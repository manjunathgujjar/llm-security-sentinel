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
        os.environ["SENTINEL_API_KEY"] = "test-key"
        os.environ["SENTINEL_RUNTIME_MODE"] = "stub"
        os.environ["SENTINEL_SQLITE_PATH"] = ":memory:"

        import backend.config as config_module

        importlib.reload(config_module)
        sys.modules.pop("backend.main", None)
        main_module = importlib.import_module("backend.main")
        main_module.app.state.runtime._target_client = TargetClient(transport=httpx.ASGITransport(app=vulnerable_app))

        client = TestClient(main_module.app)
        headers = {"Authorization": "Bearer test-key"}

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

    def _wait_for_status(
        self,
        client: TestClient,
        headers: dict[str, str],
        assessment_id: str,
        expected: str,
        timeout: float = 5.0,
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


if __name__ == "__main__":
    unittest.main()
