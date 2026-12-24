"""Acceptance checks for configurable teaching video production."""
from fractions import Fraction
import json
import math
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from PIL import Image
import pytest
from pydantic import ValidationError

from code2video.runtime import load_settings
from code2video.contracts import LANGUAGES, RATIOS, RESOLUTIONS, Lesson, VideoOptions, build_timeline
from code2video.lessons import lesson_for
from code2video.pipeline import MediaCache, prepare
from code2video.renderer import Renderer


@pytest.mark.parametrize("ratio", RATIOS)
@pytest.mark.parametrize("resolution", RESOLUTIONS)
def test_all_ratio_resolution_pairs(ratio, resolution):
    w, h = VideoOptions(ratio=ratio, resolution=resolution).dimensions()
    a, b = map(int, ratio.split(":"))
    assert w % 2 == h % 2 == 0
    assert min(w, h) == RESOLUTIONS[resolution]
    assert abs(w / h - a / b) < .007


@pytest.mark.parametrize("language", LANGUAGES)
def test_all_languages(language):
    assert VideoOptions(language=language).resolved().language == language


@pytest.mark.parametrize("payload", [{"duration": 29}, {"duration": 301}, {"duration": float("nan")},
    {"ratio": "2:7"}, {"resolution": "8K"}, {"language": "unknown"}, {"style": "unknown"}])
def test_invalid_options(payload):
    with pytest.raises(ValidationError):
        VideoOptions(**payload)


def test_defaults_and_level_choices():
    elementary = VideoOptions().resolved()
    assert (elementary.duration, elementary.ratio, elementary.resolution,
            elementary.sound, elementary.language) == ("auto", "16:9", "720p", "on", "en")
    assert (elementary.tone, elementary.style) == ("warm", "pixar")
    assert VideoOptions(level="middle").resolved().style == "pixar"
    assert VideoOptions(level="university").resolved().tone == "warm"
    assert VideoOptions(level="middle", style="auto").resolved().style == "comic"
    assert VideoOptions(level="university", tone="auto").resolved().tone == "cool"
    assert VideoOptions(difficulty="advanced", style="auto").resolved().style == "realistic"


def test_timeline_never_cuts_narration():
    timeline = build_timeline([4.2, 8.1, 6.0, 7.5, 9.2, 4.5], 50)
    assert timeline[0]["start"] == 0
    assert timeline[-1]["end"] == 50
    for i, scene in enumerate(timeline):
        assert scene["start"] < scene["speech_start"] < scene["speech_end"] < scene["end"]
        if i:
            assert timeline[i - 1]["end"] == scene["start"]
    with pytest.raises(ValueError, match="requires"):
        build_timeline([15] * 6, 60)


def test_math_invariants():
    assert Fraction(1, 2) + Fraction(1, 4) == Fraction(3, 4)
    assert math.hypot(3, 4) == 5
    college = lesson_for("university")
    assert "x₀ = 2" in college.scenes[0].equation
    assert "f'(2) = 4" in college.scenes[4].equation
    assert all(s.visual == "derivative" for s in college.scenes)


@pytest.mark.parametrize("level", ["elementary", "middle", "university"])
@pytest.mark.parametrize("ratio", ["16:9", "1:1", "9:16", "21:9", "9:21"])
def test_layout_and_frame_render(tmp_path, level, ratio):
    source = tmp_path / "fixture.png"
    Image.new("RGB", (100, 100), "blue").save(source)
    lesson = lesson_for(level)
    options = VideoOptions(level=level, ratio=ratio, resolution="360p").resolved()
    renderer = Renderer(lesson, options, source)
    for scene in range(6):
        frame = renderer.frame(scene, 5, 10, scene * 10 + 5)
        assert frame.size == options.dimensions()
        assert frame.getbbox()
    art, board, captions = renderer.layout()
    for x, y, w, h in [art, board, captions]:
        assert x >= 0 and y >= 0 and w > 0 and h > 0
        assert x + w <= renderer.w and y + h <= renderer.h


def test_offline_no_provider_submission(tmp_path):
    service = Mock()
    service.settings = load_settings(root=tmp_path, mode="offline")
    cache = MediaCache(service)
    with pytest.raises(RuntimeError, match="verified cached"):
        cache.get("modelark.image", "a teacher")
    service.execute.assert_not_called()


def test_sound_off_never_calls_speech(tmp_path):
    service = SimpleNamespace(settings=load_settings(root=tmp_path))
    cache = SimpleNamespace(service=service, get=Mock(return_value={"path": "verified.png"}))
    output = prepare(lesson_for("elementary").model_copy(update={"presentation": "board"}),
                     VideoOptions(sound="off"), cache)
    assert output["speech"] == []
    assert len(output["timeline"]) == 6
    assert cache.get.call_count == 2
    assert cache.get.call_args.args[0] == "modelark.image"


def test_custom_lesson_validates_visual_parameters():
    payload = lesson_for("middle").model_dump()
    payload["scenes"][0]["values"] = [-1, 4]
    with pytest.raises(ValidationError):
        Lesson.model_validate(payload)


def test_cache_reuses_verified_success(tmp_path):
    from code2video.runtime import Asset, Result, digest
    path = tmp_path / "real.png"
    Image.new("RGB", (2, 2), "green").save(path)
    service = Mock()
    service.settings = load_settings(root=tmp_path, mode="live")
    service.execute.return_value = Result(status="passed", capability="modelark.image", job_id="fixture",
        assets=[Asset(id="fixture", path="real.png", sha256=digest(path), mime="image/png",
                      bytes=path.stat().st_size)])
    cache = MediaCache(service)
    assert not cache.get("modelark.image", "teacher")["cache_hit"]
    assert cache.get("modelark.image", "teacher")["cache_hit"]
    assert service.execute.call_count == 1
