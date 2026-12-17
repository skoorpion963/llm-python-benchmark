from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".benchmark-cache" / "external"
SUITES = ("testgeneval", "swt-bench", "terminal-bench")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".write-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def manifest(suite: str) -> dict:
    if suite not in SUITES:
        raise ValueError(f"Unknown benchmark: {suite}")
    return read_json(Path(__file__).parent / "manifests" / f"{suite}.json")


def safe_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,150}", name):
        raise ValueError("Name must contain only letters, digits, dot, underscore or hyphen")
    return name


def run_dir(name: str) -> Path:
    return ROOT / "runs" / "external" / safe_name(name)


def process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def task_dir(suite: str, task: str) -> Path:
    return CACHE / suite / "tasks" / safe_name(task)
