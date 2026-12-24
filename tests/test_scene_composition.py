"""Acceptance for physical scene integration rather than page panels."""
from pathlib import Path

from PIL import Image
import pytest
from pydantic import ValidationError

from code2video.contracts import VideoOptions
from code2video.lessons import lesson_for
from code2video.scene_layout import SceneLayout, ScenePlacement
from code2video.scene_renderer import SceneRenderer, perspective_coefficients, place_on_surface


def test_surface_rejects_reversed_or_crossing_vertices():
    with pytest.raises(ValidationError):
        ScenePlacement(board=[(0, 0), (1, 1), (1, 0), (0, 1)])
    with pytest.raises(ValidationError):
        ScenePlacement(board=[(0, 0), (1, 0), (1, 1), (-.1, 1)])


def test_projected_content_stays_inside_physical_surface():
    canvas = Image.new("RGBA", (200, 100), "blue")
    content = Image.new("RGBA", (80, 80), "red")
    place_on_surface(canvas, content, [(0.3, 0.2), (0.8, 0.2), (0.7, 0.8), (0.2, 0.8)])
    assert canvas.getpixel((100, 50))[:3] == (255, 0, 0)
    assert canvas.getpixel((10, 10))[:3] == (0, 0, 255)
    assert canvas.getpixel((195, 95))[:3] == (0, 0, 255)


def test_integrated_background_fills_frame_and_math_belongs_to_board(tmp_path):
    classroom, desk = tmp_path / "classroom.png", tmp_path / "desk.png"
    Image.new("RGB", (1280, 720), "#8CBE80").save(classroom)
    Image.new("RGB", (1280, 720), "#C09A78").save(desk)
    engine = SceneRenderer(lesson_for("elementary"), VideoOptions(),
                           {"classroom": classroom, "desk": desk})
    for index in range(6):
        frame = engine.frame(index, 3, 10, index * 10 + 3)
        assert frame.size == (1280, 720)
        expected = (192, 154, 120) if 1 <= index <= 3 else (140, 190, 128)
        assert frame.getpixel((4, 4)) == expected
        assert engine.shot_for(index) == ("desk" if 1 <= index <= 3 else "classroom")


def test_surface_binding_requires_matching_artwork_hash():
    from types import SimpleNamespace
    from code2video.runtime import load_settings
    from code2video.pipeline import prepare
    cache = SimpleNamespace(service=SimpleNamespace(settings=load_settings(mode="offline")),
                            get=lambda *args, **kwargs: {"sha256": "b" * 64})
    with pytest.raises(ValueError, match="different scene artwork"):
        prepare(lesson_for("elementary"), VideoOptions(sound="off"), cache,
                {"artwork_sha256": {"classroom": "a" * 64}})


def test_bounded_projection_matches_full_frame_homography():
    from PIL import ImageDraw, ImageChops
    content = Image.new("RGBA", (160, 90))
    ImageDraw.Draw(content).ellipse((12, 7, 145, 82), fill=(240, 40, 10, 180))
    quad = [(.2, .15), (.8, .2), (.75, .9), (.1, .8)]
    actual = Image.new("RGBA", (300, 200), "#DACDB8")
    expected = actual.copy()
    coefficients = perspective_coefficients([(x * 300, y * 200) for x, y in quad], *content.size)
    expected.alpha_composite(content.transform(expected.size, Image.Transform.PERSPECTIVE,
                             coefficients, Image.Resampling.BICUBIC, fillcolor=(0, 0, 0, 0)))
    place_on_surface(actual, content, quad)
    assert ImageChops.difference(actual, expected).getbbox() is None


@pytest.mark.parametrize("visual,stage,values", [
    ("triangle", 0, [3, 4]), ("fractions", 2, [.5, .25]),
    ("bars", 0, [1, 3, 5]), ("number_line", 0, [1, 3, 5]),
    ("derivative", 0, [2]), ("integral", 0, [2]), ("text", 0, []),
])
def test_math_changes_on_the_board_independently_of_camera(tmp_path, visual, stage, values):
    from code2video.contracts import Scene
    image = tmp_path / "classroom.png"
    Image.new("RGB", (1280, 720), "#DDCDB8").save(image)
    scene = Scene(title="Understand the mathematics", narration="Watch the mathematical relationship.",
                  equation="A meaningful result", visual=visual, stage=stage, values=values)
    lesson = lesson_for("middle").model_copy(update={"scenes": [scene, scene]})
    engine = SceneRenderer(lesson, VideoOptions(level="middle"), {"classroom": image})
    first, second = engine.board(0, .45, "classroom"), engine.board(0, 1.4, "classroom")
    assert first.tobytes() != second.tobytes()


def test_settled_frame_cache_does_not_freeze_a_secant(tmp_path):
    image = tmp_path / "classroom.png"
    Image.new("RGB", (1280, 720), "#DDCDB8").save(image)
    engine = SceneRenderer(lesson_for("university"), VideoOptions(level="university"),
                           {"classroom": image})
    a, b = engine.frame(2, 3, 20, 3), engine.frame(2, 4, 20, 4)
    assert a.tobytes() != b.tobytes()
    engine.frame(2, 14, 20, 14)
    engine.frame(2, 15, 20, 15)
    assert engine.stats["frames_reused"] == 1
