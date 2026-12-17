"""Download pinned upstream data; never put answers into agent-visible files."""

from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .common import CACHE, digest, manifest, task_dir, write_json


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "qa-benchmark-pilot/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()


def checkout(repo: str, revision: str, destination: Path) -> None:
    if not (destination / ".git").exists():
        destination.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", str(destination)], check=True, capture_output=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(destination),
                "fetch",
                "--depth",
                "1",
                f"https://github.com/{repo}.git",
                revision,
            ],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(destination), "checkout", "--detach", "FETCH_HEAD"],
            check=True,
            capture_output=True,
        )
    actual = subprocess.check_output(
        ["git", "-C", str(destination), "rev-parse", "HEAD"], text=True
    ).strip()
    dirty = subprocess.check_output(
        ["git", "-C", str(destination), "status", "--porcelain"], text=True
    )
    if actual != revision or dirty:
        raise RuntimeError(f"Upstream checkout changed: {destination}")


def prepare_harbor(spec: dict) -> None:
    groups = {}
    for task in spec["tasks"]:
        groups.setdefault((task["git_url"], task["git_commit_id"]), []).append(task)
    for (url, revision), tasks in groups.items():
        repo = url.removeprefix("https://github.com/").removesuffix(".git")
        tree = json.loads(
            fetch(f"https://api.github.com/repos/{repo}/git/trees/{revision}?recursive=1")
        )
        if tree.get("truncated"):
            raise RuntimeError("GitHub tree truncated; refusing incomplete task download")
        downloads = []
        for task in tasks:
            prefix = task["path"] + "/"
            files = [
                entry
                for entry in tree["tree"]
                if entry["path"].startswith(prefix) and entry["type"] == "blob"
            ]
            if not files:
                raise RuntimeError(f"Missing upstream task: {task['name']}")
            for entry in files:
                relative = Path(entry["path"].removeprefix(prefix))
                if relative.is_absolute() or ".." in relative.parts or entry["mode"] == "120000":
                    raise ValueError(f"Unsupported upstream file: {entry['path']}")
                destination = task_dir(spec["benchmark"], task["name"]) / relative
                downloads.append((repo, revision, entry, destination))

        def download(item):
            repo, revision, entry, destination = item
            data = fetch(f"https://raw.githubusercontent.com/{repo}/{revision}/{entry['path']}")
            blob = b"blob " + str(len(data)).encode() + b"\0" + data
            if hashlib.sha1(blob).hexdigest() != entry["sha"]:
                raise RuntimeError(f"Git blob checksum mismatch: {entry['path']}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            destination.chmod(0o755 if entry["mode"] == "100755" else 0o644)

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(download, downloads))


def prepare_testgeneval(spec: dict) -> None:
    import pyarrow.parquet as pq

    base = CACHE / "testgeneval"
    base.mkdir(parents=True, exist_ok=True)
    checkout(spec["upstream_repo"], spec["upstream_revision"], base / "upstream")
    parquet = base / "test.parquet"
    url = (
        f"https://huggingface.co/datasets/{spec['source_dataset']}/resolve/"
        f"{spec['dataset_revision']}/{spec['dataset_file']}"
    )
    parquet.write_bytes(fetch(url))
    rows = {row["id"]: row for row in pq.read_table(parquet).to_pylist()}
    for task in spec["tasks"]:
        row = rows[task["name"]]
        if digest(row) != task["row_sha256"]:
            raise RuntimeError(f"Pinned dataset row mismatch: {task['name']}")
        write_json(base / "private" / f"{task['name']}.json", row)
        destination = task_dir("testgeneval", task["name"])
        (destination / "environment").mkdir(parents=True, exist_ok=True)
        (destination / "tests").mkdir(exist_ok=True)
        # Only the public source and import hints are exposed. No test_src, patches,
        # baseline coverage, hidden tests or full parquet file in the build context.
        (destination / "instruction.md").write_text(
            "Write a complete Python unit test file for the source below. "
            "Aim for meaningful assertions and high coverage. Use test_ functions; "
            "include imports and setup; do not include a main runner. "
            "Save the final Python code (without Markdown fences) to /app/submission.py.\n\n"
            "This is a file-only TestGenEval task. The project dependencies and original "
            "tests are intentionally unavailable during generation. The official evaluator "
            "will run your file in the project environment after submission.\n\n"
            f"Original path: {row['code_file']}\n\n```python\n{row['code_src']}\n```\n\n"
            "Import hints:\n```python\n" + "\n".join(row["local_imports"]) + "\n```\n",
            encoding="utf-8",
        )
        (destination / "environment" / "Dockerfile").write_text(
            "FROM python:3.12.13-slim-bookworm@sha256:"
            "4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2\n"
            "WORKDIR /app\n",
            encoding="utf-8",
        )
        (destination / "task.toml").write_text(
            'version = "1.0"\n[agent]\ntimeout_sec = 1200.0\n'
            "[verifier]\ntimeout_sec = 60.0\n[environment]\n"
            "build_timeout_sec = 600.0\ncpus = 1\nmemory_mb = 2048\n"
            "storage_mb = 4096\n",
            encoding="utf-8",
        )
        # Harbor only transports the submission. This reward is NEVER a test score.
        (destination / "tests" / "test.sh").write_text(
            "#!/bin/bash\nmkdir -p /logs/verifier\n"
            "printf '{\"submission_transport_only\": 1}\\n' > /logs/verifier/reward.json\n",
            encoding="utf-8",
        )


def prepare(suite: str) -> dict:
    spec = manifest(suite)
    marker = CACHE / suite / "prepared.json"
    if marker.exists():
        from .common import read_json

        if read_json(marker)["manifest_sha256"] == digest(spec):
            verify_prepared(suite)
            return {"suite": suite, "prepared": True, "cached": True, "tasks": len(spec["tasks"])}
        raise RuntimeError(
            "Prepared cache uses a different manifest; move it aside before preparing"
        )
    if suite == "testgeneval":
        prepare_testgeneval(spec)
    else:
        prepare_harbor(spec)
    for task in spec["tasks"]:
        path = task_dir(suite, task["name"])
        for name in ("instruction.md", "task.toml", "environment", "tests"):
            if not (path / name).exists():
                raise RuntimeError(f"Incomplete task: {path / name}")
    write_json(
        marker,
        {"manifest_sha256": digest(spec), "count": len(spec["tasks"]), "files": inventory(suite)},
    )
    return {"suite": suite, "prepared": True, "cached": False, "tasks": len(spec["tasks"])}


def inventory(suite: str) -> dict:
    base = CACHE / suite
    result = {}
    for folder in ("tasks", "private"):
        for path in sorted((base / folder).rglob("*")):
            if path.is_file():
                result[str(path.relative_to(base))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def verify_prepared(suite: str) -> None:
    from .common import read_json

    recorded = read_json(CACHE / suite / "prepared.json")
    if recorded.get("files") != inventory(suite):
        raise RuntimeError("Prepared files changed or missing; restore/reprepare before running")
    if suite == "testgeneval":
        spec = manifest(suite)
        checkout(spec["upstream_repo"], spec["upstream_revision"], CACHE / suite / "upstream")
