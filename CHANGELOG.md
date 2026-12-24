# Changelog

## 0.19.0 — 2026-12-24

- Move the canonical Skill to the host-neutral root `code2video/` folder.
  Development, installation and reproducible ZIP packaging use the same source.
- Remove the retired bootstrap command service, cloud-storage/keychain wrappers,
  optional original-project backend and their service-only tests. Keep portable
  ModelArk/OpenAI-compatible HTTP, native Seed Speech and the Harness bridge.
- Use the caller's active host LLM without recommending a required model switch.
  Keep separately configurable internal API defaults and capability checks.
- Refresh both READMEs and the import guide with prompt examples, input limits,
  full option/language lists, measured automatic duration and presenter casting.
- Remove historical test videos, screenshots, logs and superseded investigation
  documents. Historical measurements below remain release notes, not fresh
  verification claims. See `docs/VERIFICATION.md` for this release's checks.
- Publish regression tests and audited packaging scripts with the source.
  Keep local credentials, tools, reference media and generated outputs ignored.

## 0.18.0 — 2026-12-24

- Add optional per-presenter age direction and explicit voice descriptions to
  Seed Audio prompts. Native Seed Speech requires matching catalog age metadata
  when an age direction is requested.
- Reject missing or incompatible presenter speech casting during preflight,
  spatial rendering and final muxing. Validate the actual selected pose,
  voice, age direction, language, engine and speaker for every scene.
- Correct the previous latency demonstration: its test script reused uncast
  no-presenter audio and removed portrait casting. It was not a valid
  demonstration of matching presenter voices; performance data remains historical.
- Add a concise six-stage digestive-system lesson for durations below 45 seconds.
- Verify a fresh 40-second English lesson with six newly generated, young-adult
  feminine-directed Seed Audio clips, registered mouth and head/shoulder motion.
  417 tests passed at that release. Voice acoustics were checked; subjective
  listening quality was not independently reviewed.

## 0.17.0 — 2026-12-24

- Analyze unique speech clips with two bounded alignment workers and persist
  audio envelopes. Embed hash-bound mouth tracks in portable projects so
  unchanged offline replay no longer requires Rhubarb.
- Ship the reviewed circle-area animation and English/Mandarin lesson scripts,
  removing repeated temporary renderer authoring for this topic.
- Persist explicitly verified provider capability evidence in the workspace
  cache. Reuse it only when its provider/model/credential binding matches.
- Report preflight, presenter alignment and project-copy time separately;
  offline replay reports zero new media calls and no historical preparation cost.
- Clarify the production route: one generate command, targeted visual review
  and full media verification; development tests and packaging are separate.
- Retain original frame-transfer and encoding settings after larger batches
  failed to demonstrate a reliable gain.

## 0.16.1 — 2026-12-23

- Add reviewed `left_arm_region` / `right_arm_region` polygons and separate
  forearm layers. Bounded elbow rotation preserves the wrist and fingers
  without dragging adjacent torso or skirt pixels.
- Add `spread_arms` for modest two-arm emphasis with relaxed hands. Existing
  hand signs still require matching source artwork.
- Regression on a newly supplied portrait exposed a border remnant and
  clothing deformation; clean the input edge, isolate arm regions, and
  validate decoded-frame motion after the fix.
- 405 tests passed. A 40-second Mandarin circle-area lesson with visible arms
  fully decoded to 960 frames; longest silence was 2.480 seconds.
  Existing Seed Audio narration was reused.

## 0.16.0 — 2026-12-23

- Normalize common model-family response differences before lesson validation:
  Markdown fences or surrounding prose, trailing commas, schema-declared
  numeric strings, case variants and harmless extra fields. Raw replies remain
  cached, changes are logged in `response_normalization`, and missing required
  teaching facts still fail without a second model request.
- Add static draft-code contract checks for entry signature, allowlisted
  imports and plain static calls before human review. Never execute drafts.
- Set pytest's project python path so the documented direct `uv run pytest`
  command also collects the packaging tests on a clean install.
- Rework mouth animation: nine poses now control jaw opening, lip width and
  rounding; overlapping anticipatory/release ramps smooth short cues; audio
  gates opening and closes silent pauses while lip shape stays decoupled from
  abrupt loudness changes.
- Rework performer motion: pure `web/motion.mjs` weights drive speech-gated
  micro-nods, rigid-like local head tilt/yaw, natural single/double blinks,
  brow/cheek accents and shoulder breathing beneath directed scene beats.
- Re-ran 402 unit/contract tests, all four live provider probes, a fresh
  30-second 720p Seed Audio lesson, a fresh live Moon-phases planning request,
  and the 40-second Mandarin circle-area presenter lesson. Like-for-like
  circle comparisons show maximum per-frame jaw jump reduced from 0.689 to
  0.399 and lip-width jump from 0.413 to 0.223 at 24 fps. Both the 40-second
  project and the 30-second project replay offline byte-identically.
- Host provenance note: previous saved reports did not record the host model.
  Only DeepSeek was called live during this comparison; another model family
  was not re-run under identical conditions.
- Release archive: 79 members, 183,540 bytes; extracted archive verified with a
  30 s silent Harness-mode render. Credential and portability scans passed.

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
