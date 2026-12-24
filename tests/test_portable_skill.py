"""Caller model precedence and vendor-independent provider protocol checks."""
import base64
import io
import json
from pathlib import Path

import httpx
from PIL import Image
import pytest

from code2video.runtime import Command, load_settings
from code2video.adapters.portable import PortableService


def isolated(monkeypatch, tmp_path):
    for key in list(__import__("os").environ):
        if key.startswith(("CODE2VIDEO_", "OPENAI_")) or key in {
            "LLM_MODEL", "IMAGE_MODEL", "VISION_MODEL", "IMAGE_ENDPOINT", "LLM_ENDPOINT",
            "VLM_ENDPOINT", "AGENT_ENDPOINT", "REASONING_EFFORT", "MODELARK_BASE_URL"}:
            monkeypatch.delenv(key)
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path / "cache"))


def test_default_models_and_reasoning_without_client_configuration(monkeypatch, tmp_path):
    isolated(monkeypatch, tmp_path)
    settings = load_settings(root=tmp_path)
    assert settings.backend == "openai"
    assert settings.get("IMAGE_ENDPOINT") == "dola-seedream-5-0-flash-26091"
    assert settings.get("LLM_ENDPOINT") == "deepseek-v4-1-flash-261214"
    assert settings.get("CODE2VIDEO_REASONING_EFFORT") == "high"


def test_flags_then_process_then_workspace_model_precedence(monkeypatch, tmp_path):
    isolated(monkeypatch, tmp_path)
    (tmp_path / ".env").write_text("CODE2VIDEO_LLM_MODEL=workspace-model\nIMAGE_MODEL=workspace-image\n")
    monkeypatch.setenv("OPENAI_MODEL", "caller-model")
    monkeypatch.setenv("IMAGE_MODEL", "caller-image")
    settings = load_settings(root=tmp_path)
    assert settings.get("LLM_ENDPOINT") == "caller-model"
    assert settings.get("VLM_ENDPOINT") == "deepseek-v4-1-flash-261214"
    assert settings.get("IMAGE_ENDPOINT") == "caller-image"
    settings = load_settings(root=tmp_path, overrides={"CODE2VIDEO_LLM_MODEL": "flag-model"})
    assert settings.get("LLM_ENDPOINT") == "flag-model"
    assert settings.get("VLM_ENDPOINT") == "deepseek-v4-1-flash-261214"


def test_harness_job_can_resume_without_any_vendor_library(monkeypatch, tmp_path):
    isolated(monkeypatch, tmp_path)
    service = PortableService(load_settings(root=tmp_path, mode="live",overrides={"CODE2VIDEO_BACKEND":"harness"}))
    command = Command(capability="modelark.text", prompt="Teach a concept", client_request_key="same")
    with pytest.raises(RuntimeError, match="Harness request ready"):
        service.execute(command)
    requests = list(service.directory.glob("*.request.json"))
    assert len(requests) == 1
    request = json.loads(requests[0].read_text())
    assert request["model"] == "deepseek-v4-1-flash-261214" and request["reasoning_effort"] == "high"
    Path(request["response_file"]).write_text(json.dumps({
        "job_id": request["job_id"], "status": "passed", "data": {"text": "A real host reply"},
        "usage": {"total_tokens": 123}}))
    first, second = service.execute(command), service.execute(command)
    assert first.data["text"] == second.data["text"] == "A real host reply"
    assert len(list(service.directory.glob("*.request.json"))) == 1


def test_openai_wire_uses_selected_model_and_high_reasoning(monkeypatch, tmp_path):
    isolated(monkeypatch, tmp_path)
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BASE_URL": "https://fixture.invalid/v1",
        "CODE2VIDEO_LLM_MODEL": "caller-model"})
    original = httpx.Client
    calls = []
    def handle(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Lesson"}}],
                                        "usage": {"total_tokens": 20}})
    monkeypatch.setattr("code2video.adapters.portable.httpx.Client",
                        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs))
    service = PortableService(settings)
    command = Command(capability="modelark.text", prompt="Explain", client_request_key="original")
    assert service.execute(command).data["text"] == "Lesson"
    service.execute(command)
    assert len(calls) == 1 and calls[0]["model"] == "caller-model"
    assert calls[0]["reasoning_effort"] == "high"


def test_uncertain_openai_submission_never_posts_twice(monkeypatch, tmp_path):
    isolated(monkeypatch, tmp_path)
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BASE_URL": "https://fixture.invalid/v1"})
    original = httpx.Client
    calls = []
    def handle(request):
        calls.append(request)
        raise httpx.ReadTimeout("fixture")
    monkeypatch.setattr("code2video.adapters.portable.httpx.Client",
                        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs))
    service = PortableService(settings)
    command = Command(capability="modelark.text", prompt="Explain")
    with pytest.raises(RuntimeError, match="Provider transport failed"):
        service.execute(command)
    with pytest.raises(RuntimeError, match="no duplicate"):
        service.execute(command)
    assert len(calls) == 1


def test_image_requests_use_the_client_model_and_run_concurrently(monkeypatch, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    import threading
    isolated(monkeypatch, tmp_path)
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BASE_URL": "https://fixture.invalid/v1",
        "CODE2VIDEO_IMAGE_MODEL": "caller-image-model"})
    buffer = io.BytesIO()
    Image.new("RGB", (32, 24), "white").save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode()
    original, gate, calls = httpx.Client, threading.Barrier(2), []
    def handle(request):
        calls.append(json.loads(request.content))
        gate.wait(timeout=5)
        return httpx.Response(200, json={"data": [{"b64_json": encoded}]})
    monkeypatch.setattr("code2video.adapters.portable.httpx.Client",
                        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs))
    service = PortableService(settings)
    with ThreadPoolExecutor(max_workers=2) as workers:
        futures = [workers.submit(service.execute, Command(
            capability="modelark.image", prompt=shot, options={"size": "1024x1024"}))
            for shot in ("classroom", "desk")]
        replies = [future.result() for future in futures]
    assert len(calls) == 2 and all(call["model"] == "caller-image-model" for call in calls)
    assert all(reply.assets[0].measurements["width"] == 32 for reply in replies)


def test_standalone_modelark_url_uses_compatible_api_without_vendor_sdk(monkeypatch, tmp_path):
    isolated(monkeypatch, tmp_path)
    monkeypatch.setenv("MODELARK_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("MODELARK_APIKEY", "fixture-only-key")
    settings = load_settings(root=tmp_path)
    assert settings.backend == "openai"
    assert settings.get("CODE2VIDEO_BASE_URL") == "https://fixture.invalid/v1"
    assert settings.get("CODE2VIDEO_API_KEY") == "fixture-only-key"
