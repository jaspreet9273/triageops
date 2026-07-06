import json
import logging
import time
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_fixed

from app.config import settings
from app.observability.logging_config import log_agent_step
from app.services.circuit_breaker import CircuitBreaker, CircuitOpenError

SchemaT = TypeVar("SchemaT", bound=BaseModel)

logger = logging.getLogger("triageops.llm_client")


class LLMOutputError(Exception):
    pass


class OllamaClient:
    def __init__(self) -> None:
        self._base_url = settings.ollama_base_url
        self._model = settings.ollama_model
        self._timeout = settings.llm_timeout_seconds
        self._circuit_breaker = CircuitBreaker(
            failure_threshold=5, recovery_timeout_seconds=30.0
        )

    @retry(
        stop=stop_after_attempt(settings.llm_max_retries),
        wait=wait_fixed(1),
        retry=retry_if_exception_type(LLMOutputError),
        reraise=True,
    )
    def generate_structured(self, prompt: str, schema: type[SchemaT]) -> SchemaT:
        try:
            return self._circuit_breaker.call(lambda: self._call_model(prompt, schema))
        except CircuitOpenError as exc:
            raise LLMOutputError(f"LLM circuit breaker is open: {exc}") from exc

    def _call_model(self, prompt: str, schema: type[SchemaT]) -> SchemaT:
        start_time = time.monotonic()

        response = httpx.post(
            f"{self._base_url}/api/generate",
            json={
                "model": self._model,
                "prompt": prompt,
                "format": "json",
                "stream": False,
                "options": {"temperature": settings.llm_temperature},
            },
            timeout=self._timeout,
        )
        response.raise_for_status()
        raw_body = response.json()
        raw_output = raw_body.get("response", "")

        latency_ms = round((time.monotonic() - start_time) * 1000, 1)
        prompt_tokens = raw_body.get("prompt_eval_count")
        completion_tokens = raw_body.get("eval_count")

        log_agent_step(
            logger,
            "llm call completed",
            model=self._model,
            schema=schema.__name__,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

        try:
            parsed = json.loads(raw_output)
        except json.JSONDecodeError as exc:
            raise LLMOutputError(f"Model did not return valid JSON: {exc}") from exc

        try:
            return schema.model_validate(parsed)
        except ValidationError as exc:
            raise LLMOutputError(f"Model output failed schema validation: {exc}") from exc


llm_client = OllamaClient()
