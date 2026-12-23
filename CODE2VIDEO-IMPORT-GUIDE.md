# Import Code2Video for Education

Version **0.15.0**. All Skill instructions and implementation files are English;
lesson narration and captions use the selected language.

## 1. Import the complete folder

Import `code2video.zip` with the host's Skill importer, or extract the complete
`code2video/` directory into a readable workspace. Never import only `SKILL.md`.
Set `SKILL_DIR` to that directory. The archive contains the Python runtime,
Three.js render source, templates and task-specific references; it has no keys,
test media, system Python environment or vendor SDK.

Ask the assistant:

> Read code2video/SKILL.md. Inspect this host's coding ability, shell and install
> permissions. Use deepseek-v4-1-flash-261214 with high reasoning when available,
> unless I explicitly choose another host model. Configure and verify the
> ModelArk vision, image and Seed Audio routes before production.

The Skill reports the recommended host model; it cannot change host settings.
Any host with suitable coding/tools and a local or remote runtime can use it.
A chat-only host cannot encode an MP4.

## 2. Check and install runtime dependencies

Run from your intended output workspace:

```bash
python3 "$SKILL_DIR/scripts/run.py" preflight --for generate
uv sync --project "$SKILL_DIR" --python 3.12
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/setup_spatial.py"
```

Python 3.11+, FFmpeg, ffprobe, Node.js 20+ and Chrome/Chromium are needed for
spatial videos. The setup script installs pinned JavaScript libraries, not the
browser. Configure `CODE2VIDEO_CHROME` if necessary. Install only with the host's
permission; the preflight reports missing dependencies and installation policy.
Speaking portraits additionally need Rhubarb Lip Sync with its resource files.

## 3. Enter the ModelArk key privately

The default single-key route is ModelArk HTTP. If `MODELARK_APIKEY` is missing:

```bash
python3 "$SKILL_DIR/scripts/configure_modelark.py"
```

The hidden prompt writes only to the ignored workspace `.env`, permissions
0600. Do not paste API keys into chat, commands, screenshots or Skill files.
An existing environment variable can be used instead. Regional deployments
may set `MODELARK_BASE_URL`. No global keychain is read by the portable Skill.

Default internal models:

| Capability | Configuration name | Direct ModelArk deployment |
| --- | --- | --- |
| Coding and vision | deepseek-v4-1-flash-261214 / high | same |
| Images | dola-seedream-5-0-flash-26091 | dola-seedream-5-0-flash-260915 |
| Speech | seed-audio-1.5 | dola-seed-audio-1-5-261128 |

Flags override process environment, workspace `.env`, then defaults. Explicit
models are preserved. See `references/providers.md` for alternative transports.

Run real bounded probes once after configuring the routes:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" verify-provider \
  --live --backend openai --check coding --check vision --check image --check tts \
  > capabilities.json
```

All four probes must report `tested` for the fully configured workflow.
Failure means inspect model access, credentials or format; do not silently
switch models or repeat an uncertain submission. The saved profile is bound to
the chosen models/routes/key. Changed settings require verification again.

## 4. Generate a lesson

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --live --brief --capabilities capabilities.json \
  --topic "Pythagorean theorem" --level middle --language en --style 3d
```

Prompt examples:

> Make a 60-second English Pixar-style lesson for primary-school students.
> Cut a pizza to show why one half equals two quarters.

> Explain continental drift in Mandarin for middle school, using a moving
> map and geological evidence rather than a classroom board.

> Solve the attached PDF question in Japanese. Show the steps, verify the
> answer and deliver a 720p video with captions.

> Use this illustrated guide with a feminine Mandarin voice to explain the
> eight-head, twenty-two-foot chicken-and-rabbit problem. Remove her background,
> let her think at the question and point to the animal model as it changes.

Without `--live`, a curated silent test works without a key:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --backend harness --topic "Pythagorean theorem" --level middle \
  --sound off --duration 30 --resolution 360p --brief
```

See both READMEs and `references/options.md` for all values and defaults.
Portrait masks, alignment and directed gesture artwork are in
`references/presenter.md`. Reference-video analysis supplies visual cues; the
host reviews narrative beats rather than copying unrelated facts or audio.

## 5. Reprocess or parallelize

Each video creates a unique topic/level/time directory containing `video.mp4`,
`lesson.json`, `options.json`, `prepared.json`, local `assets/`, captions and
verification manifest. Move the complete directory, then run:

```bash
code2video render --prepared /path/to/project/prepared.json --output /path/to/new-output
```

Assets are checked by hash. Rendering uses no new model calls and does not
need the original generation cache. Keep the Skill and render dependencies
installed. Changed narration requires new preparation, reusing unchanged
segments. Do not modify timing independently of the audio.

For parallel videos, let the host run one process per lesson with distinct
`CODE2VIDEO_WORKSPACE`, `CODE2VIDEO_CACHE_DIR` and `--output` paths. Start with
two workers, respecting memory and account limits. Reuse a workspace for retries
to retain original job identities.

Use `--brief` to keep large receipts out of the host context; full evidence is
still written to disk. Never trade away narration, frame rate or validation for
claimed speed. Model token counts come only from actual usage receipts.
