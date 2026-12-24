"""Plan, generate, and validate reusable teaching videos."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import sys
import time

from .startup.preflight import assess, enforce, read_profile

PROJECT_ROOT = Path(os.environ.get("CODE2VIDEO_WORKSPACE", os.getcwd())).resolve()


def main(argv=None):
    command_started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = ["plan", "compile", "draft-code", "generate", "validate", "render"]
    parser.add_argument("action", choices=["preflight", "verify-provider", *actions])
    parser.add_argument("--check", action="append", choices=["coding", "vision", "image", "tts"],
                        help="Capability to sample with verify-provider; repeat as needed.")
    parser.add_argument("--for", choices=actions, dest="target", help="Action to check with preflight.")
    parser.add_argument("--capabilities", type=Path, help="Host capability and installation policy JSON.")
    parser.add_argument("--live", action="store_true", help="Allow real provider calls.")
    parser.add_argument("--brief", action="store_true",
                        help="Print compact progress and report paths for production; keep detailed receipts on disk.")
    parser.add_argument("--level", choices=["preschool", "elementary", "middle", "university", "graduate"],
                        default="elementary")
    parser.add_argument("--subject", default="auto", help="Any academic subject; inferred when omitted.")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--lesson", type=Path, help="Reusable custom lesson JSON.")
    inputs.add_argument("--topic", help="A concept in any academic subject.")
    inputs.add_argument("--question", help="A complete written problem to solve.")
    inputs.add_argument("--input", type=Path, help="Problem PDF, image or UTF-8 text file.")
    parser.add_argument("--character-image", type=Path, action="append", default=[],
                        help="Character artwork; repeat to rotate the cast across scenes.")
    parser.add_argument("--background-image", type=Path, action="append", default=[],
                        help="Environment artwork; repeat for successive locations.")
    parser.add_argument("--reference-video", type=Path, help="Local clip for palette and edit analysis.")
    parser.add_argument("--pages", help="One-based PDF pages, such as 2,4-5.")
    parser.add_argument("--query", help="Find relevant pages in a long text PDF.")
    parser.add_argument("--reuse-artwork", type=Path, help="Verified manifest with measured layout.")
    parser.add_argument("--prepare-only", action="store_true",
                        help="Prepare media without rendering; inspect surfaces before rendering.")
    parser.add_argument("--prepared", type=Path, help="Prepared media receipt for the render action.")
    parser.add_argument("--backend", choices=["auto", "harness", "openai"])
    parser.add_argument("--image-model", help="Caller-selected image model.")
    parser.add_argument("--llm-model", help="Caller-selected planning and temporary-code model.")
    parser.add_argument("--audio-model", help="Caller deployment ID for seed-audio-1.5.")
    parser.add_argument("--seed-languages", help="Comma-separated verified Seed Speech language coverage.")
    parser.add_argument("--vision-model", help="Caller-selected vision model.")
    parser.add_argument("--reasoning-effort", choices=["low", "medium", "high"])
    parser.add_argument("--options", type=Path, help="Video options JSON.")
    parser.add_argument("--layout", type=Path, help="Normalized physical-surface anchors JSON.")
    for name, default in [("difficulty", "standard"), ("tone", "warm"), ("style", "pixar"),
                          ("duration", "auto"), ("ratio", "auto"), ("resolution", "auto"),
                          ("sound", "auto"), ("language", "auto"), ("speaker", None)]:
        parser.add_argument(f"--{name}", default=default)
    parser.add_argument("--resource", default="seed-tts-2.0")
    parser.add_argument("--presentation", choices=["auto", "spatial", "board"], default=None)
    parser.add_argument("--speech-provider", choices=["auto", "seed-speech", "seed-audio"], default="auto")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "outputs" / "code2video")
    parser.add_argument("--presenter-image", type=Path, action="append", default=[],
                        help="Narrating portrait; pair each image with measured --speaker-mouth points.")
    parser.add_argument("--speaker-mouth", action="append", default=[], metavar="LEFT;CENTER;RIGHT",
                        help="Normalized lip seam points, e.g. '0.40,0.60;0.50,0.62;0.60,0.60'.")
    parser.add_argument("--presenter-voice", choices=["masculine","feminine","neutral"], action="append",
                        default=[], help="Reviewed voice casting direction for each speaking portrait.")
    parser.add_argument("--voice-catalog", type=Path, help="Caller-reviewed voice IDs, presentation and languages.")
    parser.add_argument("--presenter-age", choices=["child","teen","young-adult","adult","older-adult"],
                        action="append", default=[], help="Creative performance age, one per presenter.")
    parser.add_argument("--presenter-motion",type=Path,action="append",default=[],
                        help="One JSON file of visible face and body landmarks per speaking portrait.")
    parser.add_argument("--presenter-mask",type=Path,action="append",default=[],
                        help="Optional upright grayscale PNG mask per presenter; white keeps the subject.")
    args = parser.parse_args(argv)
    if args.presenter_mask and (not args.speaker_mouth or len(args.presenter_mask)!=len(args.speaker_mouth)):
        parser.error("Supply one --presenter-mask per registered speaker.")
    if args.presenter_motion and len(args.presenter_motion)!=len(args.speaker_mouth):
        parser.error("Supply one motion map per registered speaker.")
    if args.presenter_voice and not args.speaker_mouth:
        parser.error("--presenter-voice requires a speaking portrait.")
    if args.presenter_age and len(args.presenter_age) != len(args.speaker_mouth):
        parser.error("Supply one --presenter-age per speaking portrait.")
    if args.presenter_image:
        if args.character_image:
            parser.error("Choose a rotating presenter cast or a decorative cast, not both.")
        args.character_image = args.presenter_image
    if (args.presenter_image or args.speaker_mouth) and (
            not args.character_image or len(args.character_image) != len(args.speaker_mouth)):
        parser.error("Inspect each presenter and provide one --speaker-mouth per image before generation.")
    if args.action == "verify-provider":
        if not (args.check and args.live and args.backend == "openai"):
            parser.error("verify-provider requires --live --backend openai and at least one --check.")
    elif args.check:
        parser.error("--check requires verify-provider.")
    if args.target and args.action != "preflight":
        parser.error("--for applies only to preflight.")
    preview = args.action == "preflight"
    if preview:
        args.action = args.target or "generate"
    preflight_started = time.monotonic()
    try:
        profile = read_profile(args.capabilities or os.environ.get("CODE2VIDEO_CAPABILITIES_FILE"))
        checks = assess(args, PROJECT_ROOT, profile)
        preflight_seconds = round(time.monotonic()-preflight_started, 4)
    except (ValueError, OSError, TypeError, KeyError, ImportError, AttributeError) as exc:
        # Configuration files can contain private values. Do not echo their contents.
        print(json.dumps({"event": "preflight", "status": "blocked",
                          "reason": "Invalid or unreadable capability, task or runtime configuration.",
                          "error_type": type(exc).__name__}), file=sys.stderr)
        return 2
    displayed=checks
    if args.brief and not preview and checks["status"]!="blocked":
        displayed={k:checks[k] for k in ("status","action","backend","missing")}
    print(json.dumps({"event": "preflight", **displayed}), file=sys.stdout if preview else sys.stderr, flush=True)
    if preview or checks["status"] == "blocked":
        return 2 if checks["status"] == "blocked" else 0
    if args.action == "verify-provider":
        from .adapters.verification import verify
        return verify(args, PROJECT_ROOT, profile)
    from .runtime import CommandService, load_settings
    from .contracts import Lesson, VideoOptions
    from .lessons import adapt_duration, lesson_for
    from .pipeline import MediaCache, localize, prepare, render, required_shots
    from .inputs import normalize
    from .planning import check_compilation, compile_source, local_compile
    media = None
    if args.character_image or args.background_image or args.reference_video:
        if args.action not in {"plan", "generate"} or args.presentation == "board" or args.reuse_artwork or args.layout:
            parser.error("Production media requires spatial plan/generate; render reuses prepared inputs.")
        from .visuals.uploads import collect, asset_dir
        media = collect(PROJECT_ROOT, args.character_image, args.background_image, args.reference_video,
                        presenters=bool(args.speaker_mouth), masks=args.presenter_mask)
        if args.speaker_mouth:
            from .visuals.presenter import landmark_triplet
            for record, mark in zip(media["characters"], args.speaker_mouth, strict=True):
                record["mouth"] = landmark_triplet(mark, record["size"])
            from .visuals.performance import performance_map
            for record,path in zip(media["characters"],args.presenter_motion):
                record["performance"]=performance_map(json.loads(path.read_text(encoding="utf-8")))
            for record, cast in zip(media["characters"],checks.get("presenter_cast", [])):
                record["casting"] = cast
    if args.action == "render":
        if args.prepared is None or args.live or args.prepare_only or args.reuse_artwork:
            parser.error("render requires --prepared and optionally --layout, without --live.")
        stored = json.loads(args.prepared.read_text())
        items = stored if isinstance(stored, list) else [stored]
        from .delivery.project import restore_project
        items=[restore_project(item,args.prepared) for item in items]
        if not items or (args.layout and len(items) != 1):
            parser.error("A layout override requires exactly one prepared lesson.")
        if args.layout:
            items[0]["scene_layout"] = json.loads(args.layout.read_text())
        for item in items:
            item["media_prepare_seconds"] = 0
            item["localization_seconds"] = 0
            item["input_compilation"] = {}
            item["localization"] = []
            for asset in [*item.get("speech", []), *item.get("scene_artwork", {}).values()]:
                asset["cache_hit"] = True
            result = render(item, PROJECT_ROOT, args.output)
            print(json.dumps({"event": "video_verified", **result}), flush=True)
        print(json.dumps({"event": "command_complete", "elapsed_seconds":
            round(time.monotonic()-command_started, 4), "preflight_seconds": preflight_seconds}), flush=True)
        return 0
    if args.prepared or (args.prepare_only and args.action != "generate"):
        parser.error("Use --prepare-only with generate and --prepared with render.")
    payload = json.loads(args.options.read_text()) if args.options else {
        name: getattr(args, name) for name in ["level", "subject", "difficulty", "tone", "style", "duration",
                                              "ratio", "resolution", "sound", "language", "speaker", "resource",
                                              "speech_provider"]}
    if args.speech_provider != "auto":
        payload["speech_provider"] = args.speech_provider
    if payload.get("duration", "auto") != "auto":
        payload["duration"] = float(payload["duration"])
    options = VideoOptions.model_validate(payload).resolved()
    source = (normalize(PROJECT_ROOT, topic=args.topic, question=args.question,
                        path=args.input, pages=args.pages, query=args.query)
              if any(value is not None for value in (args.topic, args.question, args.input)) else None)
    if not source and (args.pages or args.query):
        parser.error("--pages and --query require --input PDF.")
    if args.action == "validate" and (source or args.lesson or args.reuse_artwork):
        parser.error("validate runs the three curated levels; use generate for custom inputs.")
    custom = Lesson.model_validate_json(args.lesson.read_text()) if args.lesson else None
    if media and custom and custom.presentation == "board" and not args.presentation:
        parser.error("Use --presentation spatial for a board lesson with production media.")
    if custom and args.presentation:
        custom = custom.model_copy(update={"presentation": args.presentation})
    if custom and custom.level != options.level:
        parser.error("Set --level or the options level to match the custom lesson.")
    lesson = custom or (None if source else adapt_duration(lesson_for(options.level), options.duration))
    overrides = {"SPEECH_TTS_RESOURCE_ID": options.resource}
    for name, key in [("backend", "CODE2VIDEO_BACKEND"), ("image_model", "CODE2VIDEO_IMAGE_MODEL"),
                      ("llm_model", "CODE2VIDEO_LLM_MODEL"), ("vision_model", "CODE2VIDEO_VISION_MODEL"),
                      ("audio_model", "CODE2VIDEO_AUDIO_MODEL"),
                      ("seed_languages", "CODE2VIDEO_SEED_SPEECH_LANGUAGES"),
                      ("reasoning_effort", "CODE2VIDEO_REASONING_EFFORT")]:
        if getattr(args, name):
            overrides[key] = getattr(args, name)
    if options.speaker:
        overrides["SPEECH_TTS_SPEAKER"] = options.speaker
    settings = load_settings(mode="live" if args.live else "offline", overrides=overrides)
    if args.action == "plan":
        local = local_compile(source, options) if source else None
        if local:
            check_compilation(local, source, options)
            lesson = local.lesson
        elif source:
            lesson = None
        from .visuals.worlds import resolve_world, coverage
        if lesson and args.presentation:
            lesson = lesson.model_copy(update={"presentation": args.presentation})
        world = resolve_world(lesson) if lesson else None
        print(json.dumps({"options": options.model_dump(), "dimensions": options.dimensions(),
                          "production_media": media,
                          "reference_storyboard": str(asset_dir(PROJECT_ROOT) /
                              (media["reference"]["storyboard"] + ".jpg")) if media and media["reference"] else None,
                          "lesson": lesson.model_dump() if lesson else None,
                          "source": source.payload() if source else None,
                          "planning_route": ("vision" if source and source.asset else
                                             "text") if lesson is None else "local",
                          "composition": "spatial-world" if world else "integrated-classroom",
                          "world": world, "shot_coverage": coverage(lesson) if world else [],
                          "planned_image_calls": (0 if args.reuse_artwork or world else
                                                  len(required_shots(lesson))) if lesson else None,
                          "planned_speech_segments": (len(lesson.scenes)
                              if options.sound == "on" else 0) if lesson else None,
                          "speech_policy": options.speech_provider},
                         indent=2, ensure_ascii=False))
        print(json.dumps({"model_configuration": {
            "backend": settings.backend, "image_model": settings.get("IMAGE_ENDPOINT"),
            "llm_model": settings.get("LLM_ENDPOINT"), "vision_model": settings.get("VLM_ENDPOINT"),
            "reasoning_effort": settings.get("CODE2VIDEO_REASONING_EFFORT")}}), file=sys.stderr)
        return 0
    started = time.monotonic()
    with CommandService(settings) as service:
        cache = MediaCache(service)
        cache.capability_report = checks
        if args.action == "draft-code":
            from .codegen import draft_code
            compiled, evidence = compile_source(source, options, cache) if source else (lesson, {})
            print(json.dumps(draft_code(compiled, cache), indent=2), flush=True)
            return 0
        if args.action == "compile":
            compiled, evidence = compile_source(source, options, cache) if source else (lesson, {})
            compiled = localize(compiled, options.language, cache)
            evidence["localization"] = cache.localizations.get(compiled.id, [])
            args.output.mkdir(parents=True, exist_ok=True)
            destination = args.output / f"compiled-{service.run_id}.json"
            destination.write_text(compiled.model_dump_json(indent=2))
            receipt = destination.with_suffix(".receipt.json")
            receipt.write_text(json.dumps(evidence, indent=2, ensure_ascii=False))
            print(json.dumps({"lesson": str(destination), "receipt": str(receipt),
                              "elapsed_seconds": round(time.monotonic() - command_started, 4)},
                             indent=2), flush=True)
            return 0
        reuse = json.loads(args.reuse_artwork.read_text()) if args.reuse_artwork else None
        levels = ["elementary", "middle", "university"] if args.action == "validate" else [options.level]
        def prepare_level(level):
            chosen_options = VideoOptions.model_validate({**payload, "level": level}).resolved()
            chosen_lesson = (custom if custom and len(levels) == 1 else None if source else
                             adapt_duration(lesson_for(level), chosen_options.duration))
            evidence = {}
            if source:
                print(json.dumps({"event": "input_compile_start", "kind": source.kind}), flush=True)
                chosen_lesson, evidence = compile_source(source, chosen_options, cache)
            if args.presentation:
                chosen_lesson = chosen_lesson.model_copy(update={"presentation": args.presentation})
            if media:
                chosen_lesson = chosen_lesson.model_copy(update={"presentation": "spatial"})
            # A remotely compiled lesson can select a different route from the
            # initial request. Revalidate before translation or media submission.
            from .visuals.worlds import resolve_world
            enforce(checks, spatial=bool(resolve_world(chosen_lesson)),
                    image=not resolve_world(chosen_lesson) and not reuse and args.live)
            localization_started = time.monotonic()
            chosen_lesson = localize(chosen_lesson, chosen_options.language, cache)
            localization_seconds = time.monotonic() - localization_started
            print(json.dumps({"event": "media_start", "level": level, "style": chosen_options.style,
                              "tone": chosen_options.tone}), flush=True)
            prepared = prepare(chosen_lesson, chosen_options, cache,
                               json.loads(args.layout.read_text()) if args.layout else None, reuse=reuse,
                               **({"cast":checks["presenter_cast"]} if checks.get("presenter_cast") else {}))
            prepared["input_compilation"] = evidence
            if media:
                from .visuals.uploads import apply_pacing
                prepared["production_media"] = media
                apply_pacing(prepared, media["reference"])
            prepared["localization_seconds"] = round(localization_seconds, 4)
            print(json.dumps({"event": "media_ready", "level": level,
                              "image_cache_hit": (prepared["illustration"] or {}).get("cache_hit"),
                              "scene_cache_hits": {shot: asset["cache_hit"] for shot, asset
                                                   in prepared["scene_artwork"].items()},
                              "speech_cache_hits": [asset["cache_hit"] for asset in prepared["speech"]],
                              "speech_engine": prepared["speech_engine"],
                              "speech_fallback": prepared["speech_fallback"],
                              "speech_seconds": [s["measurements"]["duration_seconds"]
                                                 for s in prepared["speech"]]}), flush=True)
            return prepared
        # These three tasks submit their image requests concurrently.
        with ThreadPoolExecutor(max_workers=3) as workers:
            futures = [workers.submit(prepare_level, level) for level in levels]
            prepared_items = [future.result() for future in futures]
        media_wall_seconds = time.monotonic() - started
        args.output.mkdir(parents=True, exist_ok=True)
        receipt = args.output / f"prepared-{service.run_id}.json"
        receipt.write_text(json.dumps(prepared_items, indent=2, ensure_ascii=False))
        if args.prepare_only or (not args.layout and reuse is None and any(
                item.get("composition") != "spatial-world" and scene["demonstration"]
                for item in prepared_items for scene in item["lesson"]["scenes"])):
            print(json.dumps({"status": "prepared", "prepared_receipt": str(receipt),
                              "media_wall_seconds": round(media_wall_seconds, 4),
                              "next": "Inspect the artwork; use render --prepared RECEIPT --layout LAYOUT."}),
                  flush=True)
            return 0
        results = []
        for prepared in prepared_items:
            print(json.dumps({"event": "render_start", "level": prepared["lesson"]["level"]}), flush=True)
            result = render(prepared, PROJECT_ROOT, args.output.resolve())
            results.append(result)
            print(json.dumps({"event": "video_verified", **result}), flush=True)
        from .metrics import usage_summary
        summary = {"status": "passed", "elapsed_seconds": round(time.monotonic() - command_started, 2),
                   "preflight_seconds": preflight_seconds,
                   "media_wall_seconds": round(media_wall_seconds, 4),
                   "input_processing_seconds": round(source.seconds, 4) if source else 0,
                   "planning_seconds": [item["input_compilation"].get("planning_seconds", 0)
                                        for item in prepared_items],
                   "localization_seconds": [item["localization_seconds"] for item in prepared_items],
                   "media_prepare_seconds": [item["media_prepare_seconds"] for item in prepared_items],
                   "media_usage": [usage_summary(item) for item in prepared_items],
                   "results": results, "prepared_receipt": str(receipt)}
        (args.output / f"validation-{service.run_id}.json").write_text(json.dumps(summary, indent=2))
        if args.brief:
            print(json.dumps({"status":"passed","elapsed_seconds":summary["elapsed_seconds"],
                              "report":str(args.output/f"validation-{service.run_id}.json")}),flush=True)
        else:
            print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
