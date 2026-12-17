---
name: run-testgeneval
description: Run the pinned 20-task TestGenEval Python test-generation subset using Kilo background agents, strictly one at a time, and collect official evaluation results. Use for running or resuming this repository's TestGenEval evaluation, not solving individual benchmark tasks.
---

Read `external_benchmarks/KILO_WORKFLOW.md` from the repository root and follow its orchestration procedure with `SUITE=testgeneval`.

The model orchestrates the loop. Each evaluated task uses a fresh Kilo background session on the requested model. Wait for that session and its evaluator before launching the next. The scripts do not start Kilo sessions or choose models.

Use the fixed 20 IDs in `external_benchmarks/manifests/testgeneval.json`. Mode is full test-file generation from source and import hints. Keep mutation testing disabled for the default short pilot; enable only if requested before initializing a new run. The native evaluator measures unfiltered pass, filtered coverage and optionally mutation score. Harbor's submission-transport reward is not a benchmark score.

Describe results as **TestGenEval Lite, selected 20 tasks, Kilo agentic file-only protocol**. Do not equate this with the original one-shot leaderboard protocol. Do not expose original tests, reference patches or evaluation logs to the child agent.
