from functools import cache

import numpy as np
from numpy.typing import NDArray
from sentence_transformers import SentenceTransformer

from rag.config import EMBEDDING_MODEL

# this model was trained with an instruction in front of questions, not documents
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@cache
def _model() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL)


def count_tokens(text: str) -> int:
    return len(_model().tokenizer.encode(text, add_special_tokens=False, verbose=False))


def embed_documents(texts: list[str]) -> NDArray[np.float32]:
    return np.asarray(_model().encode(texts, normalize_embeddings=True, batch_size=32))


def embed_question(question: str) -> NDArray[np.float32]:
    return np.asarray(_model().encode(QUERY_PREFIX + question, normalize_embeddings=True))
