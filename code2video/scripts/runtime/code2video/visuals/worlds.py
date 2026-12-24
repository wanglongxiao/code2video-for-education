"""Choose an honest visual world instead of routing every concept to a board."""
from __future__ import annotations

import re


def resolve_world(lesson):
    if lesson.presentation == "board":
        return None
    kinds = {scene.visual for scene in lesson.scenes}
    key = re.sub(r"[^a-z0-9]+", "-", lesson.id.lower())
    chosen = lesson.world
    if chosen == "auto":
        if kinds == {"triangle"}:
            chosen = "geometry"
        elif any(word in key for word in ("gravitation", "universal-gravity")):
            chosen = "gravitation"
        elif "tibetan-plateau" in key:
            chosen = "tectonics"
        elif all(scene.demonstration for scene in lesson.scenes):
            chosen = "objects"
        elif any(scene.demonstration for scene in lesson.scenes):
            chosen = "mixed"
        elif kinds <= {"fractions", "derivative", "integral", "trigonometry", "multiplication_table",
                       "bars", "number_line"}:
            chosen = "mathematics"
        elif kinds <= {"diagram", "solution_steps", "text"}:
            chosen = "concept"
        elif kinds <= {"continental_drift", "oxidation"}:
            chosen = "process"
        else:
            chosen = "mixed"
    if chosen == "geometry" and kinds != {"triangle"}:
        raise ValueError("The geometry world requires triangle scenes with exact leg lengths.")
    if chosen=="farm_count" and any(s.values!=[8,22] or s.stage not in range(4) for s in lesson.scenes):
        raise ValueError("Farm count illustrates the reviewed eight-head, twenty-two-foot example in stages 0–3.")
    if chosen == "circle_area" and any(s.stage not in range(4) or s.values not in ([], [3])
                                       or s.visual != "solution_steps" for s in lesson.scenes):
        raise ValueError("Circle area supports stages 0–3 and the reviewed radius-three example.")
    if chosen == "objects" and not all(scene.demonstration for scene in lesson.scenes):
        raise ValueError("The objects world requires a demonstration in every scene.")
    if chosen in {"gravitation", "tectonics"} and len(lesson.scenes) != 3:
        raise ValueError("This spatial model has three reviewed teaching beats; use exactly three scenes.")
    if chosen == "concept" and not kinds <= {"diagram", "solution_steps", "text"}:
        raise ValueError("A concept world cannot replace a specialized mathematical or physical visual.")
    if chosen == "mathematics" and not kinds <= {"fractions", "derivative", "integral", "trigonometry",
                                               "multiplication_table", "bars", "number_line"}:
        raise ValueError("The mathematics world requires a supported exact mathematical visual.")
    if chosen == "process" and not kinds <= {"continental_drift", "oxidation"}:
        raise ValueError("The process world supports only Pangaea drift or magnesium oxidation.")
    return chosen


def coverage(lesson):
    world = resolve_world(lesson)
    defaults = {
        "geometry": ("wide", "overhead", "detail"),
        "gravitation": ("wide", "section", "detail"),
        "tectonics": ("wide", "section", "detail"),
        "concept": ("wide", "detail", "overhead"),
        "objects": ("wide", "detail", "overhead"),
        "mathematics": ("wide", "detail", "overhead"),
        "process": ("wide", "detail", "overhead"),
        "mixed": ("wide", "detail", "overhead"),
        "digestion": ("wide","detail","section"),
        "farm_count": ("wide","detail"),
        "circle_area": ("wide","detail"),
    }
    choices = defaults.get(world, ("wide",))
    return [scene.shot if scene.shot != "auto" else choices[i % len(choices)]
            for i, scene in enumerate(lesson.scenes)]
