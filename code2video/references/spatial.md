# Spatial teaching scenes

Use physical demonstrations when moving or rearranging objects explains a
relationship. Open with the person and the question, cut closer when the
manipulation matters, then conclude in the same world. A science bench, home
worktop, school craft table, museum station or outdoor work surface can serve
the same role. Use the internal shot keys `classroom` and `desk` even when the
setting is outside a school. A desk-only lesson needs one image.

Set lesson `art_direction` to a short `setting`, optional `presenter`, and
optional `context_props` (for example, a globe or sports equipment in the
background). This brief is reused in both image requests. Keep generated objects
away from the active tabletop. The presenter and incidental objects are part of
the generated still; independently moving objects are composited in code.

See the [spatial lesson template](../assets/templates/spatial-lesson.json).
Attach `demonstration` to a scene to select the close-up. Leave it out on
presenter scenes. Keep a useful `equation` for the close-up's physical easel.
When `steps` are present, the first is visible before the action; the equation
replaces it near the end. Review each demonstration against the narration.

- `props`: one to eight `pencil`, `block`, `sphere` or `cone` solids.
  For a pen, choose `"kind": "pencil", "tool": "pen"`.
- `start` and `end`: tabletop coordinates between 0.08 and 0.92. The axes run
  left to right and back to front. `size` is a fraction of the table width;
  keep both the full shape and its shadow on the measured surface.
- `yaw` and `turn`: orientation and spin in degrees. `lift` is the height of
  an arc. `delay` staggers a prop within the scene's motion; `reveal` grows a
  new prop into view. Use short numbers or symbols for optional labels.
- `cue`: fraction of the narrated scene before motion starts. At least one
  prop must move or arrive. Review against actual speech; this timing is
  proportional, not word-aligned.

Every prop inherits tabletop perspective and material shading. Shadows are
rendered only in small local boxes. `shadow_direction` in the layout sets
where the shadow falls in table coordinates; match it to the actual key light.
The same camera moves the artwork, easel, props and shadows. The executor
uses local software rendering; it does not need a browser, 3D suite, video
model, generated code, or an illustration for each beat. It does not animate
the presenter or simulate arbitrary articulated objects.

## Measure and render

Run from the working folder. Use the actual receipt and output paths printed
by the first command:

```bash
code2video generate --live --topic "pencil price equation" --level elementary \
  --ratio 16:9 --prepare-only
code2video render --prepared outputs/code2video/prepared-RUN.json \
  --layout measured-layout.json
```

Open each generated image. Measure the blank writing area and clear physical
demonstration area in top-left, top-right, bottom-right, bottom-left order.
Normalize by image width/height and bind every used shot with its original
`artwork_sha256` from the prepared receipt. See [composition](composition.md)
for the layout shape. Do not estimate from the image prompt or insert
placeholder hashes. The renderer checks hash and aspect ratio. A spatial
`generate` without a measured layout stops after preparing media; the
`render` action then runs offline using those exact assets.

Check an early, moving and final frame with the camera alone ruled out:
look for changes in relative position, scale or visible faces, compare prop
shadows to nearby objects, and keep all labels inside safe areas. If an anchor
or cue needs adjustment, render again from the original receipt, without new
image or speech calls. Prefer a shipped board diagram for abstract reasoning.
Use [reviewed custom animation](code-generation.md) only when the local
primitives cannot express the required action.
