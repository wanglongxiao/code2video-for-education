# Subject-driven spatial worlds

Use `presentation=auto` for new lessons. It selects a supported spatial model
from the exact subject and visual contract. `presentation=board` explicitly
requests the legacy presenter/board or tabletop format. An existing prepared
manifest without a presentation route retains its original rendering.

The spatial route uses local Three.js geometry in a headless Chromium process.
It supports real perspective, depth testing, surface normals, physical
materials, lighting and shadows. It is a scientific visualization, not filmed
footage or a full physical simulation. A realistic material style does not
establish factual realism, acting or geographic accuracy.

## Treatment

The `circle_area` world uses four reviewed stages: radius, sector rearrangement,
limiting rectangle, and the radius-three-centimeter calculation. Select it
with `--topic "circle area"` for elementary or middle lessons. English and
Mandarin scripts are local, with shorter narration below 45 seconds.
The same integrated scene works with or without a registered presenter.
It uses 48 conserved extruded sectors; the finite arrangement is approximate,
and the exact formula follows as the pieces become arbitrarily fine.
No generated picture or temporary renderer is required.

Choose a model that actually represents the topic. Geometry uses a dimensional
triangle and extruded area tiles. Gravitation uses separated spherical bodies,
center distances and equal/opposite force arrows. Collision uses a moving,
deforming terrain block with an exposed crustal section. General diagram scenes
use a spatial arrangement of labelled concepts and animated connections.

## Model contracts

- `geometry`: right triangles with explicit perpendicular legs. Integer
  Pythagorean triples up to side 12 use conserved unit tiles; other values
  use solid squares of exact side lengths rather than an invalid unit-tile proof.
- `gravitation`: exactly three reviewed scenes in this order: mutual force,
  doubled center distance, doubled second mass at fixed size. The renderer
  uses equal opposite forces and the inverse-square law; it is not an orbit
  integrator or an Earth-scale reconstruction.
- `tectonics`: exactly three reviewed India–Eurasia scenes: ocean closure,
  collision and crustal thickening, continued uplift and regional relief.
  Terrain is procedural and vertically exaggerated, not a geographic dataset
  or a numerical geodynamics model.
- `mathematics`: typed fractions, the derivative/integral of x squared,
  trigonometry, multiplication rows/full overview, bars and number lines.
  Keep the exact `values` and `stage`; do not apply the x-squared graph to
  another function.
- `process`: typed schematic Pangaea separation or magnesium oxidation;
  conservation and the chemical meaning remain specific to those examples.
- `objects`: bounded moving props from each scene's `demonstration`.
- `concept`: short labelled relationships or complete solution steps.
  This is a conceptual visualization, not a physical mechanism.
- `mixed`: select the corresponding typed renderer for each scene. A
  mathematical visual stays mathematical even beside an explanatory scene.

Set specialized science worlds explicitly in reviewed lessons. Automatic
selection recognizes the shipped gravity/plateau lesson identifiers; it does
not verify the content of arbitrary narration. Check the prescribed scene order.
There is no automatic factual verification or universal physical simulator.

Use at least two purposeful camera compositions across a lesson. Prefer three:
an establishing view, a closer view of the changing relationship, and a
measurement or section view. Reuse the world and its lighting across shots.
Do not replace one repetitive classroom template with one repetitive camera
orbit. Avoid unmotivated cuts and keep all teaching objects inside safe areas.

Use `scene.shot` to select `wide`, `detail`, `overhead` or `section`, or leave it
as `auto` for reviewed model-specific coverage. Subject animation uses measured
speech time. Keep labels short and in the selected language. Call out schematic
scale, accelerated time or exaggerated vertical relief when applicable.

Realistic mode uses textured physical materials. The current non-realistic
styles share a simplified material treatment; this renderer does not claim
distinct film-quality cartoon, comic or character acting systems. Images and
reviewed custom production remain useful when the subject needs filmed people,
historical settings, geographic accuracy or photorealistic environments.

## Runtime and delivery

Install the optional rendering dependencies with the bundled
`scripts/setup_spatial.py`. Node.js and a Chromium-based browser are required.
The dependencies live in an external cache, not in the Skill archive.
Set `CODE2VIDEO_CHROME` for a nonstandard browser location and
`CODE2VIDEO_NODE_MODULES` for caller-managed JavaScript dependencies.
The exporter uses an isolated temporary browser profile. It does not inspect
the user's browser tabs or read credentials. Rendering only serves local files.

Retain the render manifest, subtitle file, key frames and source lesson.
Use the `render` command with that manifest for an offline replay.
Missing dependencies are an error with an installation instruction; do not
silently switch to a board video. Host-generated custom animation remains an
explicit reviewed extension when a model is unsupported.
