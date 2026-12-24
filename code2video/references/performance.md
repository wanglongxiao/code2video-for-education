# Token cost and end-to-end latency

Preserve teaching accuracy, complete narration, integrated artwork, required
animation, requested resolution and frame rate. Optimize redundant work first.
Do not claim savings from reduced content, weaker validation, silent audio or
an unrequested quality downgrade.

## Select the shortest valid route

Separate production from development. A routine video request does not require
reading runtime sources, scanning project history, running the full test suite,
rebuilding the Skill ZIP or rendering again after a successful inspection.
Time the host workflow from request to delivery as well as the CLI command.
Neither render time nor CLI time includes earlier host reasoning or upload review.

For no-presenter lessons, omit portraits, landmark measurement and lip analysis.
Narration remains enabled. For speaking presenters, reuse a reviewed matte and
landmarks for the same source hash; analyze each unique narration clip once.
Two alignment workers run concurrently, each with two recognizer threads.
The audio envelope is cached by content hash. New projects embed validated
mouth tracks bound to audio hashes, wording and timeline; layout-only replay
does not need a recognizer. Changed inputs invalidate the saved motion.

The built-in `circle_area` world covers radius, 48-sector rearrangement,
the limiting rectangle and a radius-three example. `--topic "circle area"`
selects reviewed English or Mandarin scripts for elementary/middle audiences.
It needs no planning, translation or image call for those languages.
Other topics still use their existing typed world or bounded planner route.

Reuse bound provider evidence from `verify-provider` or an explicit profile.
Do not rerun all four provider probes for every video. A changed model, endpoint
or credential binding requires fresh evidence; configuration alone never passes.

1. Resolve audience, language, duration and appearance once. Load only the
   references needed for this input. Do not paste repository listings, complete
   source files, historical logs or unrelated schemas into model prompts.
2. Reuse a reviewed Lesson JSON or the existing compilation cache. Prefer local
   solving and curated lessons when applicable. For unfamiliar inputs, combine
   recognition, solution, narration and visual planning in one structured
   request in the requested language. Use local PDF extraction first and one
   bounded vision request when needed. Avoid separate paraphrasing, translation
   and code-generation requests for an already usable lesson.
3. Prefer shipped typed animations. Draft temporary code only for a teaching
   process that the renderer cannot express. Keep the caller's model choice;
   use the documented high-reasoning default when none is supplied. Save cost
   by reusing verified work rather than overriding the requested model depth.
4. Check compatible measured artwork before generating images. Reuse intact
   art direction/style/tone/ratio-matching manifests with `--reuse-artwork`.
   Otherwise generate only the one or two used shot roles. Prefer local
   geometry for animated props instead of per-object provider requests.
   Never generate a separate image for each scene or decorative alternatives.
5. Keep narration concise during planning while preserving every required
   statement. Reuse unchanged speech segments; send only changed segments.
   Keep image and TTS preparation concurrent in the bounded worker pool.
   Do not increase concurrency blindly: account limits and rendering memory
   determine useful parallelism. Never launch speculative alternative jobs.
6. Inspect selected full-resolution frames and measured layout before a costly
   final render. For layout-only changes, reuse the saved prepared receipt and
   call `code2video.pipeline.render`; no new planning, image or TTS calls are
   needed. Keep output versions separate.
7. Render once after review. Separate measured layout review from media
   preparation using a saved receipt. Cache exact text layout, static easels,
   projection coefficients and immutable frame bytes.
   Keep motion time, scene, camera bounds and caption changes outside static
   caches. Opaque camera resizing can avoid alpha conversion work; transparent
   board projection must retain its alpha handling.
8. Validate complete decoding, frame count, dimensions, narration boundaries,
   and acoustic pauses. Retain successful media caches and original provider
   receipts for reuse. Clean disposable benchmark media and logs separately.

## Planning payload

The portable planner removes generated schema display titles and uses compact
JSON. It retains field names, types, bounds, enums, required fields and defaults.
Optional reply fields that equal defaults may be omitted; complete narration,
answers and equality checks must remain. Before Pydantic validation, a
deterministic normalizer extracts one JSON object from a fence or surrounding
prose, removes trailing commas, coerces schema-declared numeric strings, and
drops harmless unknown fields while recording the changes in
`response_normalization`. Missing required content still fails without a new
model call; raw replies remain cached for inspection. This avoids extra repair
rounds when switching host models without weakening teaching-content checks.
Existing successful planning cache identities remain valid after this
prompt-format optimization.

## Measure honestly

Use `time.monotonic` for the whole command, not the sum of overlapping tasks.
Report input processing, planning/localization, media preparation, frame
rendering/encoding, mixing, verification and wall time separately. Acoustic
verification belongs in verification time. Deduplicate provider job IDs and
exclude cache hits when reporting new calls and returned token totals.

For a comparison, use the same input, media, duration, resolution, frame rate,
encoding settings and verification. Label cached-media render time separately
from first-generation end-to-end time. Repeat local timings only enough to
resolve meaningful variance; do not repeatedly call external models for a
benchmark. Prompt character or byte reduction is not a token-count measurement.
Missing provider token counters and host conversation usage remain unknown.

## Portable delivery

Media preparation defaults to two concurrent workers. Set
`CODE2VIDEO_MEDIA_WORKERS` from 1 to 5 only when the host/account supports it.
Only explicit HTTP 429 rejections are retried, at most twice in one submission,
honoring a bounded Retry-After. Network failures and unknown submissions are
not automatically repeated; keep their original job identities for inspection.

Use `generate --brief` to avoid reading the complete validation receipt into
the host's context after every successful run. Detailed usage and artifact
paths remain in the report. The browser transfers consecutive frames in
pixel-bounded batches, preserving the per-frame JPEG quality, H.264 settings
and order. Final verification probes stream metadata once, then decodes the
entire file, counts actual output frames and detects acoustic silence in that
same FFmpeg pass. Neither operation relies on a declared container frame count.
Translation requests use compact UTF-8 content and still reuse older cached
translations with the same source, instructions and provider.
