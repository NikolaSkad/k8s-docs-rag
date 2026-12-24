"""Compares chunk sizes and search types on the dev questions. Refills the database."""

from evals.common import save_result
from evals.run_retrieval import evaluate
from rag.config import CHUNK_MAX_TOKENS, CHUNK_OVERLAP_TOKENS
from rag.ingest import build_chunks, save
from rag.retrieval import SEARCHES


def main() -> None:
    rows = []
    # the configured size goes last, so the database ends up with it
    sizes = [size for size in (150, 250, 400) if size != CHUNK_MAX_TOKENS] + [CHUNK_MAX_TOKENS]
    for size in sizes:
        chunks = build_chunks(size, CHUNK_OVERLAP_TOKENS)
        save(chunks)
        for search in SEARCHES:
            row = {"max_tokens": size, "chunks": len(chunks), **evaluate("dev", search)}
            rows.append(row)
            print(
                f"{size} {search:7} hit@1 {row['hit@1']} hit@5 {row['hit@5']} mrr {row['mrr']}"
                f" {row['ms_per_question']} ms missed {row['missed']}",
                flush=True,
            )
    print("Saved to", save_result("retrieval_comparison", {"rows": rows}))


if __name__ == "__main__":
    main()
