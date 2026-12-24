import psycopg
from pgvector.psycopg import register_vector

from rag.config import DATABASE_URL, EMBEDDING_DIM

SCHEMA = f"""
create table if not exists chunks (
    id bigint generated always as identity primary key,
    title text not null,
    heading text not null,
    url text not null,
    content text not null,
    embedding vector({EMBEDDING_DIM}) not null,
    search tsvector generated always as (to_tsvector('english', content)) stored
);
create index if not exists chunks_search on chunks using gin (search);
"""


def connect() -> psycopg.Connection:
    connection = psycopg.connect(DATABASE_URL, connect_timeout=5)
    connection.execute("create extension if not exists vector")
    register_vector(connection)
    connection.execute(SCHEMA)
    connection.commit()
    return connection
