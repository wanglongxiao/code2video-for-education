"""Cross-subject, speech-routing and measured-timing acceptance checks."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

from PIL import Image, ImageChops
import pytest

from code2video.contracts import LANGUAGES, Lesson, Scene, VideoOptions, build_timeline
from code2video.inputs import normalize
from code2video.planning import Compilation, check_compilation, compile_source
from code2video.runtime import Result, load_settings
from code2video.scene_renderer import SceneRenderer
from code2video.speech import select_engine, seed_coverage
from code2video.subjects import subject_lesson


@pytest.mark.parametrize("level", ["preschool", "elementary", "middle", "university", "graduate"])
def test_every_audience_can_use_a_subject_diagram(level):
    lesson = Lesson(id="cause", title="Cause and effect", level=level, subject="history",
        illustration="Teacher and board", scenes=[Scene(title="Sequence", narration="One event "
            "creates conditions for another.", visual="diagram", nodes=[
                {"id": "a", "label": "Cause", "x": .2, "y": .5},
                {"id": "b", "label": "Effect", "x": .8, "y": .5}],
            links=[{"source": "a", "target": "b"}])] * 2)
    assert lesson.level == VideoOptions(level=level).level


@pytest.mark.parametrize("topic,subject", [("continental drift", "geography"), ("oxidation", "chemistry")])
def test_subject_reference_lessons_compile_locally(tmp_path, topic, subject):
    cache = SimpleNamespace(service=Mock())
    lesson, receipt = compile_source(normalize(tmp_path, topic=topic),
                                    VideoOptions(level="middle", subject=subject).resolved(), cache)
    assert lesson.subject == subject and receipt["explanation"]
    cache.service.execute.assert_not_called()


@pytest.mark.parametrize("topic", ["continental drift", "oxidation"])
def test_subject_process_moves_independently_of_camera(tmp_path, topic):
    image = tmp_path / "board.png"
    Image.new("RGB", (1280, 720), "white").save(image)
    renderer = SceneRenderer(subject_lesson(topic, "middle"),
        VideoOptions(level="middle").resolved(), {"classroom": image})
    first = renderer.board(1, .4, "classroom").convert("RGB")
    last = renderer.board(1, 5.8, "classroom").convert("RGB")
    assert ImageChops.difference(first, last).getbbox()
    assert renderer.settle_time(1) >= 5.8


def test_nonnumeric_answer_has_explicit_review_scope(tmp_path):
    options = VideoOptions(level="middle", subject="chemistry").resolved()
    lesson = subject_lesson("oxidation", "middle")
    answer = "Oxidation means loss of electrons"
    lesson.scenes[-1].equation = answer
    compilation = Compilation(status="ready", source_text="Define oxidation.",
        lesson=lesson, answer=answer, explanation="Electron transfer defines oxidation.")
    source = normalize(tmp_path, question="Define oxidation.")
    assert check_compilation(compilation, source, options) == []
    compilation.explanation = ""
    with pytest.raises(ValueError, match="explanation"):
        check_compilation(compilation, source, options)


def test_auto_duration_and_paragraph_gap_bounds():
    timeline = build_timeline([9, 12, 11, 13], "auto")
    assert 30 <= timeline[-1]["end"] <= 300
    for previous, current in zip(timeline, timeline[1:]):
        assert 0 < current["speech_start"] - previous["speech_end"] <= 3
    with pytest.raises(ValueError, match="gaps"):
        build_timeline([9, 12, 11, 13], 150)
    with pytest.raises(ValueError, match="requires"):
        build_timeline([100] * 4, "auto")
    with pytest.raises(ValueError, match="gaps"):
        build_timeline([1, 1], "auto")
    assert build_timeline([0, 0], "auto")[-1]["end"] == 60


def test_declared_coverage_routes_only_unsupported_languages(tmp_path):
    settings = load_settings(root=tmp_path, overrides={
        "CODE2VIDEO_SEED_SPEECH_LANGUAGES": "zh,en"})
    assert select_engine(VideoOptions(language="en"), settings=settings) == "seed-audio"
    assert select_engine(VideoOptions(language="hi"), settings=settings) == "seed-audio"
    with pytest.raises(ValueError, match="does not cover"):
        select_engine(VideoOptions(language="hi", speech_provider="seed-speech"), settings=settings)
    assert seed_coverage(VideoOptions(speaker="zh_female_vv_uranus_bigtts")) == set(LANGUAGES)
    assert select_engine(VideoOptions(language="nl", speaker="en_voice")) == "seed-audio"


def test_generated_diagram_compiles_without_fake_math_checks(tmp_path):
    lesson = subject_lesson("continental drift", "middle").model_copy(
        update={"subject": "history", "id": "history"})
    lesson.scenes = [Scene(title="Trace a sequence", narration="A sequence of events.",
        visual="diagram", nodes=[{"id": "first", "label": "Before", "x": .2, "y": .5},
                                {"id": "next", "label": "After", "x": .8, "y": .5}],
        links=[{"source": "first", "target": "next"}])] * 2
    reply = Compilation(status="ready", source_text="Historical change", lesson=lesson,
                        explanation="A conceptual sequence, not a dated factual claim.")
    service = SimpleNamespace(settings=load_settings(root=tmp_path, mode="live"),
        execute=Mock(return_value=Result(status="passed", capability="modelark.text",
            job_id="fixture", data={"text": reply.model_dump_json()})))
    cache = SimpleNamespace(service=service, directory=tmp_path)
    compiled, receipt = compile_source(normalize(tmp_path, topic="Historical change"),
                                      VideoOptions(level="middle").resolved(), cache)
    assert compiled.subject == "history" and not receipt["mathematical_checks"]
    assert "not automatically verified" in receipt["factual_review"]


def test_draft_code_uses_caller_model_without_execution(tmp_path):
    from code2video.codegen import draft_code
    service = SimpleNamespace(settings=load_settings(root=tmp_path, mode="live",
        overrides={"CODE2VIDEO_LLM_MODEL": "caller-code-model"}),
        execute=Mock(return_value=Result(status="passed", capability="modelark.text",
            model="caller-code-model", job_id="fixture", data={"text":
                "def draw_board(draw, scene_index, progress):\n    return progress\n"})))
    cache = SimpleNamespace(service=service, directory=tmp_path / "cache")
    first = draft_code(subject_lesson("oxidation", "middle"), cache)
    second = draft_code(subject_lesson("oxidation", "middle"), cache)
    assert first["model"] == "caller-code-model" and not first["executed"]
    assert first["review_required"] and "imports_allowlisted" in first["contract_checks"]
    assert second["cache_hit"] and service.execute.call_count == 1


def test_draft_code_rejects_unreviewed_import_even_in_fenced_reply(tmp_path):
    from code2video.codegen import draft_code
    text = ("Here is the renderer:\n```python\nimport os\n"
            "def draw_board(draw, scene_index, progress):\n    return progress\n```")
    service = SimpleNamespace(settings=load_settings(root=tmp_path, mode="live"),
        execute=Mock(return_value=Result(status="passed", capability="modelark.text",
            model="fixture", job_id="fixture", data={"text": text})))
    cache = SimpleNamespace(service=service, directory=tmp_path / "cache")
    with pytest.raises(ValueError, match="unreviewed import"):
        draft_code(subject_lesson("oxidation", "middle"), cache)


def test_harness_fallback_audio_preserves_language_and_selected_model(tmp_path, monkeypatch):
    from code2video.pipeline import prepare
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BACKEND": "harness", "CODE2VIDEO_SEED_SPEECH_LANGUAGES": "zh",
        "CODE2VIDEO_AUDIO_MODEL": "caller-seed-audio"})
    media = {"path": "fixture.wav", "sha256": "a" * 64,
             "measurements": {"duration_seconds": 8}}
    cache = SimpleNamespace(service=SimpleNamespace(settings=settings),
                            get=Mock(return_value=media))
    result = prepare(subject_lesson("oxidation", "middle"),
                     VideoOptions(level="middle").resolved(), cache)
    calls = [call for call in cache.get.call_args_list if call.args[0] == "modelark.audio"]
    assert result["speech_engine"] == "seed-audio" and len(calls) == 4
    assert all("English" in call.args[1] for call in calls)
    assert all(call.kwargs["identity"]["model"] == "caller-seed-audio" for call in calls)
    assert not any(call.args[0] == "speech.tts" for call in cache.get.call_args_list)


def test_long_captions_change_after_visual_motion_settles(tmp_path):
    from code2video.scene_renderer import caption_chunks
    text = " ".join(["A complete explanation stays readable throughout this teaching scene."] * 8)
    assert all(len(part) <= 86 for part in caption_chunks(text))
    assert " ".join(caption_chunks(text)) == text
    lesson = subject_lesson("oxidation", "middle")
    lesson.scenes[1].narration = text
    image = tmp_path / "board.png"
    Image.new("RGB", (1280, 720), "white").save(image)
    renderer = SceneRenderer(lesson, VideoOptions(level="middle").resolved(), {"classroom": image})
    renderer.speech_durations[1] = 40
    renderer.camera_bounds = lambda elapsed: (0, 0, renderer.w, renderer.h)
    first = renderer.frame(1, 10, 41, 10)
    second = renderer.frame(1, 35, 41, 35)
    assert ImageChops.difference(first, second).getbbox()
