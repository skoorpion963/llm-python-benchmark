---
name: run-terminal-bench
description: Run or resume this repository's pinned 20-task Terminal-Bench 2.0 subset using sequential Kilo background agents, container commands and automatic scoring. Use for benchmarking terminal skills rather than answering shell questions or solving tasks in the parent session.
---

Read `external_benchmarks/KILO_WORKFLOW.md` from the repository root and follow its orchestration procedure with `SUITE=terminal-bench`.

The model orchestrates the loop. Each evaluated task uses a fresh Kilo background session on the requested model. Wait for that session and its evaluator before launching the next. The scripts do not start Kilo sessions or choose models.

Use exactly the 20 IDs in `external_benchmarks/manifests/terminal-bench.json`. This selection covers Git, logs, files, environments, databases and service diagnostics. Do not silently upgrade Terminal-Bench 2.0, substitute easier tasks or increase task budgets after observing failures.

Docker MCP may be used by the parent to inspect engine availability and task-specific infrastructure failures. Evaluated commands go through the supplied bridge, so they are logged, budgeted and confined to the active task's environment. Avoid direct MCP exec during the scored attempt: it bypasses the command count and transcript. Do not expose verifier files or reference solutions to the child.
