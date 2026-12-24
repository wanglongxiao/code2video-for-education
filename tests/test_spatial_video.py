"""Spatial staging, measured surfaces and provider-free resume acceptance."""
import json

from PIL import Image, ImageChops
import pytest

from code2video.contracts import Lesson, VideoOptions
from code2video.pipeline import render
from code2video.scene_renderer import SceneRenderer
from code2video.spatial_lessons import pencil_price
from code2video.visuals.art_direction import image_prompt, required_shots
from code2video.visuals.contracts import Demonstration, Prop
from code2video.visuals.tabletop import TableProjection, composite_demo


def test_only_used_shots_and_same_room_direction():
    lesson = pencil_price("elementary")
    options = VideoOptions().resolved()
    assert required_shots(lesson) == ["classroom", "desk"]
    for shot in required_shots(lesson):
        assert lesson.art_direction.setting in image_prompt(lesson, options, shot)
    only_desk = lesson.model_copy(update={"scenes": lesson.scenes[1:3]})
    assert required_shots(only_desk) == ["desk"]


def test_projection_hits_corners_and_raises_objects_above_the_table():
    quad = [(.18, .43), (.78, .45), (.97, .77), (.08, .85)]
    size = (600, 400)
    plane = TableProjection(quad, size)
    for uv, (x, y) in zip([(0, 0), (1, 0), (1, 1), (0, 1)], quad):
        assert plane.point(*uv) == pytest.approx((x * 600, y * 400))
    x, y = plane.point(.5, .5)
    assert plane.point(.5, .5, .08)[0] == pytest.approx(x)
    assert plane.point(.5, .5, .08)[1] < y


@pytest.mark.parametrize("kind", ["pencil", "block", "sphere", "cone"])
def test_subject_moves_in_depth_even_when_camera_is_fixed(kind):
    plane = TableProjection([(.1, .45), (.9, .45), (.97, .81), (.03, .81)], (600, 400))
    demo = Demonstration(props=[Prop(kind=kind, color="#b84727", start=(.25, .25),
                                    end=(.72, .72), lift=.07)])
    base = Image.new("RGBA", (600, 400), "#f7d8aa")
    first, last = base.copy(), base.copy()
    composite_demo(first, demo, plane, 0, 6)
    composite_demo(last, demo, plane, 7, 6)
    left = ImageChops.difference(first.convert("RGB"), base.convert("RGB")).getbbox()
    right = ImageChops.difference(last.convert("RGB"), base.convert("RGB")).getbbox()
    assert left and right and left[2] < right[0] and left[3] < right[3]


def test_desk_easel_updates_with_motion_and_reuses_settled_frames(tmp_path):
    path = tmp_path / "demo.png"
    Image.new("RGB", (1280, 720), "#e8c694").save(path)
    lesson = pencil_price("elementary")
    engine = SceneRenderer(lesson, VideoOptions(ratio="16:9"), {"classroom": path, "desk": path})
    engine.scene_camera_bounds = lambda index, elapsed: (0, 0, engine.w, engine.h)
    early = engine.scene(1, 1)
    middle = engine.scene(1, 6)
    end = engine.scene(1, 11)
    assert early.tobytes() != middle.tobytes() != end.tobytes()
    assert engine.stats["spatial_board_projections"] == 2
    assert engine.scene(1, 12).tobytes() == end.tobytes()


def test_spatial_render_rejects_unmeasured_layout_before_writing(tmp_path):
    prepared = {"lesson": pencil_price("elementary").model_dump(), "options": {},
                "scene_artwork": {"classroom": {}, "desk": {}}}
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="measured board and table anchors"):
        render(prepared, tmp_path, output)
    assert not output.exists()


def test_render_resume_uses_prepared_inputs_without_opening_service(monkeypatch, tmp_path):
    from code2video import cli
    receipt = tmp_path / "prepared.json"
    receipt.write_text(json.dumps([{"lesson": pencil_price("elementary").model_dump()}]))
    anchors = tmp_path / "anchors.json"
    anchors.write_text('{"artwork_sha256": {"desk": "measured"}}')
    def render_reviewed(item, root, output):
        assert item["scene_layout"]["artwork_sha256"]["desk"] == "measured"
        assert Lesson.model_validate(item["lesson"]).id == "pencil-price"
        return {"video": "verified.mp4"}
    monkeypatch.setattr("code2video.pipeline.render", render_reviewed)
    monkeypatch.setattr("code2video.runtime.CommandService", lambda *args: pytest.fail("Provider was opened"))
    assert cli.main(["render", "--prepared", str(receipt), "--layout", str(anchors)]) == 0
