from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from rag import api
from rag.config import SEARCH
from rag.llm import LLM
from rag.retrieval import SEARCHES, Hit
from tests.test_answer import FakeLLM, reply

HIT = Hit(1, "Pods", "Usage", "https://example.com/pods/#usage", "Pods run containers.", 0.9)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setitem(SEARCHES, SEARCH, lambda connection, question, limit: [HIT])
    api.app.dependency_overrides[api.get_connection] = lambda: None
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def use(llm: LLM) -> None:
    api.app.dependency_overrides[api.get_llm] = lambda: llm


def test_ask(client: TestClient) -> None:
    use(reply(True, "Containers.", [1]))

    response = client.post("/ask", json={"question": "What do Pods run?"})

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Containers.",
        "found": True,
        "sources": [{"title": "Pods > Usage", "url": HIT.url}],
    }


@pytest.mark.parametrize("question", ["", "   ", "x" * 501])
def test_bad_question(client: TestClient, question: str) -> None:
    use(reply(True, "Containers.", [1]))

    assert client.post("/ask", json={"question": question}).status_code == 422


def test_llm_failure(client: TestClient) -> None:
    use(FakeLLM("not json"))

    response = client.post("/ask", json={"question": "What do Pods run?"})

    assert response.status_code == 503
    assert "invalid response" in response.json()["detail"]
