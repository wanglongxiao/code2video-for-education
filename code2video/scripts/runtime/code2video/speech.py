"""Language-aware speech routing, acoustic evidence and optional local synthesis."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import threading
import time

from .runtime import digest, measure

LOCALES = {"zh": "zh-CN", "en": "en-US", "pt-BR": "pt-BR", "pt-PT": "pt-PT",
           "no": "nb-NO", "fil": "fil-PH"}
SEED_LOCALES = {"zh": "zh-cn", "pt-BR": "pt-br", "pt-PT": "pt", "es": "es-mx"}
SEED_BASE_LANGUAGES = frozenset(
    "zh en ja es id pt-BR pt-PT ko it de fr th vi ru fil ms ar pl tr sv".split())
SEED_EXTENDED_LANGUAGES = frozenset("nl no fi da cs hu el ro hi".split())
_build_lock = threading.Lock()


def choose_voice(voices, language, requested=None):
    """Never select another language or the wrong Portuguese variant."""
    locale = LOCALES.get(language, language)
    matches = [voice for voice in voices if voice["language"] == locale or
               ("-" not in locale and voice["language"].split("-")[0] == locale)]
    if requested:
        return next((voice for voice in matches if voice["id"] == requested), None)
    return max(matches, key=lambda voice: (int(voice.get("quality", 0)),
                                           voice["id"]), default=None)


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
    system = system or platform.system()
    if options.speech_provider == "macos":
        if system != "Darwin":
            raise ValueError("AVSpeechSynthesizer requires macOS.")
        return "macos"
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
    events = re.findall(r"silence_(start|end):\s*([0-9.]+)", result.stderr.decode(errors="replace"))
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


class MacSpeech:
    def __init__(self, settings):
        self.settings = settings
        self.directory = settings.local / "code2video" / "macos-speech"
        self.directory.mkdir(parents=True, exist_ok=True)
        source = Path(__file__).parent / "native" / "speech.swift"
        self.source_hash = digest(source)
        self.binary = self.directory / f"speech-{self.source_hash[:16]}"
        with _build_lock:
            if not self.binary.exists():
                compiler = shutil.which("swiftc")
                if not compiler:
                    raise RuntimeError("Swift compiler is unavailable for local speech.")
                self._run([compiler, "-O", str(source), "-o", str(self.binary)],
                          self.directory / "build.log", timeout=120)
        catalog = self._run([str(self.binary), "voices"], self.directory / "voices.log")
        self.voices = json.loads(catalog)
        self.lock = threading.Lock()
        self.gates = {}

    @staticmethod
    def _run(args, log, timeout=150):
        result = subprocess.run(args, capture_output=True, timeout=timeout)
        log.write_bytes(result.stdout + b"\n" + result.stderr)
        if result.returncode:
            raise RuntimeError(f"Local speech failed; inspect {log}")
        return result.stdout

    def get(self, text, voice, rate=.48):
        identity = {"engine": "AVSpeechSynthesizer", "source": self.source_hash,
                    "voice": voice["id"], "language": voice["language"], "rate": rate}
        key = hashlib.sha256(json.dumps({"text": text, **identity},
                                       sort_keys=True).encode()).hexdigest()
        with self.lock:
            gate = self.gates.setdefault(key, threading.Lock())
        with gate:
            record, audio = self.directory / f"{key}.json", self.directory / f"{key}.wav"
            if record.exists():
                saved = json.loads(record.read_text())
                if audio.is_file() and digest(audio) == saved["sha256"]:
                    return {**saved, "cache_hit": True}
            request = self.directory / f"{key}.request.json"
            request.write_text(json.dumps({"text": text, "voice": voice["id"],
                                           "output": str(audio), "rate": rate}))
            started = time.monotonic()
            self._run([str(self.binary), str(request)], self.directory / f"{key}.log")
            asset = measure(self.settings, audio, "audio").model_dump(mode="json")
            saved = {**asset, "job_id": f"macos-{key}", "request_id": None,
                     "provider": "macos", "model": "AVSpeechSynthesizer",
                     "voice": voice, "identity": identity, "usage": {},
                     "external_model_calls": 0, "text_characters": len(text),
                     "synthesis_seconds": round(time.monotonic() - started, 4),
                     "cache_hit": False}
            temporary = record.with_suffix(".tmp")
            temporary.write_text(json.dumps(saved, indent=2))
            temporary.replace(record)
            return saved
