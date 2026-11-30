"""Load run folders and label files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from eval.errors import EvalError


def load_json(path: Path) -> Any:
    return json.loads(path.read_text())


def load_planted(labels_dir: Path) -> dict[str, Any]:
    path = labels_dir / "planted.json"
    if not path.is_file():
        raise EvalError(f"planted.json not found in {labels_dir}")
    return load_json(path)


def load_known_rejections(labels_dir: Path) -> list[dict[str, Any]]:
    path = labels_dir / "known_rejections.json"
    if not path.is_file():
        raise EvalError(f"known_rejections.json not found in {labels_dir}")
    return load_json(path)


def load_run_findings(run_dir: Path) -> list[dict[str, Any]]:
    """Load all screen JSON files from one run_* folder."""
    findings: list[dict[str, Any]] = []
    for path in sorted(run_dir.glob("s*.json")):
        data = load_json(path)
        screen = data.get("screen") or path.stem
        for fin in data.get("findings") or []:
            row = dict(fin)
            row["_screen"] = screen
            findings.append(row)
    return findings


def list_run_dirs(prompt_dir: Path) -> list[Path]:
    """Return run_* dirs sorted by run number."""
    runs = [p for p in prompt_dir.iterdir() if p.is_dir() and p.name.startswith("run_")]
    return sorted(runs, key=lambda p: int(p.name.split("_", 1)[1]))


def require_prompt_dir(path: Path) -> list[Path]:
    """
    Validate a current/candidate folder has run_* dirs with screen JSON.

    Raises EvalError with a short message (no traceback at the CLI).
    """
    if not path.exists():
        raise EvalError(f"path not found: {path}")
    if not path.is_dir():
        raise EvalError(f"not a directory: {path}")
    runs = list_run_dirs(path)
    if not runs:
        raise EvalError(f"no runs found in {path}")
    for run in runs:
        if not any(run.glob("s*.json")):
            raise EvalError(f"no screen files in {run}")
    return runs


def require_labels_dir(path: Path) -> Path:
    if not path.exists():
        raise EvalError(f"path not found: {path}")
    if not path.is_dir():
        raise EvalError(f"not a directory: {path}")
    return path
