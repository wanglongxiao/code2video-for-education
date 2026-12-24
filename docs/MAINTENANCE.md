# Maintenance and release

## Portable layout

`code2video/` is the only Skill source. Its `SKILL.md` routes the host to
task-specific references. `assets/templates/` holds copyable input and
configuration examples; `scripts/run.py` starts the bundled Python runtime.
Teaching contracts, planning, rendering and delivery are separate from provider
transports in `scripts/runtime/code2video/adapters/`.

The host owns its model selection, connected tools and credentials. The runtime
owns validated lessons, measured media, cached request identities and rendering.
Direct HTTP and the file-based Harness bridge share those contracts. Neither
route imports an IDE, a user keychain, a cloud storage SDK or another checkout.

The root Python project is a development workspace referencing this same Skill.
`tests/` and `scripts/` are release tooling, not part of the import ZIP.
A local `.trae/skills/code2video` link can register the same folder in this IDE;
it is ignored and is not needed elsewhere.

## 0.19 cleanup plan and acceptance

- Move the canonical Skill out of the IDE directory without duplicating it.
- Remove the retired bootstrap service, its optional adapter, CLI, configuration,
  bootstrap Skills and service-only tests. Migrate still-useful video tests to
  the portable runtime and keep all current renderer/presenter coverage.
- Delete generated video projects, test media, screenshots, logs, Python caches,
  obsolete archives and superseded local investigation documents.
- Replace the guides with current commands, bilingual prompts and precise
  defaults; retain historical release changes in `CHANGELOG.md`.
- Scan the public file set and ZIP for known workspace secrets and generic
  credential patterns. Reject unsafe paths and symlinks inside the package.
- Run the portable tests, install the extracted package in an isolated
  environment, render a complete silent video and verify offline replay.
- Commit only the documented public directories/files and verify the remote
  commit after pushing. Keep live `.env`, `.envrc` and `.venv` local.

## Commands

```bash
uv sync --group dev
uv run pytest -q
uv run python scripts/package_code2video.py
uv run python scripts/audit_code2video.py --root . --report /tmp/code2video-audit.json
```

Packaging needs Gitleaks on PATH; it is not a production dependency. The builder
uses a file allowlist, fixed ZIP metadata, per-member hashes and a final
extraction scan. The root `code2video-package.json` records the archive version,
digest, member hashes and redacted scan result.

Public repository contents: the Skill, bilingual README, import guide, changelog,
maintenance/security/verification documents, root package and lock files,
release scripts, regression tests, current ZIP and package receipt.
Never stage the entire home directory. Verify `git rev-parse --show-toplevel`,
inspect `git diff --cached --stat`, and scan exactly the staged bytes before
committing. A source scan does not substitute for a staged/ZIP scan.

Use temporary directories for test outputs. Remove them after extracting the
non-sensitive results into the release verification document. Routine video
requests do not run development tests or rebuild the archive.
