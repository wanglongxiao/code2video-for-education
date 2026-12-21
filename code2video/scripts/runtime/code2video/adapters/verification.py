"""Explicit direct-provider checks using the same transport and durable job keys."""
import ast
import json
from pathlib import Path
import sys

from PIL import Image

from ..contracts import VideoOptions
from ..runtime import Command, CommandService, digest, load_settings
from ..speech import SEED_LOCALES, select_engine, silence_evidence


def validate_sample(kind, result, root):
    if result.status != "passed":
        raise ValueError("Missing successful provider receipt.")
    if kind == "coding":
        text = result.data.get("text", "").strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        # Match a tiny known solution without ever evaluating generated code.
        if len(text) > 2048 or ast.dump(ast.parse(text)) != ast.dump(ast.parse(
                "def triple(x):\n    return x * 3")):
            raise ValueError("Coding sample did not meet the contract.")
        return
    if len(result.assets) != 1:
        raise ValueError("Expected one usable media sample.")
    asset = result.assets[0]
    path = root / asset.path
    if digest(path) != asset.sha256:
        raise ValueError("Sample integrity check failed.")
    if kind == "image":
        with Image.open(path) as image:
            image.load()
            if min(image.size) < 16:
                raise ValueError("Invalid image sample dimensions.")
    else:
        seconds = asset.measurements.get("duration_seconds", 0)
        if seconds <= 0:
            raise ValueError("Invalid audio length.")
        silence_evidence(path, seconds)


def verify(args, root, profile):
    overrides = {"CODE2VIDEO_BACKEND": "openai"}
    for key, v in (("CODE2VIDEO_LLM_MODEL", args.llm_model), ("CODE2VIDEO_IMAGE_MODEL", args.image_model),
                   ("CODE2VIDEO_AUDIO_MODEL", args.audio_model), ("SPEECH_TTS_SPEAKER", args.speaker),
                   ("CODE2VIDEO_SEED_SPEECH_LANGUAGES", args.seed_languages)):
        if v:
            overrides[key] = v
    settings = load_settings(root=root, mode="live", overrides=overrides)
    updated = dict(profile) if profile.get("backend") == "openai" else {"backend": "openai"}
    with CommandService(settings) as service:
        for k in dict.fromkeys(args.check):
            try:
                if k == "coding":
                    command = Command(capability="modelark.text", prompt=
                        "Output only Python: def triple(x): followed by a single return x * 3. No annotations.")
                elif k == "image":
                    command = Command(capability="modelark.image", prompt="One blue circle on white.")
                else:
                    payload = json.loads(args.options.read_text()) if args.options else {}
                    options = VideoOptions.model_validate({
                        "language": args.language, "resource": args.resource, "speaker": args.speaker,
                        **payload, **({"speech_provider": args.speech_provider}
                                     if args.speech_provider != "auto" else {})}).resolved()
                    engine = select_engine(options, settings=settings)
                    if engine == "macos":
                        raise ValueError("This check tests direct provider speech only.")
                    command = Command(capability="modelark.audio" if engine == "seed-audio" else "speech.tts",
                        prompt="One, two, three.", options={"speaker": options.speaker or settings.get("SPEECH_TTS_SPEAKER"),
                        "language": SEED_LOCALES.get(options.language, options.language), "resource": options.resource})
                result = service.execute(command)
                validate_sample(k, result, root)
                updated[k] = "tested"
            except Exception as exc:
                # Never print a raw HTTP error, URL, model reply or credential.
                print(json.dumps({"event": "provider_check_failed", "capability": k,
                                  "error_type": type(exc).__name__}), file=sys.stderr)
                return 2
    print(json.dumps(updated))
    return 0
