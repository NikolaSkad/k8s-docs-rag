"""The only file that knows which LLM provider is used."""

import os
import time
from dataclasses import dataclass
from typing import Protocol

from google import genai
from google.genai import types
from google.genai.interactions import Interaction
from pydantic import BaseModel

from rag.config import GEMINI_MODEL


class LLMError(Exception):
    """The model did not give a usable response."""


@dataclass(frozen=True)
class LLMResponse:
    text: str
    input_tokens: int
    output_tokens: int
    seconds: float


class LLM(Protocol):
    def generate(self, system: str, prompt: str, schema: type[BaseModel]) -> LLMResponse:
        """Returns JSON text that should match the schema."""
        ...


class GeminiLLM:
    def __init__(self, base_url: str | None = None) -> None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise LLMError("GEMINI_API_KEY is not set, see .env.example")
        self._client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(
                base_url=base_url,
                # milliseconds. A call takes 1 to 5 seconds, but some hang, so give up early
                timeout=12_000,
                # waits and tries again on rate limits and server errors
                retry_options=types.HttpRetryOptions(attempts=3),
            ),
        )

    def generate(self, system: str, prompt: str, schema: type[BaseModel]) -> LLMResponse:
        start = time.perf_counter()
        try:
            result = self._client.interactions.create(
                model=GEMINI_MODEL,
                system_instruction=system,
                input=prompt,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema.model_json_schema(),
                },
                store=False,
            )
        except Exception as error:
            # the SDK error classes for this API are private, so only the status is used
            status = getattr(error, "status_code", None)
            if status == 429:
                raise LLMError("Gemini rate limit reached, try again later") from error
            if status:
                raise LLMError(f"Gemini returned an error, HTTP {status}") from error
            raise LLMError("Gemini did not respond") from error

        assert isinstance(result, Interaction)  # it is a stream only with stream=True
        usage = result.usage
        return LLMResponse(
            text=result.output_text or "",
            input_tokens=(usage.total_input_tokens or 0) if usage else 0,
            # thinking is billed as output
            output_tokens=(usage.total_output_tokens or 0) + (usage.total_thought_tokens or 0)
            if usage
            else 0,
            seconds=time.perf_counter() - start,
        )
