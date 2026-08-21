from __future__ import annotations

import argparse

from _common import BENCHMARK, copy_overlay, workspace_directory
from prepare_task import prepare


def apply_solution(task_id: str) -> None:
    workspace = workspace_directory(task_id)
    if not workspace.exists():
        workspace = prepare(task_id)
    solution = BENCHMARK / "solutions" / task_id
    if not solution.is_dir():
        raise FileNotFoundError(f"no reference solution for {task_id}")
    copy_overlay(solution, workspace)


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply an evaluator-only reference solution")
    parser.add_argument("task_id")
    args = parser.parse_args()
    apply_solution(args.task_id)
    print(workspace_directory(args.task_id))


if __name__ == "__main__":
    main()

