# Subject-driven composition

Start with the phenomenon, not with a presenter. New lessons default to a
spatial world as described in [spatial worlds](worlds.md). Choose at least two
useful camera compositions and show a change in the actual subject. Physical
experiments, objects, terrain sections, microscopic processes and spatial
relationships are distinct visual forms. A classroom reference demonstrates
integration and timing; it does not require using a classroom for every topic.

Realistic output requires geometry, depth testing, appropriate material
roughness, visible thickness, coherent lighting and contact shadows. A prompt
containing "photorealistic" or a camera move over a still is insufficient.
Preserve exact quantities and mark scientific diagrams as schematic when
scale, time or geography is simplified.

## Explicit board format

The rest of this reference applies when `presentation=board` is deliberately
selected or an older prepared board manifest is replayed. These layouts are
compatibility options, not general automatic templates.

The reference style uses generated artwork as the full scene. A teacher stands
beside a physical board; teaching diagrams are drawn on that board. A close-up desk
shot places manipulatives on the table, with an equation on a tabletop easel.
Artwork, teaching content, lighting, perspective, and camera form one environment.
If the caller supplies a reference video, compare against it without depending
on a repository-specific file path.

The reference uses wide-to-close coverage and lessons anchored to objects,
not just writing on one stationary board. For new subjects choose a suitable
environment and reserve a physical surface for the active demonstration.
See [spatial teaching scenes](spatial.md) for short art briefs, tabletop solids,
timed movement and measured layout review.

## Art direction

Generate a small reusable shot set. For a fraction lesson:

1. Classroom opening: warm 3D animation-style teacher gestures toward a large,
   empty ivory board. Keep both in one continuous classroom.
2. Desk explanation: use a close-up of a clean wooden table and blank tabletop
   board. Leave enough space for two or three pizza manipulatives.
3. Classroom conclusion: reuse the opening artwork with the result and a
   practice question written on its board.

The integrated renderer chooses classroom scenes 1, 5, and 6, and desk scenes
2–4 for the curated six-scene fraction lesson.
Board-only calculus lessons need just the classroom artwork. Do not generate
an unused desk image. Derivative and integral diagrams share the same physical board.

Specify blank surfaces in image prompts, not rendered formulas. Keep characters,
color palette, classroom materials, and light consistent between shots.
Avoid generated props in the intended overlay area. Ask for a native frame
aspect ratio that matches the output rather than cropping a portrait into a small card.

## Surface placement

`--layout layout.json` accepts `classroom` and `desk` placements. Each has a
`board` quadrilateral; the desk shot also has a `desk` quadrilateral. Coordinates
are normalized to the generated frame, ordered top-left, top-right, bottom-right,
bottom-left. Use a convex clockwise polygon.

```json
{
  "classroom": {"board": [[0.37,0.18],[0.93,0.18],[0.93,0.77],[0.37,0.77]]},
  "desk": {
    "board": [[0.32,0.12],[0.73,0.12],[0.73,0.39],[0.32,0.39]],
    "desk": [[0.12,0.51],[0.88,0.51],[0.94,0.86],[0.06,0.86]]
  }
}
```

These are planning anchors, not proof that a generated board is in that location.
Inspect the actual image and adjust all anchors. Optionally bind the measured
layout with `artwork_sha256` containing `classroom` and `desk` source hashes;
generation rejects a hash mismatch.

Render subject diagrams on a transparent drawing plane, then map them onto the physical
quadrilateral with a homography. Do not place another opaque presentation panel
over the classroom. Board content inherits the board's frame and perspective.
Desk manipulatives have plates, shading, and contact shadows.

## Animation and captions

Reveal equal pieces, show the conversion from halves to quarters, and add the
piece counts. Trace triangle edges during the introduction and grow its area
squares. Animate bar growth and move a point along number lines. Reveal the
function curve, let secants approach tangents, and refine integral rectangles.
Start demonstrations after the speech lead-in and keep the final result stable.
Also separate continents, preserve atoms while rearranging a reaction model,
trace a historical sequence, or move labelled objects through a causal process.
Every explanation needs relevant teaching motion; a succession of still images
with camera movement is insufficient. Use scene-level camera moves that transform artwork and content
together. Allow a brief dissolve during the next scene's speech lead-in.
Keep equations and objects stable while the corresponding sentence is spoken.

Use compact subtitles over unobtrusive space at the bottom of the actual scene.
Keep the teacher's face, hand, physical board edges, and key math uncovered.
Use learning motion that changes a relationship, not only a moving viewpoint.
The renderer animates objects, diagrams and framing. Presenter poses are
illustrated stills, without lip synchronization.

## Acceptance

- A chosen world fills the frame, with no image-thumbnail column or split screen.
- Equations fit inside the inspected physical board.
- Demonstration objects sit on the table and have plausible perspective/shadows.
- Math labels remain readable at final resolution.
- Any chosen presenter and explanation appear in one environment.
- Narration remains complete and aligned; the final video decodes.
- Compare at least two early board/table frames to verify subject motion.
- Inspect opening, conversion, addition, and conclusion frames at full size.
