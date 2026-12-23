"""Harness, native speech and compatible API requests with durable receipts."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import threading
import time
import uuid

import httpx

from ..runtime import Asset, Command, Result, digest, measure


class RateLimitRejected(RuntimeError):
    """The server explicitly rejected the submission without accepting a job."""


class PortableService:
    def __init__(self, settings):
        self.settings = settings
        self.run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8]
        self.directory = settings.local / "code2video" / "jobs"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.jobs = self.directory
        self.lock = threading.Lock()
        self.gates = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def model(self, capability):
        if capability == "speech.tts":
            return self.settings.get("CODE2VIDEO_TTS_MODEL") or "seed-speech"
        selected = self.settings.get("IMAGE_ENDPOINT" if capability == "modelark.image" else
                                 "VLM_ENDPOINT" if capability == "modelark.vlm" else
                                 "CODE2VIDEO_AUDIO_MODEL" if capability == "modelark.audio" else
                                 "LLM_ENDPOINT")
        from urllib.parse import urlparse
        base=(self.settings.get("CODE2VIDEO_IMAGE_BASE_URL") if capability=="modelark.image" else "") or self.settings.get("CODE2VIDEO_BASE_URL")
        if self.settings.backend=="openai" and (urlparse(base).hostname or "").endswith(".bytepluses.com"):
            selected={"dola-seedream-5-0-flash-26091":"dola-seedream-5-0-flash-260915",
                      "seed-audio-1.5":"dola-seed-audio-1-5-261128"}.get(selected,selected)
        return selected

    def execute(self, command):
        command = Command.model_validate(command)
        fingerprint = {**command.model_dump(), "backend": self.settings.backend,
                       "model": self.model(command.capability),
                       "base_url": self.settings.get("CODE2VIDEO_BASE_URL") or
                                   self.settings.get("OPENAI_BASE_URL"),
                       "image_base_url": self.settings.get("CODE2VIDEO_IMAGE_BASE_URL"),
                       "speech_base_url": self.settings.get("CODE2VIDEO_SPEECH_BASE_URL"),
                       "reasoning_effort": self.settings.get("CODE2VIDEO_REASONING_EFFORT")}
        if command.capability == "speech.tts":
            fingerprint.update(
                speech_base_url=self.settings.get("CODE2VIDEO_SPEECH_BASE_URL") or
                                self.settings.get("SPEECH_BASE_URL"),
                speech_protocol=self.settings.get("CODE2VIDEO_SPEECH_PROTOCOL"),
                speech_voice=self.settings.get("SPEECH_TTS_SPEAKER"),
                speech_resource=self.settings.get("SPEECH_TTS_RESOURCE_ID"),
                speech_sample_rate=self.settings.get("SPEECH_TTS_SAMPLE_RATE"))
        key = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode()).hexdigest()
        with self.lock:
            gate = self.gates.setdefault(key, threading.Lock())
        with gate:
            return self._execute(command, key)

    def _execute(self, command, key):
        record = self.directory / f"{key}.result.json"
        intent = self.directory / f"{key}.intent.json"
        if record.exists():
            return Result.model_validate_json(record.read_text())
        if self.settings.mode != "live":
            return Result(status="not_run", capability=command.capability, state="offline")
        if command.capability == "job.retry-download":
            raise RuntimeError("Restore the verified original asset; this adapter does not resubmit it.")
        if command.asset:
            path = Path(command.asset)
            path = path if path.is_absolute() else self.settings.root / path
            if not path.is_file() or digest(path) != command.asset_sha256:
                raise ValueError("Input asset is missing or its SHA-256 changed.")
        if self.settings.backend == "harness":
            return self.harness(command, key, record)
        previous=json.loads(intent.read_text()) if intent.exists() else {}
        if previous and previous.get("state")!="rate_limit_rejected":
            raise RuntimeError(f"Original submission {key} is uncertain or failed. "
                               f"Inspect {intent}; no duplicate POST was sent.")
        self.write(intent, {"state": "submitting", "job_id": key,
                            "capability": command.capability, "model": self.model(command.capability)})
        try:
            result = self.openai(command, key)
        except RateLimitRejected:
            self.write(intent, {"state":"rate_limit_rejected","job_id":key,
                                "capability":command.capability,"http_status":429})
            raise
        except Exception as error:
            self.write(intent, {"state": "submission_unknown_or_failed", "job_id": key,
                                "capability": command.capability,
                                "request_id": getattr(error, "request_id", None),
                                "error_type": type(error).__name__})
            if isinstance(error, httpx.HTTPError):
                # HTTP exceptions can contain signed media URLs or authorization
                # details supplied by a transport. Keep only safe diagnostics.
                raise RuntimeError(f"Provider transport failed ({type(error).__name__}); "
                                   f"original job {key}.") from None
            raise
        self.write(record, result.model_dump(mode="json"))
        return result

    @staticmethod
    def write(path, payload):
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload, indent=2))
        temporary.replace(path)

    def harness(self, command, key, record):
        request = self.directory / f"{key}.request.json"
        response = self.directory / f"{key}.response.json"
        if not request.exists():
            self.write(request, {"protocol": "code2video-harness-v1", "job_id": key,
                "capability": command.capability, "model": self.model(command.capability),
                "reasoning_effort": self.settings.get("CODE2VIDEO_REASONING_EFFORT"),
                "prompt": command.prompt, "asset": command.asset,
                "asset_sha256": command.asset_sha256, "options": command.options,
                "workspace": str(self.settings.root), "response_file": str(response)})
        if not response.exists():
            raise RuntimeError(f"Harness request ready: {request}. Invoke the caller's connected "
                               "tool, write the response_file, then rerun this exact command.")
        supplied = json.loads(response.read_text())
        if supplied.get("job_id") != key or supplied.get("status") != "passed":
            raise ValueError("Harness response must match the original job and report passed.")
        assets = []
        for asset in supplied.get("assets", []):
            path = Path(asset["path"])
            path = path if path.is_absolute() else self.settings.root / path
            if not path.is_file() or digest(path) != asset.get("sha256"):
                raise ValueError("Harness output asset is missing or its SHA-256 changed.")
            kind = "image" if command.capability == "modelark.image" else "audio"
            assets.append(measure(self.settings, path, kind))
        result = Result(status="passed", capability=command.capability, job_id=key,
                        model=supplied.get("model", self.model(command.capability)),
                        request_id=supplied.get("request_id"), usage=supplied.get("usage") or {},
                        data=supplied.get("data") or {}, assets=assets)
        if command.capability in {"modelark.image", "speech.tts", "modelark.audio"} and not assets:
            raise ValueError("Harness media response requires a measured asset.")
        if command.capability in {"modelark.text", "modelark.vlm"} and not result.data.get("text"):
            raise ValueError("Harness text response requires data.text.")
        self.write(record, result.model_dump(mode="json"))
        return result

    def openai(self, command, key):
        if (command.capability == "speech.tts" and
                self.settings.get("CODE2VIDEO_SPEECH_PROTOCOL") == "seed-speech"):
            from .seed_speech import synthesize
            return synthesize(self.settings, command, key, self.directory)
        image = command.capability == "modelark.image"
        speech = command.capability == "speech.tts"
        dedicated = (self.settings.get("CODE2VIDEO_IMAGE_BASE_URL") if image else
                     self.settings.get("CODE2VIDEO_SPEECH_BASE_URL") if speech else "")
        base = dedicated or self.settings.get("CODE2VIDEO_BASE_URL") or self.settings.get("OPENAI_BASE_URL")
        token = (self.settings.get("CODE2VIDEO_IMAGE_API_KEY" if image else "CODE2VIDEO_SPEECH_API_KEY")
                 if dedicated else self.settings.get("CODE2VIDEO_API_KEY"))
        if not base.startswith(("https://", "http://")):
            raise ValueError("Configure a caller-owned OpenAI-compatible base URL.")
        model = self.model(command.capability)
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        timeout = float(self.settings.get("CODE2VIDEO_TIMEOUT", "180"))
        assets = []
        with httpx.Client(timeout=timeout, headers=headers) as client:
            if command.capability in {"modelark.text", "modelark.vlm"}:
                content = command.prompt
                if command.asset:
                    path = Path(command.asset)
                    path = path if path.is_absolute() else self.settings.root / path
                    encoded = base64.b64encode(path.read_bytes()).decode()
                    content = [{"type": "text", "text": command.prompt},
                               {"type": "image_url", "image_url": {
                                   "url": "data:image/png;base64," + encoded}}]
                body = {"model": model, "messages": [{"role": "user", "content": content}],
                        "reasoning_effort": self.settings.get("CODE2VIDEO_REASONING_EFFORT", "high")}
                endpoint = "/chat/completions"
            elif image:
                body = {"model": model, "prompt": command.prompt, "n": 1,
                        "size": self.settings.get("CODE2VIDEO_IMAGE_SIZE") or
                                command.options.get("size", "1024x1024")}
                endpoint = "/images/generations"
            elif command.capability == "speech.tts":
                if not self.settings.get("CODE2VIDEO_TTS_MODEL"):
                    raise ValueError("Direct API speech requires an explicit compatible TTS model; "
                                     "select seed-speech for native Seed Speech.")
                body = {"model": model, "input": command.prompt,
                        "voice": command.options.get("speaker") or self.settings.get("CODE2VIDEO_TTS_VOICE") or
                                 self.settings.get("SPEECH_TTS_SPEAKER", "alloy"),
                        "response_format": "wav"}
                endpoint = "/audio/speech"
            elif command.capability == "modelark.audio":
                # Seed Audio uses the content-generation protocol, not OpenAI TTS.
                body = {"model": model, "content": [{"type": "text", "text": command.prompt}],
                        "output_format": "wav", "audio_config": {"sample_rate": 24000,
                        "speech_rate": 0}, "watermark": False}
                endpoint = "/contents/generations"
            else:
                raise ValueError("Unsupported portable capability.")
            for attempt in range(3):
                response = client.post(base.rstrip("/") + endpoint, json=body)
                if response.status_code!=429:break
                if attempt==2:raise RateLimitRejected(f"Provider rate limit; original rejected job {key}.")
                try:delay=float(response.headers.get("retry-after",2**(attempt+1)))
                except ValueError:delay=2**(attempt+1)
                if delay>20:raise RateLimitRejected(f"Provider rate limit; retry later with original job {key}.")
                time.sleep(max(.5,delay))
            if response.status_code >= 400:
                raise RuntimeError(f"Provider HTTP {response.status_code}; original job {key}.")
            request_id = response.headers.get("x-request-id")
            if command.capability == "speech.tts":
                path = self.directory / f"{key}.wav"
                path.write_bytes(response.content)
                assets = [measure(self.settings, path, "audio")]
                data, usage = {}, {}
            else:
                raw = response.json()
                usage = raw.get("usage") or {}
                request_id = request_id or raw.get("request_id")
                if image or command.capability == "modelark.audio":
                    if image:
                        items = raw.get("data") or []
                    else:
                        content = raw.get("content") or {}
                        items = content.get("audios") or ([{"url": content["audio_url"]}]
                            if isinstance(content.get("audio_url"), str) else [])
                    if len(items) != 1:
                        raise RuntimeError("Expected one complete generated media asset.")
                    item = items[0]
                    if item.get("b64_json"):
                        content = base64.b64decode(item["b64_json"], validate=True)
                    elif item.get("url"):
                        # Signed media reads must not inherit the provider's authorization.
                        with httpx.Client(timeout=timeout, follow_redirects=True) as downloader:
                            downloaded = downloader.get(item["url"])
                            downloaded.raise_for_status()
                            content = downloaded.content
                    else:
                        raise RuntimeError("Provider returned no generated image.")
                    path = self.directory / f"{key}{'.png' if image else '.wav'}"
                    path.write_bytes(content)
                    assets = [measure(self.settings, path, "image" if image else "audio")]
                    data = {}
                else:
                    choices = raw.get("choices") or []
                    if not choices or not isinstance(choices[0].get("message", {}).get("content"), str):
                        raise RuntimeError("Provider returned no text content.")
                    data = {"text": choices[0]["message"]["content"]}
        return Result(status="passed", capability=command.capability, job_id=key, model=model,
                      request_id=request_id, usage=usage, assets=assets, data=data)
