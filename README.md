# k8s-docs-rag

A Python app that answers questions about Kubernetes using the official documentation. Every answer names its source. When the docs do not have the answer, the app says so.

I built it to learn how RAG works from the inside, without a framework.

**Status:** work in progress

## Planned flow

1. Take a question
2. Search the documentation
3. Pick the best text chunks
4. Send them to an LLM
5. Return an answer with sources

## Stack

Python, PostgreSQL with pgvector, sentence-transformers, FastAPI, GitHub Actions
