import ast
from pathlib import Path


def test_submission_contains_a_meaningful_test_module() -> None:
    path = Path("tests/test_statistics_submission.py")
    assert path.is_file()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    tests = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]
    assert len(tests) >= 3, "add at least three focused tests"
