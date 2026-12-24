from evals.common import Question
from evals.run_retrieval import rank_of_expected, summarize
from rag.retrieval import Hit, merge


def hit(id: int, url: str = "https://example.com/") -> Hit:
    return Hit(id, "Pods", "", url, "text", 0.5)


def test_merge_prefers_hits_from_both_lists() -> None:
    merged = merge([[hit(1), hit(2)], [hit(3), hit(2)]], limit=2)

    assert merged[0].id == 2
    assert len(merged) == 2


def test_rank_ignores_the_anchor() -> None:
    question = Question("q", "regular", "dev", "?", ["https://example.com/pods/"], [], [], None)

    assert rank_of_expected(question, [hit(1), hit(2, "https://example.com/pods/#usage")]) == 2
    assert rank_of_expected(question, [hit(1)]) is None


def test_summarize() -> None:
    result = summarize([1, 2, None, None])

    assert result["hit@1"] == 0.25
    assert result["hit@5"] == 0.5
    assert result["mrr"] == 0.375
