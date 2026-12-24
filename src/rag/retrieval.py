"""Finds the chunks that are closest to a question."""

import argparse
from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from psycopg.rows import class_row

from rag.config import SEARCH, TOP_K
from rag.db import connect
from rag.embeddings import embed_question


@dataclass(frozen=True)
class Hit:
    id: int
    title: str
    heading: str
    url: str
    content: str
    score: float


Search = Callable[[psycopg.Connection, str, int], list[Hit]]


def vector_search(connection: psycopg.Connection, question: str, limit: int = TOP_K) -> list[Hit]:
    # <=> is cosine distance, so 1 minus it is similarity
    sql = """
        select id, title, heading, url, content, 1 - (embedding <=> %(vector)s) as score
        from chunks
        order by embedding <=> %(vector)s
        limit %(limit)s
    """
    with connection.cursor(row_factory=class_row(Hit)) as cursor:
        return cursor.execute(sql, {"vector": embed_question(question), "limit": limit}).fetchall()


def text_search(connection: psycopg.Connection, question: str, limit: int = TOP_K) -> list[Hit]:
    # plainto_tsquery wants every word to match, which is too strict for a question
    sql = """
        with query as (
            select replace(plainto_tsquery('english', %(question)s)::text, '&', '|')::tsquery as q
        )
        select id, title, heading, url, content, ts_rank_cd(search, q, 1)::float8 as score
        from chunks, query
        where search @@ q
        order by score desc, id
        limit %(limit)s
    """
    with connection.cursor(row_factory=class_row(Hit)) as cursor:
        return cursor.execute(sql, {"question": question, "limit": limit}).fetchall()


def merge(rankings: list[list[Hit]], limit: int, k: int = 60) -> list[Hit]:
    """Reciprocal rank fusion: only the position counts, the scores are not comparable."""
    scores: dict[int, float] = {}
    hits: dict[int, Hit] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            scores[hit.id] = scores.get(hit.id, 0.0) + 1 / (k + rank)
            hits.setdefault(hit.id, hit)
    best = sorted(scores, key=lambda id: scores[id], reverse=True)[:limit]
    return [hits[id] for id in best]


def hybrid_search(connection: psycopg.Connection, question: str, limit: int = TOP_K) -> list[Hit]:
    return merge(
        [vector_search(connection, question, 20), text_search(connection, question, 20)], limit
    )


SEARCHES: dict[str, Search] = {
    "vector": vector_search,
    "text": text_search,
    "hybrid": hybrid_search,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--search", choices=SEARCHES, default=SEARCH)
    args = parser.parse_args()

    with connect() as connection:
        for hit in SEARCHES[args.search](connection, args.question, TOP_K):
            print(f"{hit.score:.3f}  {hit.title} > {hit.heading}\n       {hit.url}")


if __name__ == "__main__":
    main()
