# Credential and publication boundaries

The portable Skill does not use AK/SK, global keychains, storage credentials
or the removed bootstrap service. It reads documented process variables and
the caller-selected workspace `.env`. Keep real keys out of prompts, source,
reference documents and templates.

Each configured URL uses its own credential family. Media downloads use a
separate client without provider authorization. Harness request files contain
teaching content and media references, not authentication settings. Transport
errors omit raw HTTP exceptions, response bodies and signed media URLs.
The native speech adapter's fixed application identifier is a public protocol
identifier; the caller's private speech key is supplied separately.

## Release checks

- `.env`, `.envrc`, installed environments, IDE registrations, caches, logs,
  generated videos and old versioned ZIPs are ignored.
- The ZIP builder selects only Skill instructions, runtime, packaging metadata
  and named templates. It rejects symlinks, credential files and unsafe paths.
- Exact matches for the selected workspace's secret values, including encoded
  forms, are checked without displaying or copying those values into reports.
- Gitleaks default rules check generic credential patterns and private keys.
- Source, staged Git bytes and the final expanded archive are separate checks.
  The archive also rejects personal machine paths.
- `code2video-package.json` records hashes and redacted scan metadata.

```bash
uv run python scripts/audit_code2video.py --root . --report /tmp/code2video-source.json
uv run python scripts/audit_code2video.py --staged --report /tmp/code2video-staged.json
uv run python scripts/package_code2video.py
```

See [verification](VERIFICATION.md) for the actual release scope and result.
A clean scan means no matching secret was found in that scope. It is not a
guarantee about unrelated workspaces, future model outputs, connected host
tools or credentials entered into source later. Do not print a secret while
diagnosing a failure. If a real published key is found, revoke it and address
history through an explicitly authorized incident workflow.
