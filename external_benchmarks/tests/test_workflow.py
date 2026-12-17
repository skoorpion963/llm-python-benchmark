from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest
from harbor.models.agent.context import AgentContext
from harbor.models.job.config import JobConfig

from external_benchmarks import __main__ as cli
from external_benchmarks import runner
from external_benchmarks.common import digest, manifest, read_json, safe_name, write_json
from external_benchmarks.kilo_bridge import KiloBridge
from external_benchmarks.report import build_report
from external_benchmarks.scoring import classify_harbor, harbor_result


@pytest.fixture
def run(tmp_path):
    destination = tmp_path / "test-run"
    runner.initialize(destination, "terminal-bench", "qwen-q6")
    return destination


def activate(run):
    attempt = runner.active_attempt(run)
    bridge = attempt / "bridge"
    (bridge / "requests").mkdir(parents=True)
    (bridge / "responses").mkdir()
    write_json(attempt / "worker.json", {"pid": os.getpid()})
    write_json(bridge / "state.json", {"phase": "awaiting_agent"})
    return attempt, bridge


def test_pinned_selections():
    for suite in ("testgeneval", "swt-bench", "terminal-bench"):
        data = manifest(suite)
        assert len(data["tasks"]) == len({t["name"] for t in data["tasks"]}) == 20
        for task in data["tasks"]:
            safe_name(task["name"])
            if suite != "testgeneval":
                assert len(task["git_commit_id"]) == 40
            else:
                assert len(task["row_sha256"]) == 64


def test_resume_preserves_failed_attempts_and_config(run):
    assert runner.initialize(run, "terminal-bench", "qwen-q6")["resumed"]
    with pytest.raises(RuntimeError, match="immutable"):
        runner.initialize(run, "terminal-bench", "another-model")
    first = runner.next_task(run)["name"]
    write_json(
        run / "tasks" / first / "result.json",
        {"task": first, "status": "completed", "passed": False},
    )
    assert runner.next_task(run)["name"] != first
    spec = read_json(run / "manifest.json")
    spec["tasks"].reverse()
    write_json(run / "manifest.json", spec)
    with pytest.raises(RuntimeError, match="manifest has changed"):
        runner.next_task(run)


def test_global_lock_excludes_other_processes(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "CACHE", tmp_path)
    lock = runner.acquire_lock()
    try:
        code = (
            "import fcntl,sys; f=open(sys.argv[1],'a+'); fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)"
        )
        other = subprocess.run(
            [sys.executable, "-c", code, str(tmp_path / "active.lock")],
            capture_output=True,
            check=False,
        )
        assert other.returncode != 0
    finally:
        lock.close()
    released = runner.acquire_lock()
    released.close()


def test_bind_rejects_wrong_model_and_session(run):
    attempt, bridge = activate(run)
    with pytest.raises(ValueError, match="Model must match"):
        cli.bind(run, attempt.name, "deepseek", "session-1")
    cli.bind(run, attempt.name, "qwen-q6", "session-1")
    with pytest.raises(RuntimeError, match="different Kilo session"):
        cli.bind(run, attempt.name, "qwen-q6", "session-2")
    assert read_json(bridge / "session.json")["session"] == "session-1"


def test_commands_cannot_leak_to_next_task_or_after_submit(run):
    attempt, bridge = activate(run)
    with pytest.raises(RuntimeError, match="Bind"):
        cli.execute(run, attempt.name, "echo hello", None, 10)
    cli.bind(run, attempt.name, "qwen-q6", "session-1")
    with pytest.raises(RuntimeError, match="stale"):
        cli.execute(run, "different-task", "echo hello", None, 10)
    cli.finish(run, attempt.name)
    with pytest.raises(RuntimeError, match="closed"):
        cli.execute(run, attempt.name, "echo hello", None, 10)
    assert list((bridge / "requests").iterdir()) == []


def test_pending_command_blocks_submission_and_duplicates(run):
    attempt, bridge = activate(run)
    cli.bind(run, attempt.name, "qwen-q6", "session-1")
    write_json(bridge / "requests" / "request-1.json", {"command": "sleep 30"})
    with pytest.raises(RuntimeError, match="pending"):
        cli.execute(run, attempt.name, "sleep 30", None, 60)
    with pytest.raises(RuntimeError, match="pending"):
        cli.finish(run, attempt.name)
    assert cli.command_result(run, attempt.name, "request-1")["phase"] == "pending"
    write_json(bridge / "responses" / "request-1.json", {"stdout": "done", "return_code": 0})
    assert cli.command_result(run, attempt.name, "request-1")["stdout"] == "done"
    assert cli.finish(run, attempt.name)["phase"] == "submitted"


class FakeEnvironment:
    def __init__(self):
        self.commands = []

    async def exec(self, command, **kwargs):
        self.commands.append((command, kwargs))
        return SimpleNamespace(stdout="container output", stderr="", return_code=7)


@pytest.mark.asyncio
async def test_bridge_forwards_exact_command_and_records_failure(tmp_path):
    bridge = tmp_path / "bridge"
    agent = KiloBridge(
        logs_dir=tmp_path, bridge_dir=str(bridge), model_name="test", skip_model_parsing=True
    )
    env = FakeEnvironment()
    await agent.setup(env)
    context = AgentContext()
    job = asyncio.create_task(agent.run("instruction", env, context))
    await asyncio.sleep(0)
    command = "python - <<'PY'\nprint('a $HOME `literal`')\nPY"
    write_json(
        bridge / "requests" / "one.json", {"command": command, "cwd": "/app", "timeout_sec": 500}
    )
    for _ in range(50):
        if (bridge / "responses" / "one.json").exists():
            break
        await asyncio.sleep(0.02)
    assert read_json(bridge / "responses" / "one.json")["return_code"] == 7
    assert env.commands == [(command, {"cwd": "/app", "timeout_sec": 300})]
    write_json(bridge / "finish.json", {})
    await asyncio.wait_for(job, 2)
    assert context.metadata["commands"] == 1
    assert context.n_input_tokens is None
    assert read_json(bridge / "state.json")["phase"] == "closed"


@pytest.mark.asyncio
async def test_command_budget_closes_bridge(tmp_path):
    bridge = tmp_path / "bridge"
    agent = KiloBridge(logs_dir=tmp_path, bridge_dir=str(bridge), max_commands=1)
    env = FakeEnvironment()
    await agent.setup(env)
    write_json(bridge / "requests" / "one.json", {"command": "first"})
    write_json(bridge / "requests" / "two.json", {"command": "second"})
    with pytest.raises(TimeoutError, match="budget"):
        await agent.run("instruction", env, AgentContext())
    assert len(env.commands) == 1
    assert read_json(bridge / "state.json")["phase"] == "closed"


def test_real_harbor_schema_and_factory(run, tmp_path):
    from harbor.agents.factory import AgentFactory

    config = read_json(run / "config.json")
    attempt = run / "tasks" / "test"
    job = JobConfig.model_validate(runner.job_config(run, attempt, "test", config))
    assert len(job.tasks) == len(job.agents) == job.n_concurrent_trials == job.n_samples == 1
    assert job.retry.max_retries == 0
    agent = AgentFactory.create_agent_from_config(job.agents[0], logs_dir=tmp_path)
    assert isinstance(agent, KiloBridge)


def test_missing_rewards_are_not_success(tmp_path):
    write_json(tmp_path / "result.json", {"stats": {}})
    with pytest.raises(RuntimeError, match="Expected one"):
        harbor_result(tmp_path)
    with pytest.raises(RuntimeError, match="Missing canonical"):
        classify_harbor({"verifier_result": {"rewards": {"submission_transport_only": 1}}})
    assert classify_harbor({"verifier_result": {"rewards": {"reward": 0}}})["passed"] is False


def test_report_separates_infrastructure_missing_metrics_and_failures(run):
    tasks = read_json(run / "manifest.json")["tasks"]
    for task, result in zip(
        tasks,
        [
            {
                "status": "completed",
                "passed": True,
                "metrics": {"coverage": [55], "mutation_score": [-1]},
            },
            {"status": "completed", "passed": False},
            {"status": "infrastructure_error", "passed": None},
        ],
        strict=False,
    ):
        write_json(run / "tasks" / task["name"] / "result.json", {"task": task["name"], **result})
    summary = build_report(run)
    assert summary["success_rate_evaluated"] == 0.5
    assert summary["success_rate_selected_lower_bound"] == 1 / 20
    assert summary["infrastructure_errors"] == 1
    assert summary["pending"] == 17
    assert summary["mean_official_mutation_score"] is None
    assert summary["mean_official_coverage"] == 55
    assert (run / "report.csv").exists()


def test_prepared_file_tampering_is_detected(tmp_path, monkeypatch):
    from external_benchmarks import prepare

    monkeypatch.setattr(prepare, "CACHE", tmp_path)
    file = tmp_path / "terminal-bench" / "tasks" / "sample" / "instruction.md"
    file.parent.mkdir(parents=True)
    file.write_text("original")
    write_json(
        tmp_path / "terminal-bench" / "prepared.json",
        {"files": prepare.inventory("terminal-bench"), "manifest_sha256": digest({})},
    )
    prepare.verify_prepared("terminal-bench")
    file.write_text("changed")
    with pytest.raises(RuntimeError, match="changed"):
        prepare.verify_prepared("terminal-bench")
