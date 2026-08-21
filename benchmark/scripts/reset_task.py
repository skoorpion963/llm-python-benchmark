from __future__ import annotations

import argparse

from prepare_task import prepare


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset a task to its deterministic initial state")
    parser.add_argument("task_id")
    args = parser.parse_args()
    print(prepare(args.task_id))


if __name__ == "__main__":
    main()

