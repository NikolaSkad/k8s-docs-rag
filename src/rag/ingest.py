"""Downloads the docs, splits them and fills the database."""

import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen

from rag.chunking import Chunk, chunk_section
from rag.config import CHUNK_MAX_TOKENS, CHUNK_OVERLAP_TOKENS, ROOT
from rag.db import connect
from rag.embeddings import count_tokens, embed_documents
from rag.markdown import Section, parse_page

SOURCES = ROOT / "data" / "sources.md"
RAW = ROOT / "data" / "raw"


def read_sources() -> tuple[str, list[str]]:
    text = SOURCES.read_text()
    commit = re.search(r"Commit: `(\w+)`", text)
    if not commit:
        raise ValueError("no commit in data/sources.md")
    return commit[1], re.findall(r"^- `(\S+\.md)`$", text, flags=re.MULTILINE)


def load_page(commit: str, path: str) -> str:
    """Returns the page, from disk if it was already downloaded."""
    file = RAW / commit / path
    if not file.exists():
        url = (
            f"https://raw.githubusercontent.com/kubernetes/website/{commit}/content/en/docs/{path}"
        )
        with urlopen(url, timeout=30) as response:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(response.read())
    return file.read_text()


def load_sections() -> list[Section]:
    commit, paths = read_sources()
    with ThreadPoolExecutor(8) as pool:
        pages = list(pool.map(lambda path: load_page(commit, path), paths))
    return [
        section for path, raw in zip(paths, pages, strict=True) for section in parse_page(path, raw)
    ]


def build_chunks(max_tokens: int, overlap_tokens: int) -> list[Chunk]:
    return [
        chunk
        for section in load_sections()
        for chunk in chunk_section(section, max_tokens, overlap_tokens, count_tokens)
    ]


def save(chunks: list[Chunk]) -> None:
    vectors = embed_documents([chunk.content for chunk in chunks])
    # one transaction, so a second run replaces the rows instead of adding copies
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute("delete from chunks")
        cursor.executemany(
            "insert into chunks (title, heading, url, content, embedding)"
            " values (%s, %s, %s, %s, %s)",
            [
                (chunk.title, chunk.heading, chunk.url, chunk.content, vector)
                for chunk, vector in zip(chunks, vectors, strict=True)
            ],
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-tokens", type=int, default=CHUNK_MAX_TOKENS)
    parser.add_argument("--overlap", type=int, default=CHUNK_OVERLAP_TOKENS)
    parser.add_argument("--if-empty", action="store_true", help="do nothing if there is data")
    args = parser.parse_args()

    if args.if_empty:
        with connect() as connection:
            if connection.execute("select 1 from chunks limit 1").fetchone():
                print("The database already has data")
                return

    chunks = build_chunks(args.max_tokens, args.overlap)
    save(chunks)
    print(f"Saved {len(chunks)} chunks")


if __name__ == "__main__":
    main()
