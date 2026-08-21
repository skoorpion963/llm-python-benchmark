import re
from pathlib import Path


def test_review_has_required_structure() -> None:
    review = Path("REVIEW.md")
    assert review.is_file(), "create REVIEW.md at the workspace root"
    text = review.read_text(encoding="utf-8").casefold()
    severities = re.findall(r"\b(?:critical|major|minor)\b", text)
    assert len(severities) >= 8
    assert "remediation" in text or "порядок" in text or "приоритет" in text

