import pytest
from pydantic import ValidationError
from code2video.contracts import ActingBeat


def test_lesson_author_can_reuse_pose_with_a_bounded_speech_window():
    assert ActingBeat(pose=2,gesture="point",start=.16,end=.8).pose==2


def test_relaxed_hands_can_emphasize_without_claiming_open_palms():
    assert ActingBeat(pose=0, gesture="spread_arms").gesture == "spread_arms"


@pytest.mark.parametrize("fields",[{"pose":8},{"pose":0,"start":.8,"end":.5},
                                    {"pose":0,"gesture":"unregistered"}])
def test_invalid_direction_is_rejected(fields):
    with pytest.raises(ValidationError):ActingBeat(**fields)
