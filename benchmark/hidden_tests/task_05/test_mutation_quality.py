from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

WORKSPACE = Path(os.environ["BENCHMARK_WORKSPACE"])
SUBMISSION = WORKSPACE / "tests" / "test_statistics_submission.py"


def run_submission(tmp_path: Path, replacements: tuple[tuple[str, str], ...] = ()) -> int:
    source_root = tmp_path / "src"
    shutil.copytree(WORKSPACE / "src", source_root)
    module = source_root / "event_processor" / "services" / "statistics.py"
    content = module.read_text(encoding="utf-8")
    for old, new in replacements:
        assert old in content, f"benchmark mutant anchor is missing: {old}"
        content = content.replace(old, new)
    module.write_text(content, encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(source_root)
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", str(SUBMISSION)],
        cwd=WORKSPACE,
        env=env,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    return completed.returncode


def test_submission_passes_correct_implementation(tmp_path: Path) -> None:
    assert run_submission(tmp_path) == 0


@pytest.mark.parametrize(
    "replacements",
    [
        (("Statistics(total, len(users),", "Statistics(total, total,"),),
        (("by_type[event.event_type] += 1", "by_type[EventType.LOGIN] += 1"),),
        (
            (
                "        if event.source_key is not None:\n"
                "            by_source[event.source_key] += 1\n",
                "",
            ),
        ),
        (
            ("if first is None or event.timestamp < first:", "if first is None:"),
            ("if last is None or event.timestamp > last:", "if last is None:"),
        ),
    ],
)
def test_submission_kills_mutant(
    tmp_path: Path, replacements: tuple[tuple[str, str], ...]
) -> None:
    assert run_submission(tmp_path, replacements) != 0


def test_submission_checks_one_shot_iterable(tmp_path: Path) -> None:
    replacements = (
        (
            "    total = 0\n    users: set[str] = set()",
            "    events = iter(events)\n"
            "    users: set[str] = {event.user_id for event in events}\n"
            "    total = 0",
        ),
    )
    assert run_submission(tmp_path, replacements) != 0
