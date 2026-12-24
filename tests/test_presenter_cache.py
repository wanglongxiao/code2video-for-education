"""Persisted motion stays portable while changed audio and timelines invalidate it."""
from copy import deepcopy
import hashlib
import threading

import pytest

from code2video.visuals.presenter import saved_motion, speech_motion
from code2video.delivery.project import write_project, restore_project


def fixture_job(tmp_path):
    speech = []
    for i in range(2):
        path = tmp_path / f"{i}.wav"
        path.write_bytes(f"fake-audio-{i}".encode())
        speech.append({"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return {"options": {"sound": "on"}, "speech": speech,
        "timeline": [{"speech_start": i*2, "speech_end": i*2+1} for i in range(2)],
        "lesson": {"language": "en", "scenes": [{"narration": f"Part {i}"} for i in range(2)]}}


def test_parallel_unique_tracks_and_portable_replay(tmp_path, monkeypatch):
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path/"cache"))
    job = fixture_job(tmp_path)
    barrier = threading.Barrier(2)
    def cues(*args):
        barrier.wait(timeout=5)
        return [[0., .5, "C"], [.5, 1., "X"]]
    monkeypatch.setattr("code2video.visuals.articulation.cached_cues", cues)
    monkeypatch.setattr("code2video.visuals.presenter.envelope", lambda path: [0, 200]*25)
    voice = speech_motion(job, tmp_path, aligned=True)
    folder = tmp_path/"project"
    folder.mkdir()
    write_project(job, tmp_path, folder)
    import json
    restored = restore_project(json.loads((folder/"prepared.json").read_text()), folder/"prepared.json")
    def forbidden(*args):
        pytest.fail("Saved motion must not invoke the decoder or recognizer")
    monkeypatch.setattr("code2video.visuals.articulation.cached_cues", forbidden)
    monkeypatch.setattr("code2video.visuals.presenter.envelope", forbidden)
    assert speech_motion(restored, tmp_path, aligned=True) == voice
    for section, field, value in [("timeline", "speech_start", .2),
                                   ("speech", "sha256", "0"*64)]:
        changed = deepcopy(restored)
        changed[section][0][field] = value
        assert saved_motion(changed) is None
    changed = deepcopy(restored)
    changed["lesson"]["scenes"][0]["narration"] = "Changed wording"
    assert saved_motion(changed) is None
    restored["presenter_motion"]["voice"]["tracks"][0]["aperture"][0] = 255
    assert saved_motion(restored) is None
    job["speech"][0]["path"] = str(tmp_path/"missing.wav")
    with pytest.raises(ValueError, match="changed"):
        speech_motion(job, tmp_path, aligned=True)


def test_envelope_persists_and_corrupt_cache_recovers(tmp_path, monkeypatch):
    from code2video.visuals.presenter import cached_envelope
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path/"cache"))
    calls = []
    monkeypatch.setattr("code2video.visuals.presenter.envelope",
                        lambda p: calls.append(p) or [0, 220, 0])
    key = "a"*64
    for _ in range(2):
        assert cached_envelope(tmp_path/"audio", key, tmp_path) == [0, 220, 0]
    assert len(calls) == 1
    (tmp_path/"cache"/"presenter-envelope-v1"/(key+".json")).write_text("{broken")
    assert cached_envelope(tmp_path/"audio", key, tmp_path) == [0, 220, 0]
    assert len(calls) == 2


def test_preflight_requires_aligner_only_when_saved_tracks_are_invalid(tmp_path, monkeypatch, capsys):
    import json
    from code2video import cli
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path/"cache"))
    job = fixture_job(tmp_path)
    casting = {"voice":"feminine","language":"en","engine":"seed-audio","speaker":None}
    job["production_media"] = {"characters": [{"mouth": [[.3,.5],[.5,.5],[.7,.5]],
                                              "casting":casting}]}
    for audio in job["speech"]:
        audio["casting"] = casting.copy()
    monkeypatch.setattr("code2video.visuals.articulation.cached_cues",
                        lambda *a: [[0., 1., "C"]])
    monkeypatch.setattr("code2video.visuals.presenter.envelope", lambda p: [100]*50)
    speech_motion(job, tmp_path, aligned=True)
    monkeypatch.setattr("code2video.visuals.articulation.executable", lambda: None)
    monkeypatch.setattr(cli, "PROJECT_ROOT", tmp_path)
    path = tmp_path/"prepared.json"
    path.write_text(json.dumps(job))
    assert cli.main(["preflight", "--for", "render", "--prepared", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["runtime"]["presenter_aligner"] is False
    job["lesson"]["scenes"][0]["narration"] = "Changed"
    path.write_text(json.dumps(job))
    assert cli.main(["preflight", "--for", "render", "--prepared", str(path)]) == 2
    assert "rhubarb_for_speaking_presenter" in json.loads(capsys.readouterr().out)["missing"]
