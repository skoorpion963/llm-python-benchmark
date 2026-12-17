"""Convenience entry point for terminal-bench; one operation per invocation."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if __name__ == "__main__":
    from external_benchmarks.__main__ import main

    main("terminal-bench")
