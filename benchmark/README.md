# Benchmark internals

Task prompts and public tests are model-visible. `hidden_tests`, `solutions`, and `expected`
are evaluator-only. The scripts resolve all paths from their own location, so commands work
from any current directory. See the root README for normal usage.

