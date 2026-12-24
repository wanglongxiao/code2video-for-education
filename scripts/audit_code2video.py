"""Scan release files without displaying or copying workspace credentials."""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import quote
import zipfile

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", ".venv", ".local", ".pytest_cache", ".ruff_cache", ".screenshots",
        "__pycache__", "node_modules", "build", "dist"}
SUFFIXES = {".py", ".md", ".mjs", ".js", ".swift", ".toml", ".json", ".jsonl",
            ".yaml", ".yml", ".txt", ".sh", ".example", ".lock", ".html"}
SENSITIVE = re.compile(
    r"(?:API_?KEY|ACCESS_?KEY|SECRET|PASSWORD|PRIVATE_KEY|(?:^|_)(?:AK|SK|TOKEN)$)", re.I)
PRIVATE_KEY = re.compile(rb"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----")
PERSONAL_PATH = re.compile(rb"(?:/Users/[^/\s\"']+/|[A-Z]:\\Users\\[^\\\s\"']+\\)")


def workspace_credentials(root):
    """Read only the explicitly selected workspace file, never a global store."""
    values = dotenv_values(Path(root) / ".env", interpolate=False)
    return {key: str(value) for key, value in values.items()
            if SENSITIVE.search(key) and value and len(str(value)) >= 8}


def payload_findings(name, payload, credentials, *, portable=False):
    findings = []
    for key, value in credentials.items():
        encoded = value.encode()
        variants = {encoded, quote(value, safe="").encode(),
                    base64.b64encode(encoded), json.dumps(value)[1:-1].encode()}
        if any(variant in payload for variant in variants):
            findings.append({"path": name, "rule": "workspace-credential", "source_key": key})
    if PRIVATE_KEY.search(payload):
        findings.append({"path": name, "rule": "private-key"})
    if portable and (PERSONAL_PATH.search(payload) or b".trae-cn/" in payload):
        findings.append({"path": name, "rule": "machine-specific-path"})
    return findings


def source_files(root):
    root = Path(root).resolve()
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.endswith(".egg-info")
                         and not (Path(base) / d).is_symlink())
        for name in sorted(files):
            path = Path(base) / name
            if path.is_symlink() or name in {".env", ".envrc"}:
                continue
            if name.startswith(".env") and name != ".env.example":
                continue
            if path.suffix in SUFFIXES or name in {".gitignore", "LICENSE", "Makefile"}:
                yield path


def scan_payloads(payloads, credentials, *, portable=False, diagnostics=None):
    """Combine exact local-secret matching with Gitleaks' standard rules."""
    payloads = list(payloads)
    findings = []
    for name, data in payloads:
        findings.extend(payload_findings(name, data, credentials, portable=portable))
    scanner = shutil.which("gitleaks")
    if not scanner:
        raise RuntimeError("Install Gitleaks to verify the release before packaging.")
    with tempfile.TemporaryDirectory(prefix="code2video-secret-scan-") as folder:
        work = Path(folder)
        staging = work / "files"
        staging.mkdir()
        for name, data in payloads:
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unsafe audit path.")
            destination = staging / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        config = work / "scanner.toml"
        config.write_text("[extend]\nuseDefault = true\n")
        report = work / "gitleaks.json"
        log = work / "gitleaks.log"
        with log.open("wb") as stream:
            result = subprocess.run([
                scanner, "dir", str(staging), "--config", str(config),
                "--gitleaks-ignore-path", str(work / "no-ignore-file"),
                "--ignore-gitleaks-allow", "--redact=100", "--no-banner", "--no-color",
                "--report-format", "json", "--report-path", str(report),
            ], stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode not in {0, 1}:
            raise RuntimeError("Secret scanner failed; no package was approved.")
        if not report.is_file():
            raise RuntimeError("Missing secret scanner receipt; no package was approved.")
        detected = json.loads(report.read_text())
        if not isinstance(detected, list) or (result.returncode == 1 and not detected):
            raise RuntimeError("Invalid secret scanner receipt; no package was approved.")
        for finding in detected:
            file = Path(finding["File"])
            try:
                file = file.relative_to(staging)
            except ValueError:
                pass
            findings.append({"path": str(file), "rule": finding["RuleID"],
                             "line": finding["StartLine"]})
        if diagnostics:
            diagnostics = Path(diagnostics)
            diagnostics.mkdir(parents=True, exist_ok=True)
            shutil.copy2(log, diagnostics / "gitleaks.log")
    return {"status": "passed" if not findings else "blocked", "files_scanned": len(payloads),
            "bytes_scanned": sum(len(data) for _, data in payloads),
            "checks": ["gitleaks-default-rules", "workspace-credential-exact-and-encoded",
                       "private-key-blocks"] + (["portable-machine-paths"] if portable else []),
            "findings": findings, "secret_values_reported": False,
            "scope": "Current files only; no global credentials or repository history."}


def archive_payloads(path):
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            name = Path(info.filename)
            if name.is_absolute() or ".." in name.parts or (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Archive contains an unsafe path or symlink.")
            if name.name in {".env", ".envrc"} or any(p in SKIP for p in name.parts):
                raise ValueError("Archive contains local configuration or temporary files.")
            yield info.filename, archive.read(info)


def staged_payloads(root):
    """Scan the full Git index, never substituting unstaged working-tree bytes."""
    root = Path(root).resolve()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args])
    if Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip()).resolve() != root:
        raise ValueError("The audit root must be the actual Git repository root.")
    for record in git("ls-files", "--stage", "-z").split(b"\0"):
        if not record:
            continue
        metadata, raw_name = record.split(b"\t", 1)
        mode, digest, stage = metadata.decode().split()
        name = os.fsdecode(raw_name)
        path = Path(name)
        if stage != "0" or mode not in {"100644", "100755"}:
            raise ValueError(f"Unsupported staged entry: {name}")
        if (path.name in {".env", ".envrc"} or
                (path.name.startswith(".env.") and path.name != ".env.example") or
                any(part in SKIP for part in path.parts)):
            raise ValueError(f"Private or temporary file is staged: {name}")
        payload = git("cat-file", "blob", digest)
        yield name, payload
        if path.suffix == ".zip":
            for member, data in archive_payloads(io.BytesIO(payload)):
                yield f"{name}.contents/{member}", data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--archive", type=Path)
    scope.add_argument("--staged", action="store_true", help="Scan every file in the Git index, including ZIP contents.")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--diagnostics", type=Path)
    args = parser.parse_args()
    args.root = args.root.resolve()
    payloads = (staged_payloads(args.root) if args.staged else
                archive_payloads(args.archive) if args.archive else
                ((str(p.relative_to(args.root)), p.read_bytes()) for p in source_files(args.root)))
    result = scan_payloads(payloads, workspace_credentials(args.root),
                           portable=bool(args.archive), diagnostics=args.diagnostics)
    if args.staged:
        result["scope"] = "Full Git index and expanded staged ZIPs; no global credentials or history."
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
