import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL") or "postgresql://rag:rag@localhost:5433/rag"
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384

# the embedding model cuts everything after 512 tokens
CHUNK_MAX_TOKENS = 400
CHUNK_OVERLAP_TOKENS = 50

TOP_K = 5
# best result in evals/results/retrieval_comparison.json
SEARCH = "hybrid"
