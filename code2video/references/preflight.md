# Check the host before starting a job

Start in the execution environment that will render the MP4. Do not install
packages, submit model jobs or assume a particular IDE before this check.

1. Inspect the current host's permitted tools. Is its LLM able to author and
   review code? Can the selected connection actually generate an image? Can
   it synthesize speech in the requested language? A text chat or an image
   *input* capability does not imply image generation, and model-generated
   music is not TTS. Identify the actual intended provider, voice and model.
2. Check whether the host can run a shell or equivalent process, write the
   output/cache and install packages. On POSIX use `command -v python3`,
   `command -v uv` and `command -v ffmpeg`; on PowerShell use `Get-Command`.
   If there is no process runtime, stop and use an execution-enabled host.
   If there is no Python yet, inventory the host's package manager and its
   installation/network permissions first. Install Python 3.11+ only within
   that policy, then run the dependency-free inspection below.
3. Copy `assets/templates/host-capabilities.json` to a local file outside
   the Skill. Fill in only evidence for this session and selected backend.
   Do not put keys, account IDs, URLs, free-text tool output or credentials
   in it. Refresh it when the host, tool permissions, provider, model,
   language, voice or account changes. Never reuse a test fixture as evidence.

| Field | Evidence and effect |
| --- | --- |
| `backend` | `harness`, `openai`, or explicitly installed `byteplus`; model declarations for a different backend are ignored. |
| `coding`, `image`, `tts` | `tested`: a successful invocation with the selected capability (inspect code, decode image or listen to/measure speech). `listed`: a callable, permitted host tool with that precise capability. `unavailable`: checked and absent/denied. `unknown`: insufficient evidence. |
| `install` | `allowed`, `denied`, or `unknown` according to host policy. A package manager on PATH is not installation permission, connectivity or successful installation. |

Only the Harness bridge accepts `listed` as sufficient for a required service.
For a direct API, use a successful check from the selected provider context;
mere configuration or a fallback model name is not proof. If no such evidence
exists, run a small real check through the caller's authorized provider tools
before marking it `tested`. The preflight command itself is offline, including
when `--live` is supplied to describe the intended job. No probe is fabricated.

If authorized to use a direct API, the following optional check requests real
samples via the regular provider adapters. It validates a small Python
function without executing it, decodes an image and checks for non-silent
speech. It writes a profile to stdout only if every requested check passes.

```bash
code2video verify-provider --backend openai --live --check coding --check image \
  --check tts --language en > host-tested.json
```

Use only the checks relevant to the host. Pass `--llm-model`, `--image-model`,
`--speaker`, etc. to match production. The ordinary job cache may return an
existing verified sample; this is evidence of a previous success, not fresh
connectivity. To check a *new* provider context, select a new session cache
before checking and keep it for production. Never replace an uncertain job to
force a duplicate submission. Output contains no prompt replies, URLs or keys.
Use the new profile only on exit 0. Never redirect over the input profile.

```bash
# Point to the session profile, not the unchanged template in the Skill.
export CODE2VIDEO_CAPABILITIES_FILE="$PWD/host-capabilities.json"
python3 "$SKILL_DIR/scripts/run.py" preflight --for generate --live \
  --topic "Pythagorean theorem" --level middle --backend harness --sound on
```

Use the same interpreter, workspace, profile and job arguments for the actual
command; replace `preflight --for generate` with `generate`. The inline gate
runs again before lesson compilation, file ingestion, media jobs or rendering.
The installed `code2video` command and archive `scripts/run.py` share the gate.
The inspection works before installing third-party Python packages. After
installation use `uv run --project "$SKILL_DIR" python ...` or the target venv.

The JSON report includes all three model capabilities, their evidence,
configuration presence (no values), whether they are needed, local tool
checks and installation routes for Python, Python packages, FFmpeg and the
JS packages. `ready` means the checked prerequisites are met, not that future
requests will succeed. `blocked` returns exit code 2 without starting the
job. `cache_only` allows offline replay attempts; the runtime still validates
the individual cached assets and can reject a miss. Normal actions send the
preflight event to stderr so their existing stdout formats stay usable.

- A shipped spatial animation with sound off needs a working renderer, not
  a coding LLM, image model or TTS. Supplied textures need no new image call.
- `draft-code --live` requires coding ability. Local renderers and reviewed
  code can run without it. Text or vision planning/translation may separately
  require the corresponding provider capability when the input is not curated.
- A new board illustration requires image generation; verified artwork reuse
  does not. Recheck the route if planning selects a different presentation.
- New narrated media requires a confirmed TTS route. Explicit local macOS
  synthesis uses the platform implementation; its voice and working synthesis
  are checked by the speech runtime. A prepared render uses its saved assets.
- Missing required tools always stop generation. Where installation is
  permitted, follow `references/installation.md` and rerun the check. Where
  policy forbids installation, use a host with the dependency preinstalled.
  Do not replace a requested narrated job with a silent video.
