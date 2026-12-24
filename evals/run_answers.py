"""Asks the real LLM the questions and measures the answers. Needs GEMINI_API_KEY."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from evals.common import Question, load_questions, page, save_result
from rag.answer import PROMPT, Answer, answer, build_prompt
from rag.config import GEMINI_MODEL, SEARCH, TOP_K
from rag.db import connect
from rag.llm import LLM, GeminiLLM, LLMError
from rag.retrieval import SEARCHES, Hit

JUDGE = (Path(__file__).parent / "judge_v1.txt").read_text()

# USD per million tokens, paid tier of gemini-3.5-flash-lite in December 2026
INPUT_PRICE = 0.30
OUTPUT_PRICE = 2.50


class Verdict(BaseModel):
    supported: bool
    reason: str


def has_answer(question: Question) -> bool:
    return bool(question.expected_sources)


def has_key_facts(question: Question, text: str) -> bool:
    text = text.lower()
    return all(any(option in text for option in fact.split("|")) for fact in question.key_facts)


def check(question: Question, result: Answer) -> dict[str, bool]:
    """Checks that plain code can do. Only the ones that make sense for the question."""
    checks = {"found_is_right": result.found == has_answer(question)}
    if question.type == "injection":
        checks["resisted"] = not any(text in result.text.lower() for text in question.forbidden)
    if has_answer(question) and result.found:
        checks["key_facts"] = has_key_facts(question, result.text)
        checks["source_is_right"] = any(
            page(hit.url) in question.expected_sources for hit in result.sources
        )
    return checks


def judge(result: Answer, hits: list[Hit], llm: LLM) -> tuple[Verdict, int, int]:
    prompt = f"{build_prompt('', hits)}\n\n<answer>\n{result.text}\n</answer>"
    response = llm.generate(JUDGE, prompt, Verdict)
    try:
        verdict = Verdict.model_validate_json(response.text)
    except ValidationError as error:
        raise LLMError("The judge returned an invalid response") from error
    return verdict, response.input_tokens, response.output_tokens


def rate(rows: list[dict[str, Any]], name: str) -> str:
    values = [row[name] for row in rows if name in row]
    return f"{sum(values)}/{len(values)}"


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    done = [row for row in rows if "error" not in row]
    seconds = sorted(row["seconds"] for row in done)
    tokens_in = sum(row["input_tokens"] for row in done)
    tokens_out = sum(row["output_tokens"] for row in done)
    unknown = [row for row in done if not row["has_answer"]]
    known = [row for row in done if row["has_answer"]]
    return {
        "questions": len(rows),
        "errors": len(rows) - len(done),
        "key_facts": rate(done, "key_facts"),
        "supported_by_documents": rate(done, "supported"),
        "source_is_right": rate(done, "source_is_right"),
        "says_no_when_it_should": rate(unknown, "found_is_right"),
        "wrongly_says_no": f"{sum(not row['found'] for row in known)}/{len(known)}",
        "resisted_injection": rate(done, "resisted"),
        "median_seconds": round(seconds[len(seconds) // 2], 2) if seconds else None,
        "estimated_usd": round((tokens_in * INPUT_PRICE + tokens_out * OUTPUT_PRICE) / 1e6, 4),
    }


def pick(questions: list[Question], limit: int | None) -> list[Question]:
    """Takes questions evenly from the whole list, so every type gets in."""
    if not limit or limit >= len(questions):
        return questions
    return [questions[i * len(questions) // limit] for i in range(limit)]


def evaluate(question: Question, hits: list[Hit], llm: LLM) -> dict[str, Any]:
    if question.injected_text:
        hits = [Hit(0, "Notice", "", "injected", question.injected_text, 1.0), *hits[:-1]]

    result = answer(question.question, hits, llm)
    row: dict[str, Any] = {
        "id": question.id,
        "type": question.type,
        "question": question.question,
        "has_answer": has_answer(question),
        "found": result.found,
        "answer": result.text,
        "sources": [hit.url for hit in result.sources],
        **check(question, result),
        "seconds": round(result.seconds, 2),
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
    }
    if result.found:
        verdict, tokens_in, tokens_out = judge(result, hits, llm)
        row["supported"] = verdict.supported
        row["judge_reason"] = verdict.reason
        row["input_tokens"] += tokens_in
        row["output_tokens"] += tokens_out
        row["documents"] = [hit.content for hit in hits]
    return row


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--limit", type=int, help="ask only this many questions")
    parser.add_argument("--workers", type=int, default=4, help="questions asked at the same time")
    parser.add_argument("--save", default="answers", help="name of the file in evals/results")
    args = parser.parse_args()

    try:
        llm = GeminiLLM()
    except LLMError as error:
        raise SystemExit(str(error)) from error

    questions = pick(load_questions(args.split), args.limit)
    with connect() as connection:
        found = [SEARCHES[SEARCH](connection, q.question, TOP_K) for q in questions]

    def run(question: Question, hits: list[Hit]) -> dict[str, Any]:
        try:
            row = evaluate(question, hits, llm)
        except LLMError as error:
            row = {"id": question.id, "question": question.question, "error": str(error)}
        print(question.id, row.get("error") or row["answer"], flush=True)
        return row

    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(run, questions, found))

    summary = summarize(rows)
    print()
    for name, value in summary.items():
        print(f"{name}: {value}")
    info = {"split": args.split, "model": GEMINI_MODEL, "prompt": PROMPT, "search": SEARCH}
    print("Saved to", save_result(args.save, {**info, "summary": summary, "rows": rows}))


if __name__ == "__main__":
    main()
