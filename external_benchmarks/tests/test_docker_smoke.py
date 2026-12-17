"""Opt-in real Docker/Harbor transport test. Does not call any language model."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from external_benchmarks.common import ROOT, read_json, write_json
from external_benchmarks.scoring import classify_harbor, harbor_result


@pytest.mark.skipif(os.environ.get("QA_BENCH_DOCKER") != "1", reason="Set QA_BENCH_DOCKER=1")
def test_real_harbor_kilo_bridge_and_verifier(tmp_path):
    task = tmp_path / "smoke-task"
    (task / "environment").mkdir(parents=True)
    (task / "tests").mkdir()
    (task / "instruction.md").write_text("Write /app/answer.txt containing smoke-ok.")
    (task / "environment" / "Dockerfile").write_text(
        "FROM python:3.12.13-slim-bookworm\nWORKDIR /app\n"
    )
    (task / "task.toml").write_text(
        'version = "1.0"\n[agent]\ntimeout_sec = 120.0\n'
        "[verifier]\ntimeout_sec = 30.0\n[environment]\nbuild_timeout_sec = 180.0\n"
    )
    (task / "tests" / "test.sh").write_text(
        "#!/bin/bash\nmkdir -p /logs/verifier\n"
        "if grep -qx smoke-ok /app/answer.txt; then echo 1; else echo 0; fi "
        "> /logs/verifier/reward.txt\n"
    )
    bridge = tmp_path / "bridge"
    config = {
        "schema_version": 2,
        "job_name": "smoke",
        "jobs_dir": str(tmp_path / "jobs"),
        "n_concurrent_trials": 1,
        "n_samples": 1,
        "retry": {"max_retries": 0},
        "agents": [
            {
                "import_path": "external_benchmarks.kilo_bridge:KiloBridge",
                "model_name": "smoke-no-model",
                "skip_model_parsing": True,
                "kwargs": {"bridge_dir": str(bridge), "max_commands": 2},
            }
        ],
        "tasks": [{"path": str(task)}],
    }
    write_json(tmp_path / "job.json", config)
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    log_path = tmp_path / "harbor.log"
    with log_path.open("w") as log:
        process = subprocess.Popen(
            [
                str(Path(sys.executable).parent / "harbor"),
                "run",
                "--config",
                str(tmp_path / "job.json"),
            ],
            cwd=ROOT,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    try:
        deadline = time.monotonic() + 180
        while not (bridge / "state.json").exists():
            assert process.poll() is None, log_path.read_text()
            assert time.monotonic() < deadline, log_path.read_text()
            time.sleep(0.5)
        write_json(bridge / "session.json", {"session": "smoke-session", "model": "smoke-no-model"})
        write_json(
            bridge / "requests" / "one.json",
            {"command": "printf 'smoke-ok\\n' > /app/answer.txt", "timeout_sec": 10},
        )
        while not (bridge / "responses" / "one.json").exists():
            assert process.poll() is None, log_path.read_text()
            assert time.monotonic() < deadline, log_path.read_text()
            time.sleep(0.2)
        assert read_json(bridge / "responses" / "one.json")["return_code"] == 0
        write_json(bridge / "finish.json", {})
        assert process.wait(timeout=60) == 0, log_path.read_text()
        result = harbor_result(tmp_path / "jobs")["trial"]
        assert classify_harbor(result)["passed"] is True, result
        assert result["agent_result"]["metadata"]["commands"] == 1
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=30)
