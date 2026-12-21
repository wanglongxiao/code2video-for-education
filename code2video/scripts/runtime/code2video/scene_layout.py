"""Validated anchors on generated physical boards and desk surfaces."""
from __future__ import annotations

import math
from pydantic import BaseModel, ConfigDict, Field, model_validator


class ScenePlacement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Clockwise normalized vertices: top-left, top-right, bottom-right, bottom-left.
    board: list[tuple[float, float]] = Field(min_length=4, max_length=4)
    desk: list[tuple[float, float]] | None = Field(default=None, min_length=4, max_length=4)
    # Direction the shadow falls in tabletop coordinates for this camera angle.
    shadow_direction: tuple[float, float] = (.42, .48)

    @model_validator(mode="after")
    def physical_surfaces(self):
        if any(not math.isfinite(v) or not -1.5 <= v <= 1.5 for v in self.shadow_direction):
            raise ValueError("Shadow direction must be finite and bounded.")
        for quad in [self.board, self.desk]:
            if quad is None:
                continue
            if any(not math.isfinite(v) or not 0 <= v <= 1 for point in quad for v in point):
                raise ValueError("Surface coordinates must be finite normalized values.")
            cross = []
            for i in range(4):
                a, b, c = quad[i], quad[(i + 1) % 4], quad[(i + 2) % 4]
                cross.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
            if any(value <= 0 for value in cross):
                raise ValueError("Surface vertices must form a convex clockwise quadrilateral.")
        return self


class SceneLayout(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artwork_sha256: dict[str, str] = Field(default_factory=dict)
    classroom: ScenePlacement = Field(default_factory=lambda: ScenePlacement(
        board=[(.37, .18), (.93, .18), (.93, .77), (.37, .77)]))
    desk: ScenePlacement = Field(default_factory=lambda: ScenePlacement(
        board=[(.32, .12), (.73, .12), (.73, .39), (.32, .39)],
        desk=[(.12, .51), (.88, .51), (.94, .86), (.06, .86)]))
