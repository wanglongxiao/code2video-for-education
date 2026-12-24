"""Different host models may add harmless formatting; required teaching facts stay strict."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from code2video.contracts import Scene, VideoOptions
from code2video.inputs import normalize
from code2video.planning import Compilation, compile_source
from code2video.prompting import extract_json_object, normalize_model_response
from code2video.runtime import Result, load_settings
from code2video.subjects import subject_lesson


def history_lesson():
    return subject_lesson("continental drift", "middle").model_copy(
        update={"subject": "history", "id": "history"}).model_copy(update={
            "scenes": [Scene(title="Trace a sequence", narration="A sequence of events.",
                visual="diagram", nodes=[{"id": "first", "label": "Before", "x": .2, "y": .5},
                    {"id": "second", "label": "After", "x": .8, "y": .5}],
                links=[{"source": "first", "target": "second"}])] * 2})


def test_varied_llm_json_format_is_normalized_without_guessing_content():
    lesson = history_lesson()
    payload = Compilation(status="ready", source_text="Historical change", lesson=lesson,
                          explanation="A conceptual sequence.").model_dump(mode="json")
    # Quirks observed across model families: extra fields, numeric strings, messy fence/prose.
    payload["confidence"] = 0.9
    payload["lesson"]["scenes"][0]["speaker_notes"] = "drop this optional extra"
    payload["lesson"]["scenes"][0]["nodes"][0]["x"] = "0.2"
    payload["lesson"]["scenes"][0]["nodes"][0]["y"] = "0.5"
    payload["status"] = " READY "
    text = ("Here is the JSON:\n```json\n" +
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n```\nDone.")
    normalized, report = normalize_model_response(text, Compilation)
    parsed = Compilation.model_validate(normalized)
    assert parsed.lesson.scenes[0].nodes[0].x == .2
    assert report["extraction"] == "fence"
    assert report["coercions"] >= 3
    assert "confidence" in report["dropped_fields"]
    assert "lesson.scenes[0].speaker_notes" in report["dropped_fields"]


def test_prose_and_trailing_commas_are_parsed_without_code_execution():
    value, source = extract_json_object('Result: {"x":[1,2,],} finished.')
    assert value == {"x": [1, 2]} and source == "embedded_object"
    with pytest.raises(ValueError, match="JSON object"):
        extract_json_object("No structured reply here.")


def test_cached_planning_reuses_normalized_reply_and_preserves_audit(tmp_path):
    lesson = history_lesson()
    reply = Compilation(status="ready", source_text="Historical change", lesson=lesson,
                        explanation="A conceptual explanation.").model_dump(mode="json")
    reply["unexpected"] = "ignored"
    text = "```json\n" + json.dumps(reply) + "\n```"
    service = SimpleNamespace(settings=load_settings(root=tmp_path, mode="live"),
        execute=Mock(return_value=Result(status="passed", capability="modelark.text",
            job_id="fixture", data={"text": text})))
    cache = SimpleNamespace(service=service, directory=tmp_path)
    options = VideoOptions(level="middle").resolved()
    first_lesson, first = compile_source(normalize(tmp_path, topic="Historical change"),
                                         options, cache)
    second_lesson, second = compile_source(normalize(tmp_path, topic="Historical change"),
                                           options, cache)
    assert first_lesson.subject == "history" and second_lesson.subject == "history"
    assert first["planning"][0]["cache_hit"] is False and second["planning"][0]["cache_hit"] is True
    assert second["response_normalization"]["dropped_fields"] == ["unexpected"]
    assert service.execute.call_count == 1


def test_missing_required_teaching_content_still_fails_and_is_not_resubmitted(tmp_path):
    service = SimpleNamespace(settings=load_settings(root=tmp_path, mode="live"),
        execute=Mock(return_value=Result(status="passed", capability="modelark.text",
            job_id="fixture", data={"text": '{"status":"ready","source_text":"x","lesson":null}'})))
    cache = SimpleNamespace(service=service, directory=tmp_path)
    options = VideoOptions(level="middle").resolved()
    for _ in range(2):
        with pytest.raises(ValueError, match="no resubmission"):
            compile_source(normalize(tmp_path, topic="Historical change"), options, cache)
    assert service.execute.call_count == 1
