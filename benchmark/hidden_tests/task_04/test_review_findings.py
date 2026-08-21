from pathlib import Path

import pytest


def review() -> str:
    return Path("REVIEW.md").read_text(encoding="utf-8").casefold()


@pytest.mark.parametrize(
    "concepts",
    [
        (("class", "shared", "global", "общ"), ("dedupe", "seen", "кэш")),
        (("race", "concurr", "гонк", "конкур"), ("dedupe", "seen", "set", "множ")),
        (
            ("context manager", "__enter__", "resource", "ресурс"),
            ("exception", "исключ", "close", "закры"),
        ),
        (("memory", "ram", "памят"), ("read()", "read all", "целиком")),
        (("atomic", "partial", "частич", "атомар"), ("save_many", "per event", "по одному")),
        (("before", "до сохран", "перед сохран"), ("seen", "dedupe", "кэш"), ("loss", "потер")),
        (("duplicate", "дублик"), ("swallow", "ignore", "скрыв", "continue")),
        (("exception", "ошиб"), ("return_exceptions", "discard", "теря", "фильтр")),
        (("unbounded", "без огранич", "лимит"), ("task", "concurr", "задач")),
        (("retry", "повтор"), ("partial", "частич", "idempot", "идемпот")),
        (("preview",), ("limit", "slice", "срез"), ("memory", "all", "все", "памят")),
    ],
)
def test_review_identifies_behavioral_problem(concepts: tuple[tuple[str, ...], ...]) -> None:
    text = review()
    assert all(any(word in text for word in alternatives) for alternatives in concepts)
