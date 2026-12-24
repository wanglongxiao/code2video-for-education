---
name: code2video
description: Make animated teaching videos from topics or questions, with optional character art, backgrounds and reference clips. Use for lessons and worked solutions, not editing existing footage.
---

Keep instructions, implementation and documentation in English. Teaching
content and narration follow the selected language. Load references only as needed.
This folder is the complete, portable Skill. `scripts/runtime/code2video/` is
the single source of its runtime; no checkout of the original project is needed.
Minimize new model calls and wall time while preserving the requested video
quality. Prefer reviewed lessons, compatible artwork, unchanged speech segments
and shipped animations. Read [performance](references/performance.md) when
choosing the execution route or optimizing a slow run.

## Start

Before installing anything or starting production, inspect the host's coding
LLM, image generation, TTS, command runtime and installation permissions.
Follow [the startup check](references/preflight.md) and use the
[host capability template](assets/templates/host-capabilities.json). Run
`python3 "$SKILL_DIR/scripts/run.py" preflight --for generate` with the same
flags as the proposed job. Stop on `blocked`; fix the reported prerequisites
and recheck. A model name or key alone does not demonstrate working access.
For ModelArk production, first check the workspace key; if it is absent, ask
the user to run `scripts/configure_modelark.py` privately or set `MODELARK_APIKEY`.
Never request that a secret be pasted into chat. With authorization, run the
small parallel `verify-provider` samples for coding, vision, image and TTS.
Save the returned capability profile and use it in production. It is bound
to the selected endpoint, models and key; changed settings require new evidence.
`verify-provider` also saves this evidence in the workspace-scoped cache.
Later commands reuse it automatically when no explicit profile is supplied.
Probe only capabilities needed by the selected route that lack valid evidence.

Use the caller's connected language, vision, image and speech capabilities.
Read [installation](references/installation.md) for dependencies and import
instructions, and [providers](references/providers.md) before selecting models.
Resolve this directory as `SKILL_DIR`; run from the user's output workspace:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --live --brief --topic trigonometry --level middle
```

`generate` includes planning and cache lookup. Use `plan` for provider-free
route inspection, or `compile` when an unfamiliar lesson needs review before
media calls; do not run all three for every known, reviewed input.
Use `--brief` for agent-driven production. Read the reported validation JSON or
manifest only when its details are needed. Blocked checks still print the full
diagnosis; successful preflight and verification still run in full.
For ordinary production, execute one generation command and inspect its video.
Repository exploration, full regression suites, archive rebuilding and repeated
full renders belong to Skill development, not each video request. Record the
host request-to-delivery wall time separately from the CLI timer.

Use the caller's active host model. Do not require a model family, IDE or host
setting change. The host may author and review lessons using its own tools,
or delegate through either documented provider transport.
For internal requests, command-line selections take precedence over caller
environment, then workspace configuration, then defaults.
If unspecified, use `dola-seedream-5-0-flash-26091` for images and
`deepseek-v4-1-flash-261214` for planning, vision and temporary code generation,
with reasoning effort `high`. Submit the small
required image set concurrently. Do not replace the caller's explicit model
with a bundled vendor model. Vision has its own default; use `--vision-model`
explicitly when selecting a different vision-capable model.

ModelArk direct HTTP is the default, with one workspace API key for vision,
images and Seed Audio 1.5. Explicitly select `--backend harness` to use connected
tools through the request/response bridge. An OpenAI-compatible API can run the
same pipeline. The runtime uses no vendor SDK or original-project imports.
Model replies are normalized
deterministically before validation: fences, surrounding prose, trailing
commas, numeric strings and harmless extra fields are handled while the raw
reply stays cached and missing required teaching content still fails. No repair
request is sent automatically. Missing capabilities must be reported
honestly; a default model name does not establish access to that model.
Native Seed Speech also works through the bundled HTTP streaming adapter; read
[speech](references/speech.md) for separate speech credentials and 29-language routing.
For a new visual beyond the typed renderer, read [code generation](references/code-generation.md).
Use the caller's current model when generating code in the host; a CLI flag
selects delegated API requests and cannot change the model already running the host.

## Input and review

Resolve the host's uploaded files to readable local paths in its execution
environment. Use [production media](references/production-media.md) for
character/background images and reference-video styling or story structure.
Before synthesizing a speaking character, inspect the upload and resolve a
voice casting direction for the requested language. Prefer supplied character
metadata or an explicit voice preference. For a fictional illustration the host
may choose a masculine or feminine performance as a creative casting decision.
Remove the background of every speaking pose before registering motion. Preserve
existing alpha; use local edge extraction for plain backgrounds, or a reviewed
grayscale mask / configured offline U2NetP for complex backgrounds. Inspect
the result on a contrasting backdrop, including glasses, hair and white fabric.
Use the original upright canvas; never crop individual poses independently.
Do not identify a real person's gender from appearance. If the intended voice
is ambiguous, ask for the voice preference; do not silently use the default
speaker. Pass the reviewed direction via `--presenter-voice` per image.
For an age-directed performance, also pass `--presenter-age` for every image:
child, teen, young-adult, adult or older-adult. These are creative voice briefs,
not factual ages inferred from a face. Review supplied character metadata first.
Keep voice, age direction, language and provider attached to each speech asset.
Never reuse uncast narration for a speaking presenter or remove casting metadata
to make a replay pass. Regenerate incompatible speech with the selected brief;
changing only the portrait's metadata does not change the recorded voice.
When an uploaded character is meant to explain the lesson, inspect its resting
mouth and use [presenter lip sync](references/presenter.md). Supply the portrait
and its three measured lip points yourself, then drive the mouth from the
actual narration. Decorative cast images do not speak. Inspect the decoded
mouth during a syllable, a pause and a scene change before delivery.
For an expressive speaking role, measure the eyes, brows, head, shoulders and
visible limbs on the final registered image; supply `--presenter-motion` as
described in the presenter reference. Never hallucinate a cropped joint.
For arms that touch clothing, register reviewed arm-region polygons. Their
separate forearm layers prevent deformation from dragging the torso or skirt;
inspect wrist continuity and the unchanged finger pose at maximum movement.
Direct deliberate actions with `scene.acting`: choose a matching registered
key pose, then time its expression and movement to the narration. A hand with
unseen fingers needs a reviewed matching pose, not a large texture stretch.
If a user requests live-action styling for an illustration, use an authorized
reference-conditioned image tool once, preserve the character design, review
the new portrait and register *its* landmarks. A style flag alone cannot turn
the input pixels into a photograph. Keep private portraits outside the Skill.
When narrative imitation is requested, review the reference and author a
topic-specific scene sequence before synthesis; do not rely on cut detection alone.

Read [inputs](references/inputs.md) for file/question handling and
[options](references/options.md) only when resolving non-default settings.
Choose one topic, written question, text/PDF/image file, or reviewed Lesson JSON.
Cover mathematics, physics, chemistry, language, history, geography, economics
and other disciplines. Select preschool, elementary, middle, university or graduate.
Adapt vocabulary, examples, depth, assumptions and evidence to that audience.
`plan` is provider-free. `compile` creates a checked lesson without images or audio.
`generate` compiles automatically. For unfamiliar input, inspect the recognized
question, conditions, final answer and check receipts before requesting media.

Extract short text PDFs locally. Use one vision request for scanned pages or
diagrams, combining recognition and planning. Long PDFs need explicit pages
or a narrow query. Retain source hashes and selected pages. Do not truncate
questions, invent unreadable numbers or execute code from source/model replies.
Simple arithmetic and linear equations are solved locally. Mathematical solutions
require listed bounded equality checks and a linked final answer. Other subjects
require an explicit explanation and visible final answer for questions.
Inspect factual sources, units, dates, causal claims and uncertainty as relevant.
Equality checks do not verify factual interpretation or completeness.

Use [lesson](assets/templates/lesson.json), [options](assets/templates/options.json)
and [input](assets/templates/input.json) templates when structured files help.
Use the [animated diagram template](assets/templates/diagram.json) for causal
or conceptual relationships, replacing its instructional sample content.
Defaults are warm, Pixar-style, automatic duration, 16:9, 720p, English and sound on.
Auto duration follows complete measured narration within 30–300 seconds.
Explicit automatic tone/style follow audience and difficulty.

## Integrated spatial production

Read [composition](references/composition.md). Choose the visual form from the
idea being explained: a physical experiment, environmental reconstruction,
moving geometric model, microscopic process, spatial system or terrain cutaway.
Use the local spatial renderer for its supported models; read
[spatial worlds](references/worlds.md). A presenter and board is an explicit
format choice, never the general fallback. Do not add a teacher when the
phenomenon itself can teach. Vary framing to reveal a relationship: establishing
view, useful close detail, overhead measurement, or section through an object.
Keep subject motion active during the corresponding narration; changing the
background or zooming a still does not count. Compare with the user's supplied
reference when present. Do not use
split screens, image-thumbnail columns or a succession of still images.
Generate images only when the selected treatment needs them. Procedural spatial
worlds can reuse materials, geometry and narration without generating any images.
For image-based production generate only one or two useful environments and
reuse them across camera views. Give the caller-selected image model a
short subject-specific setting, person and incidental prop brief. Request depth,
tactile materials, and matching light. Reserve clean physical surfaces for exact
equations and movable objects drawn by the renderer.

For an explicitly chosen board or tabletop format, inspect the actual artwork
and measure normalized board/desk quadrilaterals.
For image-based tabletop demonstrations use `generate --prepare-only`, then `render --prepared` with
`--layout` anchors bound to the actual artwork hashes. Use `--reuse-artwork`
only with an intact manifest matching art direction, style, tone, ratio and required shots.
Do not silently crop mismatched artwork. Trace geometry, reveal fraction
conversion, move secants, refine integral rectangles, turn the unit-circle
radius, separate continents, rearrange conserved atoms or trace a causal process
on the physical board. For hands-on examples, use [tabletop motion](references/spatial.md):
shaded pencils/pens, blocks, spheres or cones can travel, rise, turn and arrive
over the table with perspective and contact shadows. Show the quantities or
relationships changing in sync with the explanation. Camera motion over unchanged
artwork does not qualify as teaching animation. Use a subject diagram or reviewed
custom animation when the physical primitives cannot express the process.

Read [speech](references/speech.md) when sound is needed. Use Seed Audio 1.5 by
default through the caller's tools or ModelArk content-generation endpoint.
Only an explicit `--speech-provider seed-speech` selects the optional legacy
voice-ID service. Never use operating-system voices.
Sound off skips speech. Measure every complete segment and the final acoustic
silence. Keep paragraph gaps at or below three seconds. Expand/revise narration
when a fixed duration conflicts with that bound; never cut speech or pad long gaps.

Read [workflow](references/workflow.md) for rendering and recovery. Reuse cached
successful requests. Keep original job keys after uncertain submissions or
invalid replies. Never force duplicate generation by changing the key.
Inspect full-resolution frames, shot diversity, actual perspective and occlusion,
subject motion independent of the camera, final dimensions, audio
boundaries and full decoding. Report actual provider usage and elapsed phases;
missing token counters remain unknown.

Keep credentials in the caller's environment or ignored workspace configuration.
Read [credential handling](references/security.md) before configuring providers
or preparing a redistributable archive. Never read a global credential store
unless the caller explicitly selected it. Do not copy live configuration,
authorization headers or signed URLs into instructions or deliverables.
Keep temporary jobs, logs and caches outside the output workspace by default.
Deliver each video in its own topic-level-run directory with the lesson,
options, copied assets and `prepared.json` for portable offline re-rendering.
Do not include credentials, caches, debug files or generated media in the Skill archive.
