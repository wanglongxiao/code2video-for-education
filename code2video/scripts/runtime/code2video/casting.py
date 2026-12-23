"""Resolve a reviewed presenter voice brief against language-specific provider metadata."""
import json
from pathlib import Path

SEED = [
    ("en_male_tim_uranus_bigtts", "masculine", ["en"]),
    ("en_female_stokie_uranus_bigtts", "feminine", ["en"]),
    ("zh_male_m191_uranus_bigtts", "masculine", ["zh", "en"]),
    ("zh_female_vv_uranus_bigtts", "feminine", ["zh", "en"]),
]


def cast_voices(briefs, count, options, settings, catalog=None):
    from .speech import select_engine
    if not count or options.sound == "off":
        return []
    if len(briefs) != count:
        raise ValueError("Inspect each portrait and provide one --presenter-voice per speaker.")
    if select_engine(options,settings=settings)=="seed-audio":
        if options.speaker:
            raise ValueError("Seed Audio casting uses a voice brief, not a Seed Speech speaker ID.")
        if any(b not in ("masculine","feminine","neutral") for b in briefs):
            raise ValueError("Unresolved presenter voice brief.")
        return [dict(voice=b,language=options.language,engine="seed-audio",speaker=None) for b in briefs]
    protocol = settings.get("CODE2VIDEO_SPEECH_PROTOCOL") or "seed-speech"
    if catalog:
        rows = json.loads(Path(catalog).read_text(encoding="utf-8"))
        if not isinstance(rows,list) or len(rows)>512:
            raise ValueError("Invalid voice catalog.")
    else:
        rows = [dict(id=i, voice=v, languages=langs, resource="seed-tts-2.0")
                for i,v,langs in SEED] if protocol=="seed-speech" else []
    result=[]
    for brief in briefs:
        if brief not in ("masculine","feminine","neutral"):
            raise ValueError("Unresolved presenter voice brief.")
        matched=[r for r in rows if r["voice"]==brief and options.language in r["languages"]
                 and isinstance(r["languages"],list) and isinstance(r["id"],str) and r["id"]
                 and r.get("resource",options.resource)==options.resource
                 and (not options.speaker or options.speaker==r["id"])]
        if matched:
            selected=matched[0]["id"]
            engine=select_engine(options.model_copy(update={"speaker":selected}),settings=settings)
        else:
            engine=select_engine(options,settings=settings)
            selected=None
        if engine=="seed-speech" and not selected:
            raise ValueError("No compatible catalog voice for the presenter and language. Supply --voice-catalog.")
        if engine=="seed-audio" and options.speaker:
            raise ValueError("Model audio cannot guarantee an explicit speaker ID.")
        result.append(dict(voice=brief,language=options.language,engine=engine,
                           speaker=selected if engine=="seed-speech" else None))
    if len({r["engine"] for r in result})!=1:
        raise ValueError("Use a single supported speech route for this rotating cast.")
    return result
