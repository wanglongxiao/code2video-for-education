"""Release boundaries must not carry credentials or depend on the host project."""
import importlib.util
import secrets

import httpx
import pytest

from code2video.adapters.portable import PortableService
from code2video.runtime import Command, load_settings


def test_auto_provider_never_selects_an_installed_vendor_project(monkeypatch, tmp_path):
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: object())
    settings = load_settings(root=tmp_path, overrides={
        "CODE2VIDEO_BACKEND": "auto", "MODELARK_BASE_URL": "https://api.example.invalid/v1"})
    assert settings.backend == "openai"


def test_transport_error_cannot_expose_a_signed_url(monkeypatch, tmp_path):
    token = secrets.token_urlsafe(32)
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path / "cache"))
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BACKEND": "openai", "CODE2VIDEO_BASE_URL": "https://api.example.invalid/v1"})
    original = httpx.Client
    def fail(request):
        raise httpx.ReadTimeout("Download failed: https://media.example.invalid/file?token=" + token)
    monkeypatch.setattr("code2video.adapters.portable.httpx.Client",
                        lambda **kw: original(transport=httpx.MockTransport(fail), **kw))
    with pytest.raises(RuntimeError, match="Provider transport failed") as error:
        PortableService(settings).execute(Command(capability="modelark.text", prompt="A lesson"))
    assert token not in str(error.value)
    assert error.value.__suppress_context__
    assert all(token not in p.read_text() for p in (tmp_path / "cache").rglob("*.json"))


def miniature_skill(tmp_path):
    skill = tmp_path / "code2video"
    skill.mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: code2video\n"
        "description: Make teaching videos. Use for a lesson. Do not use for editing footage.\n"
        "---\nRun the teaching workflow.\n")
    (skill / "pyproject.toml").write_text('[project]\nname = "code2video-skill"\nversion = "0.5.1"\n')
    return skill


def test_archive_rejects_known_credential_before_publication(tmp_path):
    from scripts.package_code2video import build_archive
    skill = miniature_skill(tmp_path)
    token = secrets.token_urlsafe(32)
    (skill / "SKILL.md").write_text((skill / "SKILL.md").read_text() + "\n" + token)
    target = tmp_path / "blocked.zip"
    with pytest.raises(ValueError, match="credential"):
        build_archive(skill, target, {"CODE2VIDEO_API_KEY": token})
    assert not target.exists()


def test_archive_rejects_symlinked_credentials(tmp_path):
    from scripts.package_code2video import build_archive
    skill = miniature_skill(tmp_path)
    scripts = skill / "scripts"
    scripts.mkdir()
    external = tmp_path / "private.py"
    external.write_text("Private content")
    (scripts / "shared.py").symlink_to(external)
    with pytest.raises(ValueError, match="symlink"):
        build_archive(skill, tmp_path / "blocked.zip", {})


def test_archive_is_reproducible_and_excludes_compiled_cache(tmp_path):
    from scripts.package_code2video import build_archive
    skill = miniature_skill(tmp_path)
    compiled = skill / "scripts/__pycache__"
    compiled.mkdir(parents=True)
    (compiled / "old.pyc").write_bytes(b"obsolete")
    first = build_archive(skill, tmp_path / "one.zip", {})
    second = build_archive(skill, tmp_path / "two.zip", {})
    assert first["sha256"] == second["sha256"]
    assert len(first["files"]) == 2
    assert first["security"]["status"] == "passed"


def test_staged_audit_reads_index_instead_of_working_tree(tmp_path):
    import subprocess
    from scripts.audit_code2video import staged_payloads
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    source = tmp_path / "SKILL.md"
    source.write_text("staged version")
    subprocess.run(["git", "-C", str(tmp_path), "add", "SKILL.md"], check=True)
    source.write_text("later working copy")
    assert list(staged_payloads(tmp_path)) == [("SKILL.md", b"staged version")]


def test_staged_audit_rejects_environment_files(tmp_path):
    import subprocess
    from scripts.audit_code2video import staged_payloads
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".env").write_text("EXAMPLE=fixture")
    subprocess.run(["git", "-C", str(tmp_path), "add", ".env"], check=True)
    with pytest.raises(ValueError, match="Private or temporary"):
        list(staged_payloads(tmp_path))
