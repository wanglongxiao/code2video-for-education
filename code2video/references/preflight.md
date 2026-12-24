# Host and provider checks

Before generation, inspect the coding LLM, shell/runtime and installation
policy. Python 3.11+, FFmpeg/ffprobe, Node 20+ and Chrome/Chromium support the
spatial renderer; newly aligned speaking portraits also need Rhubarb. Saved
validated motion can replay without it. Report installed
tools separately from permission to install packages. A package manager on
PATH is not proof of permission or network access.

Keep the caller's active host model. Capability checks concern actual tool
access, not a required model family. Internal API requests have separately
configurable model defaults. All Skill code and instructions are English.

```bash
python3 "$SKILL_DIR/scripts/run.py" preflight --for generate
```

Use the same model, language, sound and runtime flags as production. Before
Python dependencies are installed the entry point can still explain missing
packages. No probe or installation happens during `preflight`.

Default direct ModelArk mode requires a workspace key for live jobs. If absent,
ask the user to run `scripts/configure_modelark.py` privately, or set
`MODELARK_APIKEY` in an ignored workspace `.env`. Never echo an existing value
or ask for secrets in chat. See [providers](providers.md) for the four parallel
`verify-provider` samples. Failed authentication, unavailable model IDs,
invalid responses and unsupported language quality must be resolved before
production. A configured model name or URL is not proof of access.

Save the successful check output to `capabilities.json` and pass
`--capabilities capabilities.json`. Direct evidence is bound to credentials,
routes and models; changing them invalidates prior success. Local lessons can
skip coding requests, but uncached compilation/localization requires verified
coding or vision just before submission. Image and audio routes are gated
before any media job. Existing prepared projects can render offline.

For explicitly selected `--backend harness`, use
[the profile template](../assets/templates/host-capabilities.json).
`coding`, `vision`, `image`, `tts` each accept `tested`, `listed`, `unavailable`
or `unknown`. Only the host may assert that a connected tool is listed or
tested. `install` is `allowed`, `denied` or `unknown`. Runtime permissions
always apply even when the profile allows installation.

Status values: `ready` permits the selected route; `blocked` lists missing
prerequisites; `cache_only` permits only verified existing media. A silent
local lesson needs no external provider, but live ModelArk jobs first require
the key. `--brief` reduces successful terminal output; it does not skip checks.
