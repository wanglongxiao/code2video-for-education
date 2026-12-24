"""Local spatial export with no model service or browser-profile access."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from pathlib import Path
import time
import uuid

from PIL import Image

from .contracts import Lesson, VideoOptions
from .runtime import cache_directory
from .visuals.worlds import resolve_world, coverage


def spatial_runtime():
    from .startup.system_tools import spatial_tools
    node, browser, dependencies, versions = spatial_tools()
    if not node or not browser or not all(versions.values()):
        raise RuntimeError("Spatial rendering needs Node.js, Chromium and the optional dependencies. "
                           "Run the Skill's scripts/setup_spatial.py; set CODE2VIDEO_CHROME if needed. "
                           "An explicit --presentation board can select the legacy format.")
    return node, browser, dependencies.resolve()


def render_world(prepared, root, output_root):
    from .pipeline import run_process, finish_render
    from .casting import validate_presenter_speech
    validate_presenter_speech(prepared)
    node, browser, dependencies = spatial_runtime()
    started = time.monotonic()
    root, output_root = Path(root).resolve(), Path(output_root).resolve()
    lesson = Lesson.model_validate(prepared["lesson"])
    options = VideoOptions.model_validate(prepared["options"])
    world = resolve_world(lesson)
    if not world or world != prepared.get("world"):
        raise ValueError("Prepared spatial world does not match the lesson.")
    shots = coverage(lesson)
    if len(set(shots)) < 2:
        raise ValueError("Spatial lessons need at least two purposeful camera compositions.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    slug=re.sub(r"[^a-z0-9]+","-",lesson.id.lower()).strip("-")[:48] or lesson.level
    directory = output_root / f"{slug}-{lesson.level}-{stamp}"
    directory.mkdir(parents=True)
    diagnostics = cache_directory(root) / "render-logs" / directory.name
    diagnostics.mkdir(parents=True, exist_ok=True)
    (directory / "lesson.json").write_text(lesson.model_dump_json(indent=2))
    width, height = options.dimensions()
    # Only the public lesson and timing reach the renderer; provider state stays outside it.
    request = {"lesson": lesson.model_dump(), "options": options.model_dump(),
               "world": world, "shots": shots, "timeline": prepared["timeline"],
               "width": width, "height": height, "output": str(directory),
               "dependencies": str(dependencies), "browser": browser}
    request_path = diagnostics / "render-input.json"
    from .locale_data import catalog
    request["labels"] = catalog().get(lesson.language, {}).get("labels", {})
    alignment_seconds = 0
    if prepared.get("production_media"):
        from .visuals.uploads import render_media
        request["media"] = render_media(root, prepared["production_media"])
        cast = prepared["production_media"]["characters"]
        if any("mouth" in actor for actor in cast):
            from .visuals.presenter import landmark_triplet, speech_motion
            request["media"]["mouths"] = [landmark_triplet(actor["mouth"], actor["size"]) for actor in cast]
            from .visuals.performance import performance_map
            request["media"]["performance"] = [performance_map(actor["performance"]) if actor.get("performance") else None for actor in cast]
            alignment_started = time.monotonic()
            request["media"]["voice"] = speech_motion(prepared, root, aligned=True)
            alignment_seconds = time.monotonic() - alignment_started
    prepared["presenter_alignment_seconds"] = round(alignment_seconds, 4)
    request_path.write_text(json.dumps(request, ensure_ascii=False))
    encode_start = time.monotonic()
    try:
        run_process([node, str(Path(__file__).parent / "web/export.mjs"), str(request_path)],
                    diagnostics / "spatial-render.log", timeout=1800)
    finally:
        if "media" in request:
            request_path.unlink(missing_ok=True)
    encode_seconds = time.monotonic() - encode_start
    stats = json.loads((directory / "spatial-evidence.json").read_text())
    previews = stats["previews"]
    result = finish_render(prepared, root, directory, directory / "visual.mp4", diagnostics,
                           started, encode_seconds, stats, previews, {})
    thumb_w = min(640, width)
    thumb_h = round(height * thumb_w / width)
    sheet = Image.new("RGB", (thumb_w, thumb_h * len(previews)))
    for index, name in enumerate(previews):
        with Image.open(directory / name) as image:
            sheet.paste(image.resize((thumb_w, thumb_h)), (0, index * thumb_h))
    sheet.save(directory / "contact-sheet.jpg", quality=92)
    return result
