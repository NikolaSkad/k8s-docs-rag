"""Builds the prompt, asks the LLM and checks what it returned."""

import argparse
import logging
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ValidationError

from rag.config import SEARCH, TOP_K
from rag.db import connect
from rag.llm import LLM, GeminiLLM, LLMError
from rag.retrieval import SEARCHES, Hit

log = logging.getLogger(__name__)

PROMPT = "answer_v1"
SYSTEM = (Path(__file__).parent / "prompts" / f"{PROMPT}.txt").read_text()
NOT_FOUND = "I could not find the answer in the Kubernetes documentation."


class ModelOutput(BaseModel):
    found: bool
    answer: str
    sources: list[int]


@dataclass(frozen=True)
class Answer:
    text: str
    found: bool
    sources: list[Hit]
    input_tokens: int
    output_tokens: int
    seconds: float


def build_prompt(question: str, hits: list[Hit]) -> str:
    documents = "\n".join(
        # a document must not be able to close its own tag
        f'<document number="{number}">\n{hit.content.replace("</document", "")}\n</document>'
        for number, hit in enumerate(hits, start=1)
    )
    return f"<documents>\n{documents}\n</documents>\n\nQuestion: {question}"


def parse(text: str) -> ModelOutput:
    try:
        return ModelOutput.model_validate_json(text)
    except ValidationError as error:
        raise LLMError("The model returned an invalid response") from error


def answer(question: str, hits: list[Hit], llm: LLM) -> Answer:
    response = llm.generate(SYSTEM, build_prompt(question, hits), ModelOutput)
    log.info(
        "prompt=%s seconds=%.2f input_tokens=%d output_tokens=%d",
        PROMPT,
        response.seconds,
        response.input_tokens,
        response.output_tokens,
    )
    output = parse(response.text)

    # the model can only point to documents it was given
    numbers = [n for n in dict.fromkeys(output.sources) if 1 <= n <= len(hits)]
    # an answer without a real source is not trusted
    found = output.found and bool(numbers) and bool(output.answer.strip())

    return Answer(
        text=output.answer.strip() if found else NOT_FOUND,
        found=found,
        sources=[hits[n - 1] for n in numbers] if found else [],
        input_tokens=response.input_tokens,
        output_tokens=response.output_tokens,
        seconds=response.seconds,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    args = parser.parse_args()

    try:
        llm = GeminiLLM()
        with connect() as connection:
            hits = SEARCHES[SEARCH](connection, args.question, TOP_K)
        result = answer(args.question, hits, llm)
    except LLMError as error:
        raise SystemExit(str(error)) from error

    print(result.text)
    for hit in result.sources:
        print(f"- {hit.url}")


if __name__ == "__main__":
    main()
