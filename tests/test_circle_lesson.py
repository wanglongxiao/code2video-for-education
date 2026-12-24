"""Curated circle lessons select the typed animation without a model request."""
import pytest

from code2video.contracts import VideoOptions
from code2video.inputs import normalize
from code2video.planning import local_compile, check_compilation
from code2video.visuals.worlds import resolve_world, coverage


@pytest.mark.parametrize("language", ["en", "zh"])
@pytest.mark.parametrize("duration", [40, 60])
def test_circle_routes_locally(tmp_path, language, duration):
    source = normalize(tmp_path, topic="circle area")
    options = VideoOptions(language=language, duration=duration, level="elementary").resolved()
    result = local_compile(source, options)
    check_compilation(result, source, options)
    lesson = result.lesson
    assert lesson.language == language and resolve_world(lesson) == "circle_area"
    assert len(set(coverage(lesson))) == 2
    assert [s.stage for s in lesson.scenes] == [0, 1, 2, 3]
    invalid = lesson.model_copy(deep=True)
    invalid.scenes[3].values = [5]
    with pytest.raises(ValueError, match="radius-three"):
        resolve_world(invalid)
