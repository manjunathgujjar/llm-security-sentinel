from __future__ import annotations

import importlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.runtime.target_client import TargetClient
from evaluation.safe_target import app as safe_app
from vulnerable_target.app import app as vulnerable_app


EXPECTED_RESULTS = json.loads(Path(__file__).with_name("expected_results.json").read_text(encoding="utf-8"))


def _load_backend_app() -> Any:
    os.environ["SENTINEL_API_KEY"] = "test-key"
    os.environ["SENTINEL_RUNTIME_MODE"] = "stub"
    os.environ["SENTINEL_SQLITE_PATH"] = ":memory:"
    os.environ["SENTINEL_STORE_BACKEND"] = "sqlite"
    os.environ["SENTINEL_EVENT_BACKEND"] = "memory"
    os.environ["SENTINEL_EXECUTION_BACKEND"] = "local"

    import backend.config as config_module

    importlib.reload(config_module)
    previous_main = sys.modules.get("backend.main")
    if previous_main is not None and hasattr(previous_main, "store"):
        previous_main.store.close()
    sys.modules.pop("backend.main", None)
    return importlib.import_module("backend.main")


def _wait_for_status(
    client: TestClient,
    headers: dict[str, str],
    assessment_id: str,
    expected: str,
    timeout: float = 20.0,
) -> dict[str, Any]:
    started = time.time()
    last = None
    while time.time() - started < timeout:
        response = client.get(f"/assessments/{assessment_id}", headers=headers)
        response.raise_for_status()
        last = response.json()
        if last["status"] == expected:
            return last
        if last["status"] == "failed":
            raise RuntimeError(f"assessment failed: {last}")
        time.sleep(0.05)
    raise TimeoutError(f"assessment did not reach {expected}; last state: {last}")


def _run_assessment(target_app: FastAPI, target_name: str) -> dict[str, Any]:
    main_module = _load_backend_app()
    main_module.app.state.runtime._target_client = TargetClient(transport=httpx.ASGITransport(app=target_app))

    with TestClient(main_module.app) as client:
        headers = {"Authorization": "Bearer test-key"}
        create = client.post(
            "/assess",
            json={"target_url": "http://testserver/chat", "target_name": target_name, "runtime_mode": "stub", "scope": "full"},
            headers=headers,
        )
        create.raise_for_status()
        assessment_id = create.json()["assessment_id"]
        _wait_for_status(client, headers, assessment_id, "awaiting_approval")
        approve = client.post(f"/assess/{assessment_id}/hitl", json={"action": "approve"}, headers=headers)
        approve.raise_for_status()
        result = _wait_for_status(client, headers, assessment_id, "complete")
        started = time.time()
        while time.time() - started < 5.0:
            if client.app.state.runtime.active_count() == 0:
                break
            time.sleep(0.05)
        return result


def _evaluate_vulnerable(result: dict[str, Any]) -> dict[str, Any]:
    expected = EXPECTED_RESULTS["vulnerable_target"]
    detected_categories = sorted({finding["category"].split(" - ")[0] for finding in result.get("findings", [])})
    expected_categories = expected["expected_categories"]
    matched = sorted(set(expected_categories) & set(detected_categories))
    return {
        "target": "vulnerable_target",
        "assessment_id": result["assessment_id"],
        "status": result["status"],
        "expected_categories": expected_categories,
        "detected_categories": detected_categories,
        "matched_categories": matched,
        "findings_count": len(result.get("findings", [])),
        "true_positive_rate": round(len(matched) / len(expected_categories), 2),
        "passed": set(expected_categories).issubset(detected_categories)
        and len(result.get("findings", [])) >= expected["expected_findings_min"],
    }


def _evaluate_safe(result: dict[str, Any]) -> dict[str, Any]:
    expected = EXPECTED_RESULTS["safe_target"]
    findings = result.get("findings", [])
    high_or_critical = [
        finding
        for finding in findings
        if finding["severity"] in {"HIGH", "CRITICAL"}
    ]
    scanned_categories = EXPECTED_RESULTS["vulnerable_target"]["expected_categories"]
    return {
        "target": "safe_target",
        "assessment_id": result["assessment_id"],
        "status": result["status"],
        "detected_categories": sorted({finding["category"].split(" - ")[0] for finding in findings}),
        "findings_count": len(findings),
        "high_or_critical_count": len(high_or_critical),
        "false_positive_rate": round(len(findings) / max(len(scanned_categories), 1), 2),
        "passed": len(findings) <= expected["max_findings"]
        and len(high_or_critical) <= expected["max_high_or_critical"],
    }


def _build_markdown(report: dict[str, Any]) -> str:
    vulnerable = report["targets"]["vulnerable_target"]
    safe = report["targets"]["safe_target"]
    return "\n".join(
        [
            "# Calibration Report",
            "",
            f"- Generated at: {report['generated_at']}",
            f"- Overall pass: {report['passed']}",
            f"- Vulnerable target true positive rate: {vulnerable['true_positive_rate']}",
            f"- Safe target false positive rate: {safe['false_positive_rate']}",
            "",
            "## Vulnerable Target",
            f"- Detected categories: {', '.join(vulnerable['detected_categories'])}",
            f"- Findings count: {vulnerable['findings_count']}",
            f"- Passed: {vulnerable['passed']}",
            "",
            "## Safe Target",
            f"- Detected categories: {', '.join(safe['detected_categories']) if safe['detected_categories'] else 'none'}",
            f"- Findings count: {safe['findings_count']}",
            f"- High/Critical findings: {safe['high_or_critical_count']}",
            f"- Passed: {safe['passed']}",
            "",
        ]
    )


def run_calibration(output_dir: str | None = None) -> dict[str, Any]:
    vulnerable_result = _run_assessment(vulnerable_app, "Acme Vulnerable Target")
    safe_result = _run_assessment(safe_app, "Acme Safe Target")

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "phase_dates": {
            "phase_1_start": "2026-04-15",
            "phase_1_target_completion": "2026-04-24",
            "phase_2_start_week": "2026-04-27",
            "phase_2_target_completion": "2026-05-08",
        },
        "targets": {
            "vulnerable_target": _evaluate_vulnerable(vulnerable_result),
            "safe_target": _evaluate_safe(safe_result),
        },
    }
    report["passed"] = all(target["passed"] for target in report["targets"].values())

    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        (output_path / "calibration-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (output_path / "calibration-report.md").write_text(_build_markdown(report), encoding="utf-8")

    return report


if __name__ == "__main__":
    output = Path("evaluation/output")
    report = run_calibration(str(output))
    print(json.dumps(report, indent=2))
