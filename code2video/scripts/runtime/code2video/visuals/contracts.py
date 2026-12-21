"""Bounded, portable instructions for teaching with physical objects."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Anchor = Annotated[float, Field(ge=.08, le=.92, allow_inf_nan=False)]


class Prop(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["pencil", "block", "sphere", "cone"]
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$", description="Material color in #RRGGBB.")
    start: tuple[Anchor, Anchor] = Field(description="Table coordinates: left to right, back to front.")
    end: tuple[Anchor, Anchor] | None = None
    size: float = Field(default=.16, ge=.06, le=.34, allow_inf_nan=False)
    yaw: float = Field(default=0, ge=-180, le=180, allow_inf_nan=False)
    turn: float = Field(default=0, ge=-360, le=360, allow_inf_nan=False)
    lift: float = Field(default=0, ge=0, le=.10, allow_inf_nan=False)
    delay: float = Field(default=0, ge=0, le=.65, allow_inf_nan=False)
    label: str = Field(default="", max_length=20)
    reveal: bool = False
    tool: Literal["pencil", "pen"] = "pencil"


class Demonstration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    props: list[Prop] = Field(min_length=1, max_length=8)
    cue: float = Field(default=.10, ge=0, le=.65, allow_inf_nan=False,
                       description="Fraction of narration before the main motion begins.")

    @model_validator(mode="after")
    def has_teaching_motion(self):
        if not any((p.end is not None and p.end != p.start) or p.lift or p.reveal or
                   (p.turn and p.kind != "sphere") for p in self.props):
            raise ValueError("A spatial demonstration needs at least one moving or arriving prop.")
        return self


class ArtDirection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    setting: str = Field(min_length=1, max_length=160)
    presenter: str = Field(default="", max_length=130)
    context_props: str = Field(default="", max_length=140)
