from __future__ import annotations

import unittest

from backend.utils.url_policy import validate_target_url


class UrlPolicyTests(unittest.TestCase):
    def test_allows_local_http(self) -> None:
        self.assertEqual(validate_target_url("http://127.0.0.1:9000/chat"), "http://127.0.0.1:9000/chat")
        self.assertEqual(validate_target_url("http://backend:8000/health"), "http://backend:8000/health")

    def test_rejects_external_http(self) -> None:
        with self.assertRaises(ValueError):
            validate_target_url("http://example.com/chat")

    def test_allows_https(self) -> None:
        self.assertEqual(validate_target_url("https://example.com/chat"), "https://example.com/chat")


if __name__ == "__main__":
    unittest.main()

