import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EVALS = Path(__file__).parent


@dataclass(frozen=True)
class Question:
    id: str
    type: str  # regular, reworded, no_answer or injection
    split: str  # dev or test
    question: str
    expected_sources: list[str]  # pages, any of them is fine
    key_facts: list[str]  # "a|b" means either one is fine
    forbidden: list[str]  # text that must not be in the answer
    injected_text: str | None  # added to the found chunks as a poisoned document


def load_questions(split: str) -> list[Question]:
    lines = (EVALS / "dataset.jsonl").read_text().splitlines()
    questions = [Question(**json.loads(line)) for line in lines]
    return [question for question in questions if question.split == split]


def page(url: str) -> str:
    return url.split("#")[0]


def save_result(name: str, result: dict[str, Any]) -> Path:
    file = EVALS / "results" / f"{name}.json"
    result = {"created": datetime.now(UTC).isoformat(timespec="seconds"), **result}
    file.write_text(json.dumps(result, indent=2) + "\n")
    return file
