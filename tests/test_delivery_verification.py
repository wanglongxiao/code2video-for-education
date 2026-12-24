import subprocess
import pytest
from code2video.delivery.verify import inspect_final


def test_decoded_frames_and_internal_audio_pause(tmp_path):
    v=tmp_path/"lesson.mp4"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=size=64x64:rate=12:duration=5",
        "-f","lavfi","-i","sine=duration=5","-af","volume=0:enable='between(t,0.6,4.2)'",
        "-c:v","libx264","-c:a","aac",str(v)],check=True)
    kw=dict(width=64,height=64,duration=5,fps=12,sound=True)
    with pytest.raises(ValueError,match="frame count"):
        inspect_final(v,tmp_path,frames=59,**kw)
    with pytest.raises(ValueError,match="silence exceeds"):
        inspect_final(v,tmp_path,frames=60,**kw)
