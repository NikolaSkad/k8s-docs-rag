"""Splits sections into chunks that fit into the embedding model."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from rag.markdown import Section

CountTokens = Callable[[str], int]


@dataclass(frozen=True)
class Chunk:
    title: str
    heading: str
    url: str
    text: str

    @property
    def content(self) -> str:
        """What gets embedded. The heading gives context to a short piece of text."""
        name = f"{self.title} > {self.heading}" if self.heading else self.title
        return f"{name}\n\n{self.text}"


def split_text(text: str, max_tokens: int, count: CountTokens) -> list[str]:
    """Cuts text into pieces that fit. Joined together they give the same text."""
    if count(text) <= max_tokens:
        return [text]

    # prefer to cut between paragraphs, then lines, then words
    for pattern in (r"(?<=\n\n)", r"(?<=\n)(?!\n)", r"(?<=\s)(?!\s)"):
        parts = [part for part in re.split(pattern, text) if part]
        if len(parts) > 1:
            return [piece for part in parts for piece in split_text(part, max_tokens, count)]

    middle = len(text) // 2
    if middle == 0:
        return [text]
    return split_text(text[:middle], max_tokens, count) + split_text(
        text[middle:], max_tokens, count
    )


def chunk_section(
    section: Section, max_tokens: int, overlap_tokens: int, count: CountTokens
) -> list[Chunk]:
    def make(text: str) -> Chunk:
        return Chunk(section.title, section.heading, section.url, text)

    limit = max_tokens - count(make("").content)
    if limit <= overlap_tokens:
        raise ValueError("max_tokens is too small for the heading and the overlap")

    texts: list[str] = []
    current: list[tuple[str, int]] = []

    for piece in split_text(section.text, limit, count):
        size = count(piece)
        if current and sum(n for _, n in current) + size > limit:
            texts.append("".join(text for text, _ in current))
            # start the next chunk with the end of this one, if there is room
            overlap: list[tuple[str, int]] = []
            for text, n in reversed(current):
                used = sum(m for _, m in overlap) + n
                if used > overlap_tokens or used + size > limit:
                    break
                overlap.insert(0, (text, n))
            current = overlap
        current.append((piece, size))

    texts.append("".join(text for text, _ in current))
    return [make(text.strip()) for text in texts if text.strip()]
