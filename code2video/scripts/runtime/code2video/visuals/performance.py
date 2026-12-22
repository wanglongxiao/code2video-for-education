"""Validate image-relative joints before any paid narration job is created."""
import math


def performance_map(data):
    sizes={"eyes":2,"brows":2,"head":1,"shoulders":2,"left_arm":3,"right_arm":3,
           "left_leg":3,"right_leg":3}
    if not isinstance(data,dict) or not data or set(data)-sizes.keys():
        raise ValueError("Use only visible, supported presenter landmarks.")
    for k,pts in data.items():
        if not isinstance(pts,list) or len(pts)!=sizes[k] or any(
            not isinstance(p,list) or len(p)!=2 or any(type(v) not in (int,float) or
            not math.isfinite(v) or not 0<v<1 for v in p) for p in pts):
            raise ValueError(f"Invalid normalized coordinates for {k}.")
        if len(pts)>1 and any(math.dist(a,b)<.014 for a,b in zip(pts,pts[1:])):
            raise ValueError(f"Overlapping landmarks in {k}.")
    return data
