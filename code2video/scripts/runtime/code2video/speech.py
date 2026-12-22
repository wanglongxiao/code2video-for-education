"""Language-aware speech routing, acoustic evidence and provider-only narration."""
from __future__ import annotations

import re
import subprocess

SEED_LOCALES = {"zh": "zh-cn", "pt-BR": "pt-br", "pt-PT": "pt", "es": "es-mx"}
SEED_BASE_LANGUAGES = frozenset(
    "zh en ja es id pt-BR pt-PT ko it de fr th vi ru fil ms ar pl tr sv".split())
SEED_EXTENDED_LANGUAGES = frozenset("nl no fi da cs hu el ro hi".split())
def seed_coverage(options, settings=None):
    """Use a caller declaration first, then the documented resource/voice family."""
    declared = settings.get("CODE2VIDEO_SEED_SPEECH_LANGUAGES") if settings else ""
    if declared:
        from .contracts import LANGUAGES
        chosen = set(declared.replace(",", " ").split())
        if chosen - LANGUAGES.keys():
            raise ValueError("Seed Speech coverage contains unknown language codes.")
        return chosen
    if options.resource != "seed-tts-2.0":
        # Other resources need an explicit caller capability declaration.
        return {"zh", "en"}
    speaker = options.speaker or (settings.get("SPEECH_TTS_SPEAKER") if settings else "")
    if speaker.startswith("en_"):
        return {"en"}
    return SEED_BASE_LANGUAGES | (SEED_EXTENDED_LANGUAGES if
        re.fullmatch(r"zh_.+_uranus_bigtts", speaker) else frozenset())


def select_engine(options, system=None, settings=None):
    if options.speech_provider == "seed-speech":
        if options.resolved().language not in seed_coverage(options, settings):
            raise ValueError("Selected Seed Speech resource/voice does not cover this language.")
        return "seed-speech"
    if options.speech_provider == "seed-audio":
        return "seed-audio"
    return "seed-speech" if options.resolved().language in seed_coverage(options, settings) else "seed-audio"


def silence_evidence(path, duration):
    """Measure acoustic silence, not text estimates or presumed file boundaries."""
    result = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path),
        "-af", "silencedetect=noise=-40dB:d=0.15", "-f", "null", "-"],
        capture_output=True, timeout=120, check=True)
    return silence_intervals(result.stderr.decode(errors="replace"), duration)


def silence_intervals(log, duration):
    events = re.findall(r"silence_(start|end):\s*([0-9.]+)", log)
    intervals, start = [], None
    for kind, value in events:
        if kind == "start":
            start = float(value)
        elif start is not None:
            intervals.append((start, float(value)))
            start = None
    if start is not None:
        intervals.append((start, duration))
    leading = intervals[0][1] if intervals and intervals[0][0] <= .02 else 0.0
    trailing = duration - intervals[-1][0] if intervals and intervals[-1][1] >= duration - .05 else 0.0
    if leading >= duration - .05:
        raise ValueError("Speech output contains no audible narration.")
    return {"threshold_db": -40, "leading_seconds": leading, "trailing_seconds": trailing,
            "max_silence_seconds": max((b - a for a, b in intervals), default=0.0),
            "intervals": intervals}
