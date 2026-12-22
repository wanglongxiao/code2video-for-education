"""Probe once, then count decoded frames and inspect AAC silence in one pass."""
import json
import mimetypes
from pathlib import Path
import re
import subprocess
import uuid

from ..runtime import Asset, digest
from ..speech import silence_intervals


def inspect_final(path, root, *, frames, width, height, duration, fps, sound):
    path = Path(path).resolve()
    probe = subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],
                           check=True,capture_output=True,timeout=60)
    info = json.loads(probe.stdout)
    streams = info["streams"]
    videos = [s for s in streams if s["codec_type"] == "video"]
    audios = [s for s in streams if s["codec_type"] == "audio"]
    if len(videos)!=1 or len(audios)!=int(sound):
        raise ValueError("Unexpected final stream layout.")
    v = videos[0]
    length = float(info["format"]["duration"])
    if (v["width"],v["height"])!=(width,height) or abs(length-duration)>1/fps+.03:
        raise ValueError("Final dimensions or duration differ from the requested timeline.")
    args = ["ffmpeg","-nostdin","-hide_banner","-nostats","-xerror","-v","info",
            "-progress","pipe:1","-i",str(path),"-map","0:v:0","-fps_mode","passthrough"]
    if sound:
        args += ["-map","0:a:0","-af","silencedetect=noise=-40dB:d=0.15"]
    proc = subprocess.run([*args,"-f","null","-"],capture_output=True,check=True,timeout=max(120,duration*4))
    decoded = re.findall(rb"^frame=\s*(\d+)\s*$",proc.stdout,re.M)
    if not decoded or int(decoded[-1])!=frames or b"progress=end" not in proc.stdout:
        raise ValueError("Decoded frame count does not match the requested timeline.")
    acoustic = silence_intervals(proc.stderr.decode(errors="replace"),duration) if sound else None
    if acoustic and acoustic["max_silence_seconds"]>3:
        raise ValueError("Final acoustic silence exceeds 3 seconds; revise timing or narration.")
    root=Path(root).resolve()
    return Asset(id=uuid.uuid4().hex,path=str(path.relative_to(root) if path.is_relative_to(root) else path),
                 sha256=digest(path),bytes=path.stat().st_size,mime=mimetypes.guess_type(path.name)[0] or "video/mp4",
                 measurements=dict(width=width,height=height,duration_seconds=length,frames=int(decoded[-1]),
                                   codec=v["codec_name"])), acoustic
