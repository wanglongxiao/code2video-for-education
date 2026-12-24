import pytest
from code2video.visuals.performance import performance_map


def test_head_only_accepts_no_invented_limbs():
    m={"eyes":[[.33,.31],[.61,.30]],"head":[[.45,.35]]}
    assert performance_map(m)==m


@pytest.mark.parametrize("m", [
    {"left_arm":[[.24,.5],[.25,.7]]}, {"head":[[1.1,.4]]},
    {"right_leg":[[.7,.4],[.7,.4],[.8,.8]]}, {"eyes":[[float("nan"),.4],[.55,.4]]},
])
def test_invalid_rigs_fail_before_rendering(m):
    with pytest.raises(ValueError):performance_map(m)


def test_arm_region_requires_registered_joints_and_real_polygon():
    polygon=[[.6,.45],[.9,.45],[.9,.85],[.6,.85]]
    with pytest.raises(ValueError,match="three visible"):
        performance_map({"right_arm_region":polygon})
    joints=[[.72,.4],[.76,.6],[.80,.78]]
    assert performance_map({"right_arm":joints,"right_arm_region":polygon})
    with pytest.raises(ValueError,match="nonzero"):
        performance_map({"right_arm":joints,"right_arm_region":[[.6,.4],[.7,.5],[.8,.6]]})
