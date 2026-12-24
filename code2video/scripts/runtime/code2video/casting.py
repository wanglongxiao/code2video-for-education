"""Resolve a reviewed presenter voice brief against language-specific provider metadata."""
import json
from pathlib import Path

SEED = [
    ("en_male_tim_uranus_bigtts", "masculine", ["en"]),
    ("en_female_stokie_uranus_bigtts", "feminine", ["en"]),
    ("zh_male_m191_uranus_bigtts", "masculine", ["zh", "en"]),
    ("zh_female_vv_uranus_bigtts", "feminine", ["zh", "en"]),
]
AGES = ("child", "teen", "young-adult", "adult", "older-adult")


def cast_voices(briefs, count, options, settings, catalog=None, *, ages=None):
    from .speech import select_engine
    if not count or options.sound == "off":
        return []
    if len(briefs) != count:
        raise ValueError("Inspect each portrait and provide one --presenter-voice per speaker.")
    if ages and (len(ages) != count or any(age not in AGES for age in ages)):
        raise ValueError("Provide one supported --presenter-age per speaker.")
    directions = [{"age_group": age} for age in ages] if ages else [{} for _ in range(count)]
    if select_engine(options,settings=settings)=="seed-audio":
        if options.speaker:
            raise ValueError("Seed Audio casting uses a voice brief, not a Seed Speech speaker ID.")
        if any(b not in ("masculine","feminine","neutral") for b in briefs):
            raise ValueError("Unresolved presenter voice brief.")
        return [dict(voice=b,language=options.language,engine="seed-audio",speaker=None,**age)
                for b,age in zip(briefs,directions)]
    protocol = settings.get("CODE2VIDEO_SPEECH_PROTOCOL") or "seed-speech"
    if catalog:
        rows = json.loads(Path(catalog).read_text(encoding="utf-8"))
        if not isinstance(rows,list) or len(rows)>512:
            raise ValueError("Invalid voice catalog.")
    else:
        rows = [dict(id=i, voice=v, languages=langs, resource="seed-tts-2.0")
                for i,v,langs in SEED] if protocol=="seed-speech" else []
    result=[]
    for brief,age in zip(briefs,directions):
        if brief not in ("masculine","feminine","neutral"):
            raise ValueError("Unresolved presenter voice brief.")
        matched=[r for r in rows if r["voice"]==brief and options.language in r["languages"]
                 and isinstance(r["languages"],list) and isinstance(r["id"],str) and r["id"]
                 and r.get("resource",options.resource)==options.resource
                 and (not age or r.get("age_group")==age["age_group"])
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
                           speaker=selected if engine=="seed-speech" else None,**age))
    if len({r["engine"] for r in result})!=1:
        raise ValueError("Use a single supported speech route for this rotating cast.")
    return result


def voice_instruction(cast):
    """Express a creative voice brief explicitly; included in the audio cache key."""
    age = cast.get("age_group", "adult")
    voice = cast["voice"]
    if age not in AGES or voice not in ("masculine", "feminine", "neutral"):
        raise ValueError("Unresolved presenter voice or age direction.")
    who = {"feminine": "woman", "masculine": "man", "neutral": "speaker"}[voice]
    if age in ("child", "teen"):
        who = {"feminine": "girl", "masculine": "boy", "neutral": "speaker"}[voice]
    return (f"Use one {age.replace('-', ' ')} {who}'s voice with a natural {voice} timbre. "
            "Keep this voice and age consistent throughout: warm, clear teaching narration. ")


def validate_presenter_speech(prepared):
    """Reject uncast or incompatible narration before spending time rendering a presenter."""
    if prepared.get("options", {}).get("sound") == "off":
        return
    actors = (prepared.get("production_media") or {}).get("characters", [])
    if not any(actor.get("mouth") for actor in actors):
        return
    message = ("Presenter narration has missing or incompatible casting. "
               "Regenerate speech with the selected presenter voice, age and language; "
               "do not relabel or reuse uncast audio.")
    def identity(cast):
        if not isinstance(cast, dict) or cast.get("voice") not in ("masculine", "feminine", "neutral"):
            raise ValueError(message)
        if (cast.get("age_group", "adult") not in AGES or not cast.get("language") or
                cast.get("engine") not in ("seed-audio", "seed-speech")):
            raise ValueError(message)
        return tuple(cast.get(k, "adult" if k == "age_group" else None)
                     for k in ("voice", "age_group", "language", "engine", "speaker"))
    scenes = prepared["lesson"]["scenes"]
    speech = prepared.get("speech", [])
    if len(scenes) != len(speech):
        raise ValueError(message)
    for i, (scene, audio) in enumerate(zip(scenes, speech)):
        pose = (scene.get("acting") or {}).get("pose", i % len(actors))
        if type(pose) is not int or not 0 <= pose < len(actors):
            raise ValueError(message)
        selected = identity(actors[pose].get("casting"))
        if (selected != identity(audio.get("casting")) or
                selected[2] != prepared["lesson"]["language"]):
            raise ValueError(message)
