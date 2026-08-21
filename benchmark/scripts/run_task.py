from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from _common import BENCHMARK, file_manifest, load_metadata, run_directory, workspace_directory
from prepare_task import prepare


@dataclass(frozen=True)
class CheckResult:
    passed: int
    total: int
    return_code: int
    duration: float
    output: str

    @property
    def ratio(self) -> float:
        return self.passed / self.total if self.total else 0.0


def _pytest_check(task_id: str, name: str, test_path: Path, workspace: Path) -> CheckResult:
    report_dir = run_directory(task_id) / "evaluation"
    report_dir.mkdir(parents=True, exist_ok=True)
    report = report_dir / f"{name}.xml"
    report.unlink(missing_ok=True)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(workspace / "src")
    env["BENCHMARK_WORKSPACE"] = str(workspace)
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        str(test_path),
        f"--junitxml={report}",
    ]
    started = time.monotonic()
    completed = subprocess.run(
        command,
        cwd=workspace,
        env=env,
        text=True,
        capture_output=True,
        timeout=120,
        check=False,
    )
    duration = time.monotonic() - started
    total = passed = 0
    if report.exists():
        root = ET.parse(report).getroot()
        suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
        total = sum(int(suite.attrib.get("tests", 0)) for suite in suites)
        failed = sum(
            int(suite.attrib.get("failures", 0)) + int(suite.attrib.get("errors", 0))
            for suite in suites
        )
        skipped = sum(int(suite.attrib.get("skipped", 0)) for suite in suites)
        passed = max(0, total - failed - skipped)
    output = (completed.stdout + completed.stderr)[-8000:]
    return CheckResult(passed, total, completed.returncode, duration, output)


def _static_check(command: list[str], workspace: Path) -> CheckResult:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(workspace / "src")
    started = time.monotonic()
    completed = subprocess.run(
        command,
        cwd=workspace,
        env=env,
        text=True,
        capture_output=True,
        timeout=120,
        check=False,
    )
    duration = time.monotonic() - started
    output = (completed.stdout + completed.stderr)[-8000:]
    passed = int(completed.returncode == 0)
    return CheckResult(passed, 1, completed.returncode, duration, output)


def _instruction_check(workspace: Path, metadata: dict[str, Any]) -> CheckResult:
    manifest_path = workspace / ".benchmark-workspace.json"
    manifest: object = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("initial_files"), dict):
        return CheckResult(0, 1, 1, 0.0, "workspace manifest is invalid")
    initial = manifest["initial_files"]
    current = file_manifest(workspace)
    changed = {
        path
        for path in set(initial).union(current)
        if initial.get(path) != current.get(path)
    }
    raw_targets = metadata.get("target_files", [])
    if not isinstance(raw_targets, list) or not all(isinstance(path, str) for path in raw_targets):
        return CheckResult(0, 1, 1, 0.0, "target_files metadata is invalid")
    allowed = set(raw_targets)
    unexpected = sorted(changed - allowed)
    if unexpected:
        return CheckResult(0, 1, 1, 0.0, "unexpected changed files: " + ", ".join(unexpected))
    return CheckResult(1, 1, 0, 0.0, "changed files stay within task target_files")


def evaluate(task_id: str) -> dict[str, Any]:
    metadata = load_metadata(task_id)
    workspace = workspace_directory(task_id)
    if not workspace.exists():
        workspace = prepare(task_id)

    checks = {
        "instruction_following": _instruction_check(workspace, metadata),
        "public_tests": _pytest_check(task_id, "public", workspace / "public_tests", workspace),
        "hidden_tests": _pytest_check(
            task_id,
            "hidden",
            BENCHMARK / "hidden_tests" / task_id,
            workspace,
        ),
        "compatibility": _pytest_check(task_id, "compatibility", workspace / "tests", workspace),
        "ruff": _static_check(
            [sys.executable, "-m", "ruff", "check", "src", "tests", "public_tests"],
            workspace,
        ),
        "mypy": _static_check([sys.executable, "-m", "mypy", "src"], workspace),
    }
    weights = metadata.get(
        "weights",
        {
            "public_tests": 15,
            "hidden_tests": 50,
            "compatibility": 10,
            "instruction_following": 5,
            "ruff": 10,
            "mypy": 10,
        },
    )
    if not isinstance(weights, dict) or sum(int(value) for value in weights.values()) != 100:
        raise ValueError(f"weights for {task_id} must add up to 100")
    score = round(
        sum(checks[name].ratio * int(weight) for name, weight in weights.items())
    )
    result: dict[str, Any] = {
        "task": task_id,
        "title": metadata["title"],
        "category": metadata["category"],
        "difficulty": metadata["difficulty"],
        "score": score,
        "checks": {name: asdict(value) for name, value in checks.items()},
    }
    result_path = run_directory(task_id) / "result.json"
    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a prepared benchmark task")
    parser.add_argument("task_id")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    result = evaluate(args.task_id)
    print(f"{result['task']} {result['category']}: {result['score']}/100")
    if args.verbose:
        for name, check in result["checks"].items():
            print(f"\n[{name}] {check['passed']}/{check['total']}")
            if check["return_code"]:
                print(check["output"])


if __name__ == "__main__":
    main()
