"""Complete multiplication facts, readable row scenes, and advancing highlights."""
from PIL import Image
import pytest
from pydantic import ValidationError

from code2video.contracts import Lesson, Scene, VideoOptions
from code2video.scene_renderer import SceneRenderer


def lesson(row=9, stage=0):
    scene = Scene(title="Multiplication facts", narration="Read each fact with the teacher.",
                  visual="multiplication_table", values=[row], stage=stage)
    return Lesson(id="times-table", title="Multiplication", level="elementary",
                  illustration="A classroom", scenes=[scene, scene])


def test_complete_45_fact_triangle():
    facts = [fact for row in range(1, 10) for fact in SceneRenderer.multiplication_facts(row)]
    assert len(facts) == len(set(facts)) == 45
    assert facts[0] == (1, 1, 1) and facts[-1] == (9, 9, 81)
    assert all(1 <= a <= b <= 9 and a * b == c for a, b, c in facts)


@pytest.mark.parametrize("values,stage", [
    ([], 0), ([0], 0), ([10], 0), ([2.5], 0), ([float("nan")], 0),
    ([float("inf")], 0), ([2, 3], 0), ([3], 3), ([4], 2),
])
def test_invalid_multiplication_parameters(values, stage):
    payload = lesson().model_dump()
    payload["scenes"][0].update(values=values, stage=stage)
    with pytest.raises(ValidationError):
        Lesson.model_validate(payload)


def test_highlight_progress_uses_real_speech_without_freezing(tmp_path):
    source = tmp_path / "classroom.png"
    Image.new("RGB", (1280, 720), "#DACDB8").save(source)
    engine = SceneRenderer(lesson(), VideoOptions(), {"classroom": source})
    engine.speech_durations = {0: 18}
    assert engine.multiplication_state(0, .1) == (-1, 0)
    assert engine.multiplication_state(0, 1)[0] == 0
    assert engine.multiplication_state(0, 5)[0] == 2
    assert engine.multiplication_state(0, 19) == (8, 255)
    a, b = engine.frame(0, 3, 20, 3), engine.frame(0, 5, 20, 5)
    assert a.tobytes() != b.tobytes()
    c, d = engine.frame(0, 19, 20, 19), engine.frame(0, 19.5, 20, 19.5)
    assert c.tobytes() == d.tobytes()


@pytest.mark.parametrize("row,stage", [(1, 0), (9, 0), (9, 1), (3, 2)])
def test_rows_overview_and_groups_fit_final_frame(tmp_path, row, stage):
    source = tmp_path / "classroom.png"
    Image.new("RGB", (1280, 720), "#DACDB8").save(source)
    engine = SceneRenderer(lesson(row, stage), VideoOptions(), {"classroom": source})
    assert engine.frame(0, 5, 12, 5).size == (1280, 720)
    assert engine.board(0, .1, "classroom").tobytes() != engine.board(0, 5, "classroom").tobytes()
