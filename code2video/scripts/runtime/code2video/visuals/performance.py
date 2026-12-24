"""Validate image-relative joints before any paid narration job is created."""
import math


def performance_map(data):
    sizes={"eyes":2,"brows":2,"head":1,"shoulders":2,"left_arm":3,"right_arm":3,
           "left_leg":3,"right_leg":3}
    regions = {"left_arm_region", "right_arm_region"}
    if not isinstance(data,dict) or not data or set(data)-(sizes.keys() | regions):
        raise ValueError("Use only visible, supported presenter landmarks.")
    for k,pts in data.items():
        is_region = k in regions
        if not isinstance(pts,list) or (not 3 <= len(pts) <= 32 if is_region else
                                       len(pts)!=sizes[k]) or any(
            not isinstance(p,list) or len(p)!=2 or any(type(v) not in (int,float) or
            not math.isfinite(v) or not 0<v<1 for v in p) for p in pts):
            raise ValueError(f"Invalid normalized coordinates for {k}.")
        if is_region:
            if k.removesuffix("_region") not in data:
                raise ValueError("An arm region requires its three visible arm joints.")
            area = abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts, pts[1:]+pts[:1])))/2
            if area < .0005:
                raise ValueError("An arm region must enclose a nonzero visible area.")
            continue
        if len(pts)>1 and any(math.dist(a,b)<.014 for a,b in zip(pts,pts[1:])):
            raise ValueError(f"Overlapping landmarks in {k}.")
    return data
