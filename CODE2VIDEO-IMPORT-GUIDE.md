# Import code2video into an AI terminal

Applies to `code2video.zip`, version **0.14.0**. For speaking portraits, see
`references/presenter.md` inside the imported Skill. For uploaded artwork or reference
clips, see `references/production-media.md` inside the imported Skill.

For a speaking portrait, install Rhubarb Lip Sync with its resources and put
`rhubarb` on PATH or set `CODE2VIDEO_RHUBARB` to its executable. This is a
local analyzer of already-generated audio, not a synthesizer. System voices
are not supported. The default frame is warm, Pixar-style and 1280 × 720.
For expressions and gestures, have the host mark visible joints in the final
portrait and supply `--presenter-motion` alongside the registered mouth.
Use only lip sync if no reliable motion landmarks are available.
Plain-background removal needs no extra installation. For a complex backdrop
pass a reviewed same-size grayscale PNG via `--presenter-mask`. Alternatively,
if installation is permitted, install `onnxruntime` in the Skill interpreter
and point `CODE2VIDEO_MATTE_MODEL` at a trusted local U2NetP ONNX file.

The target terminal must be able to read local files and run shell commands.
The normal workflow is: extract the Skill, load `SKILL.md`, check host capabilities, install missing dependencies if permitted,
verify local rendering, then connect the caller's model and speech tools.
Uploading the ZIP to a chat without code execution does not enable rendering.

These commands use macOS and a Bash-compatible shell. Standalone installation
and rendering were verified on macOS; other operating systems were not retested
for this release. The archive does not contain an IDE or model-service account.

## 1. Transfer the archive

Download or copy `code2video.zip` to the machine on which the AI terminal runs.
For a remote terminal, transfer it to the remote machine, not only the local PC.

Use the destination terminal's documented ZIP importer if it has one. Otherwise,
use the explicit file-loading method below. The `skills/` directory in this
method is an ordinary project directory; it does not claim automatic discovery
by every host.

Use a new workspace, or choose another name if this directory already contains
a Skill installation:

```bash
ARCHIVE="/absolute/path/to/code2video.zip"
WORKSPACE="$HOME/code2video-demo-v0140"
mkdir -p "$WORKSPACE/skills"
unzip -n "$ARCHIVE" -d "$WORKSPACE/skills"
cd "$WORKSPACE"

export SKILL_DIR="$WORKSPACE/skills/code2video"
export CODE2VIDEO_WORKSPACE="$WORKSPACE"
test -f "$SKILL_DIR/SKILL.md"
```

Replace only the archive path and, if desired, the workspace path.
`unzip -n` does not overwrite existing files; use a fresh destination to avoid
mixing versions.

The extracted layout must be:

```text
code2video-demo-v0140/
  skills/
    code2video/
      SKILL.md
      pyproject.toml
      references/
      assets/
      scripts/
```

Import the whole `code2video` folder, not just its Markdown entry point.
Avoid an extra nested `code2video/code2video/` folder.

If a host importer placed the folder elsewhere, set `SKILL_DIR` to that actual
folder. Continue running generation commands from your output workspace.

## 2. Load the Skill in the AI terminal

Open the new workspace in the destination AI terminal. Send this message:

> Read `skills/code2video/SKILL.md` and use that Skill for this project.
> Resolve its actual directory before running commands. Read only the
> references needed for each step. Check the required dependencies and first
> run the provider-free 30-second, 360p Pythagorean theorem rendering check.
> Save final videos under this workspace's `outputs/code2video/`.
> Use the host's connected capabilities or my explicit provider configuration.
> Do not assume a model is available merely because a fallback name exists.

If the terminal supports a dedicated Skills directory, move the complete folder
to its documented project/user Skill location and reload Skills or start a new
session as required by that terminal. Update the path in the message and
`SKILL_DIR`. Host-specific UI names and discovery paths vary; explicit loading
does not depend on them.

## 3. Install execution dependencies

First have the AI inspect the host's coding, image and speech capabilities,
shell access and installation policy. Copy the profile template outside the
Skill and fill it from actual evidence. Empty or unknown optional capabilities
are fine for a local silent lesson.

```bash
cp -n "$SKILL_DIR/assets/templates/host-capabilities.json" "$WORKSPACE/host-capabilities.json"
export CODE2VIDEO_CAPABILITIES_FILE="$WORKSPACE/host-capabilities.json"
python3 "$SKILL_DIR/scripts/run.py" preflight --for generate \
  --topic "Pythagorean theorem" --level middle --backend harness --sound off
```

If Python is absent, inspect the shell, package managers and current permission
to install Python first. Resolve the reported missing runtime items, then rerun
the check with the **same Python environment and job flags** used for generation.
See `references/preflight.md` inside the Skill for state meanings and optional
real direct-provider checks. Live image/TTS/coding routes with unknown access
are blocked before provider submission. Do not turn on sound without checking TTS.

Required for spatial teaching video:

| Dependency | Requirement |
| --- | --- |
| Python | 3.11 or later; 3.12 is suitable |
| FFmpeg | Both `ffmpeg` and `ffprobe` available on `PATH` |
| Node.js | Version 20 or later, with npm |
| Browser | Installed Google Chrome or Chromium |
| Python packages | Declared in the Skill's `pyproject.toml` |
| Spatial packages | Installed by the provided setup script |

On macOS with Homebrew already installed, install only missing tools:

```bash
brew install uv ffmpeg node
brew install --cask google-chrome
uv python install 3.12
```

Then, in the same shell as step 1:

```bash
uv sync --project "$SKILL_DIR" --python 3.12
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/setup_spatial.py"
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" --help
```

The setup script installs pinned Three.js and puppeteer-core into an external
cache. It does not install Chrome. If browser discovery fails, point to the
actual executable, for example on a standard macOS Chrome installation:

```bash
export CODE2VIDEO_CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
```

Variables set with `export` last only for that shell. Re-establish the paths in
a new session or have the AI terminal resolve them before execution.

## 4. Verify import without a model API

First inspect a locally supported lesson:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" plan \
  --topic "Pythagorean theorem" --level middle --backend harness --sound off
```

Then produce a real short silent video:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --topic "Pythagorean theorem" --level middle --backend harness \
  --sound off --duration 30 --resolution 360p --brief
```

This curated spatial lesson uses local geometry and local planning. It needs
neither an API key nor a new model call. The expected result includes a
`video_verified` event and an actual file under:

```text
outputs/code2video/<generated-run-directory>/
  video.mp4
  manifest.json
  captions.srt
  contact-sheet.jpg
```

`--brief` keeps full receipts on disk and prints the report path. Run a
standalone `preflight` for the full capability inventory; the brief mode
still prints complete details for a blocked job.

The silent video should be 30 seconds, 640 × 360, 24 fps. No audio stream is
expected. Once this passes, the import and local renderer are working.

## 5. Connect models and narration

Choose one connection method.

### A. Use tools already connected to the AI terminal

Use `--backend harness`. The host needs a relevant tool for each requested
capability, such as speech synthesis for narrated output or vision for a
scanned question. Its chat-model login alone does not necessarily provide
these media tools.

When the executor reports `Harness request ready`, the AI agent must:

1. Read the exact request JSON path printed by the command.
2. Invoke the appropriate connected tool using the selected model.
3. Write the specified response file with the matching original job ID,
   actual result, asset path/hash and usage if available.
4. Rerun the same command so the executor resumes the original job.

The response contract is in `references/providers.md` inside the Skill.
This pause is a handoff, not automatic tool discovery. Do not invent a response
or replace unavailable narration with silent audio.

### B. Use caller-owned compatible APIs

Copy the empty template into a new workspace configuration without overwriting
an existing one:

```bash
cp -n "$SKILL_DIR/assets/templates/provider.env.example" "$WORKSPACE/.env"
```

Edit that file locally. Add `.env`, `.envrc`, `.venv/` and `outputs/` to the
workspace's `.gitignore`. Keep credentials out of chat, `SKILL.md`, the imported
Skill folder and any new ZIP.

For a compatible text service, set `CODE2VIDEO_BACKEND=openai`,
`CODE2VIDEO_BASE_URL`, `CODE2VIDEO_API_KEY` and `CODE2VIDEO_LLM_MODEL`.
The base URL normally includes the API prefix, such as `/v1`.

For compatible speech, set the actual values for:

```dotenv
CODE2VIDEO_SPEECH_PROTOCOL=openai
CODE2VIDEO_SPEECH_BASE_URL=
CODE2VIDEO_SPEECH_API_KEY=
CODE2VIDEO_TTS_MODEL=
CODE2VIDEO_TTS_VOICE=
```

The blank fields above are field names to configure, not working credentials.
For native Seed Speech instead, use `CODE2VIDEO_SPEECH_PROTOCOL=seed-speech`
with the separate speech URL/key, speaker and resource described in
`references/speech.md`.

Configure `CODE2VIDEO_VISION_MODEL` for scanned questions and
`CODE2VIDEO_IMAGE_MODEL` when generated artwork is needed. A separate image
service can use `CODE2VIDEO_IMAGE_BASE_URL` and `CODE2VIDEO_IMAGE_API_KEY`.
Curated procedural worlds do not require image generation.

Provider request formats and model availability must match the configured
service. Read `references/providers.md` for supported wire formats and
`references/speech.md` for language/voice coverage.

## 6. Generate a narrated teaching video

For an uploaded speaking portrait, give the host the actual image and a voice
direction. For example: “Use this illustrated guide and a friendly masculine
English voice to teach the human digestive system.” The host inspects the image,
registers three lip landmarks and passes `--presenter-image`, `--speaker-mouth`
and `--presenter-voice`. A matching voice for that language must be available
before submission. Use `--voice-catalog` for a caller-supplied catalog.
See `references/presenter.md` inside the imported folder for the full command.

After the chosen speech capability works, ask the AI terminal:

> Use the imported code2video Skill to create an English teaching video on the
> Pythagorean theorem, with Pixar-style animation, sound on, 720p and automatic
> duration. Use the caller's configured models and speech tools. Show the
> relationship through moving objects in a continuous dimensional scene.
> Check complete narration, visible mathematical steps and full decoding.
> Deliver the MP4, useful previews and the measured generation report.

For a configured direct API, the equivalent starting command is:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate --live \
  --topic "Pythagorean theorem" --level middle \
  --style pixar --language en --sound on --resolution 720p --duration auto
```

For connected host tools, add `--backend harness` and let the AI handle the
request/response handoffs. `--live` permits actual model/media requests;
the silent verification in step 4 does not use it.

## 7. Run several lessons in parallel

For an AI host, request one job per lesson, with separate output and cache
directories. Start with two workers and wait for both manifests before
reporting success. Do not run concurrent copies of the same provider job to
try for a different answer.

The following Bash example runs two real local renders without model calls.
It assumes `uv sync --project "$SKILL_DIR"` and spatial setup have completed.
`SKILL_DIR` must be an absolute path.

```bash
ROOT="$PWD/parallel-lessons"

render_one() {
  local name="$1" topic="$2" level="$3" job
  job="$ROOT/$name"
  mkdir -p "$job/workspace" || return
  CODE2VIDEO_WORKSPACE="$job/workspace" CODE2VIDEO_CACHE_DIR="$job/cache" \
    uv run --no-sync --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" \
    generate --topic "$topic" --level "$level" --backend harness \
    --sound off --duration 30 --resolution 360p --output "$job/output"
}

render_one triangle "Pythagorean theorem" middle &
triangle_pid=$!
render_one calculus "derivatives" university &
calculus_pid=$!

status=0
wait "$triangle_pid" || status=1
wait "$calculus_pid" || status=1
test "$status" -eq 0
```

Each output directory should contain a new run with a `video.mp4` and
`manifest.json`. For live jobs, each task must have access to its configured
provider credentials and host capability profile. Pass the profile by absolute
path; do not copy secrets into job files, prompts or output folders.

With the Harness backend, keep each request and response in its own job cache.
After supplying a tool response, resume that specific job with the same
arguments. Limit workers according to available memory and provider rate
limits. Reuse the same job workspace for retries so the original requests
remain identifiable.

## Quick troubleshooting

| Result | Action |
| --- | --- |
| Skill does not appear in the host UI | Check the host's supported location or explicitly load the real `SKILL.md` path. |
| `ModuleNotFoundError` | Run through `uv run --project "$SKILL_DIR"` after dependency installation. |
| Spatial runtime unavailable | Run `setup_spatial.py`; verify Node/npm and the Chrome executable. |
| `Harness request ready` | Have the AI fulfill that exact request and resume it; do not create a replacement job. |
| A model name is unavailable | Select an accessible caller model; a fallback name does not grant access. |
| Native speech needs its own URL/key | Configure the distinct speech service or explicitly select compatible API TTS. |
| Speech cannot fit the requested duration | Use `--duration auto` or extend the duration; do not cut narration. |
| The requested concept needs an unfamiliar animation | Let the host inspect the lesson and follow `references/code-generation.md`; review new code before execution. |

No original project checkout, BytePlus SDK, TOS bucket, STS source or TRAE
installation is needed for the portable Harness/API path. The destination
terminal's permissions, dependencies and connected capabilities remain necessary.
