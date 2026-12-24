import pytest
from pydantic import ValidationError
from code2video.contracts import VideoOptions
from code2video.speech import select_engine


def test_system_speech_is_rejected_and_provider_routing_is_platform_independent():
    with pytest.raises(ValidationError):
        VideoOptions(speech_provider="macos")
    for system in ("Darwin","Linux","Windows"):
        assert select_engine(VideoOptions(language="ja"),system)=="seed-audio"
        assert select_engine(VideoOptions(language="hi",speaker="en_only"),system)=="seed-audio"


def test_identical_audio_reuses_the_aligner_not_a_different_recording(tmp_path, monkeypatch):
    from code2video.visuals import articulation
    tool=tmp_path/"aligner";tool.touch()
    monkeypatch.setattr(articulation,"executable",lambda:str(tool))
    calls=[]
    def align(path):
        calls.append(path)
        return [[0,.2,"X"],[.2,.45,"E"],[.45,.6,"A"]]
    monkeypatch.setattr(articulation,"extract",align)
    for key in ("a","a","b"):
        articulation.cached_cues("voice.wav",key,tmp_path/"cache")
    assert len(calls)==2
