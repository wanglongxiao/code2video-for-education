"""Input compilation, bounded mathematics and board-motion acceptance tests."""
import hashlib
import json
from types import SimpleNamespace

import pymupdf
from PIL import Image, ImageChops
import pytest

from code2video.runtime import Result
from code2video.cli import main
from code2video.contracts import VideoOptions, Lesson
from code2video.inputs import normalize, selected_pages
from code2video.math_checks import expression, verify
from code2video.planning import Compilation, compile_source, local_compile, trigonometry
from code2video.scene_renderer import SceneRenderer
from code2video.pipeline import reusable_artwork


def pdf(tmp_path, count=1, text="Solve 2*x + 3 = 11.", scan=False):
    path = tmp_path / "problem.pdf"
    with pymupdf.open() as document:
        for i in range(count):
            page = document.new_page(width=600, height=500)
            if scan:
                image = tmp_path / "scan.png"
                Image.new("RGB", (600, 300), "white").save(image)
                page.insert_image(pymupdf.Rect(20, 20, 580, 300), filename=str(image))
            elif text:
                page.insert_text((40, 70), text if count == 1 else f"Chapter {i + 1}: {text}")
        document.save(path)
    return path


class Cache:
    def __init__(self, root, response=None):
        self.directory = root / "cache"
        self.directory.mkdir(exist_ok=True)
        self.calls = []
        self.response = response
        self.service = SimpleNamespace(settings=SimpleNamespace(
            mode="live", backend="harness", get=lambda key: "configured", root=root), execute=self.execute)

    def execute(self, command):
        self.calls.append(command)
        return self.response


def test_text_pdf_stays_local_and_source_is_hashed(tmp_path):
    path = pdf(tmp_path)
    source = normalize(tmp_path, path=path)
    assert source.kind == "pdf-text" and source.pages == [1] and source.asset is None
    assert source.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    cache = Cache(tmp_path)
    lesson, evidence = compile_source(source, VideoOptions(duration=30).resolved(), cache)
    assert evidence["answer"] == "4"
    assert all(item["status"] == "passed" for item in evidence["mathematical_checks"])
    assert not cache.calls and lesson.scenes[-1].equation == "Answer: 4"


def test_scanned_pdf_and_image_preserve_vision_assets(tmp_path):
    source = normalize(tmp_path, path=pdf(tmp_path, scan=True))
    assert source.kind == "pdf-vision" and source.pages == [1]
    assert hashlib.sha256((tmp_path / source.asset).read_bytes()).hexdigest() == source.asset_sha256
    assert normalize(tmp_path, path=tmp_path / "scan.png").kind == "image"


def test_long_pdf_requires_selection_or_narrow_query(tmp_path):
    path = pdf(tmp_path, count=6)
    with pytest.raises(ValueError, match="Long PDFs"):
        normalize(tmp_path, path=path)
    assert normalize(tmp_path, path=path, pages="5-6").pages == [5, 6]
    assert normalize(tmp_path, path=path, query="Chapter 6").pages == [6]
    with pytest.raises(ValueError, match="identify"):
        normalize(tmp_path, path=path, query="absent")


@pytest.mark.parametrize("value", ["0", "4-2", "1,2,3,4,5", "1-100", "x"])
def test_invalid_pages_are_rejected(value):
    with pytest.raises(ValueError):
        selected_pages(value, 6)


@pytest.mark.parametrize("text", ["", "a" * 6001])
def test_excessive_or_empty_input_is_not_truncated(tmp_path, text):
    with pytest.raises(ValueError):
        normalize(tmp_path, question=text)


@pytest.mark.parametrize("text", ["__import__('os').system('true')", "x.__class__",
                                "open('file')", "2**100", "1/0", "((10**8)**8)**8"])
def test_untrusted_or_unbounded_math_is_rejected(text):
    with pytest.raises(ValueError):
        expression(text)


def test_wrong_equalities_or_unlinked_answers_stop():
    with pytest.raises(ValueError, match="check failed"):
        verify([{"lhs": "2+2", "rhs": "5", "purpose": "Wrong sum", "final": True}], "5")
    with pytest.raises(ValueError, match="not linked"):
        verify([{"lhs": "2+2", "rhs": "4", "purpose": "Right sum", "final": True}], "5")


def structured_response(answer="4"):
    base = local_compile(normalize(__import__("pathlib").Path("/tmp"),
        question="Solve 2*x + 3 = 11."), VideoOptions().resolved())
    return {**base.model_dump(), "answer": answer, "source_text": "Solve 2*x + 3 = 11."}


def test_vision_uses_one_cached_call_and_independent_substitution(tmp_path):
    image = tmp_path / "question.png"
    Image.new("RGB", (400, 200), "white").save(image)
    source = normalize(tmp_path, path=image)
    cache = Cache(tmp_path, Result(status="passed", capability="modelark.vlm",
        job_id="job", request_id="request", usage={"total_tokens": 300},
        data={"text": json.dumps(structured_response())}))
    first = compile_source(source, VideoOptions().resolved(), cache)
    second = compile_source(source, VideoOptions().resolved(), cache)
    assert len(cache.calls) == 1 and cache.calls[0].asset_sha256 == source.asset_sha256
    assert first[1]["answer"] == "4" and second[1]["planning"][0]["cache_hit"]


def test_invalid_response_is_cached_without_resubmission(tmp_path):
    source = normalize(tmp_path, question="Find the area of the blue shape.")
    cache = Cache(tmp_path, Result(status="passed", capability="modelark.text",
                                   job_id="bad", data={"text": "not JSON"}))
    for _ in range(2):
        with pytest.raises(ValueError, match="original job bad"):
            compile_source(source, VideoOptions().resolved(), cache)
    assert len(cache.calls) == 1


def test_ambiguous_problem_stops_before_media(tmp_path):
    source = normalize(tmp_path, question="How long is the missing side?")
    output = Compilation(status="needs_clarification", source_text=source.text,
                         reason="Supply the triangle lengths and angle.")
    cache = Cache(tmp_path, Result(status="passed", capability="modelark.text", job_id="unclear",
                                   data={"text": output.model_dump_json()}))
    with pytest.raises(ValueError, match="Clarification required"):
        compile_source(source, VideoOptions().resolved(), cache)


def test_plan_has_no_service_or_network(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        raise AssertionError("Provider created during plan")
    monkeypatch.setattr("code2video.runtime.CommandService", forbidden)
    main(["plan", "--question", "Find the missing side from the diagram."])
    output = json.loads(capsys.readouterr().out)
    assert output["lesson"] is None and output["planning_route"] == "text"


@pytest.mark.parametrize("question, answer", [
    ("Solve 2x + 3 = 11.", "4"), ("Calculate 1/2 + 1/4.", "3/4"),
    ("Solve 3*x + 5 = 2*x + 9.", "4"),
    ("Solve the equation:\n\n2x + 3 = 11\n\nShow your steps and check your answer.", "4")])
def test_local_problem_answers(tmp_path, question, answer):
    _, result = compile_source(normalize(tmp_path, question=question),
                              VideoOptions().resolved(), Cache(tmp_path))
    assert result["answer"] == answer


@pytest.mark.parametrize("topic", ["trigonometry", "calculus", "pythagorean theorem", "fractions"])
def test_topics_compile_without_providers(tmp_path, topic):
    cache = Cache(tmp_path)
    lesson, evidence = compile_source(normalize(tmp_path, topic=topic),
                                     VideoOptions().resolved(), cache)
    assert 2 <= len(lesson.scenes) <= 12 and not cache.calls


@pytest.mark.parametrize("kind", ["trig", "solution"])
def test_mathematical_board_motion_is_independent_of_camera(tmp_path, kind):
    options = VideoOptions(level="middle", duration=30).resolved()
    lesson = trigonometry("middle") if kind == "trig" else local_compile(
        normalize(tmp_path, question="Solve 2*x+3=11"), options).lesson
    image = tmp_path / "classroom.png"
    Image.new("RGB", (1280, 720), "white").save(image)
    renderer = SceneRenderer(lesson, options, {"classroom": image})
    first, second = renderer.board(1, .4, "classroom"), renderer.board(1, 2.4, "classroom")
    assert ImageChops.difference(first.convert("RGB"), second.convert("RGB")).getbbox()


def test_reused_artwork_requires_matching_hash_layout_and_ratio(tmp_path):
    options = VideoOptions(level="middle").resolved()
    image = tmp_path / "scene.png"
    Image.new("RGB", (1280, 720), "white").save(image)
    sha = hashlib.sha256(image.read_bytes()).hexdigest()
    manifest = {"options": options.model_dump(), "scene_artwork": {
        "classroom": {"path": "scene.png", "sha256": sha}},
        "scene_layout": {"artwork_sha256": {"classroom": sha}}}
    assets, _ = reusable_artwork(manifest, trigonometry("middle"), options, tmp_path)
    assert assets["classroom"]["cache_hit"]
    with pytest.raises(ValueError, match="match"):
        reusable_artwork(manifest, trigonometry("middle"),
                         options.model_copy(update={"ratio": "4:3"}), tmp_path)
    manifest["scene_layout"]["artwork_sha256"] = {}
    with pytest.raises(ValueError, match="hash"):
        reusable_artwork(manifest, trigonometry("middle"), options, tmp_path)


def test_sound_off_and_reused_scene_make_no_media_calls(tmp_path, monkeypatch):
    from code2video.pipeline import prepare
    options = VideoOptions(level="middle", sound="off").resolved()
    image = tmp_path / "scene.png"
    Image.new("RGB", (1280, 720), "white").save(image)
    sha = hashlib.sha256(image.read_bytes()).hexdigest()
    manifest = {"options": options.model_dump(), "scene_artwork": {
        "classroom": {"path": "scene.png", "sha256": sha}},
        "scene_layout": {"artwork_sha256": {"classroom": sha}}}
    cache = Cache(tmp_path)
    cache.get = lambda *args, **kwargs: pytest.fail("Media call with a reused silent scene")
    monkeypatch.setattr("code2video.speech.select_engine",
                        lambda *args: pytest.fail("Speech selected with sound off"))
    prepared = prepare(trigonometry("middle").model_copy(update={"presentation": "board"}),
                       options, cache, reuse=manifest)
    assert prepared["speech"] == [] and prepared["speech_engine"] == "off"


def test_final_scene_does_not_accept_an_answer_substring(tmp_path):
    from code2video.planning import check_compilation
    source = normalize(tmp_path, question="Solve 2*x+3=11")
    options = VideoOptions().resolved()
    compiled = local_compile(source, options)
    compiled.lesson.scenes[-1] = compiled.lesson.scenes[-1].model_copy(
        update={"equation": "Answer: 14", "steps": ["Answer: 14"]})
    with pytest.raises(ValueError, match="final scene"):
        check_compilation(compiled, source, options)
