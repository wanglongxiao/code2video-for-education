"""Build a self-contained, credential-free Skill archive in the project root."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import tomllib
import zipfile

import yaml

if __package__:
    from .audit_code2video import SKIP, archive_payloads, scan_payloads, workspace_credentials
else:
    from audit_code2video import SKIP, archive_payloads, scan_payloads, workspace_credentials

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "code2video"


def validate(directory):
    text = (directory / "SKILL.md").read_text()
    _, frontmatter, body = text.split("---", 2)
    metadata = yaml.safe_load(frontmatter)
    if metadata["name"] != directory.name or not body.strip() or not re.fullmatch(
            r"[a-z0-9]+(?:-[a-z0-9]+)*", metadata["name"]):
        raise ValueError("Invalid Skill name or body.")
    description = metadata.get("description", "")
    if not description or any(s in description for s in (": ", "<", ">", "TODO")):
        raise ValueError("Invalid Skill description.")
    if any(re.search(rf"^{key}:\s*['\"]", frontmatter, re.M) for key in ("name", "description")):
        raise ValueError("Skill metadata must use plain YAML scalars.")
    for document in [directory / "SKILL.md", *(directory / "references").glob("*.md")]:
        for target in re.findall(r"\]\(([^)]+)\)", document.read_text()):
            if "://" not in target and not target.startswith("#"):
                destination = (document.parent / target.split("#")[0]).resolve()
                if not destination.is_relative_to(directory.resolve()) or not destination.exists():
                    raise ValueError(f"Missing local reference: {document.name}: {target}")


def release_files(directory):
    templates = {"host-capabilities.json", "input.json", "lesson.json", "spatial-lesson.json",
                 "diagram.json", "options.json", "provider.env.example"}
    for base, dirs, files in os.walk(directory, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.endswith(".egg-info"))
        for name in dirs + files:
            path = Path(base) / name
            if path.is_symlink():
                raise ValueError("Archive must not contain a symlink.")
        for name in sorted(files):
            path = Path(base) / name
            if name in {".env", ".envrc"}:
                raise ValueError("Archive input contains a local credential file.")
            parts = path.relative_to(directory).parts
            if (parts in {("SKILL.md",), ("pyproject.toml",), ("scripts", "run.py"),
                          ("scripts", "setup_spatial.py"), ("scripts","configure_modelark.py")} or
                (parts[:-1] == ("assets", "templates") and name in templates) or
                (parts[:-1] == ("references",) and path.suffix == ".md") or
                parts == ("scripts","runtime","code2video","locales.json") or
                (parts[:3] == ("scripts", "runtime", "code2video")
                 and path.suffix in {".py", ".mjs"})):
                yield path


def build_archive(directory, archive, credentials):
    directory, archive = Path(directory), Path(archive)
    files = sorted(release_files(directory))
    validate(directory)
    payloads = [(f"code2video/{path.relative_to(directory).as_posix()}", path.read_bytes())
                for path in files]
    security = scan_payloads(payloads, credentials, portable=True)
    if security["status"] != "passed":
        raise ValueError("Archive credential or portability scan failed: " +
                         json.dumps(security["findings"]))
    manifest = {}
    with tempfile.TemporaryDirectory(prefix="code2video-package-") as temporary:
        target = Path(temporary) / archive.name
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as package:
            for name, payload in payloads:
                entry = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                entry.compress_type = zipfile.ZIP_DEFLATED
                package.writestr(entry, payload)
                manifest[name] = hashlib.sha256(payload).hexdigest()
        extracted = list(archive_payloads(target))
        if {name: hashlib.sha256(data).hexdigest() for name, data in extracted} != manifest:
            raise ValueError("Archive member hashes do not match the source.")
        security = scan_payloads(extracted, credentials, portable=True)
        if security["status"] != "passed":
            raise ValueError("Final archive credential scan failed.")
        archive.parent.mkdir(parents=True, exist_ok=True)
        # The old release stays intact until all validation has succeeded.
        # os.replace is atomic; use a sibling stage across filesystem boundaries.
        sibling = archive.with_suffix(".zip.tmp")
        try:
            sibling.write_bytes(target.read_bytes())
            sibling.replace(archive)
        finally:
            sibling.unlink(missing_ok=True)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    version = tomllib.loads((directory / "pyproject.toml").read_text())["project"]["version"]
    receipt = {"archive": archive.name, "version": version, "bytes": archive.stat().st_size,
               "sha256": digest, "files": manifest,
               "entry_point": "code2video/SKILL.md",
               "runtime": "code2video/scripts/runtime/code2video",
               "reproducible_archive": True,
               "required_vendor_sdk": False, "required_ide": False,
               "security": security}
    return receipt


def main():
    receipt = build_archive(SKILL, ROOT / "code2video.zip", workspace_credentials(ROOT))
    (ROOT / "code2video-package.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps({**{k: receipt[k] for k in ("archive", "version", "bytes", "sha256")},
                      "files": len(receipt["files"]),
                      "credential_scan": receipt["security"]["status"]}, indent=2))


if __name__ == "__main__":
    main()
