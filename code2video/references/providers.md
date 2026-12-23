# Models and host-independent execution

The recommended Harness LLM is `deepseek-v4-1-flash-261214`, reasoning `high`.
Select it in the host unless the user chooses another model. The Skill cannot
discover or change every host's active model. Its own API model defaults are:

| Use | Flag | Environment | Default |
| --- | --- | --- | --- |
| Planning, translation, code drafts | `--llm-model` | `CODE2VIDEO_LLM_MODEL` | `deepseek-v4-1-flash-261214` |
| Vision | `--vision-model` | `CODE2VIDEO_VISION_MODEL` | `deepseek-v4-1-flash-261214` |
| Images | `--image-model` | `CODE2VIDEO_IMAGE_MODEL` | `dola-seedream-5-0-flash-26091` |
| Reasoning | `--reasoning-effort` | `CODE2VIDEO_REASONING_EFFORT` | `high` |
| Narration | `--audio-model` | `CODE2VIDEO_AUDIO_MODEL` | `seed-audio-1.5` |
| Transport | `--backend` | `CODE2VIDEO_BACKEND` | ModelArk-compatible HTTP |

Flags override process environment, workspace `.env`, then defaults. Existing
`LLM_ENDPOINT`, `VLM_ENDPOINT`, `IMAGE_ENDPOINT` and `AUDIO_ENDPOINT` are supported
explicit settings. A changed text-model setting does not implicitly change VLM.

## ModelArk setup and validation

Use `MODELARK_APIKEY` in the workspace environment. When no API URL is supplied,
the default is ModelArk's Southeast Asia API v3 host. A caller-supplied
`MODELARK_BASE_URL` selects another authorized regional endpoint. Other providers
use a matching `CODE2VIDEO_BASE_URL` / `CODE2VIDEO_API_KEY` pair; a foreign URL
never inherits the ModelArk token.

If no key is present, stop production and ask the user to run:

```bash
python3 "$SKILL_DIR/scripts/configure_modelark.py"
```

The prompt hides the key and stores it in the ignored workspace `.env` with
owner-only permissions. Keys are not arguments or chat messages. Next run:

```bash
code2video verify-provider --live --backend openai \
  --check coding --check vision --check image --check tts > capabilities.json
```

The four small probes are concurrent, measured and cached. Failed probes report
only safe diagnostics. Check credentials, model access and configuration; do
not change models silently or retry uncertain paid submissions. On success use
`--capabilities capabilities.json` with production. A profile's binding includes
the selected models, routes and key; editing any of these invalidates evidence.

**Deployment names:** the requested short image name maps to the catalog ID
`dola-seedream-5-0-flash-260915`; Seed Audio 1.5 maps to
`dola-seed-audio-1-5-261128`. These two mappings apply only to direct ModelArk
hosts and preserve the requested model family. Actual model IDs appear in
provider receipts. Caller model choices and harness requests are not rewritten.

Text/VLM uses `/chat/completions`, images use `/images/generations`, and Seed
Audio uses `/contents/generations`. The portable package needs no vendor SDK.
Successful outputs and usage receipts are reused; missing token counters remain
unknown. No fixed completion time is promised.

## Connected Harness tools

Use `--backend harness` explicitly when the host supplies tools instead of a
direct HTTP connection. The host supplies a capability profile using the
template. Each request contains protocol `code2video-harness-v1`, job ID,
capability, model, reasoning effort, prompt, input asset/hash, options and a
response-file path. Invoke the corresponding connected tool, then write:

```json
{
  "job_id": "original-request-hash",
  "status": "passed",
  "model": "actual-model",
  "request_id": "actual-request-id",
  "usage": {},
  "data": {"text": "the generated JSON or text"},
  "assets": []
}
```

For media, put `{"path":"/path/to/asset","sha256":"actual-sha256"}` in `assets`;
omit text. Rerun the same command and original job. The runtime validates hashes
and fully decodes assets. `modelark.text`, `.vlm`, `.image`, `.audio` are protocol
aliases for connected capabilities, not a dependency on a particular harness.
