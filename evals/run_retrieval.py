"""Measures how often the search finds a page that has the answer."""

import argparse
import sys
import time
from typing import Any

from evals.common import Question, load_questions, page, save_result
from rag.config import SEARCH, TOP_K
from rag.db import connect
from rag.retrieval import SEARCHES, Hit


def rank_of_expected(question: Question, hits: list[Hit]) -> int | None:
    """Position of the first hit from an expected page, starting from 1."""
    for rank, hit in enumerate(hits, start=1):
        if page(hit.url) in question.expected_sources:
            return rank
    return None


def summarize(ranks: list[int | None]) -> dict[str, float]:
    found = [rank for rank in ranks if rank is not None]
    return {
        "questions": len(ranks),
        "hit@1": round(sum(rank == 1 for rank in found) / len(ranks), 3),
        "hit@5": round(len(found) / len(ranks), 3),
        "mrr": round(sum(1 / rank for rank in found) / len(ranks), 3),
    }


def evaluate(split: str, search: str) -> dict[str, Any]:
    # an injection question can have an answer too, but it measures something else
    questions = [q for q in load_questions(split) if q.type in ("regular", "reworded")]
    with connect() as connection:
        SEARCHES[search](connection, "warm up", TOP_K)  # loads the model
        start = time.perf_counter()
        ranks = [
            rank_of_expected(q, SEARCHES[search](connection, q.question, TOP_K)) for q in questions
        ]
        seconds = time.perf_counter() - start

    return {
        "split": split,
        "search": search,
        **summarize(ranks),
        "ms_per_question": round(seconds / len(questions) * 1000, 1),
        "missed": [q.question for q, rank in zip(questions, ranks, strict=True) if rank is None],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--search", choices=SEARCHES, default=SEARCH)
    parser.add_argument("--min-hit5", type=float, help="fail if hit@5 is lower than this")
    parser.add_argument("--min-mrr", type=float, help="fail if the MRR is lower than this")
    parser.add_argument("--save", help="name of the file in evals/results")
    args = parser.parse_args()

    result = evaluate(args.split, args.search)
    for name, value in result.items():
        print(f"{name}: {value}")
    if args.save:
        print("Saved to", save_result(args.save, result))

    for name, minimum in (("hit@5", args.min_hit5), ("mrr", args.min_mrr)):
        if minimum is not None and result[name] < minimum:
            sys.exit(f"{name} {result[name]} is below {minimum}")


if __name__ == "__main__":
    main()
