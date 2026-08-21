from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from _common import BENCHMARK, ROOT, task_ids
from apply_solution import apply_solution
from prepare_task import prepare
from run_task import evaluate


def _baseline_check(name: str, arguments: list[str]) -> dict[str, Any]:
    completed = subprocess.run(
        [sys.executable, *arguments],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=120,
        check=False,
    )
    if completed.returncode:
        output = (completed.stdout + completed.stderr)[-8000:]
        raise RuntimeError(f"baseline {name} failed:\n{output}")
    return {"passed": True, "command": arguments}


def verify() -> dict[str, Any]:
    report: dict[str, Any] = {
        "baseline": {
            "pytest": _baseline_check("pytest", ["-m", "pytest"]),
            "ruff": _baseline_check("ruff", ["-m", "ruff", "check", "."]),
            "mypy": _baseline_check("mypy", ["-m", "mypy", "src/"]),
        },
        "tasks": {},
    }
    task_report: dict[str, Any] = report["tasks"]
    for task_id in task_ids():
        prepare(task_id)
        initial_score = int(evaluate(task_id)["score"])
        if initial_score >= 100:
            raise RuntimeError(f"{task_id} initial state unexpectedly receives 100")
        apply_solution(task_id)
        reference_score = int(evaluate(task_id)["score"])
        if reference_score != 100:
            raise RuntimeError(f"{task_id} reference solution receives {reference_score}")
        task_report[task_id] = {
            "initial_score": initial_score,
            "reference_score": reference_score,
        }
        prepare(task_id)  # Leave a clean model-ready workspace behind.

    destination = BENCHMARK / "results" / "verification.json"
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    report = verify()
    print(f"Verified {len(report['tasks'])} tasks; every reference solution scored 100")
    print(Path(BENCHMARK / "results" / "verification.json"))


if __name__ == "__main__":
    main()

