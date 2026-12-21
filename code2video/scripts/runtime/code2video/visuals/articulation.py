"""Local phonetic mouth cues from the delivered voice, independent of TTS vendor."""
import json
import hashlib
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def executable():
    return shutil.which(os.getenv("CODE2VIDEO_RHUBARB") or "rhubarb")


def extract(path, transcript=None):
    binary = executable()
    if not binary:
        raise ValueError("Install Rhubarb Lip Sync for narrated presenters or set CODE2VIDEO_RHUBARB.")
    with tempfile.TemporaryDirectory(prefix="speech-cues-") as folder:
        wav = Path(folder) / "voice.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe",
                        "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                        "-t", "301", str(wav)], check=True, timeout=90)
        hints=[]
        if transcript:
            text=Path(folder)/"dialog.txt"
            text.write_text(transcript, encoding="utf-8")
            hints=["-d",str(text)]
        response = subprocess.run([binary, "-q", "-r", "pocketSphinx" if hints else "phonetic",
                                  *hints, "--threads", "2", "-f", "json", str(wav)],
                                  capture_output=True, check=True, timeout=240)
    cues = json.loads(response.stdout)["mouthCues"]
    previous = 0.
    checked = []
    for cue in cues:
        a,b,shape = cue["start"],cue["end"],cue["value"]
        if not (math.isfinite(a) and math.isfinite(b) and previous <= a < b <= 301
                and shape in set("ABCDEFGHX")):
            raise ValueError("Invalid timed mouth cue returned by aligner.")
        checked.append([a,b,shape])
        previous=b
    if not any(c[2] not in ("A","X") for c in checked):
        raise ValueError("No articulating mouth cues in narration.")
    return checked


def cached_cues(path, audio_hash, directory, transcript=None):
    """Reuse timing only for the same audio and installed recognizer build."""
    tool = executable()
    if not tool:
        raise ValueError("Narrated portraits require Rhubarb Lip Sync.")
    stat = Path(tool).stat()
    key = hashlib.sha256(f"dialog-v2:{transcript or ''}:{audio_hash}:{tool}:{stat.st_size}:{stat.st_mtime_ns}".encode()).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    record = directory / (key+".json")
    if record.is_file():
        saved = json.loads(record.read_text())
        if saved["checksum"] == hashlib.sha256(json.dumps(saved["cues"]).encode()).hexdigest():
            return saved["cues"]
    cues = extract(path,transcript) if transcript else extract(path)
    with tempfile.NamedTemporaryFile("w",dir=directory,delete=False) as f:
        json.dump({"cues":cues,"checksum":hashlib.sha256(json.dumps(cues).encode()).hexdigest()},f)
    Path(f.name).replace(record)
    return cues
