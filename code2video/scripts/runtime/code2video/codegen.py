"""Draft an optional task-specific board renderer with the caller's language model."""
from __future__ import annotations

import ast
import hashlib
import json

from .prompting import code_fence
from .runtime import Command, provider_identity

ALLOWED_IMPORTS = {"__future__", "math", "PIL", "typing"}
FORBIDDEN_CALLS = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint"}
FORBIDDEN_ROOTS = {"os", "sys", "subprocess", "socket", "pathlib", "shutil", "requests", "httpx"}


def validate_generated_code(text):
    """Apply a conservative static contract before any human review or execution."""
    parsed = ast.parse(text)
    definitions = [node for node in parsed.body
                   if isinstance(node, ast.FunctionDef) and node.name == "draw_board"]
    if not definitions:
        raise ValueError("Draft must define draw_board; inspect the existing source before retrying.")
    arguments = definitions[0].args
    positional = [*arguments.posonlyargs, *arguments.args]
    if len(positional) != 3 or arguments.vararg or arguments.kwarg or arguments.kwonlyargs:
        raise ValueError("Draft draw_board must accept exactly three positional arguments.")
    for node in ast.walk(parsed):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                if root not in ALLOWED_IMPORTS:
                    raise ValueError(f"Draft uses an unreviewed import: {root}.")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".", 1)[0]
            if node.level or root not in ALLOWED_IMPORTS:
                raise ValueError(f"Draft uses an unreviewed import: {root or 'relative'}.")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_CALLS:
                raise ValueError(f"Draft calls a disallowed function: {node.func.id}.")
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            if node.value.id in FORBIDDEN_ROOTS:
                raise ValueError(f"Draft accesses a disallowed module: {node.value.id}.")
    return ["valid_python", "draw_board_entry", "three_positional_parameters",
            "imports_allowlisted", "no_dynamic_or_external_calls"]


def draft_code(lesson, cache):
    """Persist inspectable source; the host owns review, isolation and execution."""
    prompt = (
        "Write an English Python module for this teaching lesson. Return only Python source. "
        "Implement draw_board(draw, scene_index, progress), using Pillow ImageDraw on a "
        "1500 by 960 transparent board surface. progress ranges from zero to one. "
        "Animate the subject's actual process; do not make a slide show. Keep content inside "
        "x=70..1430, y=230..710. Use only math and Pillow; no files, network, subprocess, "
        "environment access or package installation. This code will be reviewed by the caller "
        "before isolated execution. Keep source concise. Lesson:\n" + lesson.model_dump_json())
    identity = {"version": 2, "prompt": prompt, "provider": provider_identity(cache.service, "text")}
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    directory = cache.directory.parent / "drafts"
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / f"{key}.py"
    receipt = source.with_suffix(".receipt.json")
    if source.exists() and receipt.exists():
        return {**json.loads(receipt.read_text()), "cache_hit": True}
    result = cache.service.execute(Command(capability="modelark.text", prompt=prompt,
                                          client_request_key=f"codegen-{key}"))
    if result.status != "passed" or not result.data.get("text"):
        raise RuntimeError(f"Code drafting failed; inspect original job {result.job_id}.")
    text = code_fence(result.data["text"])
    source.write_text(text + "\n")
    checks = validate_generated_code(text)
    evidence = {"source": str(source), "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "model": result.model, "request_id": result.request_id, "job_id": result.job_id,
                "reasoning_effort": cache.service.settings.get("CODE2VIDEO_REASONING_EFFORT"),
                "usage": result.usage, "executed": False, "cache_hit": False,
                "contract_checks": checks, "review_required": True,
                "review": "Static contract checks only. Caller review and isolated execution are required."}
    receipt.write_text(json.dumps(evidence, indent=2))
    return evidence
