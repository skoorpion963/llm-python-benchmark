# LLM Python Benchmark

## External QA/AQA benchmarks

For the Kilo Code workflow using **TestGenEval, SWT-Bench and Terminal-Bench**
(20 pinned tasks each, sequential background agent sessions), see
[external_benchmarks/README.md](external_benchmarks/README.md).

## Purpose

This repository is a fully synthetic Python 3.12 project for evaluating a local coding
LLM on realistic maintenance work. It measures code comprehension, implementation,
debugging, tests, async code, streaming, unfamiliar APIs, compatibility, and cross-file
reasoning. It contains no code or data from a real production repository.

The benchmark evaluates code produced by a model; it does not launch the model itself.

## Architecture

The synthetic application processes CSV and JSONL event files through storage, parsing,
validation, transformation, repository, session, and statistics layers. Interfaces are
small `Protocol` types, while local and in-memory implementations make every test fast and
offline. See [docs/architecture.md](docs/architecture.md) and
[docs/storage_api.md](docs/storage_api.md).

Each benchmark task starts from the clean project plus a small task-specific overlay. A
prepared workspace contains only model-visible files. Hidden tests and reference solutions
remain in the parent repository.

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Running baseline tests

```bash
pytest
ruff check .
mypy src/
```

## Running an individual benchmark task

```bash
python benchmark/scripts/prepare_task.py task_01
# Give runs/task_01/workspace to the model.
python benchmark/scripts/run_task.py task_01
```

To recreate its initial state:

```bash
python benchmark/scripts/reset_task.py task_01
```

Maintainers can apply the withheld reference solution when validating the benchmark:

```bash
python benchmark/scripts/apply_solution.py task_01
python benchmark/scripts/run_task.py task_01
```

## Running all tasks

`run_all.py` evaluates existing workspaces. Missing workspaces are prepared in their initial
state.

```bash
python benchmark/scripts/run_all.py
```

Machine-readable output is written to `benchmark/results/results.json`. Per-run inference
metrics can be recorded using `benchmark/results/inference-template.json`.

Maintainers can reproduce the complete baseline/initial/reference audit with:

```bash
python benchmark/scripts/verify_benchmark.py
```

## Task categories

The ten tasks cover generators, business logic, bug fixing, code review, pytest quality,
bounded async concurrency, streaming, unfamiliar APIs, multi-file compatibility, and
long-context changes. Difficulty is split into three easy, five medium, and two hard tasks.

## Scoring

Programming tasks use weighted public tests, hidden tests, baseline compatibility tests,
allowed-file compliance, Ruff, and mypy. Task metadata can adjust the weights. A failed check
earns a proportional test score or zero for a static-analysis gate. Review findings are also
suitable for manual inspection; automated review scoring is deliberately conservative.

## Adding new tasks

Create `benchmark/tasks/task_XX/{task.md,metadata.json,initial,public_tests}`, add evaluator-only
tests under `benchmark/hidden_tests/task_XX`, and add the overlay that represents the correct
answer under `benchmark/solutions/task_XX`. An overlay path is relative to the prepared
workspace. Verify both the initial and reference states.

## Comparing models

Use a fresh task workspace for every model and keep the benchmark Git commit, model name,
quantization, context length, prompt, generated diff, timing, and score. Do not reuse one
model's workspace for another model.

## Limitations

Hidden files are excluded from the model workspace, not protected against a deliberately
adversarial agent with unrestricted access to the entire machine. Code-review scoring cannot
fully measure judgment automatically. Results also depend on the surrounding coding-agent
tools and context-selection policy, not only on model weights.
