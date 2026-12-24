"""Read-only host inventory and task gate. Startup needs only the standard library."""
import importlib.metadata as metadata
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from .system_tools import spatial_tools


FEATURES = ("coding", "vision", "image", "tts")
STATES = {"tested", "listed", "unavailable", "unknown"}
PACKAGES = (("pydantic", "pydantic", (2, 8), 3), ("Pillow", "PIL", (10,), 13),
            ("httpx", "httpx", (0, 27), 1), ("python-dotenv", "dotenv", (1,), 2),
            ("PyMuPDF", "fitz", (1, 24), 2), ("sympy", "sympy", (1, 13), 2))


def read_profile(path):
    if not path:
        return {}
    path = Path(path)
    if path.stat().st_size > 4096:
        raise ValueError("Invalid host profile.")
    p = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(p, dict) or set(p) - {"backend", "install", "binding", *FEATURES}:
        raise ValueError("Unexpected host profile fields.")
    if p.get("backend") not in {"harness", "openai"} or (
            p.get("install", "unknown") not in {"allowed", "denied", "unknown"} or
            any(p.get(k, "unknown") not in STATES for k in FEATURES)):
        raise ValueError("Invalid host capability state.")
    if "binding" in p and (not isinstance(p["binding"],str) or not re.fullmatch("[a-f0-9]{64}",p["binding"])):
        raise ValueError("Invalid provider verification binding.")
    return p


def provider_binding(settings):
    # Bind successful probes to models, routes and credential values. Never
    # serialize the source values, even when verification fails.
    keys=("CODE2VIDEO_BASE_URL","CODE2VIDEO_API_KEY","CODE2VIDEO_IMAGE_BASE_URL",
          "CODE2VIDEO_IMAGE_API_KEY","LLM_ENDPOINT","VLM_ENDPOINT","IMAGE_ENDPOINT",
          "CODE2VIDEO_AUDIO_MODEL","CODE2VIDEO_REASONING_EFFORT","CODE2VIDEO_TTS_MODEL",
          "CODE2VIDEO_SPEECH_BASE_URL","CODE2VIDEO_SPEECH_API_KEY","SPEECH_BASE_URL",
          "SPEECH_APIKEY","SPEECH_TTS_SPEAKER","CODE2VIDEO_SPEECH_PROTOCOL")
    return hashlib.sha256(json.dumps({k:settings.get(k) for k in keys},sort_keys=True).encode()).hexdigest()


def cached_profile(root):
    """Read only evidence previously written by explicit provider verification."""
    from ..runtime import cache_directory
    path = cache_directory(root)/"verified-capabilities.json"
    return read_profile(path) if path.is_file() else {}


def require_capability(report, capability):
    if not report["services"][capability]["callable"]:
        raise ValueError(f"Verify the {capability} capability before creating a model job.")


def command_available(name, flag, minimum=0):
    exe = shutil.which(name)
    if not exe:
        return False
    try:
        result = subprocess.run([exe, flag], capture_output=True, timeout=5)
        if result.returncode:
            return False
        if minimum:
            match = re.match(rb"v?(\d+)", result.stdout)
            return bool(match and int(match[1]) >= minimum)
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False


def package_available(dist, module, low, high):
    try:
        version = tuple(int(i) for i in re.match(r"\d+(?:\.\d+)*", metadata.version(dist))[0].split("."))
        return low <= version < (high,) and importlib.util.find_spec(module) is not None
    except (metadata.PackageNotFoundError, TypeError, ValueError, ImportError):
        return False


def writable(path):
    # Check the closest existing parent without creating the final output directory.
    path = Path(path).resolve()
    while not path.exists() and path != path.parent:
        path = path.parent
    try:
        with tempfile.TemporaryFile(dir=path) as f:
            f.write(b"ok")
        return True
    except OSError:
        return False


def inventory(output):
    _, browser, _, js = spatial_tools()
    managers = {name: bool(shutil.which(name)) for name in
                ("uv", "npm", "brew", "apt-get", "dnf", "pacman", "winget", "choco", "conda")}
    managers["pip"] = importlib.util.find_spec("pip") is not None
    return {"python_3_11": sys.version_info >= (3, 11),
            "python_packages": {d: package_available(d, m, lo, hi) for d, m, lo, hi in PACKAGES},
            "ffmpeg": command_available("ffmpeg", "-version"), "ffprobe": command_available("ffprobe", "-version"),
            "node_20": command_available("node", "--version", 20), "chromium": bool(browser),
            "spatial_packages": js, "output_writable": writable(output),
            "cache_writable": writable(os.getenv("CODE2VIDEO_CACHE_DIR") or tempfile.gettempdir()),
            "package_managers": [name for name, found in managers.items() if found]}


def spatial_missing(rt):
    return [k for k in ("node_20", "chromium") if not rt[k]] + [
        k for k, ok in rt["spatial_packages"].items() if not ok]


def enforce(report, *, spatial, image):
    missing = spatial_missing(report["runtime"]) if spatial else []
    if image and not report["services"]["image"]["callable"]:
        missing.append("image")
    if missing:
        raise ValueError("Resolved lesson failed preflight: " + ", ".join(missing))


def audio_route(args, options, settings):
    from ..contracts import VideoOptions
    from ..speech import select_engine
    opts = VideoOptions.model_validate({**options, "speech_provider":
        args.speech_provider if args.speech_provider != "auto" else options.get("speech_provider", "auto"),
        "language": options.get("language", args.language),
        "resource": options.get("resource", args.resource),
        "speaker": options.get("speaker", args.speaker)}).resolved()
    return select_engine(opts, settings=settings)


def service_inventory(settings, profile, backend, engine):
    def get(key):
        return settings.get(key) if settings else ""
    base = get("CODE2VIDEO_BASE_URL") or get("OPENAI_BASE_URL")
    image_base = get("CODE2VIDEO_IMAGE_BASE_URL") or base
    speech_base = get("CODE2VIDEO_SPEECH_BASE_URL")
    if engine == "seed-audio":
        tts_config = bool(base and get("CODE2VIDEO_AUDIO_MODEL"))
    elif get("CODE2VIDEO_SPEECH_PROTOCOL") == "openai":
        tts_config = bool((speech_base or base) and get("CODE2VIDEO_TTS_MODEL"))
    else:
        tts_config = bool((speech_base or get("SPEECH_BASE_URL")) and
                          (get("CODE2VIDEO_SPEECH_API_KEY") if speech_base else get("SPEECH_APIKEY")))
    key_ok=bool(get("CODE2VIDEO_API_KEY"))
    configured = {"coding": bool(base and key_ok), "vision": bool(base and key_ok),
                  "image": bool(image_base and (get("CODE2VIDEO_IMAGE_API_KEY") if get("CODE2VIDEO_IMAGE_BASE_URL") else key_ok)),
                  "tts": bool(tts_config and (key_ok if engine=="seed-audio" else
                      get("CODE2VIDEO_SPEECH_API_KEY") or get("SPEECH_APIKEY") or key_ok))}
    rows = {}
    for k in FEATURES:
        state = profile.get(k, "unknown") if profile.get("backend") == backend else "unknown"
        if backend=="openai" and settings and profile.get("binding")!=provider_binding(settings):
            state="unknown"
        usable = state == "tested" or (state == "listed" and backend == "harness")
        if backend == "openai" and not configured[k]:
            usable = False
        rows[k] = {"evidence": state, "callable": usable,
                   "configured": configured[k] if backend == "openai" else None}
    return rows


def assess(args, root, profile):
    options = json.loads(args.options.read_text()) if args.options else {}
    production = args.action in {"generate", "validate", "render"}
    existing = args.action == "render"
    lesson = json.loads(args.lesson.read_text()) if args.lesson else {}
    board = (args.presentation or lesson.get("presentation")) == "board"
    spatial = production and not board
    if existing and args.prepared:
        items = json.loads(args.prepared.read_text())
        spatial = any(i.get("composition") == "spatial-world" for i in
                      (items if isinstance(items, list) else [items]))
    sound = options.get("sound", args.sound) != "off"
    runtime = inventory(args.output)
    from ..visuals.articulation import executable
    runtime["presenter_aligner"] = bool(executable())
    missing = [] if runtime["python_3_11"] else ["python>=3.11"]
    missing += [name for name, ok in runtime["python_packages"].items() if not ok]
    backend, settings = args.backend or "auto", None
    engine = options.get("speech_provider", args.speech_provider)
    if not missing:
        from ..runtime import load_settings
        overrides = {key: value for key, value in [
            ("CODE2VIDEO_BACKEND", args.backend), ("SPEECH_TTS_SPEAKER", options.get("speaker", args.speaker)),
            ("CODE2VIDEO_SEED_SPEECH_LANGUAGES", args.seed_languages),
            ("CODE2VIDEO_AUDIO_MODEL", args.audio_model),("CODE2VIDEO_LLM_MODEL",args.llm_model),
            ("CODE2VIDEO_VISION_MODEL",args.vision_model),("CODE2VIDEO_IMAGE_MODEL",args.image_model),
            ("CODE2VIDEO_REASONING_EFFORT",args.reasoning_effort)] if value}
        settings = load_settings(root=root, overrides=overrides)
        if not profile:
            profile = cached_profile(root)
        backend = settings.backend
        if (production and not existing and sound) or "tts" in (args.check or []):
            engine = audio_route(args, options, settings)
    if production or args.reference_video or "tts" in (args.check or []):
        missing.extend(k for k in ("ffmpeg", "ffprobe") if not runtime[k])
    if spatial:
        missing.extend(spatial_missing(runtime))
    speaking_cast = getattr(args, "speaker_mouth", []) and sound
    if existing and args.prepared:
        from ..visuals.presenter import saved_motion
        from ..casting import validate_presenter_speech
        try:
            for item in (items if isinstance(items, list) else [items]):
                validate_presenter_speech(item)
        except ValueError:
            missing.append("regenerate_presenter_audio_for_selected_cast")
        speaking_cast = any(i.get("options", {}).get("sound") != "off" and
            any("mouth" in c for c in (i.get("production_media") or {}).get("characters", []))
            and saved_motion(i) is None
            for i in (items if isinstance(items, list) else [items]))
    if production and speaking_cast and not runtime["presenter_aligner"]:
        missing.append("rhubarb_for_speaking_presenter")
    if args.action != "plan":
        missing.extend(k for k in ("output_writable", "cache_writable") if not runtime[k])
    cast = []
    if settings and getattr(args,"speaker_mouth",[]) and sound and args.action in {"plan","generate"}:
        from ..contracts import VideoOptions
        from ..casting import cast_voices
        opts = VideoOptions.model_validate({**{"language":args.language,"resource":args.resource,
            "speaker":args.speaker,"speech_provider":args.speech_provider},**options}).resolved()
        try:
            cast=cast_voices(args.presenter_voice,len(args.speaker_mouth),opts,settings,args.voice_catalog,
                            ages=getattr(args,"presenter_age",None))
            engine=cast[0]["engine"]
        except (ValueError, KeyError, TypeError, OSError):
            missing.append("review_presenter_voice_and_language_catalog")
    services = service_inventory(settings, profile, backend, engine)
    if settings and backend=="openai" and args.live and not existing and not settings.get("CODE2VIDEO_API_KEY"):
        missing.append("modelark_api_key")
    if args.action == "verify-provider":
        missing.extend(k + "_configuration" for k in set(args.check) if not services[k]["configured"])
    required = {"coding": args.action == "draft-code" and args.live,
                "vision": False,
                "image": production and not existing and board and not args.reuse_artwork and args.live,
                "tts": production and not existing and sound and args.live}
    for k, needed in required.items():
        services[k]["required"] = bool(needed)
        if needed and not services[k]["callable"]:
            missing.append(k)
    cache_only = not args.live and not existing and (
        args.action == "draft-code" or production and (board and not args.reuse_artwork or sound))
    permission = profile.get("install", "unknown")
    managers = runtime["package_managers"]
    system = set(managers) & {"brew", "apt-get", "dnf", "pacman", "winget", "choco", "conda"}
    paths = {"python_runtime": bool(system or "uv" in managers),
             "python_packages": any(k in managers for k in ("pip", "uv", "conda")),
             "ffmpeg_tools": bool(system), "spatial_packages": "npm" in managers}
    installation = {"host_policy": permission, "routes": {
        k: ("denied" if permission == "denied" else "no_detected_manager" if not found else
            "permitted_manager_present" if permission == "allowed" else "permission_unknown")
        for k, found in paths.items()}, "installation_attempted": False}
    return {"status": "blocked" if missing else "cache_only" if cache_only else "ready",
            "action": args.action, "backend": backend, "runtime": runtime, "services": services,
            "presenter_cast":cast,
            "installation": installation, "missing": missing, "provider_probes_sent": 0,
            "harness_model": {"selection": "Use the caller's active host model.",
                              "required_model": None},
            "remediation": ("Set MODELARK_APIKEY securely in the workspace environment, then verify-provider. Do not paste the key into chat."
                            if "modelark_api_key" in missing else
                            "See references/preflight.md; resolve missing items and rerun the same check."
                            if missing else "Existing media must pass cache hash checks." if cache_only else None)}
