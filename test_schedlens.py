import json
import subprocess
import sys
import unittest
from pathlib import Path

from schedlens import analyze, bucket, read_csv

HERE = Path(__file__).parent

class SchedLensTest(unittest.TestCase):
    def test_demo(self):
        result = analyze(read_csv(HERE / "synthetic.csv", 7))
        self.assertEqual(result["observed_ns"], 18_000_000)
        self.assertEqual(result["incomplete_rows_not_counted"], 1)
        self.assertEqual(result["states"]["runnable"],
                         {"total_ns": 9_000_000, "longest_ns": 8_000_000, "slices": 2})
        self.assertEqual(result["states"]["sleeping"]["total_ns"], 4_000_000)
        self.assertEqual(result["states"]["running"]["total_ns"], 3_000_000)

    def test_half_open_window(self):
        result = analyze(read_csv(HERE / "synthetic.csv", 7), 8_000_000, 12_000_000)
        self.assertEqual(result["observed_ns"], 4_000_000)
        self.assertEqual(result["states"]["runnable"]["total_ns"], 1_000_000)
        self.assertEqual(result["states"]["sleeping"]["total_ns"], 1_000_000)

    def test_other_and_unfinished(self):
        self.assertEqual(bucket("DK"), "uninterruptible")
        self.assertEqual(bucket("W"), "other")
        self.assertEqual(analyze([(9, -1, "S")], 1, 9)["incomplete_rows_not_counted"], 0)
        self.assertEqual(analyze([])["observed_ns"], 0)

    def test_cli(self):
        raw = subprocess.check_output([sys.executable, str(HERE / "schedlens.py"),
            "--csv", str(HERE / "synthetic.csv"), "--utid", "9"])
        self.assertEqual(json.loads(raw)["states"]["sleeping"]["total_ns"], 21_000_000)

if __name__ == "__main__":
    unittest.main()
