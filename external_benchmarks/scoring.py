from __future__ import annotations

import json
import subprocess
import sys
import uuid
from pathlib import Path

from .common import CACHE, read_json, write_json


def harbor_result(directory: Path) -> dict:
    trials = []
    for path in directory.rglob("result.json"):
        data = read_json(path)
        if "task_name" in data and "trial_name" in data:
            trials.append((path, data))
    if len(trials) != 1:
        raise RuntimeError(f"Expected one Harbor trial result, found {len(trials)}")
    path, data = trials[0]
    return {"result_path": str(path), "trial": data}


def classify_harbor(data: dict) -> dict:
    error = data.get("exception_info")
    rewards = (data.get("verifier_result") or {}).get("rewards") or {}
    if error:
        kind = error["exception_type"]
        status = (
            "agent_timeout"
            if kind in {"AgentTimeoutError", "TimeoutError"}
            else "infrastructure_error"
        )
        return {
            "status": status,
            "passed": False if status == "agent_timeout" else None,
            "rewards": rewards,
            "error": error,
        }
    if "reward" not in rewards:
        raise RuntimeError(f"Missing canonical Harbor reward; found {list(rewards)}")
    reward = rewards["reward"]
    if not isinstance(reward, int | float) or reward not in (0, 1):
        raise RuntimeError(f"Unexpected non-binary reward: {reward}")
    return {"status": "completed", "passed": reward == 1, "rewards": rewards}


def score_testgeneval(attempt: Path, task: str, config: dict) -> dict:
    """Use upstream container entrypoint + official log parser, with argv-safe Docker.

    This avoids the upstream host launcher's shell joining and positional timeout
    bug without changing test execution, filtering, coverage or mutation scoring.
    """
    source = CACHE / "testgeneval" / "upstream"
    sys.path.insert(0, str(source))
    from swebench_docker.constants import MAP_REPO_TO_TEST_FRAMEWORK, MAP_VERSION_TO_INSTALL
    from swebench_docker.swebench_utils import get_logs_eval, get_test_directives

    submission = attempt / "bridge" / "submission.py"
    if not submission.exists() or not submission.read_text(encoding="utf-8").strip():
        return {"status": "completed", "passed": False, "reason": "missing_submission"}
    row = read_json(CACHE / "testgeneval" / "private" / f"{task}.json")
    prediction = {
        "id": row["id"],
        "instance_id": row["instance_id"],
        "model_name_or_path": "kilo",
        "preds": {"full": [submission.read_text(encoding="utf-8")]},
    }
    (attempt / "predictions.jsonl").write_text(json.dumps(prediction) + "\n", encoding="utf-8")
    directives = get_test_directives(row)
    instance = {
        **row,
        **prediction,
        "test_directives": directives,
        "test_cmd": f"{MAP_REPO_TO_TEST_FRAMEWORK[row['repo']]} {' '.join(directives)}",
    }
    instance_path = attempt / "instance.json"
    write_json(instance_path, instance)
    spec = MAP_VERSION_TO_INSTALL[row["repo"]][row["version"]]
    repo = row["repo"].replace("/", "_")
    image = (
        f"kdjain/swe-bench-{repo}-instance:{row['instance_id']}"
        if spec.get("instance_image", False)
        else f"kdjain/swe-bench-{repo}-testbed:{row['version']}"
    )
    logs = attempt / "evaluation"
    logs.mkdir(exist_ok=True)
    logs.chmod(0o777)
    container_logs = (
        "/home/swe-bench/logs" if spec.get("packages") == "environment.yml" else "/opt/logs"
    )
    container = "qa-testgen-" + uuid.uuid4().hex[:16]
    command = [
        "docker",
        "run",
        "--name",
        container,
        "--rm",
        "--network",
        "host",
        "-v",
        f"{logs}:{container_logs}",
        "-v",
        f"{instance_path}:/home/swe-bench/task_instance.json:ro",
    ]
    for target in (
        "/opt/swebench_docker",
        "/home/swe-bench/swebench_docker",
        "/home/swe-bench/swebench",
    ):
        command.extend(["-v", f"{source / 'swebench_docker'}:{target}:ro"])
    for key, value in {
        "LOG_DIR": container_logs,
        "SETTING": "full",
        "IND": "0",
        "TIMEOUT": str(config["test_timeout_sec"]),
        "ONLY_BASELINE": "False",
        "SKIP_MUTATION": str(not config["mutation"]),
    }.items():
        command.extend(["-e", f"{key}={value}"])
    command.append(image)
    write_json(attempt / "evaluator-command.json", command)
    try:
        with (attempt / "evaluation.log").open("w") as log:
            process = subprocess.run(
                command,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=config["evaluation_timeout_sec"],
                check=False,
            )
        if process.returncode:
            raise RuntimeError(
                f"TestGenEval container exited {process.returncode}; see evaluation.log"
            )
    finally:
        subprocess.run(
            ["docker", "rm", "-f", container], capture_output=True, timeout=30, check=False
        )
    image_info = subprocess.run(
        ["docker", "image", "inspect", image, "--format", "{{json .RepoDigests}}"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    write_json(attempt / "image.json", {"image": image, "digests": image_info.stdout.strip()})
    files = list(logs.rglob(f"{task}.kilo.full.eval.log"))
    if len(files) != 1:
        raise RuntimeError(f"Missing or ambiguous official evaluation log: {files}")
    metrics = get_logs_eval(str(files[0])).get("full", {})
    if len(metrics.get("unfiltered_tests_passed", [])) != 1:
        raise RuntimeError("Official TestGenEval log has no single full-generation result")
    # Upstream filters out failing tests before computing coverage. Keep BOTH
    # pass metrics and label coverage as filtered; never present it as all-pass.
    return {
        "status": "completed",
        "passed": bool(metrics["unfiltered_tests_passed"][0]),
        "metrics": metrics,
        "mutation_enabled": config["mutation"],
        "primary_metric": "unfiltered_all_tests_pass",
        "coverage_semantics": "official coverage after upstream filtering of failing tests",
    }
