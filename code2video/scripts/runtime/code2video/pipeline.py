"""Cached provider media, measured narration, and local H.264 video encoding."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import threading
import time
import uuid

from .runtime import CommandService, Command, digest, measure, provider_identity
from .contracts import LANGUAGES, Lesson, VideoOptions, build_timeline
from .visuals.art_direction import art_profile, image_prompt, required_shots


def run_process(args, log: Path, timeout=600):
    """Keep complete process diagnostics before raising an error."""
    with log.open("wb") as output:
        result = subprocess.run(args, stdout=output, stderr=subprocess.STDOUT, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Command failed; inspect {log}")


class MediaCache:
    def __init__(self, service: CommandService):
        self.service = service
        self.directory = service.settings.local / "code2video" / "cache"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.locks = {}
        self.localizations = {}
        if service.settings.mode == "live":
            # Open the job database once before worker threads start.
            service.jobs

    def get(self, capability, text, *, options=None, identity=None):
        fingerprint = json.dumps({"capability": capability, "text": text,
                                  "options": options or {}, "identity": identity}, sort_keys=True)
        key = hashlib.sha256(fingerprint.encode()).hexdigest()
        with self.lock:
            gate = self.locks.setdefault(key, threading.Lock())
        with gate:
            record = self.directory / f"{key}.json"
            if record.exists():
                saved = json.loads(record.read_text())
                path = self.service.settings.root / saved["path"]
                if path.is_file() and digest(path) == saved["sha256"]:
                    return {**saved, "cache_hit": True}
                # Repair local damage from the persisted receipt, never resubmit generation.
                if self.service.settings.mode == "live":
                    result = self.service.execute(Command(capability="job.retry-download",
                        project="code2video", job_id=saved["job_id"]))
                else:
                    raise RuntimeError("Cached asset is unavailable in offline mode.")
            elif self.service.settings.mode != "live":
                raise RuntimeError("No verified cached media; use --live for provider generation.")
            else:
                result = self.service.execute(Command(capability=capability, project="code2video",
                    prompt=text, options=options or {}, client_request_key=f"c2v-{key}"))
            if result.status != "passed" or not result.assets:
                code = ((result.error.get("code") if isinstance(result.error, dict)
                         else result.error.code) if result.error else result.state or result.status)
                raise RuntimeError(f"{capability}: {code}; original job {result.job_id}. "
                                   "Inspect the original job before any new submission.")
            asset = result.assets[0]
            saved = {**asset.model_dump(mode="json"), "job_id": result.job_id,
                     "request_id": result.request_id, "model": result.model,
                     "usage": result.usage, "cache_hit": False}
            temporary = record.with_suffix(".tmp")
            temporary.write_text(json.dumps(saved, indent=2))
            temporary.replace(record)
            return saved


def scene_image_size(options: VideoOptions):
    """Use an approximately 2K native frame with the requested aspect ratio."""
    a, b = map(int, options.resolved().ratio.split(":"))
    unit = math.sqrt(2560 * 1440 / (a * b))
    width, height = (math.ceil(a * unit / 16) * 16, math.ceil(b * unit / 16) * 16)
    return f"{width}x{height}"


def reusable_artwork(manifest, lesson, options, root):
    """Validate appearance, intact source files and measured placement before reuse."""
    previous = VideoOptions.model_validate(manifest["options"]).resolved()
    if any(getattr(previous, field) != getattr(options, field)
           for field in ("style", "tone", "ratio")):
        raise ValueError("Reused artwork must match the requested style, tone and ratio.")
    if (lesson.art_direction or manifest.get("lesson", {}).get("art_direction")) and (
            manifest.get("lesson", {}).get("art_direction") != art_profile(lesson)):
        raise ValueError("Reused artwork must match the lesson's art direction.")
    from .scene_layout import SceneLayout
    placement = SceneLayout.model_validate(manifest["scene_layout"])
    artwork = manifest["scene_artwork"]
    selected = {}
    for shot in required_shots(lesson):
        if shot not in artwork:
            raise ValueError(f"Reused artwork has no required {shot} shot.")
        asset = artwork[shot]
        path = (root / asset["path"]).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError("Reused artwork must be an existing project-local file.")
        if digest(path) != asset["sha256"] or placement.artwork_sha256.get(shot) != asset["sha256"]:
            raise ValueError("Reused artwork requires an intact hash and matching measured layout.")
        from PIL import Image
        with Image.open(path) as image:
            a, b = map(int, options.ratio.split(":"))
            if abs(image.width / image.height / (a / b) - 1) > .01:
                raise ValueError("Reused artwork would require cropping to match the selected ratio.")
        selected[shot] = {**asset, "cache_hit": True}
    placement = placement.model_copy(update={
        "artwork_sha256": {shot: placement.artwork_sha256[shot] for shot in selected}})
    return selected, placement.model_dump()


def prepare(lesson: Lesson, options: VideoOptions, cache: MediaCache, layout=None, reuse=None):
    started = time.monotonic()
    options = options.resolved()
    from .visuals.worlds import resolve_world, coverage
    world = resolve_world(lesson)
    if world:
        if len(set(coverage(lesson))) < 2:
            raise ValueError("Spatial lessons need at least two purposeful camera compositions.")
        from .world_renderer import spatial_runtime
        spatial_runtime()
        if reuse:
            raise ValueError("Spatial worlds use geometry; --reuse-artwork applies to explicit board lessons.")
    if lesson.level != options.level or lesson.language != options.language:
        raise ValueError("Lesson level/language must match the resolved video options.")
    reused = {}
    if reuse is not None:
        reused, measured_layout = reusable_artwork(reuse, lesson, options, cache.service.settings.root)
        if layout is not None and layout != measured_layout:
            raise ValueError("Reused artwork carries its measured layout; omit a different --layout.")
        layout = measured_layout
    local_speech, voice, fallback = None, None, None
    engine = "off"
    if options.sound == "on":
        from .speech import MacSpeech, choose_voice, select_engine
        engine = select_engine(options, settings=cache.service.settings)
        if engine == "seed-audio" and options.speech_provider == "auto":
            fallback = f"{options.language} is outside the declared Seed Speech resource/voice coverage."
        if engine == "macos":
            try:
                local_speech = MacSpeech(cache.service.settings)
                voice = choose_voice(local_speech.voices, options.language, options.local_voice)
                if voice is None:
                    raise ValueError(f"No installed macOS voice for {options.language}.")
            except (ValueError, RuntimeError) as error:
                if options.speech_provider == "macos":
                    raise
                fallback = str(error)
                engine, local_speech = "seed-speech", None
    if engine == "seed-speech":
        legacy_speech = getattr(cache.service.settings, "backend", "byteplus") == "byteplus"
        configured = cache.service.settings.get("SPEECH_TTS_SPEAKER")
        speaker = options.speaker or configured
        if not speaker:
            raise ValueError("Configure a Seed-Speech speaker before generation.")
        if legacy_speech and (speaker != configured or
                              options.resource != cache.service.settings.get("SPEECH_TTS_RESOURCE_ID")):
            raise ValueError("Pipeline speaker/resource must match this service's explicit configuration.")
    else:
        speaker = None
    with ThreadPoolExecutor(max_workers=5) as workers:
        image_futures = {shot: workers.submit(cache.get, "modelark.image",
            image_prompt(lesson, options, shot), options={"size": scene_image_size(options)},
            identity=provider_identity(cache.service, "image")) for shot in ([] if world else required_shots(lesson))
            if shot not in reused}
        speech_futures = []
        if engine == "macos":
            speech_futures = [workers.submit(local_speech.get, scene.narration, voice)
                              for scene in lesson.scenes]
        elif engine == "seed-speech":
            from .speech import SEED_LOCALES
            identity = {"speaker": speaker, "resource": options.resource,
                        "model": cache.service.settings.get("CODE2VIDEO_TTS_MODEL"),
                        "protocol": cache.service.settings.get("CODE2VIDEO_SPEECH_PROTOCOL"),
                        "backend": getattr(cache.service.settings, "backend", "byteplus"),
                        "base_url": cache.service.settings.get("CODE2VIDEO_SPEECH_BASE_URL") or
                                    cache.service.settings.get("SPEECH_BASE_URL") or
                                    cache.service.settings.get("CODE2VIDEO_BASE_URL") or
                                    cache.service.settings.get("OPENAI_BASE_URL"),
                        "sample_rate": cache.service.settings.get("SPEECH_TTS_SAMPLE_RATE"),
                        "language": options.language}
            speech_options = {"language": SEED_LOCALES.get(options.language, options.language),
                              "speaker": speaker, "resource": options.resource}
            speech_futures = [workers.submit(cache.get, "speech.tts", scene.narration,
                              options=speech_options, identity=identity)
                              for scene in lesson.scenes]
        elif engine == "seed-audio":
            identity = {"model": cache.service.settings.get("AUDIO_ENDPOINT"),
                        "backend": getattr(cache.service.settings, "backend", "byteplus"),
                        "base_url": cache.service.settings.get("CODE2VIDEO_BASE_URL") or
                                    cache.service.settings.get("OPENAI_BASE_URL") or
                                    cache.service.settings.get("MODELARK_BASE_URL"),
                        "language": options.language}
            speech_futures = [workers.submit(cache.get, "modelark.audio",
                f"Read the following text verbatim in {LANGUAGES[options.language]}. "
                "Use clear teaching narration only, without music, sound effects or added words.\n"
                + scene.narration, identity=identity) for scene in lesson.scenes]
        artwork = {**reused, **{shot: future.result() for shot, future in image_futures.items()}}
        speech = [future.result() for future in speech_futures]
    durations = [asset["measurements"]["duration_seconds"] for asset in speech] if speech else [0] * len(lesson.scenes)
    timeline = build_timeline(durations, options.duration, options.fps)
    requested_duration = options.duration
    options = options.model_copy(update={"duration": timeline[-1]["end"]})
    from .scene_layout import SceneLayout
    chosen_layout = SceneLayout.model_validate(layout or {})
    for shot, expected in chosen_layout.artwork_sha256.items():
        if shot not in artwork or artwork[shot]["sha256"] != expected:
            raise ValueError("Measured layout belongs to different scene artwork.")
    return {"lesson": lesson.model_dump(), "options": options.model_dump(),
            "illustration": next(iter(artwork.values()), None), "scene_artwork": artwork,
            "scene_layout": chosen_layout.model_dump(),
            "composition": "spatial-world" if world else "integrated-classroom",
            "world": world, "shot_coverage": coverage(lesson) if world else [],
            "speech": speech, "timeline": timeline,
            "requested_duration": requested_duration,
            "localization": getattr(cache, "localizations", {}).get(lesson.id, []),
            "speech_engine": engine, "speech_fallback": fallback,
            "media_prepare_seconds": round(time.monotonic() - started, 4)}


def localize(lesson: Lesson, language: str, cache: MediaCache):
    """One bounded translation request; math parameters and equations stay immutable."""
    if lesson.language == language:
        return lesson
    if language not in LANGUAGES:
        raise ValueError("Unknown language.")
    prompt = ("Translate the following teaching titles and narration into "
              f"{LANGUAGES[language]}. Keep it concise and speakable. Return only JSON with "
              "'title' and 'scenes', a list of objects with 'title' and 'narration'. "
              "Preserve every factual statement and the scene order.\n"
              + json.dumps({"title": lesson.title, "scenes": [
                  {"title": scene.title, "narration": scene.narration} for scene in lesson.scenes]}))
    key = hashlib.sha256(json.dumps({"prompt": prompt, "provider": provider_identity(
        cache.service, "text")}, sort_keys=True).encode()).hexdigest()
    path = cache.directory / f"translation-{key}.json"
    receipt_path = path.with_suffix(".receipt.json")
    cache_hit = path.exists()
    receipt = {"job_id": f"translation-{key}", "usage": {}, "cache_hit": cache_hit}
    if path.exists():
        translated = json.loads(path.read_text())
        if receipt_path.exists():
            receipt = {**json.loads(receipt_path.read_text()), "cache_hit": True}
    else:
        if cache.service.settings.mode != "live":
            raise RuntimeError("Translation is not cached; use --live or provide a translated lesson.")
        result = cache.service.execute(Command(capability="modelark.text", project="code2video",
            prompt=prompt, client_request_key=f"translation-{key}"))
        if result.status != "passed":
            raise RuntimeError(f"Translation failed; original job {result.job_id}")
        receipt = {"job_id": result.job_id, "request_id": result.request_id,
                   "model": result.model, "usage": result.usage, "cache_hit": False}
        raw = result.data["text"].strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
        translated = json.loads(raw)
    if len(translated["scenes"]) != len(lesson.scenes):
        raise ValueError("Translation changed the scene count.")
    scenes = [scene.model_copy(update={"title": item["title"], "narration": item["narration"]})
              for scene, item in zip(lesson.scenes, translated["scenes"])]
    output = Lesson.model_validate({**lesson.model_dump(), "language": language,
                                   "title": translated["title"],
                                   "scenes": [s.model_dump() for s in scenes]})
    path.write_text(json.dumps(translated, indent=2, ensure_ascii=False))
    receipt_path.write_text(json.dumps(receipt, indent=2))
    with cache.lock:
        cache.localizations[lesson.id] = [receipt]
    return output


def render(prepared: dict, root: Path, output_root: Path):
    if prepared.get("composition") == "spatial-world":
        from .world_renderer import render_world
        return render_world(prepared, root, output_root)
    from .scene_renderer import SceneRenderer
    started = time.monotonic()
    root, output_root = root.resolve(), output_root.resolve()
    lesson = Lesson.model_validate(prepared["lesson"])
    options = VideoOptions.model_validate(prepared["options"])
    shots = required_shots(lesson)
    artwork = prepared.get("scene_artwork")
    if not artwork or not set(shots) <= artwork.keys():
        raise ValueError("The prepared receipt is missing required scene artwork.")
    from .scene_layout import SceneLayout
    layout = SceneLayout.model_validate(prepared.get("scene_layout") or {})
    if any(scene.demonstration for scene in lesson.scenes):
        if not set(shots) <= layout.artwork_sha256.keys() or layout.desk.desk is None:
            raise ValueError("Spatial demonstrations need measured board and table anchors bound to all "
                             "artwork hashes. Prepare media first, then render with --layout.")
    for shot, expected in layout.artwork_sha256.items():
        if shot not in artwork or digest(root / artwork[shot]["path"]) != expected:
            raise ValueError(f"Measured layout does not match the source file for {shot}.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    directory = output_root / f"{lesson.level}-{stamp}"
    directory.mkdir(parents=True)
    from .runtime import cache_directory
    diagnostics = cache_directory(root) / "render-logs" / directory.name
    diagnostics.mkdir(parents=True, exist_ok=True)
    (directory / "lesson.json").write_text(json.dumps(prepared["lesson"], indent=2, ensure_ascii=False))
    # Deliver original image bytes. Transcoding to PNG costs time and changes the
    # measured hash without adding any image detail.
    from PIL import Image
    delivered_artwork = {}
    for shot in shots:
        asset = artwork[shot]
        source = root / asset["path"]
        with Image.open(source) as image:
            a, b = map(int, options.resolved().ratio.split(":"))
            if shot in layout.artwork_sha256 and abs(image.width / image.height / (a / b) - 1) > .01:
                raise ValueError(f"Measured {shot} artwork does not match the output aspect ratio.")
            extension = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "AVIF": "avif"}.get(image.format, "img")
        delivered_artwork[shot] = f"{shot}.{extension}"
        shutil.copyfile(source, directory / delivered_artwork[shot])
    engine = SceneRenderer(lesson, options, {shot: directory / name for shot, name in delivered_artwork.items()},
                           layout)
    engine.speech_durations = {index: asset["measurements"]["duration_seconds"]
                               for index, asset in enumerate(prepared["speech"])}
    engine.scene_durations = {index: segment["end"] - segment["start"]
                              for index, segment in enumerate(prepared["timeline"])}
    width, height = options.dimensions()
    frames = round(float(options.duration) * options.fps)
    silent = directory / "visual.mp4"
    args = ["ffmpeg", "-nostdin", "-y", "-v", "warning", "-f", "rawvideo",
            "-pixel_format", "rgb24", "-video_size", f"{width}x{height}",
            "-framerate", str(options.fps), "-i", "pipe:0", "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-threads", "2", "-movflags", "+faststart", str(silent)]
    previews = []
    encode_started = time.monotonic()
    with (diagnostics / "render.log").open("wb") as log:
        process = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=log, stderr=log)
        try:
            index = 0
            last_image, frame_bytes = None, None
            engine.stats.update(raw_frame_serializations=0, raw_frame_reuses=0)
            for frame in range(frames):
                t = frame / options.fps
                while index + 1 < len(prepared["timeline"]) and t >= prepared["timeline"][index]["end"]:
                    index += 1
                segment = prepared["timeline"][index]
                image = engine.frame(index, t - segment["start"], segment["end"] - segment["start"], t)
                # A settled frame is immutable; serialize it once while it is reused.
                if image is not last_image:
                    frame_bytes = image.tobytes()
                    last_image = image
                    engine.stats["raw_frame_serializations"] += 1
                else:
                    engine.stats["raw_frame_reuses"] += 1
                process.stdin.write(frame_bytes)
                if frame == round(((segment["start"] + segment["end"]) / 2) * options.fps):
                    name = f"scene-{index + 1:02d}.png"
                    image.save(directory / name, compress_level=1)
                    previews.append(name)
            process.stdin.close()
            if process.wait(timeout=600):
                raise RuntimeError(f"Video encoding failed; inspect {diagnostics / 'render.log'}")
        except BaseException:
            process.kill()
            process.wait()
            raise
    encode_seconds = time.monotonic() - encode_started
    result = finish_render(prepared, root, directory, silent, diagnostics, started,
                           encode_seconds, engine.stats, previews, delivered_artwork)
    engine.contact_sheet([directory / p for p in previews], directory / "contact-sheet.jpg")
    return result


def finish_render(prepared, root, directory, silent, diagnostics, started,
                  encode_seconds, renderer_stats, previews, delivered_artwork):
    """Shared full decode, complete speech, acoustic checks and delivery receipts."""
    lesson = Lesson.model_validate(prepared["lesson"])
    options = VideoOptions.model_validate(prepared["options"])
    width, height = options.dimensions()
    frames = round(float(options.duration) * options.fps)
    mix_started = time.monotonic()
    final = directory / "video.mp4"
    if options.sound == "on":
        inputs, filters, labels = [], [], []
        for index, (asset, segment) in enumerate(zip(prepared["speech"], prepared["timeline"])):
            inputs.extend(["-i", str(root / asset["path"])])
            delay = round(segment["speech_start"] * 1000)
            filters.append(f"[{index + 1}:a]aresample=48000,adelay={delay}:all=1[a{index}]")
            labels.append(f"[a{index}]")
        filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,"
                       f"apad,atrim=duration={options.duration}[voice]")
        run_process(["ffmpeg", "-nostdin", "-y", "-v", "warning", "-i", str(silent), *inputs,
                     "-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[voice]",
                     "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", str(options.duration),
                     "-movflags", "+faststart", str(final)], diagnostics / "audio-mix.log")
        silent.unlink()
    else:
        silent.rename(final)
    mix_seconds = time.monotonic() - mix_started
    # Export an ordinary subtitle file in addition to burned-in scene captions.
    def timestamp(t):
        ms = round(t * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    captions = []
    for index, (scene, segment) in enumerate(zip(lesson.scenes, prepared["timeline"])):
        end = segment["speech_end"] if prepared["speech"] else segment["end"]
        start = segment["speech_start"] if prepared["speech"] else segment["start"]
        captions.append(f"{index + 1}\n{timestamp(start)} --> {timestamp(end)}\n{scene.narration}\n")
    (directory / "captions.srt").write_text("\n".join(captions))
    from .runtime import load_settings
    verify_started = time.monotonic()
    measured = measure(load_settings(root=root), final, "video")
    streams = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                                  "-of", "json", str(final)]))["streams"]
    actual_audio = any(s["codec_type"] == "audio" for s in streams)
    if actual_audio != (options.sound == "on"):
        raise RuntimeError("Final audio stream does not match the sound option.")
    if abs(measured.measurements["duration_seconds"] - float(options.duration)) > 1 / options.fps + .03:
        raise RuntimeError("Final video duration does not match the requested duration.")
    if (measured.measurements["width"], measured.measurements["height"]) != (width, height):
        raise RuntimeError("Final frame dimensions do not match the requested resolution.")
    if measured.measurements["frames"] != frames:
        raise RuntimeError("Final frame count does not match the requested timeline.")
    acoustic = None
    if actual_audio:
        from .speech import silence_evidence
        acoustic = silence_evidence(final, float(options.duration))
        # Check every acoustic pause, including silence inside provider-produced segments.
        if acoustic["max_silence_seconds"] > 3.0:
            raise ValueError("Final acoustic silence exceeds 3 seconds; revise timing or narration.")
    verify_seconds = time.monotonic() - verify_started
    manifest = {**prepared, "video": measured.model_dump(mode="json"), "previews": previews,
                "delivered_artwork": delivered_artwork,
                "render_seconds": round(time.monotonic() - started, 2),
                "phase_seconds": {"input_processing": prepared.get("input_compilation", {}).get(
                                      "input_processing_seconds", 0),
                                  "lesson_planning": prepared.get("input_compilation", {}).get(
                                      "planning_seconds", 0),
                                  "localization": prepared.get("localization_seconds", 0),
                                  "media_preparation": prepared.get("media_prepare_seconds", 0),
                                  "frame_render_and_encode": round(encode_seconds, 4),
                                  "audio_mix": round(mix_seconds, 4),
                                  "media_verification": round(verify_seconds, 4)},
                "renderer_stats": renderer_stats,
                "verification": {"full_decode": "passed", "duration": "passed",
                                 "audio_stream": "passed", "speech_boundaries": "passed",
                                 "acoustic_silence": acoustic},
                "source": "code2video portable teaching runtime"}
    from .metrics import usage_summary
    manifest["media_usage"] = usage_summary(prepared)
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    return {"directory": str(directory), "video": str(final), "manifest": str(directory / "manifest.json")}
