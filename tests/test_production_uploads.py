import base64
import io

import pytest
from PIL import Image

from code2video.visuals.uploads import asset_dir, collect, render_media, apply_pacing


def test_replay_uses_only_normalized_texture_and_detects_tampering(tmp_path, monkeypatch):
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path / "cache"))
    source = tmp_path / "actor.png"
    Image.new("RGBA", (20, 10), (80, 100, 120, 70)).save(source)
    media = collect(tmp_path, [source], [], None)
    source.unlink()
    payload = render_media(tmp_path, media)["characters"][0].split(",", 1)[1]
    assert Image.open(io.BytesIO(base64.b64decode(payload))).getpixel((0, 0)) == (80, 100, 120, 70)
    (asset_dir(tmp_path) / (media["characters"][0]["texture"] + ".png")).write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        render_media(tmp_path, media)


def test_reference_pacing_preserves_length_and_never_retimes_voice():
    prepared = {"timeline": [{"end": 15}, {"end": 30}], "options": {"fps": 24}, "speech": []}
    profile = {"beats": [{"start": 0}, {"start": .2}]}
    apply_pacing(prepared, profile)
    a, b = prepared["timeline"]
    assert 2 < a["end"] == b["start"] < 15
    assert b["end"] == 30
    prepared["speech"] = [{"measured": True}]
    apply_pacing(prepared, {"beats": [{"start": 0}]})
    assert prepared["timeline"][0]["end"] == b["start"] < 15


def test_separate_media_service_never_inherits_main_key(tmp_path, monkeypatch):
    import httpx
    from code2video.runtime import load_settings, Command
    from code2video.adapters.portable import PortableService
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path))
    service = PortableService(load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BASE_URL": "https://text.invalid", "CODE2VIDEO_API_KEY": "fixture-main",
        "CODE2VIDEO_IMAGE_BASE_URL": "https://images.invalid"}))
    def check(request):
        assert "Authorization" not in request.headers
        return httpx.Response(403)
    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(check), **kw))
    with pytest.raises(RuntimeError, match="403"):
        service.execute(Command(capability="modelark.image", prompt="Test"))
