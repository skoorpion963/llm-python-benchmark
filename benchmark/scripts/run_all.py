from __future__ import annotations

import json

from _common import BENCHMARK, task_ids
from run_task import evaluate


def main() -> None:
    results = {task_id: evaluate(task_id) for task_id in task_ids()}
    destination = BENCHMARK / "results" / "results.json"
    destination.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"{'Task':<10} {'Category':<22} {'Score':>5}")
    print("-" * 39)
    for task_id, result in results.items():
        print(f"{task_id:<10} {result['category']:<22} {result['score']:>5}")


if __name__ == "__main__":
    main()

