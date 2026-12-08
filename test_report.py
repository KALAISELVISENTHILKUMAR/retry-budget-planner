import json
from pathlib import Path
import subprocess
import sys
import unittest

from report import evaluate

ROOT = Path(__file__).resolve().parent


class ReportTests(unittest.TestCase):
    def test_demo_cli(self):
        result = subprocess.run([sys.executable, "report.py", "example.json"],
                                cwd=ROOT, check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout), json.loads(
            (ROOT / "expected.json").read_text(encoding="utf-8")
        ))

    def test_missing_file(self):
        result = subprocess.run([sys.executable, "report.py", "does-not-exist.json"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("error:", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_boundary(self):
        data = json.loads((ROOT / "example.json").read_text(encoding="utf-8"))
        data["deadline_ms"] = 199
        self.assertEqual(evaluate(data), {"attempts": [], "remaining_ms": 199})
