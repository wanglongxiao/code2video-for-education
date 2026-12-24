# Production workflow

1. Resolve options once. Use `code2video plan` only when provider-free route
   inspection is needed; `generate` already includes planning and cache lookup.
   Check lesson statements and audience.
   Select `--topic`, `--question`, `--input`, a reviewed `--lesson`, or a curated
   level. For an unfamiliar source, use `compile --live` to inspect the recognized
   input, lesson, final answer and listed mathematical checks before media work.
   Different host or delegated models may wrap JSON in fences/prose or add
   harmless fields; normalization handles those before validation and records
   the audit in the compilation receipt. Required facts, answers, checks and
   schema bounds stay strict. Never bypass a validation failure by silently
   rewriting lesson content or resubmitting the same uncertain job.
   Read [input compilation](inputs.md) for file limits and page selection.
2. Use concise teaching scenes appropriate to the subject and audience. A custom lesson may
   contain 2–12 scenes; each scene gets enough time for its actual narration.
   Curated durations below 45 seconds automatically select the shorter script.
3. Resolve presentation and check the spatial runtime and camera coverage
   before any media call. Supported spatial worlds render geometry locally
   and require no images or physical-board anchors.
   For an explicit board format, generate the minimum useful scene set with the caller's image model. Use the
   shared subject environment and only the shot roles the lesson uses.
   Submit needed shots concurrently and reuse the scenes.
   Inspect actual physical surfaces and measure their `--layout` anchors.
   For image-based tabletop demonstrations use `generate --prepare-only`, followed by `render --prepared`
   as shown in [spatial teaching scenes](spatial.md).
   Or use `--reuse-artwork` with an intact measured manifest matching the new
   tone, style and ratio. Keep the previous video's files and receipts.
4. Select Seed Audio 1.5 by default; Seed Speech is an explicit alternative.
   Operating-system speech is not supported.
   Synthesize segments concurrently with image requests through the bounded
   worker pool. Sound off makes no TTS requests.
5. Cache verified images, audio, and translations by content and configuration.
   Cache metadata includes hashes, job IDs, and provider request IDs.
6. Resolve auto duration from measured speech within 30–300 seconds, then
   distribute only bounded lead/tail margins. Reject undersized durations and
   durations that require paragraph gaps over three seconds; never cut speech.
7. For the spatial route, render perspective geometry, material, lighting,
   subject motion and planned camera coverage with the isolated local exporter.
   Keep at least two meaningful camera compositions. Record scientific state
   samples so subject changes can be checked independently of camera motion.
   For an explicit board route, attach transparent code-drawn equations to physical boards, and shaded
   manipulatives to desk surfaces using perspective mapping. Stage solids with
   height, orientation, material shading and local contact shadows. Animate subject
   processes such as drift, atom rearrangement, causal links or secants,
   move the complete scene camera, and stream
   RGB frames into local FFmpeg. Encode H.264 and mix AAC narration at measured starts.
   Limit each homography and shadow to a small bounding box. Cache unchanged
   easel artwork independently of moving objects. Cache subtitle bands and
   exact text layouts, and serialize repeated settled frames only once. Resize
   opaque camera composites without redundant alpha passes. Keep ongoing subject
   motion and changing captions outside the settled-frame cache.
8. Write `video.mp4`, `manifest.json`, `lesson.json`, `captions.srt`,
   used shot artwork, scene previews and a contact sheet
   into a new timestamped output directory. Keep render logs in the external
   diagnostic cache and remove obsolete test artifacts after evidence is saved.
9. Validate full decoding, frame count, dimensions, duration, and audio stream.
   Check final acoustic silence at -40 dB, rejecting pauses over three seconds.
   Visually inspect the preview sheet and listen to narration when practical.

`plan` is always provider-free. Offline generation uses only verified cached
images, provider narration and translations and fails if a required asset is missing.
It never substitutes drawings
for a failed live illustration or silent tracks for failed live speech.

Recovery retains the original job request, response and submission receipt.
For the harness bridge, complete its existing response file; direct API calls
with an uncertain submission require inspection rather than a new POST.
Re-rendering successful cached media does not issue new provider POSTs.

Use the saved `prepared-*.json` receipt with `code2video.pipeline.render` to
rerender after a layout adjustment. The original media and video versions remain.

FFmpeg, ffprobe, Python 3.11+, and Pillow are required. The default fonts are
macOS Arial; set `CODE2VIDEO_FONT` to an installed TrueType/OpenType font elsewhere.
For Arabic/Indic scripts, use Pillow with RAQM shaping and a suitable font.

The references cover fraction addition, Pythagoras, calculus, continental drift
and magnesium oxidation. They do not establish factual correctness in arbitrary
subjects or live synthesis for every language, style and resolution combination.

The self-contained calculus topic adds change, definite integrals and the fundamental
theorem. Its exact area under x² from 0 to 2 is 8/3.
For a benchmark, use the manifest's `phase_seconds` and the actual provider
`usage` fields. Use `code2video.metrics.usage_summary` to deduplicate jobs,
exclude cache hits, and retain missing speech token counters as unknown.
