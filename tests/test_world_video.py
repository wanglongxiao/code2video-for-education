"""Subject-driven routing and scientific spatial-model acceptance."""
import pytest
from code2video.contracts import Lesson, Scene, VideoOptions
from code2video.visuals.worlds import resolve_world, coverage


def lesson(visual="triangle", **kwargs):
    base = dict(title="Triangle", narration="A complete description.", visual=visual,
                values=[3, 4] if visual == "triangle" else [],
                steps=["x = 2"] if visual == "solution_steps" else [])
    return Lesson(id="sample", title="Sample", level="middle", illustration="A physical model.",
                  scenes=[Scene(**base), Scene(**{**base, "stage": 1}), Scene(**{**base, "stage": 3})],
                  **kwargs)


def test_new_triangle_uses_geometry_without_generated_board():
    assert resolve_world(lesson()) == "geometry"
    assert len(set(coverage(lesson()))) >= 2
    assert VideoOptions().resolved().style == "pixar"


def test_board_is_explicit_and_remains_available():
    assert resolve_world(lesson(presentation="board")) is None


def test_typed_math_remains_a_mathematical_visual():
    assert resolve_world(lesson("derivative", presentation="spatial")) == "mathematics"


def test_general_diagram_uses_space_without_presenter():
    from code2video.contracts import DiagramNode
    data = lesson().model_dump()
    data["scenes"] = [dict(title="Cause", narration="Cause changes an effect.", visual="diagram",
        nodes=[DiagramNode(id="a", label="Cause", x=.2, y=.5).model_dump(),
               DiagramNode(id="b", label="Effect", x=.8, y=.5).model_dump()],
        links=[{"source": "a", "target": "b"}])] * 2
    assert resolve_world(Lesson.model_validate(data)) == "concept"


def test_explicit_world_is_checked_against_its_scene_contract():
    with pytest.raises(ValueError, match="triangle"):
        resolve_world(lesson("solution_steps", world="geometry", presentation="spatial"))


def test_mixed_math_and_explanation_keep_typed_models():
    data = lesson().model_dump()
    data["scenes"][1].update(visual="solution_steps", values=[], steps=["3² + 4² = 25"])
    assert resolve_world(Lesson.model_validate(data)) == "mixed"


def test_partial_demonstrations_are_not_discarded_as_concept_nodes():
    from code2video.spatial_lessons import pencil_price
    assert resolve_world(pencil_price("middle")) == "mixed"


def test_duplicate_shots_fail_before_runtime_or_paid_requests(monkeypatch):
    from code2video.pipeline import prepare
    from code2video import world_renderer
    monkeypatch.setattr(world_renderer, "spatial_runtime",
        lambda: pytest.fail("Camera preflight must precede runtime and provider work."))
    data = lesson().model_dump()
    for scene in data["scenes"]:
        scene["shot"] = "wide"
    with pytest.raises(ValueError, match="two purposeful"):
        prepare(Lesson.model_validate(data), VideoOptions(level="middle"), None)


def test_spatial_preparation_never_requests_generated_artwork(monkeypatch):
    from code2video.pipeline import prepare
    from code2video import world_renderer
    monkeypatch.setattr(world_renderer, "spatial_runtime", lambda: None)
    class NoMedia:
        def get(self, *args, **kwargs):
            pytest.fail("Sound-off geometry must not call a provider.")
    prepared = prepare(lesson(), VideoOptions(level="middle", sound="off"), NoMedia())
    assert prepared["scene_artwork"] == {}
    assert prepared["composition"] == "spatial-world"
    assert prepared["speech"] == []
