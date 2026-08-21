# Architecture

## Application

The project models a synthetic event-processing service:

```text
Storage -> ParserRegistry -> EventParser -> EventValidator
        -> EventTransformer -> ProcessingService -> EventRepository
                                      |-> SessionService
                                      `-> StatisticsService
```

Storage owns bytes and metadata. Parsers only translate byte streams into domain events.
Validation reports domain issues without persistence side effects. Transformation returns
new immutable events. The processing service coordinates the pipeline and persists valid
events in bounded batches. Repositories own persistence and expose async methods so tasks can
exercise realistic boundaries without a database.

## Benchmark workspaces

The repository has one known-good baseline. A task's `initial/` directory is an overlay, not
a second copy of the whole project. Preparation performs these deterministic steps:

1. copy the allowlisted baseline paths into `runs/<task>/workspace`;
2. apply the task's initial overlay;
3. copy `task.md`, `metadata.json`, and public tests into that workspace;
4. write a manifest containing the benchmark commit when available.

Evaluation runs public, hidden, and baseline compatibility suites in separate subprocesses.
Each subprocess imports from the prepared workspace through `PYTHONPATH`; the root package is
never used accidentally. Ruff and mypy run against the changed workspace.

## Architecture self-review

The initial design considered separate public and evaluator repositories, Git worktrees,
containers, and automatic model adapters. Those features would make a ten-task optional
benchmark harder to operate than to understand, so they are intentionally omitted.

The selected overlay design has four useful properties: the baseline stays testable, task
fixtures do not duplicate the whole codebase, reset is a deterministic delete-and-rebuild
operation, and hidden material is absent from the folder given to the model. Plain directory
copies are more portable than worktrees and make concurrent model runs possible by choosing
different run directories.

Known trade-offs are explicit. The evaluator assumes a non-adversarial model workspace; it
is not a security sandbox. Static-analysis scores are gates rather than nuanced quality
metrics. A single task may combine multiple benchmark categories to keep the suite compact.
Review answers receive a conservative automated score and should be inspected manually when
two models are close. These limitations are acceptable for the intended local comparison
workflow and can be strengthened later without changing task prompts.

