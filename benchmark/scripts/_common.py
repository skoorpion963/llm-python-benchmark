from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = ROOT / "benchmark"
TASKS = BENCHMARK / "tasks"
RUNS = ROOT / "runs"
TASK_PATTERN = re.compile(r"task_\d{2}")
BASELINE_PATHS = ("pyproject.toml", "README.md", "src", "tests", "docs")


def task_directory(task_id: str) -> Path:
    if TASK_PATTERN.fullmatch(task_id) is None:
        raise ValueError(f"invalid task id: {task_id!r}")
    path = TASKS / task_id
    if not path.is_dir():
        raise FileNotFoundError(f"unknown task: {task_id}")
    return path


def run_directory(task_id: str) -> Path:
    task_directory(task_id)
    return RUNS / task_id


def workspace_directory(task_id: str) -> Path:
    return run_directory(task_id) / "workspace"


def load_metadata(task_id: str) -> dict[str, Any]:
    with (task_directory(task_id) / "metadata.json").open(encoding="utf-8") as handle:
        result: object = json.load(handle)
    if not isinstance(result, dict):
        raise ValueError(f"metadata for {task_id} must be an object")
    return result


def copy_overlay(source: Path, destination: Path) -> None:
    if not source.exists():
        return
    for item in source.rglob("*"):
        if item.is_dir():
            continue
        relative = item.relative_to(source)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)


def file_manifest(root: Path) -> dict[str, str]:
    ignored_parts = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    result: dict[str, str] = {}
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root)
        if path.name == ".benchmark-workspace.json" or ignored_parts.intersection(relative.parts):
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        result[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def clean_directory(path: Path) -> None:
    resolved_runs = RUNS.resolve()
    resolved = path.resolve()
    if resolved == resolved_runs or not resolved.is_relative_to(resolved_runs):
        raise ValueError(f"refusing to remove path outside runs: {path}")
    if path.exists():
        shutil.rmtree(path)


def benchmark_commit() -> str | None:
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else None


def task_ids() -> Iterable[str]:
    for path in sorted(TASKS.glob("task_[0-9][0-9]")):
        if path.is_dir():
            yield path.name
