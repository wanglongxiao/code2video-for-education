# Caller-owned providers and models

Model precedence is command-line flags, caller process environment, workspace
`.env`, then fallback. Read only the selected caller configuration. Do not search
global credential stores, infer an account, or hardcode an API host.

Check [host capabilities](preflight.md) for the selected connection first.
Configure base URL and key as a matching pair in the same naming family.
Do not rely on a differently named service's key as an implicit fallback.

| Purpose | Flag | Environment | Fallback |
| --- | --- | --- | --- |
| Planning, translation, temporary code | `--llm-model` | `CODE2VIDEO_LLM_MODEL`, `LLM_MODEL`, `OPENAI_MODEL`, `LLM_ENDPOINT`, `AGENT_ENDPOINT` | `dola-seed-evolving` |
| Vision planning | `--vision-model` | `CODE2VIDEO_VISION_MODEL`, `VISION_MODEL`, `VLM_ENDPOINT` | selected language model |
| Images | `--image-model` | `CODE2VIDEO_IMAGE_MODEL`, `IMAGE_MODEL`, `IMAGE_ENDPOINT` | `dola-seedream-5-0-flash-26091` |
| Thinking depth | `--reasoning-effort` | `CODE2VIDEO_REASONING_EFFORT`, `REASONING_EFFORT` | `low` |
| Backend | `--backend` | `CODE2VIDEO_BACKEND` | automatic selection |
| Fallback narration | `--audio-model` | `CODE2VIDEO_AUDIO_MODEL`, `AUDIO_ENDPOINT` | `seed-audio-1.5` |

Within one tier, the variables listed first have precedence. The caller may
choose different text and image providers. Cache keys retain provider/model,
base URL, options and thinking depth. API keys are never written into requests,
receipts or the archive.

## Harness tools

Use `--backend harness` when the host has connected model/media tools rather
than a directly callable API. This is the automatic fallback when no API URL
is configured. The executor writes a request and stops with its exact path.
The assistant should read that file, invoke its available tool, write the
specified response file and rerun the same command. A request contains:

```json
{
  "protocol": "code2video-harness-v1",
  "job_id": "original-request-hash",
  "capability": "modelark.text",
  "model": "caller-selected-model",
  "reasoning_effort": "low",
  "prompt": "structured lesson request",
  "asset": null,
  "asset_sha256": null,
  "options": {},
  "workspace": "/caller/workspace",
  "response_file": "/temporary/cache/original-request-hash.response.json"
}
```

The capability names `modelark.text`, `modelark.vlm`, `modelark.image`,
`speech.tts` and `modelark.audio` are compatibility aliases for text, vision,
image, Seed Speech and model narration.
They do not require that vendor or SDK. Map them to the caller's equivalent
connected tools. Forward the chosen model and reasoning effort if supported.
Use the host's configured default when it has already selected a model;
make that selection explicit before creating requests.

Write a response with the matching job, original tool request ID and actual
usage when available. Text/vision replies use `data.text`; image/speech replies
use assets with paths and SHA-256 values:

```json
{
  "job_id": "original-request-hash",
  "status": "passed",
  "model": "actual-caller-model",
  "request_id": "actual-tool-request-id-or-null",
  "usage": {},
  "data": {"text": "JSON lesson response or translated scene text"},
  "assets": []
}
```

For media, `assets` is a list of `{"path": "/path/to/media", "sha256": "actual-hash"}`;
omit `data.text`. The executor measures and decodes each asset itself.
Missing models/tools, invalid source, failed speech or unknown usage remain
explicit failures/unknown values. Never substitute placeholder art or silence.
Requests for the small required shot set are produced concurrently. Keep each
job's response associated with its original key; do not recreate jobs to retry.

## OpenAI-compatible API

Set `CODE2VIDEO_BASE_URL` and `CODE2VIDEO_API_KEY`, or the caller's
`OPENAI_BASE_URL` and `OPENAI_API_KEY`. The base URL includes its API version,
for example `/v1`; endpoints append `/chat/completions`, `/images/generations`
and `/audio/speech`. No endpoint is bundled.
In a standalone installation, caller-supplied `MODELARK_BASE_URL` and
`MODELARK_APIKEY` can use this compatible transport without a vendor SDK.

For a separate image service, set `CODE2VIDEO_IMAGE_BASE_URL` and
`CODE2VIDEO_IMAGE_API_KEY`. `CODE2VIDEO_IMAGE_SIZE` can provide a size accepted
by that model. Inspect geometry/ratio and layout before rendering.
`CODE2VIDEO_TTS_MODEL` and `CODE2VIDEO_TTS_VOICE` explicitly select compatible
direct API speech. `CODE2VIDEO_SPEECH_BASE_URL` and `CODE2VIDEO_SPEECH_API_KEY`
can select a separate speech transport. Native Seed Speech uses the bundled
SDK-free streaming adapter when `CODE2VIDEO_SPEECH_PROTOCOL=seed-speech` (the
automatic default without `CODE2VIDEO_TTS_MODEL`). It accepts `SPEECH_BASE_URL`
and `SPEECH_APIKEY` aliases and requires separate speech credentials and URL.
See [speech](speech.md) for voice coverage and language routing. Seed Audio uses its own
`/contents/generations` wire contract; an arbitrary OpenAI API need not support it.
The protocol supports JSON text/vision replies, base64 or URL image replies,
and complete WAV speech. Thinking depth is sent as `reasoning_effort`.
A provider with another wire format should use the harness bridge or a new
adapter; no universal protocol compatibility is claimed.

`draft-code` uses the same selected language model and thinking depth as planning.
It returns source and usage receipts without executing the draft. The host's
already-running model remains controlled by the caller's terminal/Harness.

## Optional original-project adapter

`--backend byteplus` can reuse the original project's configured ModelArk,
Seed-Speech and private storage. It imports that adapter lazily only when selected.
This requires an explicit flag or `CODE2VIDEO_BACKEND=byteplus`; auto mode
never chooses it merely because another package is installed. A configured
`MODELARK_BASE_URL` uses the compatible HTTP transport in auto mode.
All original-project imports are isolated in `adapters/byteplus.py`; portable
Harness/API transports and native HTTP speech live alongside it, without
depending on that bridge.
The standalone package does not include or depend on the vendor SDK, storage
credentials, keychain records, cloud region or IDE. A standalone environment
without that optional project should use harness or OpenAI mode.

Transport failures report the exception type and original job key, omitting
raw response bodies and URLs. Preserve the job key when recovering a failed
request; see [credential handling](security.md).
