"""Validated video options, reusable scenes, and speech-safe timelines."""
from __future__ import annotations

import math
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .visuals.contracts import ArtDirection, Demonstration

LANGUAGES = {
    "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "th": "Thai",
    "id": "Indonesian", "vi": "Vietnamese", "ms": "Malay", "fil": "Filipino",
    "en": "English", "de": "German", "fr": "French", "pt-BR": "Brazilian Portuguese",
    "pt-PT": "European Portuguese", "es": "Spanish", "it": "Italian", "ru": "Russian",
    "nl": "Dutch", "pl": "Polish", "tr": "Turkish", "sv": "Swedish", "fi": "Finnish",
    "da": "Danish", "no": "Norwegian", "cs": "Czech", "hu": "Hungarian", "el": "Greek",
    "ro": "Romanian", "ar": "Arabic", "hi": "Hindi",
}
RATIOS = ("1:1", "1:2", "2:1", "4:3", "3:4", "16:9", "9:16", "3:2",
          "2:3", "21:9", "9:21")
RESOLUTIONS = {"360p": 360, "480p": 480, "720p": 720, "1080p": 1080, "2K": 1440, "4K": 2160}
Level = Literal["preschool", "elementary", "middle", "university", "graduate"]


class VideoOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    level: Level = "elementary"
    subject: str = Field(default="auto", min_length=1, max_length=80)
    difficulty: Literal["easy", "standard", "advanced"] = "standard"
    tone: Literal["auto", "warm", "cool", "neutral"] = "warm"
    style: Literal["auto", "cartoon", "pixar", "3d", "comic", "realistic"] = "pixar"
    duration: float | Literal["auto"] = "auto"
    ratio: str = "auto"
    resolution: str = "auto"
    sound: Literal["auto", "on", "off"] = "auto"
    language: str = "auto"
    speaker: str | None = None
    speech_provider: Literal["auto", "seed-speech", "seed-audio"] = "auto"
    resource: str = "seed-tts-2.0"
    fps: int = Field(default=24, ge=12, le=60)

    @field_validator("duration")
    @classmethod
    def duration_range(cls, value):
        if value != "auto" and not 30 <= value <= 300:
            raise ValueError("Duration must be between 30 and 300 seconds.")
        return value

    @field_validator("ratio", "resolution", "language")
    @classmethod
    def known_value(cls, value, info):
        choices = {"ratio": RATIOS, "resolution": RESOLUTIONS, "language": LANGUAGES}
        if value != "auto" and value not in choices[info.field_name]:
            raise ValueError(f"Unsupported {info.field_name}: {value}")
        return value

    def resolved(self):
        tone = ("warm" if self.level in {"preschool", "elementary"} and self.difficulty != "advanced"
                else "cool" if self.level in {"university", "graduate"} or self.difficulty == "advanced"
                else "neutral")
        style = ("pixar" if self.level in {"preschool", "elementary"} and self.difficulty != "advanced"
                 else "realistic" if self.level in {"university", "graduate"} or self.difficulty == "advanced"
                 else "comic")
        defaults = {"tone": tone, "style": style, "ratio": "16:9",
                    "resolution": "720p", "sound": "on", "language": "en"}
        return self.model_copy(update={key: value for key, value in defaults.items()
                                       if getattr(self, key) == "auto"})

    def dimensions(self):
        options = self.resolved()
        a, b = map(int, options.ratio.split(":"))
        short = RESOLUTIONS[options.resolution]
        # Resolution labels refer to the short edge; H.264 requires even dimensions.
        return (round(short * a / min(a, b) / 2) * 2,
                round(short * b / min(a, b) / 2) * 2)


class DiagramNode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,23}$")
    label: str = Field(min_length=1, max_length=70)
    x: float = Field(ge=.12, le=.88, allow_inf_nan=False)
    y: float = Field(ge=.12, le=.88, allow_inf_nan=False)
    to_x: float | None = Field(default=None, ge=.12, le=.88, allow_inf_nan=False)
    to_y: float | None = Field(default=None, ge=.12, le=.88, allow_inf_nan=False)
    shape: Literal["box", "circle"] = "box"


class DiagramLink(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str
    target: str


class ActingBeat(BaseModel):
    """One reviewed pose at a scene cut; emphasis follows a measured speech interval."""
    model_config = ConfigDict(extra="forbid")
    pose: int = Field(ge=0, le=7)
    expression: Literal["neutral","thinking","smile","surprise","approval"] = "neutral"
    gesture: Literal["none","nod","thumbs_up","half_turn","raise_arm","spread_arms","palms_together",
                     "open_palms","point","clap","salute","chin_rest"] = "none"
    start: float = Field(default=0,ge=0,lt=1)
    end: float = Field(default=1,gt=0,le=1)

    @model_validator(mode="after")
    def ordered(self):
        if self.start>=self.end:raise ValueError("Acting beat end must follow its start.")
        return self


class Scene(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=160)
    narration: str = Field(min_length=1, max_length=1500)
    equation: str = Field(default="", max_length=200)
    visual: Literal["fractions", "triangle", "derivative", "integral", "number_line",
                    "bars", "text", "multiplication_table", "trigonometry", "solution_steps",
                    "continental_drift", "oxidation", "diagram"]
    stage: int = Field(default=0, ge=0, le=5)
    values: list[float] = Field(default_factory=list, max_length=32)
    steps: list[str] = Field(default_factory=list, max_length=4)
    nodes: list[DiagramNode] = Field(default_factory=list, max_length=8)
    links: list[DiagramLink] = Field(default_factory=list, max_length=12)
    demonstration: Demonstration | None = None
    shot: Literal["auto", "wide", "detail", "overhead", "section"] = "auto"
    acting: ActingBeat | None = None

    @field_validator("steps")
    @classmethod
    def bounded_steps(cls, value):
        if any(not item.strip() or len(item) > 120 for item in value):
            raise ValueError("Each solution step must contain 1–120 characters.")
        return value


class Lesson(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
    title: str = Field(min_length=1, max_length=160)
    level: Level
    subject: str = Field(default="mathematics", min_length=1, max_length=80)
    language: str = "en"
    illustration: str = Field(min_length=1, max_length=2000)
    art_direction: ArtDirection | None = None
    presentation: Literal["auto", "spatial", "board"] = "auto"
    world: Literal["auto", "geometry", "gravitation", "tectonics", "concept", "objects",
                   "mathematics", "process", "mixed", "digestion", "farm_count", "circle_area"] = "auto"
    scenes: list[Scene] = Field(min_length=2, max_length=12)

    @field_validator("language")
    @classmethod
    def language_known(cls, value):
        if value not in LANGUAGES:
            raise ValueError("Unknown lesson language.")
        return value

    @model_validator(mode="after")
    def visual_values(self):
        for scene in self.scenes:
            if scene.visual == "diagram":
                ids = [node.id for node in scene.nodes]
                if len(ids) < 2 or len(ids) != len(set(ids)):
                    raise ValueError("Diagrams require at least two uniquely identified nodes.")
                if any(link.source not in ids or link.target not in ids or link.source == link.target
                       for link in scene.links):
                    raise ValueError("Diagram links must connect two existing distinct nodes.")
            if any(not math.isfinite(value) or abs(value) > 1_000_000 for value in scene.values):
                raise ValueError("Visual values must be finite and bounded.")
            if scene.visual == "solution_steps" and not scene.steps:
                raise ValueError("Solution scenes require explicit mathematical steps.")
            if scene.visual == "trigonometry":
                if len(scene.values) != 1 or not 0 < scene.values[0] <= 90:
                    raise ValueError("Trigonometry requires an angle in degrees from 0 to 90.")
            if scene.visual == "multiplication_table":
                if (len(scene.values) != 1 or not math.isfinite(scene.values[0])
                        or scene.values[0] != int(scene.values[0])
                        or not 1 <= scene.values[0] <= 9):
                    raise ValueError("Multiplication scenes require one integer row from 1 to 9.")
                if scene.stage not in {0, 1, 2}:
                    raise ValueError("Multiplication stages are row, overview, and equal groups.")
                if scene.stage == 2 and scene.values[0] != 3:
                    raise ValueError("The equal-groups introduction demonstrates three groups of three.")
            if scene.visual == "fractions" and scene.values:
                if (len(scene.values) != 2 or any(not 0 <= v <= 1 for v in scene.values)
                        or sum(scene.values) > 1):
                    raise ValueError("Fractions require two values whose sum is at most one.")
            if scene.visual == "triangle" and scene.values:
                if len(scene.values) != 2 or any(v <= 0 for v in scene.values):
                    raise ValueError("Triangle values are the two positive perpendicular legs.")
            if scene.visual == "number_line" and len(scene.values) < 2:
                raise ValueError("A number line requires at least two values.")
            if scene.visual == "bars" and (not scene.values or any(v < 0 for v in scene.values)):
                raise ValueError("Bars require nonnegative values.")
            if scene.visual == "derivative" and scene.values:
                if len(scene.values) != 1 or scene.values[0] <= 0:
                    raise ValueError("The derivative visual requires one positive x coordinate.")
            if scene.visual == "integral" and scene.values:
                if len(scene.values) != 1 or scene.values[0] <= 0:
                    raise ValueError("The integral visual requires one positive upper bound.")
        return self


def build_timeline(durations: list[float], total: float | str = "auto", fps: int = 24):
    """Fit complete narration with at most three seconds between paragraphs."""
    if not durations or any(not math.isfinite(d) or d < 0 for d in durations):
        raise ValueError("Audio durations must be nonnegative.")
    silent = not any(durations)
    if total == "auto":
        total = 60.0 if silent else math.ceil(max(30, sum(durations) + .8 * len(durations)) * fps) / fps
    total = float(total)
    if not math.isfinite(total) or not 30 <= total <= 300:
        raise ValueError("Measured narration requires a duration outside 30–300 seconds; revise the script.")
    # A frame of headroom prevents rounding from consuming the tail margin.
    minimum = [max(3.0, d + .6 + 1 / fps) if silent else d + .6 + 1 / fps for d in durations]
    if sum(minimum) > total + 1e-8:
        raise ValueError(f"Narration requires at least {sum(minimum):.1f}s; choose auto or a longer duration.")
    slack = (total - sum(minimum)) / len(durations)
    if not silent and max(base + slack - d for base, d in zip(minimum, durations)) > 3 - 1 / fps:
        raise ValueError("Duration would create paragraph gaps above 3 seconds; choose auto or expand narration.")
    end, timeline = 0.0, []
    for index, (duration, base) in enumerate(zip(durations, minimum)):
        start = end
        end = total if index == len(durations) - 1 else round((start + base + slack) * fps) / fps
        timeline.append({"index": index, "start": start, "end": end,
                         "speech_start": start + 0.35, "speech_end": start + 0.35 + duration})
        if timeline[-1]["speech_end"] > end - 0.2:
            raise ValueError("Narration crosses a scene boundary.")
    for previous, current in zip(timeline, timeline[1:]):
        if not silent and current["speech_start"] - previous["speech_end"] > 3:
            raise ValueError("Paragraph gap exceeds 3 seconds.")
    return timeline
