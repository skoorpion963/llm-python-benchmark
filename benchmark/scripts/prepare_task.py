from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from _common import (
    BASELINE_PATHS,
    ROOT,
    benchmark_commit,
    clean_directory,
    copy_overlay,
    file_manifest,
    run_directory,
    task_directory,
    workspace_directory,
)


def prepare(task_id: str) -> Path:
    task = task_directory(task_id)
    run = run_directory(task_id)
    workspace = workspace_directory(task_id)
    clean_directory(run)
    workspace.mkdir(parents=True)

    for relative_name in BASELINE_PATHS:
        source = ROOT / relative_name
        target = workspace / relative_name
        if source.is_dir():
            shutil.copytree(
                source,
                target,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
            )
        else:
            shutil.copy2(source, target)

    copy_overlay(task / "initial", workspace)
    shutil.copytree(task / "public_tests", workspace / "public_tests")
    shutil.copy2(task / "task.md", workspace / "TASK.md")
    shutil.copy2(task / "metadata.json", workspace / "task-metadata.json")
    manifest = {
        "task": task_id,
        "benchmark_commit": benchmark_commit(),
        "model_visible": True,
        "hidden_tests_included": False,
        "reference_solution_included": False,
        "initial_files": file_manifest(workspace),
    }
    (workspace / ".benchmark-workspace.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return workspace


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a clean, model-visible task workspace")
    parser.add_argument("task_id")
    args = parser.parse_args()
    workspace = prepare(args.task_id)
    print(workspace)


if __name__ == "__main__":
    main()
