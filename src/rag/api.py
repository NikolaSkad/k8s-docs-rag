import logging
from collections.abc import Iterator
from functools import cache
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints

from rag.answer import answer
from rag.config import SEARCH, TOP_K
from rag.db import connect
from rag.llm import LLM, GeminiLLM, LLMError
from rag.retrieval import SEARCHES

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="k8s-docs-rag")


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class Source(BaseModel):
    title: str
    url: str


class AskResponse(BaseModel):
    answer: str
    found: bool
    sources: list[Source]


def get_connection() -> Iterator[psycopg.Connection]:
    try:
        connection = connect()
    except psycopg.OperationalError as error:
        raise HTTPException(503, "The database is not available") from error
    with connection:
        yield connection


@cache
def _gemini() -> GeminiLLM:
    return GeminiLLM()


def get_llm() -> LLM:
    try:
        return _gemini()
    except LLMError as error:
        raise HTTPException(503, str(error)) from error


Connection = Annotated[psycopg.Connection, Depends(get_connection)]


@app.get("/health")
def health(connection: Connection) -> dict[str, str]:
    connection.execute("select 1")
    return {"status": "ok"}


@app.post("/ask")
def ask(
    request: AskRequest, connection: Connection, llm: Annotated[LLM, Depends(get_llm)]
) -> AskResponse:
    hits = SEARCHES[SEARCH](connection, request.question, TOP_K)
    if not hits:
        raise HTTPException(503, "The database is empty, run python -m rag.ingest")
    try:
        result = answer(request.question, hits, llm)
    except LLMError as error:
        raise HTTPException(503, str(error)) from error

    return AskResponse(
        answer=result.text,
        found=result.found,
        sources=[
            Source(title=f"{hit.title} > {hit.heading}" if hit.heading else hit.title, url=hit.url)
            for hit in result.sources
        ],
    )
