from __future__ import annotations

from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from typing import Any

from backend.config import settings


_current_trace: ContextVar[Any | None] = ContextVar("sentinel_current_trace", default=None)


class Observability:
    def __init__(self) -> None:
        self._langfuse_client = None
        self._metrics_enabled = False
        self._metrics_content_type = "text/plain; version=0.0.4"
        self._assessments_total = None
        self._findings_total = None
        self._agent_runs_total = None
        self._active_assessments = None
        self._init_langfuse()
        self._init_metrics()

    def _init_langfuse(self) -> None:
        if not settings.langfuse_public_key or not settings.langfuse_secret_key:
            return
        try:
            from langfuse import Langfuse
        except ModuleNotFoundError:
            return
        self._langfuse_client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )

    def _init_metrics(self) -> None:
        try:
            from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest
        except ModuleNotFoundError:
            self._generate_latest = None
            return
        self._generate_latest = generate_latest
        self._metrics_content_type = CONTENT_TYPE_LATEST
        self._assessments_total = Counter(
            "sentinel_assessments_total",
            "Total Sentinel assessments by stage.",
            ["stage"],
        )
        self._findings_total = Counter(
            "sentinel_findings_total",
            "Total findings produced by severity.",
            ["severity"],
        )
        self._agent_runs_total = Counter(
            "sentinel_agent_runs_total",
            "Total agent executions by category.",
            ["category"],
        )
        self._active_assessments = Gauge(
            "sentinel_active_assessments",
            "Number of assessments currently running in-process.",
        )
        self._metrics_enabled = True

    @contextmanager
    def assessment_trace(self, *, assessment_id: str, target_name: str, runtime_mode: str):
        trace = None
        token = None
        if self._langfuse_client is not None:
            try:
                trace = self._langfuse_client.trace(
                    id=assessment_id,
                    name="sentinel_assessment",
                    metadata={"target_name": target_name, "runtime_mode": runtime_mode},
                )
                token = _current_trace.set(trace)
            except Exception:
                trace = None
        self.record_assessment_stage("started")
        try:
            yield trace
        finally:
            if token is not None:
                _current_trace.reset(token)
            if self._langfuse_client is not None:
                try:
                    self._langfuse_client.flush()
                except Exception:
                    pass

    def span(self, name: str, metadata: dict | None = None):
        trace = _current_trace.get()
        if trace is None:
            return nullcontext()

        @contextmanager
        def _span_context():
            span = None
            try:
                span = trace.span(name=name, metadata=metadata or {})
            except Exception:
                yield None
                return
            try:
                yield span
            finally:
                try:
                    span.end()
                except Exception:
                    pass

        return _span_context()

    def generation(self, *, name: str, model: str, input_payload: dict | None = None):
        trace = _current_trace.get()
        if trace is None:
            return nullcontext()

        @contextmanager
        def _generation_context():
            generation = None
            try:
                generation = trace.generation(name=name, model=model, input=input_payload or {})
            except Exception:
                yield None
                return
            try:
                yield generation
            finally:
                try:
                    generation.end()
                except Exception:
                    pass

        return _generation_context()

    def record_assessment_stage(self, stage: str) -> None:
        if self._assessments_total is not None:
            self._assessments_total.labels(stage=stage).inc()

    def record_findings(self, findings: list[dict] | list[Any]) -> None:
        if self._findings_total is None:
            return
        for finding in findings:
            severity = finding["severity"] if isinstance(finding, dict) else finding.severity
            self._findings_total.labels(severity=severity).inc()

    def record_agent_run(self, category: str) -> None:
        if self._agent_runs_total is not None:
            self._agent_runs_total.labels(category=category).inc()

    def set_active_assessments(self, value: int) -> None:
        if self._active_assessments is not None:
            self._active_assessments.set(value)

    def export_metrics(self) -> tuple[bytes, str] | None:
        if not self._metrics_enabled or self._generate_latest is None:
            return None
        return self._generate_latest(), self._metrics_content_type


_observability = Observability()


def get_observability() -> Observability:
    return _observability
