"""Draft an optional task-specific board renderer with the caller's language model."""
from __future__ import annotations

import ast
import hashlib
import json

from .runtime import Command, provider_identity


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
    identity = {"version": 1, "prompt": prompt, "provider": provider_identity(cache.service, "text")}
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
    text = result.data["text"].strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    source.write_text(text + "\n")
    parsed = ast.parse(text)
    if not any(isinstance(node, ast.FunctionDef) and node.name == "draw_board"
               for node in parsed.body):
        raise ValueError("Draft must define draw_board; inspect the existing source before retrying.")
    evidence = {"source": str(source), "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "model": result.model, "request_id": result.request_id, "job_id": result.job_id,
                "reasoning_effort": cache.service.settings.get("CODE2VIDEO_REASONING_EFFORT"),
                "usage": result.usage, "executed": False, "cache_hit": False,
                "review": "Syntax checked only. Caller review and isolated execution are required."}
    receipt.write_text(json.dumps(evidence, indent=2))
    return evidence
