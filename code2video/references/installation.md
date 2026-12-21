# Install and run

Import `code2video.zip` with an assistant's custom-Skill importer, or extract
the `code2video/` directory into its supported Skill directory. The folder's
`SKILL.md` is the entry point. The layout does not depend on any IDE-specific
directory, server, keychain, account or repository.

Start with [host preflight](preflight.md) in the target environment before
installing dependencies. A restricted host with a complete runtime can run
without installation permission. A chat-only host cannot render the video.

```text
code2video/
  SKILL.md
  pyproject.toml
  references/
    installation.md
    providers.md
    code-generation.md
    inputs.md
    options.md
    composition.md
    spatial.md
    worlds.md
    speech.md
    workflow.md
    performance.md
    preflight.md
    production-media.md
    security.md
  assets/templates/
    input.json
    lesson.json
    spatial-lesson.json
    diagram.json
    options.json
    provider.env.example
    host-capabilities.json
  scripts/
    run.py
    setup_spatial.py
    runtime/code2video/
      adapters/
        __init__.py
        portable.py
        seed_speech.py
        byteplus.py
      cli.py
      runtime.py
      startup/
        preflight.py
        system_tools.py
      planning.py
      prompting.py
      codegen.py
      subjects.py
      subject_renderer.py
      inputs.py
      math_checks.py
      contracts.py
      lessons.py
      pipeline.py
      renderer.py
      scene_renderer.py
      scene_layout.py
      world_renderer.py
      web/
        export.mjs
        world.mjs
        mathematics.mjs
      spatial_lessons.py
      visuals/
        art_direction.py
        contracts.py
        tabletop.py
        worlds.py
      metrics.py
      speech.py
      native/speech.swift
```

The runtime in `scripts/runtime/code2video/` is canonical, not a generated copy.
Development installs and the standalone archive use those same files.
The runtime has three boundaries: teaching/planning/rendering modules,
caller configuration and measured-media contracts in `runtime.py`, and optional
network transports under `adapters/`. `adapters/portable.py` implements the
Harness bridge and compatible APIs. `adapters/seed_speech.py` implements native
streaming speech with ordinary HTTP. Only `adapters/byteplus.py` imports the
original project, and only when the caller selects that backend.
Automatic selection never probes for the original project or a vendor SDK.
No adapter imports a vendor SDK on the portable path.
`visuals/` holds shot selection, bounded spatial specifications and local
tabletop rendering, independent of those adapters.

Requirements: Python 3.11+, FFmpeg and ffprobe. `uv` is optional but convenient.
New spatial generation also needs Node.js 20+ and Chromium. Run
`python "$SKILL_DIR/scripts/setup_spatial.py"` once to install pinned Three.js
and puppeteer-core outside the workspace. The archive contains their adapter,
not downloaded packages. Use `CODE2VIDEO_CHROME` and `CODE2VIDEO_NODE_MODULES`
for caller-managed installations. An explicit board render needs only the
original Python and FFmpeg dependencies.
The included `pyproject.toml` declares Python dependencies. Local macOS speech
also needs `swiftc` and an installed voice. Select an installed font covering
the teaching language with `CODE2VIDEO_FONT`; Arial, DejaVu and Liberation
are discovered on macOS, Windows and Linux. Complex scripts need suitable
font coverage and Pillow shaping support.

Run from the user's desired output workspace, not from the Skill folder:

```bash
SKILL_DIR=/path/to/code2video
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" plan --topic calculus \
  --level university
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate --live \
  --topic "continental drift" --level middle --duration auto
```

Alternatively, install the directory using the user's interpreter:

```bash
python -m pip install /path/to/code2video
code2video plan --question "Solve 2x + 3 = 11."
```

The host may invoke connected tools through the harness bridge; it need not
provide an API key. Direct API mode needs caller-supplied configuration.
Default model names are fallbacks, not bundled models or included service access.
The Python executor is included; no source import from the original project
is required for harness or OpenAI-compatible operation.

`CODE2VIDEO_WORKSPACE` can explicitly select the output workspace.
`CODE2VIDEO_CACHE_DIR` can select the cache location. The default cache is an
OS temporary directory scoped by the workspace hash. Keep it to reuse successful
requests; remove it only when its jobs/media are no longer needed.
The archive intentionally contains no environment files, credentials, installed
packages, test outputs, generated media or absolute machine paths.

Importing the folder registers the workflow with hosts that support Skills.
Python packages and the optional spatial dependencies still need installation.
Hosts without a Skill importer can load `SKILL.md` and run the same entry point.
The archive contains no host-specific tool IDs or global configuration.
