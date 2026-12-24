"""Host checks must block work before any provider side effects."""
import base64
import io
import json
from pathlib import Path
import secrets
import subprocess
import sys
import wave

import httpx
import pytest
from PIL import Image

from code2video import cli
from code2video.startup import preflight
from code2video.runtime import load_settings


def run_check(tmp_path, monkeypatch, capsys, *args, profile=None):
    monkeypatch.setattr(cli, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.delenv("CODE2VIDEO_CAPABILITIES_FILE", raising=False)
    extra = []
    if profile is not None:
        p = tmp_path / "host.json"
        p.write_text(json.dumps(profile))
        extra = ["--capabilities", str(p)]
    code = cli.main([*args, *extra])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_cold_python_can_explain_missing_dependencies(tmp_path):
    script = Path(__file__).resolve().parents[1] / "code2video/scripts/run.py"
    p = subprocess.run([sys.executable, "-S", str(script), "preflight", "--sound", "off"],
                       capture_output=True, cwd=tmp_path)
    assert p.returncode == 2
    assert "pydantic" in json.loads(p.stdout)["missing"]
    assert not list(tmp_path.iterdir())


def test_missing_tts_blocks_before_provider_or_output(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("code2video.runtime.CommandService", lambda *a: pytest.fail("started provider"))
    rc, _, err = run_check(tmp_path, monkeypatch, capsys, "generate", "--live", "--backend", "harness")
    assert rc == 2 and "tts" in json.loads(err)["missing"]
    assert not (tmp_path/"outputs").exists() and not (tmp_path/"cache").exists()


def test_host_policy_is_distinct_from_installed_tools(tmp_path, monkeypatch, capsys):
    code, out, _ = run_check(tmp_path, monkeypatch, capsys, "preflight", "--for", "compile",
        "--backend", "harness", profile={"backend":"harness", "install":"denied", "coding":"unavailable"})
    report = json.loads(out)
    assert code == 0 and report["status"] == "ready"
    assert set(report["installation"]["routes"].values()) == {"denied"}
    assert not report["services"]["coding"]["required"]


@pytest.mark.parametrize(("target","flags","feature"),[
    ("generate", ["--presentation","board","--sound","off"], "image"),
    ("draft-code", [], "coding"), ("validate", ["--sound","on"], "tts"),
])
def test_only_matching_harness_evidence_opens_live_gate(tmp_path, monkeypatch, capsys, target, flags, feature):
    args = ["preflight","--for",target,"--backend","harness","--live",*flags]
    rc, out, _ = run_check(tmp_path,monkeypatch,capsys,*args,profile={"backend":"openai", feature:"tested"})
    assert rc == 2 and feature in json.loads(out)["missing"]
    _, out, _ = run_check(tmp_path,monkeypatch,capsys,*args,profile={"backend":"harness", feature:"listed"})
    assert json.loads(out)["services"][feature]["callable"] and feature not in json.loads(out)["missing"]


def test_bad_profile_never_echoes_its_contents(tmp_path, monkeypatch, capsys):
    token = secrets.token_urlsafe(28)
    rc, out, err = run_check(tmp_path, monkeypatch, capsys, "generate", profile={"extra": token})
    assert rc == 2 and token not in out+err


def test_detected_manager_does_not_imply_ready(tmp_path, monkeypatch, capsys):
    original = preflight.command_available
    monkeypatch.setattr(preflight,"command_available",lambda name,*a: False if name=="ffmpeg" else original(name,*a))
    rc, out, _ = run_check(tmp_path,monkeypatch,capsys,"preflight","--sound","off","--backend","harness",
                           profile={"backend":"harness","install":"allowed"})
    assert rc == 2 and "ffmpeg" in json.loads(out)["missing"]


def test_configured_api_is_not_a_callable_tool_and_does_not_leak(tmp_path, monkeypatch, capsys):
    token = secrets.token_urlsafe(36)
    monkeypatch.setenv("CODE2VIDEO_BASE_URL", "https://private.invalid/v1")
    monkeypatch.setenv("CODE2VIDEO_API_KEY", token)
    rc, out, err = run_check(tmp_path,monkeypatch,capsys,"preflight","--for","draft-code","--live",
                              "--backend","openai",profile={"backend":"openai","coding":"listed"})
    assert rc == 2 and json.loads(out)["services"]["coding"]["configured"]
    assert token not in out+err and "private.invalid" not in out+err


def test_switching_base_does_not_forward_foreign_alias_key(tmp_path):
    s = load_settings(root=tmp_path, overrides={"CODE2VIDEO_BASE_URL":"https://new.invalid/v1",
        "CODE2VIDEO_API_KEY":"", "MODELARK_APIKEY":"fixture-legacy", "OPENAI_API_KEY":"fixture-other"})
    assert not s.get("CODE2VIDEO_API_KEY")


def test_opt_in_probe_validates_actual_response_formats(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CODE2VIDEO_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("CODE2VIDEO_TTS_MODEL", "test-voice-model")
    monkeypatch.setenv("CODE2VIDEO_API_KEY","fixture-key")
    png = io.BytesIO()
    Image.new("RGB", (24,24), "blue").save(png, format="PNG")
    wav = io.BytesIO()
    with wave.open(wav, "wb") as audio:
        audio.setparams((1, 2, 8000, 4000, "NONE", "NONE"))
        audio.writeframes((b"\x20\x20"*10 + b"\xc0\xde"*10)*200)
    calls = []
    def handle(request):
        endpoint = request.url.path.split("/")[-1]
        calls.append(endpoint)
        if endpoint == "completions":
            return httpx.Response(200,json={"choices":[{"message":{"content":"def triple(x): return x * 3"}}]})
        if endpoint == "generations":
            return httpx.Response(200,json={"data":[{"b64_json":base64.b64encode(png.getvalue()).decode()}]})
        return httpx.Response(200,content=wav.getvalue())
    client = httpx.Client
    monkeypatch.setattr(httpx,"Client",lambda **kwargs:client(transport=httpx.MockTransport(handle),**kwargs))
    rc, out, _ = run_check(tmp_path,monkeypatch,capsys,"verify-provider","--live","--backend","openai",
        "--check","coding","--check","image","--check","tts","--speech-provider","seed-speech")
    report=json.loads(out)
    assert rc == 0 and all(report[k]=="tested" for k in ("coding","image","tts"))
    assert len(report["binding"])==64
    assert sorted(calls)==sorted(["completions","generations","speech"])
    assert preflight.cached_profile(tmp_path) == report
    # A later command can reuse bound evidence, but changing models invalidates it.
    rc, out, _ = run_check(tmp_path,monkeypatch,capsys,"preflight","--for","draft-code",
                          "--live","--backend","openai")
    assert rc == 0 and json.loads(out)["services"]["coding"]["callable"]
    rc, out, _ = run_check(tmp_path,monkeypatch,capsys,"preflight","--for","draft-code",
                          "--live","--backend","openai","--llm-model","changed-model")
    assert rc == 2 and not json.loads(out)["services"]["coding"]["callable"]
