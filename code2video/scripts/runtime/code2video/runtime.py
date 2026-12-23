"""Portable configuration, measured media and provider selection."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import subprocess
import tempfile
import uuid

from dotenv import dotenv_values
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

PROJECT_ROOT = Path(os.environ.get("CODE2VIDEO_WORKSPACE", os.getcwd())).resolve()
DEFAULT_IMAGE_MODEL = "dola-seedream-5-0-flash-26091"
DEFAULT_LLM_MODEL = "deepseek-v4-1-flash-261214"
DEFAULT_MODELARK_BASE = "https://ark.ap-southeast.bytepluses.com/api/v3"


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    capability: str
    project: str = "code2video"
    prompt: str = Field(default="", max_length=16000)
    asset: str | None = None
    asset_sha256: str | None = None
    client_request_key: str | None = None
    job_id: str | None = None
    options: dict = Field(default_factory=dict)


class Asset(BaseModel):
    id: str
    path: str
    sha256: str
    mime: str
    bytes: int
    measurements: dict = Field(default_factory=dict)


class Result(BaseModel):
    status: str
    capability: str
    job_id: str | None = None
    request_id: str | None = None
    model: str | None = None
    state: str | None = None
    usage: dict = Field(default_factory=dict)
    data: dict = Field(default_factory=dict)
    assets: list[Asset] = Field(default_factory=list)
    error: dict | None = None


def cache_directory(root):
    configured = os.environ.get("CODE2VIDEO_CACHE_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    key = hashlib.sha256(str(Path(root).resolve()).encode()).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / "code2video-cache" / key


@dataclass
class Settings:
    root: Path
    mode: str
    values: dict = field(repr=False)
    backend: str = "harness"

    def get(self, key, default=""):
        return str(self.values.get(key, default) or "").strip()

    @property
    def local(self):
        return cache_directory(self.root)


def resolve_models(values):
    def first(*names, default=""):
        return next((str(values[name]).strip() for name in names if values.get(name)), default)
    return {
        "IMAGE_ENDPOINT": first("CODE2VIDEO_IMAGE_MODEL", "IMAGE_MODEL", "IMAGE_ENDPOINT",
                                default=DEFAULT_IMAGE_MODEL),
        "LLM_ENDPOINT": first("CODE2VIDEO_LLM_MODEL", "LLM_MODEL", "OPENAI_MODEL", "LLM_ENDPOINT",
                              "AGENT_ENDPOINT", default=DEFAULT_LLM_MODEL),
        "VLM_ENDPOINT": first("CODE2VIDEO_VISION_MODEL", "VISION_MODEL", "VLM_ENDPOINT",
                              default=first("CODE2VIDEO_LLM_MODEL", "LLM_MODEL", "OPENAI_MODEL",
                                            "LLM_ENDPOINT", "AGENT_ENDPOINT", default=DEFAULT_LLM_MODEL)),
        "CODE2VIDEO_REASONING_EFFORT": first("CODE2VIDEO_REASONING_EFFORT", "REASONING_EFFORT",
                                            default="high"),
    }


def load_settings(*, root=PROJECT_ROOT, mode="offline", overrides=None):
    root = Path(root).resolve()
    # Read only caller-selected process variables and this workspace's optional .env.
    allowed = {"CODE2VIDEO_BACKEND", "CODE2VIDEO_BASE_URL", "CODE2VIDEO_API_KEY",
               "CODE2VIDEO_IMAGE_BASE_URL", "CODE2VIDEO_IMAGE_API_KEY",
               "CODE2VIDEO_IMAGE_MODEL", "CODE2VIDEO_LLM_MODEL", "CODE2VIDEO_VISION_MODEL",
               "CODE2VIDEO_REASONING_EFFORT", "CODE2VIDEO_TTS_MODEL", "CODE2VIDEO_TTS_VOICE",
               "CODE2VIDEO_AUDIO_MODEL", "CODE2VIDEO_SEED_SPEECH_LANGUAGES", "AUDIO_ENDPOINT",
               "CODE2VIDEO_SPEECH_BASE_URL", "CODE2VIDEO_SPEECH_API_KEY",
               "CODE2VIDEO_SPEECH_PROTOCOL", "SPEECH_BASE_URL", "SPEECH_APIKEY", "SPEECH_APPID",
               "CODE2VIDEO_IMAGE_SIZE",
               "CODE2VIDEO_TIMEOUT", "CODE2VIDEO_MEDIA_WORKERS", "OPENAI_BASE_URL", "OPENAI_API_KEY", "OPENAI_MODEL",
               "IMAGE_MODEL", "LLM_MODEL", "VISION_MODEL", "REASONING_EFFORT",
               "IMAGE_ENDPOINT", "LLM_ENDPOINT", "VLM_ENDPOINT", "AGENT_ENDPOINT",
               "MODELARK_BASE_URL", "MODELARK_APIKEY", "SPEECH_TTS_RESOURCE_ID", "SPEECH_TTS_SPEAKER",
               "SPEECH_TTS_SAMPLE_RATE"}
    local = {k: v for k, v in dotenv_values(root / ".env", interpolate=False).items()
              if k in allowed and v is not None}
    process = {k: os.environ[k] for k in allowed if k in os.environ}
    values = {**local, **process}
    values.update(overrides or {})
    model_names = {"IMAGE_ENDPOINT": ("CODE2VIDEO_IMAGE_MODEL", "IMAGE_MODEL", "IMAGE_ENDPOINT"),
                   "LLM_ENDPOINT": ("CODE2VIDEO_LLM_MODEL", "LLM_MODEL", "OPENAI_MODEL",
                                    "LLM_ENDPOINT", "AGENT_ENDPOINT"),
                   "VLM_ENDPOINT": ("CODE2VIDEO_VISION_MODEL", "VISION_MODEL", "VLM_ENDPOINT"),
                   "CODE2VIDEO_REASONING_EFFORT": ("CODE2VIDEO_REASONING_EFFORT", "REASONING_EFFORT")}
    selected = resolve_models(values)
    for key, names in model_names.items():
        for tier in (overrides or {}, process, local):
            supplied = next((tier[name] for name in names if tier.get(name)), None)
            if supplied is not None:
                selected[key] = str(supplied).strip()
                break
    if not any(tier.get(name) for tier in (overrides or {}, process, local)
               for name in model_names["VLM_ENDPOINT"]):
        selected["VLM_ENDPOINT"] = DEFAULT_LLM_MODEL
    values.update(selected)
    values["CODE2VIDEO_AUDIO_MODEL"] = (values.get("CODE2VIDEO_AUDIO_MODEL") or
                                        values.get("AUDIO_ENDPOINT") or "seed-audio-1.5")
    values["AUDIO_ENDPOINT"] = values["CODE2VIDEO_AUDIO_MODEL"]
    if values["CODE2VIDEO_REASONING_EFFORT"] not in {"low", "medium", "high"}:
        raise ValueError("Reasoning effort must be low, medium or high.")
    values["TEXT_ENDPOINT"] = values["LLM_ENDPOINT"]
    protocol = values.get("CODE2VIDEO_SPEECH_PROTOCOL") or "auto"
    if protocol == "auto":
        protocol = "openai" if values.get("CODE2VIDEO_TTS_MODEL") else "seed-speech"
    if protocol not in {"seed-speech", "openai"}:
        raise ValueError("Speech protocol must be auto, seed-speech or openai.")
    values["CODE2VIDEO_SPEECH_PROTOCOL"] = protocol
    if not any(values.get(k) for k in ("CODE2VIDEO_BASE_URL","OPENAI_BASE_URL","MODELARK_BASE_URL")):
        # The default route is ModelArk. No key is ever borrowed for an
        # explicitly configured foreign URL.
        values["MODELARK_BASE_URL"] = DEFAULT_MODELARK_BASE
    backend = values.get("CODE2VIDEO_BACKEND", "auto")
    if backend == "auto":
        if (values.get("CODE2VIDEO_BASE_URL") or values.get("OPENAI_BASE_URL") or
                values.get("CODE2VIDEO_IMAGE_BASE_URL")):
            backend = "openai"
        elif values.get("MODELARK_BASE_URL"):
            # Installing an unrelated project must not change provider selection.
            backend = "openai"
        elif values.get("CODE2VIDEO_SPEECH_BASE_URL") or values.get("SPEECH_BASE_URL"):
            backend = "openai"
        else:
            backend = "harness"
    if backend == "openai":
        # Select a URL and its matching credential family together. Another
        # service's configured token is never a default for a new destination.
        for url_key, key_name in (("CODE2VIDEO_BASE_URL", "CODE2VIDEO_API_KEY"),
                                  ("OPENAI_BASE_URL", "OPENAI_API_KEY"),
                                  ("MODELARK_BASE_URL", "MODELARK_APIKEY")):
            if values.get(url_key):
                values["CODE2VIDEO_BASE_URL"] = values[url_key]
                values["CODE2VIDEO_API_KEY"] = values.get(key_name, "")
                break
    if backend not in {"harness", "openai", "byteplus"}:
        raise ValueError("CODE2VIDEO_BACKEND must be harness, openai, byteplus or auto.")
    if mode not in {"live", "offline"}:
        raise ValueError("Mode must be live or offline.")
    values["SPEECH_TTS_SPEAKER"] = (values.get("CODE2VIDEO_TTS_VOICE") or
                                    values.get("SPEECH_TTS_SPEAKER") or "zh_female_vv_uranus_bigtts")
    values["SPEECH_TTS_RESOURCE_ID"] = values.get("SPEECH_TTS_RESOURCE_ID") or "seed-tts-2.0"
    values.setdefault("SPEECH_TTS_SAMPLE_RATE", "24000")
    return Settings(root, mode, values, backend)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def measure(settings, path, kind):
    path = Path(path).resolve()
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError("Media is missing or empty.")
    if kind == "image":
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            image.load()
            measurements = {"width": image.width, "height": image.height, "format": image.format}
            mime = Image.MIME.get(image.format, "application/octet-stream")
    else:
        result = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                                 "-show_format", "-of", "json", str(path)],
                                capture_output=True, timeout=60, check=True)
        data = json.loads(result.stdout)
        streams = [s for s in data.get("streams", []) if s.get("codec_type") == kind]
        if not streams:
            raise RuntimeError("Expected media stream is missing.")
        stream = streams[0]
        duration = float(data.get("format", {}).get("duration") or stream.get("duration") or 0)
        if duration <= 0:
            raise RuntimeError("Media duration is invalid.")
        measurements = {"duration_seconds": duration, "codec": stream.get("codec_name")}
        if kind == "video":
            measurements.update(width=stream["width"], height=stream["height"],
                                frames=int(stream.get("nb_read_frames") or 0))
        else:
            rate = int(stream.get("sample_rate") or 0)
            if rate <= 0:
                raise RuntimeError("Audio sample rate is invalid.")
            measurements.update(sample_rate=rate, channels=stream.get("channels"),
                                samples=round(duration * rate))
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-f", "null", "-"],
                       capture_output=True, timeout=60, check=True)
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    name = str(path.relative_to(settings.root)) if path.is_relative_to(settings.root) else str(path)
    return Asset(id=uuid.uuid4().hex, path=name, sha256=digest(path), mime=mime,
                 bytes=path.stat().st_size, measurements=measurements)


def CommandService(settings):
    if settings.backend == "byteplus":
        try:
            from .adapters.byteplus import BytePlusAdapter
            return BytePlusAdapter(settings)
        except ImportError as error:
            raise RuntimeError("BytePlus compatibility needs the optional original project; "
                               "select harness or openai in a standalone installation.") from error
    from .adapters.portable import PortableService
    return PortableService(settings)


def provider_identity(service, kind):
    """Keep model, caller backend, base URL and thinking depth in cache identities."""
    settings = service.settings
    return {"model": settings.get({"image": "IMAGE_ENDPOINT", "text": "LLM_ENDPOINT",
                                 "vision": "VLM_ENDPOINT"}[kind]),
            "backend": getattr(settings, "backend", "byteplus"),
            "base_url": settings.get("CODE2VIDEO_IMAGE_BASE_URL") if kind == "image" else
                        settings.get("CODE2VIDEO_BASE_URL"),
            "fallback_base_url": settings.get("OPENAI_BASE_URL") or settings.get("MODELARK_BASE_URL"),
            "reasoning_effort": settings.get("CODE2VIDEO_REASONING_EFFORT")}
