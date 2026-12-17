from __future__ import annotations

import csv
import io
from pathlib import Path

from .common import read_json, write_json


def build_report(run: Path) -> dict:
    config = read_json(run / "config.json")
    spec = read_json(run / "manifest.json")
    rows = []
    for task in spec["tasks"]:
        path = run / "tasks" / task["name"] / "result.json"
        rows.append(
            read_json(path)
            if path.exists()
            else {"task": task["name"], "status": "pending", "passed": None}
        )
    for row in rows:
        metadata = row.get("agent_metadata") or {}
        row["agent_seconds"] = metadata.get("agent_wall_seconds")
        row["commands"] = metadata.get("commands")
        for field in ("coverage", "mutation_score", "tests_passed"):
            values = row.get("metrics", {}).get(field, [])
            value = values[0] if values else None
            row["filtered_tests_passed" if field == "tests_passed" else field] = (
                None if value == -1 else value
            )
    evaluated = [row for row in rows if row.get("passed") is not None]
    passed = sum(row["passed"] is True for row in rows)
    summary = {
        "suite": config["suite"],
        "model": config["model"],
        "selected": len(rows),
        "evaluated": len(evaluated),
        "passed": passed,
        "success_rate_evaluated": passed / len(evaluated) if evaluated else None,
        "success_rate_selected_lower_bound": passed / len(rows),
        "infrastructure_errors": sum(
            r["status"] in {"infrastructure_error", "interrupted"} for r in rows
        ),
        "pending": sum(r["status"] == "pending" for r in rows),
        "manifest_sha256": config["manifest_sha256"],
        "protocol": config["protocol"],
        "token_usage": None,
        "notes": [
            "Kilo inference tokens are unavailable through the command bridge.",
            "Selected subset, not a full benchmark/leaderboard result.",
        ],
    }
    # Upstream -1 means unavailable; never convert it into measured zero coverage.
    for metric in ("coverage", "mutation_score"):
        values = [
            value
            for row in rows
            for value in row.get("metrics", {}).get(metric, [])
            if isinstance(value, int | float) and value >= 0
        ]
        summary[f"mean_official_{metric}"] = sum(values) / len(values) if values else None
        summary[f"{metric}_measured_tasks"] = len(values)
    write_json(run / "report.json", {"summary": summary, "tasks": rows})
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "task",
            "status",
            "passed",
            "filtered_tests_passed",
            "coverage",
            "mutation_score",
            "agent_seconds",
            "commands",
            "wall_seconds",
        ],
    )
    writer.writeheader()
    writer.writerows({key: row.get(key) for key in writer.fieldnames} for row in rows)
    (run / "report.csv").write_text(buffer.getvalue(), encoding="utf-8")
    lines = [
        f"# {config['suite']} — {config['model']}",
        "",
        f"Passed: {passed}/{len(evaluated)} evaluated; {len(rows)} selected.",
        f"Infrastructure errors: {summary['infrastructure_errors']}; "
        f"pending: {summary['pending']}.",
        "",
        "| Task | Status | Passed | Seconds |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {r['task']} | {r['status']} | {r.get('passed')} | {r.get('wall_seconds', '')} |"
        for r in rows
    ]
    lines += [
        "",
        "TestGenEval primary result: all unfiltered tests pass. Coverage is the official",
        "post-filtering coverage; mutation is unmeasured unless explicitly enabled.",
        "Kilo model identity is operator-attested; token usage is unavailable.",
    ]
    (run / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary
