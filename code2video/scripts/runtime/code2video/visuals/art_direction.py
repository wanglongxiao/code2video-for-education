"""Shared shot selection and concise, subject-aware image prompts."""
from ..contracts import Lesson, VideoOptions


def shot_for(scene, index):
    return "desk" if scene.demonstration or (scene.visual == "fractions" and 1 <= index <= 3) else "classroom"


def required_shots(lesson: Lesson):
    return list(dict.fromkeys(shot_for(scene, index) for index, scene in enumerate(lesson.scenes)))


def art_profile(lesson):
    return (lesson.art_direction.model_dump() if lesson.art_direction else
            {"setting": "general learning room", "presenter": "", "context_props": ""})


def image_prompt(lesson: Lesson, options: VideoOptions, shot="classroom"):
    look = {"cartoon": "expressive stylized animation with dimensional forms",
            "pixar": "polished 3D family animation still with tactile materials",
            "3d": "dimensional animation with physically shaded objects, contact shadows and perspective",
            "comic": "cinematic ink illustration with volumetric light and cubical room depth",
            "realistic": "cinematic editorial photograph with natural detail"}[options.style]
    tone = {"warm": "warm amber and cream", "cool": "cool slate and teal",
            "neutral": "ivory, wood, and balanced daylight"}[options.tone]
    profile = art_profile(lesson)
    environment = profile["setting"] if lesson.art_direction else f"{lesson.subject} learning room"
    context = (f" Background objects near the edge: {profile['context_props']}."
               if profile["context_props"] else "")
    if shot == "classroom":
        presenter = profile["presenter"] or f"an expressive presenter for a {lesson.level} audience"
        staging = (
            f"Medium-wide shot at eye level of {presenter} on the LEFT, naturally gesturing toward "
            "a large completely blank ivory board on the RIGHT (roughly x .38–.91, y .18–.78). "
            "Keep the presenter and gesture outside the board writing area. "
            "A foreground edge and a layered background establish real room depth."
        )
    else:
        staging = (
            "Three-quarter elevated close-up of a broad table filling the lower half, no person in frame. "
            "A single blank ivory easel board stands in back at center (x .28–.73, y .12–.40). "
            "Show the table's near lip and physical thickness. Reserve a broad EMPTY tabletop "
            "from y .49 to .85 for animated objects. Keep that area free of objects, markings and glare."
        )
    return (f"{look}; {tone}; setting: {environment}. {staging}{context} "
            "Soft directional key light from upper left, believable shadows, solid materials, "
            "subtle foreground/background separation. One edge-to-edge camera image; "
            "no collage, panels, writing, letters, logos or watermarks.")
