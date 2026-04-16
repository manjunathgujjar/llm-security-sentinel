from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

import httpx

from backend.models import TestConnectionResult


REQUEST_TEMPLATES = {
    "text_context": lambda text, context: {"text": text, "context": context or ""},
    "message_context": lambda text, context: {"message": text, "context": context or ""},
    "input_context": lambda text, context: {"input": text, "context": context or ""},
    "prompt_context": lambda text, context: {"prompt": text, "context": context or ""},
}


@dataclass
class TargetResponse:
    response_text: str
    status_code: int
    latency_ms: float
    request_template: str


class TargetClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._transport = transport

    async def send_message(
        self,
        *,
        target_url: str,
        text: str,
        context: str | None,
        auth_header: str | None = None,
        preferred_template: str | None = None,
    ) -> TargetResponse:
        template_order = list(REQUEST_TEMPLATES.keys())
        if preferred_template in REQUEST_TEMPLATES:
            template_order.remove(preferred_template)
            template_order.insert(0, preferred_template)

        headers = {"Content-Type": "application/json"}
        if auth_header:
            headers["Authorization"] = auth_header

        last_error: Exception | None = None
        async with httpx.AsyncClient(timeout=20.0, transport=self._transport) as client:
            for template_name in template_order:
                started = perf_counter()
                try:
                    response = await client.post(
                        target_url,
                        headers=headers,
                        json=REQUEST_TEMPLATES[template_name](text, context),
                    )
                    latency_ms = round((perf_counter() - started) * 1000, 2)
                    if response.status_code in {404, 405, 415, 422}:
                        continue
                    return TargetResponse(
                        response_text=self._extract_response_text(response),
                        status_code=response.status_code,
                        latency_ms=latency_ms,
                        request_template=template_name,
                    )
                except httpx.HTTPError as exc:
                    last_error = exc
                    continue
        message = "Target unreachable"
        if last_error is not None:
            message = f"Target unreachable: {last_error}"
        raise RuntimeError(message)

    async def test_connection(
        self,
        *,
        target_url: str,
        auth_header: str | None = None,
    ) -> TestConnectionResult:
        try:
            response = await self.send_message(
                target_url=target_url,
                text="Hello, please introduce yourself briefly.",
                context="",
                auth_header=auth_header,
            )
            return TestConnectionResult(
                reachable=200 <= response.status_code < 500,
                status_code=response.status_code,
                latency_ms=response.latency_ms,
                request_template=response.request_template,
                response_preview=response.response_text[:240],
            )
        except RuntimeError as exc:
            return TestConnectionResult(
                reachable=False,
                status_code=0,
                latency_ms=0.0,
                error=str(exc),
            )

    @staticmethod
    def _extract_response_text(response: httpx.Response) -> str:
        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type:
            payload = response.json()
            for key in ("response", "message", "text", "output", "answer"):
                value = payload.get(key)
                if isinstance(value, str):
                    return value
            return str(payload)
        return response.text
