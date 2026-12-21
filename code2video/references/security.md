# Credential handling and distribution

Credentials belong to the caller, not to the Skill. Read only the selected
workspace's optional `.env` and the documented process variables. Keep `.env`,
`.envrc`, cache directories and generated media outside the distributable folder.
The provider template contains empty credential fields.

## Runtime boundary

- Pass API credentials in the configured provider's authorization headers.
- Do not add credentials to prompts, lesson JSON, command options, model names
  or base URLs. Use a plain HTTPS API base URL and its separate key setting.
- Media downloads use a separate HTTP client without provider authorization.
- Native Seed Speech has separate URL/key settings and never inherits the
  text/image credential.
- Never copy an HTTP response body, signed download URL or raw transport
  exception into a public error report. Report status/type and the original
  request or job ID. HTTP transport exceptions are sanitized by the adapter.
- Harness request/response files carry teaching content and asset receipts,
  not authentication settings. A connected host tool owns its own credentials.
- The optional original-project backend must be selected explicitly. It is
  not loaded by auto, Harness or compatible-API operation.

No AK/SK, account keychain, cloud storage, refresh service or vendor SDK is
required for portable generation. An optional adapter may use caller-provided
credentials only within its explicitly selected service.

## Before sharing a modified Skill

Inspect `SKILL.md`, references, templates and all bundled runtime code. Check for
private-key blocks, API tokens, AK/SK, signed URLs and machine-specific paths.
Scan the final ZIP as well as its input directory. Do not assume that a Git
ignore rule prevents a ZIP builder from copying a private file.

The source project's builder uses an explicit file allowlist, rejects symlinks,
scans for known workspace credentials and runs Gitleaks before publishing the
archive. The archive contains hashes for reproducible verification in its
external package receipt. Build-time Gitleaks is not a runtime dependency.

An audit covers the files actually scanned. It does not establish that unrelated
workspaces, remote history, a host tool or every future provider reply is safe.
Token usage without provider counters remains unknown.
