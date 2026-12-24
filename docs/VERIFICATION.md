# Release verification — 0.19.0

Verified on 2026-12-24. This release reorganizes and cleans the portable Skill;
it does not claim a fresh live-model benchmark.

## Regression and independent installation

- `uv sync --group dev` installs the root development workspace using the
  editable `code2video/` package. The retired bootstrap package and TOS SDK
  are no longer dependencies.
- `uv run pytest -q`: **351 passed in 8.60 seconds**, with five upstream
  PyMuPDF/SWIG deprecation warnings. The previous 417-test suite included
  68 removed bootstrap-only or duplicate speech tests; two Git-index audit
  tests were added. Active video tests were migrated to the portable runtime.
- `uv run code2video plan --topic "circle area" --level elementary` succeeds.
- Extracted the actual ZIP to an unrelated temporary directory; installed
  it into a new Python environment. Imported the runtime and delivery module
  with isolated Python, and confirmed `code2eduvideo` and `tos` are absent.
- Generated a complete silent circle-area lesson using the extracted entry
  point, without workspace credentials or any provider calls.
- FFprobe and the generation verifier confirmed **30 seconds, 640×360,
  24 fps, 720 decoded frames**. Inspected the four-scene contact sheet:
  radius, sector rearrangement, formula and numerical example.
- Re-rendered the saved project offline. Both MP4 files have identical bytes:
  593,306 bytes, SHA-256
  `22a1e0c8c2e7606f8aa666b8cf00424f59f20809d746ecdd92e67bb959500593`.

Measured subprocess wall times for the isolated check:

| Step | Seconds |
| --- | ---: |
| Create environment | 0.072 |
| Install extracted package | 2.459 |
| Isolated import checks | 1.724 |
| Generate video | 10.993 |
| Offline replay | 4.464 |
| Additional FFprobe check | 0.154 |

These are local subprocess timers, not request-to-delivery or live-TTS
benchmarks. No external model calls were made by this release check; no model
token total is claimed for the host assistant.

## Package and credential checks

The archive contains **80 files**, is **193,386 bytes**, and has SHA-256:

`af9cc494047b924decae296f4ce6067ebfd1af33d9a02aefd34cfcc4121dbf39`

The builder validates Skill metadata and local references, uses fixed ZIP
metadata, rejects symlinks/private configuration and compares every extracted
member hash with its source. The package receipt records the exact files.

- Current source and Markdown: Gitleaks plus exact/encoded matching against
  secrets from the selected local workspace `.env`; no findings.
- Final expanded ZIP: the same checks plus personal-machine-path rejection;
  no findings.
- Full publication index, including expanded staged ZIP contents: scanned
  before commit; no findings.
- Existing Git history: Gitleaks scanned all **6 existing commits** with
  fully redacted reports; no findings. This history scan covers Git text
  changes, not decompressed historical binary archives.
- `.env`, `.envrc`, `.venv`, local IDE registration and the user's original
  reference video are ignored. No global keychain was read.

## Cleanup and limits

Removed the old generated-video tree (approximately 103 MiB reported by `du`),
screenshots, bootstrap service/Skills/scripts/configuration, retired service
tests and superseded investigation documents. Kept the original supplied
reference clip locally in the ignored `.local/reference/` directory.
The current ZIP replaces the old root package. Regression media and full
temporary logs are deleted after recording the results here.

The Skill now has one host-neutral source folder and an optional ignored local
IDE registration link. Public files include maintenance tools and regression
tests; they are not bundled into the Skill archive.

This run did not repeat live TTS, subjective voice/lip-sync evaluation, every
language, 4K rendering or installation on Windows/Linux. Existing voice casting,
presenter motion, credential separation and response-normalization behavior
remains covered by the portable tests. Secret scans provide evidence for their
stated scope, not a universal guarantee.
