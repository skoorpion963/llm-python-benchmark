"""One action per invocation. Kilo, not this CLI, chooses the next action/task."""

from __future__ import annotations

import argparse
import fcntl
import importlib.metadata
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

from .common import SUITES, read_json, run_dir, safe_name, write_json
from .prepare import prepare
from .report import build_report
from .runner import active_attempt, initialize, mark_interrupted, start, status, worker


def bridge_for(run: Path, task: str) -> Path:
    attempt = active_attempt(run, task)
    if status(run)["phase"] not in {"awaiting_agent", "executing"}:
        raise RuntimeError("Task container is not accepting commands; inspect status")
    bridge = attempt / "bridge"
    if (bridge / "finish.json").exists():
        raise RuntimeError("Submission is already closed")
    return bridge


def bind(run: Path, task: str, model: str, session: str) -> dict:
    bridge = bridge_for(run, task)
    expected = read_json(run / "config.json")["model"]
    if model != expected:
        raise ValueError(f"Model must match run configuration: {expected}")
    if not session.strip():
        raise ValueError("Kilo task/session identifier is required")
    record = {"model": model, "session": session, "verification": "operator-attested"}
    with (bridge / "client.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = bridge / "session.json"
        if path.exists() and read_json(path) != record:
            raise RuntimeError("A different Kilo session is already bound to this task")
        write_json(path, record)
    return record


def command_result(run: Path, task: str, request_id: str, wait: float = 0) -> dict:
    safe_name(task)
    safe_name(request_id)
    bridge = run / "tasks" / task / "bridge"
    if not (bridge / "requests" / f"{request_id}.json").exists():
        raise ValueError("Unknown command request")
    response = bridge / "responses" / f"{request_id}.json"
    deadline = time.monotonic() + min(wait, 30)
    while not response.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    if response.exists():
        result = read_json(response)
        for field in ("stdout", "stderr"):
            if isinstance(result.get(field), str) and len(result[field]) > 30000:
                result[field] = (
                    result[field][:30000] + "\n[truncated; full output in response_file]"
                )
        return {"request": request_id, "phase": "done", "response_file": str(response), **result}
    return {
        "request": request_id,
        "phase": "pending",
        "message": "Poll command-result; do not resubmit.",
    }


def execute(run: Path, task: str, command: str, cwd: str | None, timeout: int) -> dict:
    bridge = bridge_for(run, task)
    if not (bridge / "session.json").exists():
        raise RuntimeError("Bind the evaluated Kilo session before executing commands")
    with (bridge / "client.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        bridge_for(run, task)
        pending = [
            p
            for p in (bridge / "requests").glob("*.json")
            if not (bridge / "responses" / p.name).exists()
        ]
        if pending:
            raise RuntimeError(f"Command {pending[0].stem} still pending; poll command-result")
        request = uuid.uuid4().hex
        write_json(
            bridge / "requests" / f"{request}.json",
            {"command": command, "cwd": cwd, "timeout_sec": timeout},
        )
    return command_result(run, task, request, wait=10)


def finish(run: Path, task: str) -> dict:
    bridge = bridge_for(run, task)
    with (bridge / "client.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        bridge_for(run, task)
        if not (bridge / "session.json").exists():
            raise RuntimeError("No evaluated Kilo session has been bound")
        if any(
            not (bridge / "responses" / p.name).exists()
            for p in (bridge / "requests").glob("*.json")
        ):
            raise RuntimeError("Wait for the pending command before submitting")
        write_json(bridge / "finish.json", {"submitted_at": time.time()})
    return {"phase": "submitted", "task": task}


def doctor() -> dict:
    checks = {}
    try:
        checks["harbor"] = importlib.metadata.version("harbor")
    except importlib.metadata.PackageNotFoundError:
        checks["harbor"] = "missing"
    for name, command in [
        ("docker", ["docker", "info", "--format", "{{.ServerVersion}}"]),
        ("compose", ["docker", "compose", "version", "--short"]),
    ]:
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, timeout=15, check=False
            )
            checks[name] = {
                "ok": result.returncode == 0,
                "output": (result.stdout + result.stderr).strip(),
            }
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks[name] = {"ok": False, "output": str(exc)}
    checks["ready"] = checks["harbor"] == "0.28.0" and all(
        checks[k]["ok"] for k in ("docker", "compose")
    )
    return checks


def main(default_suite: str | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    if default_suite:
        parser.set_defaults(suite=default_suite)
    else:
        parser.add_argument("suite", choices=SUITES)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("prepare")
    commands.add_parser("doctor")
    init = commands.add_parser("init")
    init.add_argument("--run", required=True)
    init.add_argument(
        "--model", required=True, help="Exact Kilo profile/model label, including quantization"
    )
    init.add_argument("--agent-timeout", type=int, default=1200)
    init.add_argument("--max-commands", type=int, default=80)
    init.add_argument(
        "--mutation", action="store_true", help="TestGenEval: enable costly native mutation scoring"
    )
    for name in ("start", "status", "report", "mark-interrupted", "_worker"):
        sub = commands.add_parser(name)
        sub.add_argument("--run", required=True)
        if name == "_worker":
            sub.add_argument("--lock-fd", type=int, required=True)
    for name in ("bind", "exec", "command-result", "finish"):
        sub = commands.add_parser(name)
        sub.add_argument("--run", required=True)
        sub.add_argument("--task", required=True)
        if name == "bind":
            sub.add_argument("--model", required=True)
            sub.add_argument("--session", required=True)
        elif name == "exec":
            group = sub.add_mutually_exclusive_group(required=True)
            group.add_argument("--command")
            group.add_argument("--command-file", type=Path)
            sub.add_argument("--cwd")
            sub.add_argument(
                "--timeout", type=int, default=60, choices=range(1, 301), metavar="1..300"
            )
        elif name == "command-result":
            sub.add_argument("--request", required=True)
            sub.add_argument("--wait", type=float, default=0)
    args = parser.parse_args()
    try:
        run = run_dir(args.run) if hasattr(args, "run") else None
        if (
            run
            and (run / "config.json").exists()
            and read_json(run / "config.json")["suite"] != args.suite
        ):
            raise ValueError("Run belongs to another benchmark")
        if args.action == "prepare":
            result = prepare(args.suite)
        elif args.action == "doctor":
            result = doctor()
        elif args.action == "init":
            if args.agent_timeout <= 0 or args.max_commands <= 0:
                raise ValueError("Budgets must be positive")
            result = initialize(
                run, args.suite, args.model, args.agent_timeout, args.max_commands, args.mutation
            )
        elif args.action == "start":
            result = start(run)
        elif args.action == "status":
            result = status(run)
        elif args.action == "report":
            result = build_report(run)
        elif args.action == "mark-interrupted":
            result = mark_interrupted(run)
        elif args.action == "bind":
            result = bind(run, args.task, args.model, args.session)
        elif args.action == "exec":
            command = (
                args.command_file.read_text(encoding="utf-8") if args.command_file else args.command
            )
            result = execute(run, args.task, command, args.cwd, args.timeout)
        elif args.action == "command-result":
            result = command_result(run, args.task, args.request, args.wait)
        elif args.action == "finish":
            result = finish(run, args.task)
        else:
            worker(run, args.lock_fd)
            return
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if args.action == "doctor" and not result["ready"]:
            sys.exit(1)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(
            json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False),
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
