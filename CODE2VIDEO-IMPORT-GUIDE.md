# Import and run Code2Video

Version 0.19.0 uses the same `code2video/` directory for source and distribution.
The ZIP expands to one folder with `SKILL.md` at its root. Import that entire
folder using your host's Skill importer, or let the assistant read the file
directly. Do not copy only the Markdown entry point.

No host model switch is required. A host needs file access and a command runner
for local rendering; connected model tools or a configured API provide any
required planning, vision, images and speech.

## Install the runtime

Install Python 3.11+, FFmpeg/ffprobe and, for spatial video, Node.js 20+ and
Chromium using the target system's package manager. Inspect prerequisites before
installing. The preflight entry point runs with Python's standard library:

```bash
SKILL_DIR=/absolute/path/to/code2video
python3 "$SKILL_DIR/scripts/run.py" preflight --for generate \
  --topic "circle area" --sound off --backend harness
```

Run production from the desired output workspace. With `uv`:

```bash
uv sync --project "$SKILL_DIR"
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/setup_spatial.py"
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" plan \
  --topic "circle area" --level elementary
```

Or install with an existing Python interpreter:

```bash
python -m pip install /absolute/path/to/code2video
code2video plan --question "Solve 2x + 3 = 11."
```

`setup_spatial.py` installs pinned Three.js and puppeteer-core outside the
workspace. Set `CODE2VIDEO_CHROME` to a Chromium executable if discovery fails.
`CODE2VIDEO_NODE_MODULES` overrides the dependency location. Fresh speaking
presenters also need [Rhubarb and measured landmarks](code2video/references/presenter.md).
Saved projects with valid mouth tracks can replay without the aligner.

## Choose a provider route

**Connected host tools:** select `--backend harness`. Copy
`assets/templates/host-capabilities.json` to the output workspace and let the
host record its actual tool availability and install policy. Pass the file
with `--capabilities`. Requests use `code2video-harness-v1`; the host invokes
the corresponding tool, writes the requested response file and resumes the
same command. See [the protocol](code2video/references/providers.md).
Do not mark a capability available solely because a model name is configured.

**Direct ModelArk:** the default API route. Configure the workspace key privately:

```bash
python3 "$SKILL_DIR/scripts/configure_modelark.py"
```

This prompts without echoing the key, writes the output workspace's ignored
`.env` with owner-only permissions and does not inspect global keychains.
An environment-provided `MODELARK_APIKEY` also works. Verify only capabilities
needed for the job that do not already have valid evidence, for example:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" verify-provider \
  --live --backend openai --check coding --check vision --check image --check tts \
  > capabilities.json
```

These are real, bounded provider calls, potentially billable. Successful
evidence is cached and bound to models/routes/credentials. Production reuses
it automatically; changed configuration requires new verification.

**Other compatible APIs:** configure `CODE2VIDEO_BASE_URL` and
`CODE2VIDEO_API_KEY` together, plus supported model IDs. Dedicated image and
speech URL/key pairs are also supported. `--backend openai` names the HTTP
adapter, not a required vendor. Default Seed Audio uses `/contents/generations`,
which ordinary OpenAI-compatible text services may not implement; configure
a matching speech service or use the Harness bridge.

Internal defaults remain DeepSeek V4.1 Flash for planning/vision, Seedream Flash
for images and Seed Audio 1.5 for narration. They can be overridden independently.
They do not select the host's active LLM or prove model access.

## Generate, inspect and replay

Provider-free spatial smoke example:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --topic "circle area" --level elementary --duration 30 --sound off \
  --backend harness --resolution 360p --brief
```

Voiced production after provider verification:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --live --topic "circle area" --level elementary --duration auto \
  --language en --ratio 16:9 --resolution 720p --brief
```

For a speaking character, ask the assistant to inspect the uploaded image,
remove its background, measure its lips and visible joints, and select a
reviewed voice/age direction before synthesis. It supplies `--presenter-image`,
`--speaker-mouth`, `--presenter-voice`, optional `--presenter-age` and
`--presenter-motion`. There are no universal landmarks suitable for every image.
Do not reuse ordinary narration for a presenter with incompatible casting.

Each generation has a unique directory under `outputs/code2video/` by default.
Move the whole directory, including assets, to preserve offline replay:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" render \
  --prepared /path/to/video-project/prepared.json --output /path/to/replay --brief
```

The command prints result paths. Inspect decoded frames, motion and narration,
then the verification receipt. `--brief` shortens console output without
disabling verification. Auto duration follows complete speech within 30–300
seconds; fixed durations reject truncation and paragraph gaps over three seconds.

Use `CODE2VIDEO_WORKSPACE` to select an explicit output workspace and
`CODE2VIDEO_CACHE_DIR` to select a private cache. Default caches are temporary
and scoped by workspace hash. Keep them for reuse; share only reviewed video
projects, never credentials, provider caches or a live `.env`.

## Develop or redistribute

The root repository includes tests and release scripts, separate from the
importable folder. See [maintenance](docs/MAINTENANCE.md) for test, audit and
packaging commands. The root [`code2video.zip`](code2video.zip) and
[`code2video-package.json`](code2video-package.json) contain the current release
and its member hashes. No repository checkout is required after extraction.

See the [English README](README.md) or [Chinese README](README.zh-CN.md)
for prompts, all supported formats, options, defaults and 29 language codes.
