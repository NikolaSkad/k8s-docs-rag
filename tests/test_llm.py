import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

from rag.answer import ModelOutput
from rag.llm import GeminiLLM, LLMError

REPLY = {
    "id": "x",
    "object": "interaction",
    "model": "gemini",
    "status": "completed",
    "steps": [{"type": "model_output", "content": [{"type": "text", "text": '{"a": 1}'}]}],
    "usage": {"total_input_tokens": 12, "total_output_tokens": 3, "total_thought_tokens": 4},
}


class FakeGemini:
    def __init__(self) -> None:
        self.statuses: list[int] = []
        self.requests: list[dict[str, Any]] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"]))
                fake.requests.append(json.loads(body))
                status = fake.statuses.pop(0) if fake.statuses else 200
                reply = REPLY if status == 200 else {"error": {"code": status, "message": "no"}}
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(reply).encode())

            def log_message(self, *args: Any) -> None:
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"


@pytest.fixture
def gemini(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeGemini]:
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    fake = FakeGemini()
    threading.Thread(target=fake.server.serve_forever, daemon=True).start()
    yield fake
    fake.server.shutdown()
    fake.server.server_close()


def test_generate(gemini: FakeGemini) -> None:
    response = GeminiLLM(gemini.url).generate("rules", "question", ModelOutput)

    assert response.text == '{"a": 1}'
    assert (response.input_tokens, response.output_tokens) == (12, 7)
    assert gemini.requests[0]["system_instruction"] == "rules"
    assert gemini.requests[0]["store"] is False


def test_rate_limit_is_retried(gemini: FakeGemini) -> None:
    gemini.statuses = [429]

    GeminiLLM(gemini.url).generate("rules", "question", ModelOutput)

    assert len(gemini.requests) == 2


def test_error_after_retries(gemini: FakeGemini) -> None:
    gemini.statuses = [429] * 10

    with pytest.raises(LLMError, match="rate limit"):
        GeminiLLM(gemini.url).generate("rules", "question", ModelOutput)


def test_missing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(LLMError, match="GEMINI_API_KEY"):
        GeminiLLM()
