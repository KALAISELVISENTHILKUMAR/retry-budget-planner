import json
from pathlib import Path
import subprocess
import sys
import unittest


def run(raw):
    return subprocess.run([sys.executable,"measurements.py","example.json","-"], cwd=Path(__file__).parent,
                          input=raw, capture_output=True, text=True, timeout=5)


class MeasurementTests(unittest.TestCase):
    def test_replays_export(self):
        result = run(Path(__file__).with_name("measurements.ndjson").read_text())
        self.assertEqual(result.returncode,1,result.stderr)
        a,b = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(a["status"],"pass")
        self.assertEqual(b["violations"][0]["rule"],"backoff_short")

    def test_wall_deadline_attempt_count_and_retry_after_success(self):
        samples = [{"start_ms":i*300,"finish_ms":i*300+250,
                    "result":"success" if i==0 else "timeout"} for i in range(6)]
        result = run(json.dumps({"id":"slow","attempts":samples}) + "\n")
        self.assertEqual(result.returncode,1,result.stderr)
        checks = {v["rule"] for v in json.loads(result.stdout)["violations"]}
        self.assertEqual(checks,{"deadline_exceeded","attempt_cap_exceeded","retry_after_success",
                                 "backoff_short","timeout_exceeded"})

    def test_locally_exported_overlap_is_invalid(self):
        attempts = [{"start_ms":0,"finish_ms":20,"result":"error"},{"start_ms":10,"finish_ms":20,"result":"error"}]
        result = run(json.dumps({"id":"overlap","attempts":attempts}) + "\n")
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"],"invalid")

    def test_empty_and_oversized_fail_closed(self):
        self.assertEqual(run("").returncode,2)
        self.assertEqual(run(" "*(256*1024+1)).returncode,2)
