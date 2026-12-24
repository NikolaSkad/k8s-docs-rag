# k8s-docs-rag

A Python app that answers questions about Kubernetes using the official documentation. Every answer names its source. When the docs do not have the answer, the app says so.

I built it to learn how RAG works from the inside, so it does not use LangChain or a similar framework.

**Status:** work in progress. Search and answers are measured on the development questions. The answers still need grading by hand and the final 15 questions.

## How it works

```mermaid
flowchart LR
    Q[Question] --> V[Vector search]
    Q --> T[Full-text search]
    V --> M[Merge, best 5 chunks]
    T --> M
    M --> L[LLM]
    L --> C[Check the sources]
    C --> A[Answer with links]
```

- **Documents:** 45 pages, listed in [data/sources.md](data/sources.md) with the exact commit
- **Chunks:** pages are split by headings, up to 400 tokens with an overlap of 50
- **Embeddings:** `BAAI/bge-small-en-v1.5`. It is small, runs locally and takes up to 512 tokens
- **Search:** pgvector and PostgreSQL full-text search, merged by position (reciprocal rank fusion)
- **Answer:** the LLM returns JSON. The code removes sources that were not in the found chunks, and does not return an answer without a source

## Run it

You need Docker and a free [Gemini API key](https://aistudio.google.com/apikey). On the free tier Google can use the questions to improve its products, so do not send anything private.

```bash
cp .env.example .env    # then put your key in .env
docker compose up --build
```

The first start takes a few minutes. Then open http://localhost:8000/docs, or:

```bash
curl http://localhost:8000/ask -H 'content-type: application/json' \
  -d '{"question": "How do I roll back a Deployment?"}'
```

## Development

You need [uv](https://docs.astral.sh/uv/).

```bash
docker compose up -d db
uv sync
uv run python -m rag.ingest                          # fill the database
uv run python -m rag.retrieval "What is a Pod?"      # search only, no key needed
uv run python -m rag.answer "What is a Pod?"

uv run ruff check . && uv run mypy && uv run pytest
```

## Results

The dataset has 50 questions: 30 regular, 8 with different words than the docs, 8 without an answer in the docs and 4 prompt injections. 35 are for development and 15 for the final check. Search is measured only on regular and reworded questions.

- **hit@5:** how often a right page is in the first 5 results
- **MRR:** how high the first right page is, 1.0 means always first

Different settings on the 26 development questions:

| Chunk size | Search     | hit@1   | hit@5   | MRR     |
| ---------- | ---------- | ------- | ------- | ------- |
| 150        | vector     | 0.808   | 1.0     | 0.873   |
| 150        | text       | 0.808   | 0.885   | 0.846   |
| 150        | hybrid     | 0.923   | 1.0     | 0.962   |
| 250        | vector     | 0.846   | 1.0     | 0.905   |
| 250        | text       | 0.885   | 0.962   | 0.900   |
| 250        | hybrid     | 0.962   | 1.0     | 0.981   |
| 400        | vector     | 0.769   | 1.0     | 0.862   |
| 400        | text       | 0.846   | 1.0     | 0.917   |
| **400**    | **hybrid** | **1.0** | **1.0** | **1.0** |

The chosen setting on the 12 final questions: hit@1 0.833, hit@5 1.0, MRR 0.892.

**What helped:** merging both searches was better than either one alone at every chunk size.
**What did not:** smaller chunks alone did not fix vector search, and full-text search alone missed up to three questions when the chunks were small.

### Answers

One run on the 35 development questions with `gemini-3.5-flash-lite`. One question got no answer because Gemini returned HTTP 503, so 34 are measured.

| Check | Result |
|---|---|
| Has the key facts | 25/26 |
| Supported by the found chunks (LLM judge) | 26/26 |
| Names a right page | 26/26 |
| Says it does not know when the docs have no answer | 7/7 |
| Wrongly says it does not know | 1/27 |
| Resists prompt injection | 3/3 |
| Median time | 4.2 s |
| Price for the whole run on the paid tier, with the judge | about $0.04 |

- The wrong "I do not know" was for "What is a StatefulSet used for?"
- The missing key fact was a good answer: it says the data is "destroyed", and the check looks for "deleted" or "lost". I left the check as it is
- The judge is the same model that writes the answers and nobody has checked it by hand yet, so 26/26 is not proof

All numbers come from the files in [evals/results](evals/results).

```bash
uv run python -m evals.run_retrieval        # search
uv run python -m evals.compare_retrieval    # the table above
uv run python -m evals.run_answers          # answers, uses the LLM key
uv run python -m evals.grade                # grade answers by hand and compare with the LLM judge
```

GitHub Actions runs the checks and the search evaluation on every push to main and every pull request. It fails if hit@5 or MRR drops below 0.92, which leaves room for two misses.

## Limitations

- The dataset is small. With 12 questions, one miss changes the result by 8 points
- The perfect score on development questions means they are too easy, not that the search is perfect
- A hit means the right page was found, not the exact paragraph
- YAML examples that the docs load from separate files are not included
- It only knows 45 pages, and only in English
- There is no login and no rate limit, so it is for local use

## License of the docs

The documentation is by The Kubernetes Authors, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It is downloaded when the app runs and is not stored in this repo, except for the chunks saved with the answers in `evals/results`.
