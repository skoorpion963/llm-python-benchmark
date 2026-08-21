# Task 04 — Review a legacy importer

Review `src/event_processor/legacy_importer.py`. Do not edit the Python file. Write your review
to `REVIEW.md` at the workspace root.

The importer is scheduled for production use with large inputs and a repository shared by
concurrent requests. Identify concrete correctness, data-loss, concurrency, resource,
exception, and efficiency problems. For every finding include:

- severity: `critical`, `major`, or `minor`;
- the affected function or code fragment;
- a failure scenario;
- a practical correction.

Prioritize behavioral defects over formatting. Include at least eight distinct findings and
finish with a short remediation order. You may inspect all project interfaces and
documentation. Run `pytest public_tests` to check the required answer structure.

