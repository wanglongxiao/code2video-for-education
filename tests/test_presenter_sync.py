import hashlib
import math
import struct
import wave

import pytest

from code2video.visuals.presenter import HZ, RATE, landmark_triplet, speech_motion


def test_motion_follows_audio_not_text_or_a_loop(tmp_path):
    path = tmp_path / "speech.wav"
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        w.writeframes(b"".join(struct.pack("<h", int(14000*math.sin(i*2*math.pi*220/RATE))
            if RATE//4 <= i < RATE//2 else 0) for i in range(RATE)))
    job = {"options":{"sound":"on"}, "timeline":[{"speech_start":5.3501, "speech_end":6.3501}],
           "speech":[{"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}]}
    track = speech_motion(job,tmp_path)["tracks"][0]
    a = track["aperture"]
    assert track["start"] == 5.35 and len(a) == HZ
    assert max(a[:10]) == 0 and max(a[16:23]) > 160 and max(a[-10:]) == 0
    assert 0 < a[12] < a[15] and a[25] > a[29] > 0
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        speech_motion(job,tmp_path)
    job["options"]["sound"] = "off"
    assert speech_motion(job,tmp_path)["tracks"] == []


@pytest.mark.parametrize("value", ["nan,.4;.5,.4;.8,.5", ".5,.6;.3,.6;.7,.6",
                                   ".2,.2;.5,.8;.8,.2", ".2,.7;.5,.5;.2,.3"])
def test_reject_bad_registration(value):
    with pytest.raises(ValueError, match="resting lip seam"):
        landmark_triplet(value,(200,300))


def test_tilted_smile_registered_in_image_pixels():
    marks = ".3,.51;.49,.56;.7,.54"
    assert landmark_triplet(marks,(200,280))[1] == [.49,.56]


def test_mandarin_uses_phonetic_cues_and_english_uses_transcript(tmp_path, monkeypatch):
    path = tmp_path / "speech.wav"
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        w.writeframes(b"".join(struct.pack("<h", int(12000*math.sin(i*2*math.pi*180/RATE)))
                               for i in range(RATE)))
    job = {"options": {"sound": "on"}, "timeline": [{"speech_start": 1.0, "speech_end": 2.0}],
           "speech": [{"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}],
           "lesson": {"language": "zh", "scenes": [{"narration": "求圆的面积。"}]}}
    calls = []
    def fake_cues(path, audio_hash, directory, transcript=None):
        calls.append(transcript)
        return [[0.0, 0.4, "C"], [0.4, 1.0, "E"]]
    monkeypatch.setattr("code2video.visuals.articulation.cached_cues", fake_cues)
    zh = speech_motion(job, tmp_path, aligned=True)["tracks"][0]
    assert calls == [None] and zh["cues"][0][2] == "C"
    job["lesson"] = {"language": "en", "scenes": [{"narration": "Find the area."}]}
    speech_motion(job, tmp_path, aligned=True)
    assert calls == [None, "Find the area."]
