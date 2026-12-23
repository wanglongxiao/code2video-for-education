# Use uploaded artwork and a reference clip

Use the host attachment picker or transfer files to the machine running the
executor. Pass local paths as separate arguments; do not paste remote URLs or
credentials. A question image (`--input`) supplies problem content, while
`--character-image` and `--background-image` supply actual production pixels.
These roles can be combined with a topic, question or reviewed lesson.

```bash
code2video plan --level middle --topic "Pythagorean theorem" \
  --character-image "guide.png" --background-image "studio.jpg" \
  --reference-video "reference.mp4"
```

Read `reference_storyboard` from the plan in the same execution environment.
Review the chronological frames and, for story imitation, view the original
clip or use the host's authorized video understanding capability. Identify each
beat's function (for example, prediction, failed attempt, demonstration, reveal)
and its relative length. Write a new `Lesson` JSON with corresponding scenes in
that order: each scene needs its own title, narration, subject-appropriate visual
and verified values. For example, translate a surprise ending into a numerical
prediction followed by the measured result. Do not transplant unrelated claims
or reorder a mathematical dependency. Keep a specialized world's required scene
order or choose a different suitable world. If the host cannot interpret a
story-critical moment, request a short beat description instead of guessing.

```bash
code2video generate --lesson lesson.json --level middle --presentation spatial \
  --character-image "guide.png" --background-image "studio.jpg" \
  --reference-video "reference.mp4" --sound off --duration 30
```

Add `--live` and select available narration tools for sound. Omit `--lesson` and
use `--topic` for automatic visual matching without semantic story adaptation.

- Images: up to eight PNG/JPEG/WebP files per role, single-frame, up to 24 MP
  each. Repeat the flag in desired order. One image per role is shown per
  scene, cycling if needed. Backgrounds cover the frame (edges may crop);
  characters retain their aspect and alpha. Use transparent PNG/WebP for
  cutouts. Opaque photos retain their own background. For a speaking role,
  use a [narrating presenter](presenter.md); other characters are decorative
  image layers. Captions remain above the scene.
- References: MP4/MOV, MKV/WebM or AVI, 0.5 to 300 seconds. Local FFmpeg
  samples up to 180 frames; image changes estimate up to 12 edit spans.
  Representative colors grade the scene, edge density suggests camera
  coverage and edit positions guide transitions. An explicit lesson shot
  takes precedence. Silent scene pacing follows reference spans; measured
  narration controls scene lengths with sound on. These are approximate
  editing cues, not a semantic or frame-accurate reconstruction.
- Sources are read-only. Images are resized and stripped of metadata in a
  content-addressed local cache. Only the storyboard, measurements and hashes
  are retained from the clip; its audio and footage are not inserted. There
  are no extra provider calls on the local path. Prepared replay needs the
  same cache for an intermediate receipt. Final projects copy all used assets;
  their `prepared.json` can be moved and re-rendered without that cache.
- Scope: spatial rendering only. Explicit board/tabletop layout and artwork
  reuse use their existing separate workflow. Inspect the actual decoded video
  for crop, subject placement, color and readable labels before delivery.
