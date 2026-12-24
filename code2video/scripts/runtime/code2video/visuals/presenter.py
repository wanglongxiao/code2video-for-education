"""Image-relative lip landmarks and deterministic motion from measured narration."""
from array import array
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from ..runtime import digest


def landmark_triplet(value, size):
    """Validate three points on the lip seam of the upright, uncropped image."""
    try:
        points = [[float(n) for n in p.split(",")] for p in value.split(";")] if isinstance(value, str) else value
        if len(points) != 3 or any(len(p) != 2 or not all(0 < n < 1 for n in p) for p in points):
            raise ValueError
        (x0, y0), (xm, ym), (x1, y1) = [(x*size[0], y*size[1]) for x,y in points]
        dx, dy = x1-x0, y1-y0
        width = math.hypot(dx, dy)
        if dx < 7 or abs(dy) > .65*dx or not .3 < ((xm-x0)*dx+(ym-y0)*dy)/width**2 < .7:
            raise ValueError
        if abs((ym-y0)*dx-(xm-x0)*dy) > .28*width**2:
            raise ValueError
    except (ValueError, TypeError, ZeroDivisionError) as exc:
        raise ValueError("Mark the left corner, center and right corner of a visible resting lip seam "
                         "as normalized x,y;x,y;x,y on the upright image.") from exc
    return points


RATE = 16000
HZ = 50


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def motion_binding(prepared, aligned):
    return fingerprint({"version": 1, "aligned": aligned, "hz": HZ,
        "audio": [a["sha256"] for a in prepared["speech"]],
        "timeline": prepared["timeline"],
        "language": prepared.get("lesson", {}).get("language"),
        "narration": [s["narration"] for s in prepared.get("lesson", {}).get("scenes", [])]})


def saved_motion(prepared, *, aligned=True):
    """Validate portable motion against audio identities, narration and timing."""
    record = prepared.get("presenter_motion")
    try:
        if not record or record["binding"] != motion_binding(prepared, aligned):
            return None
        voice = record["voice"]
        if record["checksum"] != fingerprint(voice) or voice["hz"] != HZ:
            return None
        if len(voice["tracks"]) != len(prepared["speech"]):
            return None
        for track, part in zip(voice["tracks"], prepared["timeline"]):
            if track["start"] != round(part["speech_start"]*1000)/1000 or track["end"] != part["speech_end"]:
                return None
            if not valid_aperture(track["aperture"]):
                return None
            previous = 0
            for a, b, shape in track["cues"]:
                if not (0 <= previous <= a < b <= 301 and shape in "ABCDEFGHX"):
                    return None
                previous = b
            if aligned and not any(c[2] not in ("A", "X") for c in track["cues"]):
                return None
        return voice
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def valid_aperture(values):
    return isinstance(values, list) and 0 < len(values) <= HZ*301 and all(
        type(v) is int and 0 <= v <= 255 for v in values)


def cached_envelope(path, key, root):
    from ..runtime import cache_directory
    directory = cache_directory(root)/"presenter-envelope-v1"
    directory.mkdir(parents=True, exist_ok=True)
    record = directory/(key+".json")
    try:
        saved = json.loads(record.read_text())
        if valid_aperture(saved["values"]) and saved["checksum"] == fingerprint(saved["values"]):
            return saved["values"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    values = envelope(path)
    with tempfile.NamedTemporaryFile("w", dir=directory, delete=False) as stream:
        json.dump({"values": values, "checksum": fingerprint(values)}, stream)
    Path(stream.name).replace(record)
    return values


def envelope(path):
    """Short-time loudness, consonant attenuation and asymmetric response at 50 Hz."""
    data = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe",
        "-i", str(path), "-map", "0:a:0", "-af", "highpass=f=75", "-ac", "1", "-ar", str(RATE),
        "-t", "301", "-f", "s16le", "-"], timeout=90)
    pcm = array("h")
    pcm.frombytes(data)
    if sys.byteorder != "little":
        pcm.byteswap()
    if not 0 < len(pcm) <= RATE*301:
        raise ValueError("Could not decode narration for lip sync.")
    hop = RATE//HZ
    windows = []
    for i in range(0, len(pcm), hop):
        block = pcm[i:i+hop]
        power = sum(v*v for v in block)
        diff = sum((b-a)**2 for a,b in zip(block, block[1:]))
        db = 10*math.log10(max(1, power/len(block))/32768**2)
        brightness = min(1, math.sqrt(diff/max(power,1)))
        windows.append((db, brightness))
    audible = sorted(db for db,_ in windows if db > -60)
    if not audible:
        raise ValueError("Presenter narration has no usable voice signal.")
    reference = audible[int(.93*(len(audible)-1))]
    gate = max(-60, reference-32)
    jaw = 0.
    values = []
    for db, brightness in windows:
        energy = min(1, max(0, (db-gate)/max(10, reference-gate)))
        target = energy**1.65 * (1-.58*brightness)
        jaw += (.52 if target > jaw else .36)*(target-jaw)
        values.append(round(255*jaw) if jaw > .012 else 0)
    return values


def speech_motion(prepared, root, *, aligned=False):
    assets, parts = prepared["speech"], prepared["timeline"]
    if prepared["options"]["sound"] == "off":
        return {"hz": HZ, "tracks": []}
    if not assets or len(assets) != len(parts):
        raise ValueError("Presenter lip sync requires one verified narration asset per scene.")
    tracks, jobs, verified = [], {}, set()
    for i,(asset, part) in enumerate(zip(assets, parts)):
        path = Path(root) / asset["path"]
        key = asset["sha256"]
        identity = (str(path), key)
        if identity not in verified:
            if not path.is_file() or digest(path) != key:
                raise ValueError("Narration changed since preparation; cannot synchronize the presenter.")
            verified.add(identity)
        text=(prepared["lesson"]["scenes"][i]["narration"] if aligned and
              prepared.get("lesson",{}).get("language")=="en" else None)
        jobs[key,text] = path
        tracks.append(((key,text), part))
    saved = saved_motion(prepared, aligned=aligned)
    if saved is not None:
        return saved
    def analyze(item):
        (key,text), path = item
        from .articulation import cached_cues
        from ..runtime import cache_directory
        return (key,text), {"aperture": cached_envelope(path, key, root), "cues": cached_cues(
            path, key, cache_directory(root)/"presenter-cues", text) if aligned else []}
    # Each recognizer already uses two threads. Keep cold alignment bounded.
    with ThreadPoolExecutor(max_workers=min(2, len(jobs))) as workers:
        cache = dict(workers.map(analyze, jobs.items()))
    voice = {"hz": HZ, "tracks": [{"start": round(part["speech_start"]*1000)/1000,
        "end": part["speech_end"], **cache[key]} for key,part in tracks]}
    prepared["presenter_motion"] = {"binding": motion_binding(prepared, aligned),
        "checksum": fingerprint(voice), "voice": voice}
    return voice
