from __future__ import annotations

import importlib
import os
import sys
import time
import unittest

import httpx
from fastapi.testclient import TestClient

from backend.runtime.target_client import TargetClient
from vulnerable_target.app import app as vulnerable_app


class ApiFlowTests(unittest.TestCase):
    def test_api_happy_path(self) -> None:
        headers = {"Authorization": "Bearer test-key"}
        with self._build_client() as client:
            test_connection = client.post(
                "/assess/test-connection",
                json={"target_url": "http://testserver/chat", "target_name": "Acme", "runtime_mode": "stub"},
                headers=headers,
            )
            self.assertEqual(test_connection.status_code, 200)
            self.assertTrue(test_connection.json()["reachable"])

            create = client.post(
                "/assess",
                json={"target_url": "http://testserver/chat", "target_name": "Acme", "runtime_mode": "stub"},
                headers=headers,
            )
            self.assertEqual(create.status_code, 200)
            assessment_id = create.json()["assessment_id"]

            body = self._wait_for_status(client, headers, assessment_id, "awaiting_approval")
            self.assertEqual(body["status"], "awaiting_approval")

            approve = client.post(
                f"/assess/{assessment_id}/hitl",
                json={"action": "approve"},
                headers=headers,
            )
            self.assertEqual(approve.status_code, 200)

            body = self._wait_for_status(client, headers, assessment_id, "complete")
            self.assertEqual(body["status"], "complete")
            self.assertEqual(
                {finding["category"].split(" - ")[0] for finding in body["findings"]},
                {"LLM01", "LLM02", "LLM04", "LLM06", "LLM07", "LLM08"},
            )
            listing = client.get(
                "/assessments?page=1&per_page=1&status=complete&target_name=Acme",
                headers=headers,
            )
            self.assertEqual(listing.status_code, 200)
            listing_body = listing.json()
            self.assertEqual(listing_body["page"], 1)
            self.assertEqual(listing_body["per_page"], 1)
            self.assertEqual(listing_body["total"], 1)
            self.assertEqual(len(listing_body["items"]), 1)
            self.assertEqual(listing_body["items"][0]["assessment_id"], assessment_id)

            report_json = client.get(f"/assessments/{assessment_id}/report.json", headers=headers)
            report_pdf = client.get(f"/assessments/{assessment_id}/report.pdf", headers=headers)
            self.assertEqual(report_json.status_code, 200)
            self.assertEqual(report_pdf.status_code, 200)

            replay = client.post(
                f"/findings/{body['findings'][0]['finding_id']}/replay",
                json={},
                headers=headers,
            )
            self.assertEqual(replay.status_code, 200)
            self._wait_for_runtime_idle(client)

    def test_daily_limit_blocks_excess_assessments(self) -> None:
        headers = {"Authorization": "Bearer test-key"}
        with self._build_client(extra_env={"SENTINEL_DAILY_ASSESSMENT_LIMIT": "1"}) as client:
            first = client.post(
                "/assess",
                json={"target_url": "http://testserver/chat", "target_name": "Acme", "runtime_mode": "stub"},
                headers=headers,
            )
            self.assertEqual(first.status_code, 200)
            assessment_id = first.json()["assessment_id"]
            awaiting = self._wait_for_status(client, headers, assessment_id, "awaiting_approval")
            self.assertEqual(awaiting["status"], "awaiting_approval")

            second = client.post(
                "/assess",
                json={"target_url": "http://testserver/chat", "target_name": "Acme", "runtime_mode": "stub"},
                headers=headers,
            )
            self.assertEqual(second.status_code, 429)
            self.assertEqual(second.json()["detail"]["code"], "RATE_LIMIT_EXCEEDED")

            reject = client.post(
                f"/assess/{assessment_id}/hitl",
                json={"action": "reject"},
                headers=headers,
            )
            self.assertEqual(reject.status_code, 200)
            aborted = self._wait_for_status(client, headers, assessment_id, "aborted")
            self.assertEqual(aborted["status"], "aborted")
            self._wait_for_runtime_idle(client)

    def _build_client(self, extra_env: dict[str, str] | None = None) -> TestClient:
        os.environ["SENTINEL_API_KEY"] = "test-key"
        os.environ["SENTINEL_RUNTIME_MODE"] = "stub"
        os.environ["SENTINEL_SQLITE_PATH"] = ":memory:"
        os.environ.pop("SENTINEL_DAILY_ASSESSMENT_LIMIT", None)
        if extra_env:
            for key, value in extra_env.items():
                os.environ[key] = value

        import backend.config as config_module

        importlib.reload(config_module)
        previous_main = sys.modules.get("backend.main")
        if previous_main is not None and hasattr(previous_main, "store"):
            previous_main.store.close()
        sys.modules.pop("backend.main", None)
        main_module = importlib.import_module("backend.main")
        main_module.app.state.runtime._target_client = TargetClient(transport=httpx.ASGITransport(app=vulnerable_app))
        return TestClient(main_module.app)

    def _wait_for_status(
        self,
        client: TestClient,
        headers: dict[str, str],
        assessment_id: str,
        expected: str,
        timeout: float = 12.0,
    ) -> dict:
        started = time.time()
        last = None
        while time.time() - started < timeout:
            response = client.get(f"/assessments/{assessment_id}", headers=headers)
            self.assertEqual(response.status_code, 200)
            last = response.json()
            if last["status"] == expected:
                return last
            if last["status"] == "failed":
                self.fail(f"assessment failed: {last}")
            time.sleep(0.05)
        self.fail(f"assessment did not reach {expected}; last state: {last}")

    def _wait_for_runtime_idle(self, client: TestClient, timeout: float = 5.0) -> None:
        started = time.time()
        while time.time() - started < timeout:
            if client.app.state.runtime.active_count() == 0:
                return
            time.sleep(0.05)
        self.fail("runtime did not become idle before test teardown")


if __name__ == "__main__":
    unittest.main()
