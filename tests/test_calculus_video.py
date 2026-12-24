"""Calculus visuals and honest token accounting acceptance."""
import json
from pathlib import Path

from PIL import Image
import pytest
from pydantic import ValidationError

from code2video.contracts import Lesson, Scene, VideoOptions
from code2video.metrics import usage_summary
from code2video.pipeline import required_shots
from code2video.scene_renderer import SceneRenderer


def test_riemann_sum_converges_to_exact_area():
    values = [SceneRenderer.integral_sum(2, n) for n in [4, 8, 16, 64]]
    assert all(a < b for a, b in zip(values, values[1:]))
    assert values[-1] < 8 / 3
    assert abs(values[-1] - 8 / 3) < .07


def test_negative_integral_interval_rejected():
    payload = {"id": "test", "title": "Test", "level": "university", "illustration": "A professor",
               "scenes": [{"title": "Test", "narration": "Test", "visual": "integral", "values": [-2]}] * 2}
    with pytest.raises(ValidationError):
        Lesson.model_validate(payload)


def test_calculus_lesson_uses_only_needed_classroom(tmp_path):
    root = Path(__file__).resolve().parents[1]
    lesson = Lesson.model_validate_json((root / "tests/fixtures/university-calculus-150.json").read_text())
    assert len(lesson.scenes) == 9
    assert required_shots(lesson) == ["classroom"]
    image = tmp_path / "scene.png"
    Image.new("RGB", (1680, 720), "#E8D8B8").save(image)
    options = VideoOptions(level="university", duration=150, ratio="21:9", style="realistic", tone="warm")
    renderer = SceneRenderer(lesson, options, {"classroom": image})
    for index in range(9):
        assert renderer.frame(index, 8, 16, index * 16 + 8).size == (1680, 720)


def test_missing_speech_tokens_are_unknown_and_cached_jobs_excluded():
    prepared = {"scene_artwork": {"classroom": {"job_id": "image", "usage": {"total_tokens": 14536}}},
                "speech": [{"job_id": "voice", "usage": {}, "measurements": {"duration_seconds": 3}},
                           {"job_id": "cached", "cache_hit": True, "usage": {"total_tokens": 99},
                            "measurements": {"duration_seconds": 2}}],
                "lesson": {"language": "en", "scenes": [{"narration": "Hello world"}]}}
    result = usage_summary(prepared)
    assert result["reported_token_sum"] == 14536
    assert result["speech"]["reported_total_tokens"] is None
    assert not result["all_token_usage_complete"]
    assert result["speech"]["new_calls"] == 1


def test_translation_receipts_count_only_new_returned_usage():
    result = usage_summary({"scene_artwork": {}, "speech": [], "localization": [
        {"job_id": "translate", "usage": {"total_tokens": 234}},
        {"job_id": "old", "usage": {"total_tokens": 999}, "cache_hit": True}],
        "lesson": {"language": "ja", "scenes": [{"narration": "A translated lesson"}]}})
    assert result["reported_token_sum"] == 234
    assert result["llm_planning_or_translation_calls"] == 1
    assert result["translation"]["cache_hits"] == 1
