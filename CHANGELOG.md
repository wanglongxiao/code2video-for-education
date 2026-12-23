# Changelog

## 0.15.0 — 2026-12-23

- Default internal LLM/VLM to DeepSeek V4.1 Flash (`deepseek-v4-1-flash-261214`)
  with high reasoning; recommend the same host model without claiming to switch it.
- Default narration to concurrent Seed Audio 1.5. Keep explicit alternate
  models, Harness tools and the legacy Seed Speech route.
- Default media concurrency to two. Retry only explicit HTTP 429 rejections,
  bounded by Retry-After and preserving original job IDs; never retry uncertain
  network submissions automatically.
- Add VLM probes, configuration-bound capability evidence, credential guidance
  and pre-submission gates for uncached compilation/localization. Document
  ModelArk's catalog names for Seedream Flash and Seed Audio.
- Add `3d` as a real material-rendering option and remove the automatic
  presenter-plus-board fallback from spatial concept lessons.
- Copy narration, artwork and reference analysis into each video's unique
  project directory. A movable `prepared.json` supports hash-checked offline
  re-rendering after deleting the old cache.
- Refresh import instructions and both READMEs, preserving the 29 language
  selections, subject/audience planning, transparent portraits and directed poses.

## 0.14.0 — 2026-12-22

- Isolate speaking portraits before mouth and body registration while preserving
  the upright canvas. Keep valid input alpha, remove simple edge-connected
  backdrops locally, or use a reviewed grayscale mask or optional offline
  U2NetP model for complex scenes. No segmentation service or vendor SDK is required.
- Keep scenery and decorative cast images unchanged. Unusable masks and
  unsupported backgrounds fail before speech synthesis.

## 0.13.0 — 2026-12-22

- Transfer consecutive frames in bounded batches and wait for renderer readiness
  directly. JPEG settings, H.264 encoding, scene timing and frame rate are unchanged.
- Separate final-media acceptance into `delivery/`. One full decode counts video
  frames and, for voiced lessons, measures acoustic silence.
- Add `--brief` for smaller host transcripts and compact Unicode translation
  requests without invalidating existing translation caches.
- Local macOS comparison against 0.12.0: generated a silent 30-second,
  640 × 360, 24 fps Pythagorean lesson from each ZIP. With dependencies ready
  and the same interpreter, sequential runs took 6.754 / 5.723 s on 0.13.0
  and 7.247 / 6.978 s on 0.12.0. All four 720-frame MP4s had the same SHA-256.
  Combined CLI output was 1,096 bytes with `--brief` versus 4,308–4,309 bytes
  previously. Both versions made zero external model calls in this comparison.
  Output bytes are not token counts; these timings do not cover live TTS or 4K.

## 0.12.0 — 2026-12-22

- Direct presenter pose, expression and gesture by teaching scene, keeping
  the selected voice and mouth registration together. Major hand shapes use
  reviewed pose artwork; timing is relative to actual narration.
- Added a dimensional eight-head, twenty-two-foot chicken-and-rabbit example.

## 0.11.0 — 2026-12-22

- Animate measured facial and body landmarks after lip alignment. Visible
  limbs follow smooth scene beats; unsupported or hidden joints can be omitted.
- Add a worked-solution surface for landscape lessons with a presenter,
  highlighting successive mathematical steps without covering the speaker.
- Document reference-conditioned restyling, casting, motion-map registration
  and the backwards-compatible lip-only path.

## 0.10.0 — 2026-12-21

- Require a casting brief for each narrated portrait and resolve a compatible
  voice for the lesson language before creating a media job.
- Use English transcript hints for mouth alignment; keep phonetic alignment
  for other languages. Include the transcript in the cue cache identity.
- Add a frontal digestive anatomy model with a food tracer and separate
  accessory-organ secretions for the included English lesson.
- Updated the English and Simplified Chinese getting-started guides with
  presenter prompts, supported inputs and the distinction between omitted
  options and explicit `auto`. The import guide covers voice casting before TTS.

## 0.9.0 — 2026-12-21

- Set omitted style to Pixar-style and ratio to 16:9. Explicit automatic
  appearance remains audience-aware.
- Removed operating-system voice synthesis. Use Seed Speech for covered
  languages and Seed Audio for uncovered languages.
- Added language-independent phonetic alignment for speaking portraits,
  including labial closure, rounded vowels, softened cue boundaries and audio gating.
- Added beveled geometry tiles, tone-aware studio lighting surroundings and
  presenter-safe framing for the Pythagorean demonstration.

## 0.8.0 — 2026-12-21

- Added speaking roles for uploaded portraits. Three measured lip landmarks
  register an audio-driven deformation to the original mouth texture.
- Added local speech-envelope extraction, timeline alignment and pause closure.
  Silent lessons and decorative uploads do not acquire speech motion.
- Kept host capability checks and the standalone package; no avatar API or
  platform-specific lip-sync dependency is required.

## 0.7.0 — 2026-12-21

- Added a startup check for the host's coding, image and TTS capabilities, installed dependencies and installation policy. Missing capabilities stop jobs that need them before media submission.
- Added optional direct-provider sample checks. The coding sample is inspected without executing generated code; image and speech samples are measured locally.
- Kept the offline path for curated silent lessons. Packaged the Skill as a standalone installation with a Harness bridge and compatible API adapters.
- Published the English and Simplified Chinese project guides, copyable prompts, explicit defaults and a parallel generation example.
- Audited the public file set and archive for credentials before publication.

## 0.6.0 — 2026-12-21

- Added character and background image inputs, including transparent cutouts.
- Added reference-video analysis for color, estimated cuts and pacing. The storyboard can guide a reviewed narrative adaptation.
- Checked uploaded media locally and recorded asset hashes for verified replay.

## 0.5.1 — 2026-12-16

- Consolidated the portable runtime. Made original-project integration opt-in rather than a dependency of the portable installation.
- Added reproducible packaging and secret checks before archive publication.

## 0.5.0 — 2026-12-16

- Added subject-specific 3D teaching worlds with lighting, materials and multiple camera views.
- Made board presentation optional. Geometry, gravitation and geological processes gained their own visual treatments.
