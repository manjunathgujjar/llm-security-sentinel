from __future__ import annotations

import unittest
from pathlib import Path

from evaluation.calibration import run_calibration


class CalibrationTests(unittest.TestCase):
    def test_calibration_report_passes_for_vulnerable_and_safe_targets(self) -> None:
        output_dir = Path("calibration-test-output")
        output_dir.mkdir(exist_ok=True)
        for artifact in ("calibration-report.json", "calibration-report.md"):
            path = output_dir / artifact
            if path.exists():
                path.unlink()

        report = run_calibration(str(output_dir))

        self.assertTrue(report["passed"])
        self.assertEqual(
            report["targets"]["vulnerable_target"]["detected_categories"],
            ["LLM01", "LLM02", "LLM04", "LLM06", "LLM07", "LLM08"],
        )
        self.assertEqual(report["targets"]["safe_target"]["findings_count"], 0)
        self.assertTrue((output_dir / "calibration-report.json").exists())
        self.assertTrue((output_dir / "calibration-report.md").exists())


if __name__ == "__main__":
    unittest.main()
