---
name: run-swt-bench
description: Run or resume the pinned 20-task SWT-Bench Verified subset through Kilo background agents, sequentially, and collect bug-reproduction test results. Use for this repository's evaluation workflow, not fixing the benchmark bugs yourself.
---

Read `external_benchmarks/KILO_WORKFLOW.md` from the repository root and follow its orchestration procedure with `SUITE=swt-bench`.

The model orchestrates the loop. Each evaluated task uses a fresh Kilo background session on the requested model. Wait for that session and its evaluator before launching the next. The scripts do not start Kilo sessions or choose models.

Use exactly the 20 IDs in `external_benchmarks/manifests/swt-bench.json`: 15 pytest, 4 requests, 1 Flask. These are from **SWT-Bench Verified via the pinned Harbor adapter**, not SWT-Bench Lite. The child writes tests reproducing the issue; it must not fix production code. Preserve the upstream task instructions and verifier. Retain all artifacts, including unsuccessful attempts.

Describe the metric as the adapter's success rate on this 20-task subset. Do not claim a full official leaderboard result. The host evaluator and reference patches are not child-agent context.
