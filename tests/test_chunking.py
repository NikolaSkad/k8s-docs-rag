import pytest

from rag.chunking import chunk_section, split_text
from rag.markdown import Section


def count(text: str) -> int:
    return len(text.split())


def section(text: str) -> Section:
    return Section("Pods", "Usage", "https://example.com", text)


def test_short_section_is_one_chunk() -> None:
    chunks = chunk_section(section("one two three"), 20, 5, count)

    assert [chunk.text for chunk in chunks] == ["one two three"]
    assert chunks[0].content == "Pods > Usage\n\none two three"


def test_split_keeps_all_text() -> None:
    text = "one two\nthree four\n\nfive six seven eight nine"

    pieces = split_text(text, 3, count)

    assert "".join(pieces) == text
    assert all(count(piece) <= 3 for piece in pieces)


def test_long_section_fits_and_loses_nothing() -> None:
    words = [f"w{i}" for i in range(100)]

    chunks = chunk_section(section(" ".join(words)), 20, 5, count)

    assert len(chunks) > 1
    assert all(count(chunk.content) <= 20 for chunk in chunks)
    assert {word for chunk in chunks for word in chunk.text.split()} == set(words)


def test_chunks_overlap() -> None:
    words = " ".join(f"w{i}" for i in range(40))

    first, second = chunk_section(section(words), 30, 5, count)[:2]

    assert first.text.split()[-5:] == second.text.split()[:5]


def test_cuts_between_paragraphs() -> None:
    chunks = chunk_section(section("a b c d\n\ne f g h"), 8, 0, count)

    assert [chunk.text for chunk in chunks] == ["a b c d", "e f g h"]


def test_too_small_limit() -> None:
    with pytest.raises(ValueError):
        chunk_section(section("text"), 5, 5, count)
