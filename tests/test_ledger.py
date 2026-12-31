import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "skills" / "ht-shared" / "scripts" / "ht_ledger.py"


def run(*args):
    return subprocess.run([sys.executable, str(LEDGER), *args], capture_output=True, text=True)


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = str(Path(self.tmp.name) / "run-1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_begin_record_verify(self):
        r = run("begin", "--run-dir", self.dir, "--demand", "加导出", "--lane", "L1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("begin OK", r.stdout)
        r = run("record", "--run-dir", self.dir, "--type", "stage_result",
                "--stage", "1", "--verdict", "PASS", "--anchor", "01-requirement.md#验收标准")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("verify", "--run-dir", self.dir)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("VERIFY OK", r.stdout)
        self.assertIn("共 2 条", r.stdout)
        lines = (Path(self.dir) / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[1])["verdict"], "PASS")

    def test_tamper_detected(self):
        run("begin", "--run-dir", self.dir, "--demand", "加导出")
        run("record", "--run-dir", self.dir, "--type", "stage_result", "--stage", "1", "--verdict", "PASS")
        path = Path(self.dir) / "ledger.jsonl"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace('"verdict": "PASS"', '"verdict": "FAIL"'), encoding="utf-8")
        r = run("verify", "--run-dir", self.dir)
        self.assertEqual(r.returncode, 1)
        self.assertIn("VERIFY FAIL", r.stdout)

    def test_begin_twice_rejected(self):
        run("begin", "--run-dir", self.dir, "--demand", "加导出")
        r = run("begin", "--run-dir", self.dir, "--demand", "加导出")
        self.assertNotEqual(r.returncode, 0)

    def test_bad_verdict_rejected(self):
        run("begin", "--run-dir", self.dir, "--demand", "加导出")
        r = run("record", "--run-dir", self.dir, "--type", "stage_result", "--verdict", "OK")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("裁决只能是", r.stderr)

    def test_show(self):
        run("begin", "--run-dir", self.dir, "--demand", "加导出", "--lane", "L2")
        r = run("show", "--run-dir", self.dir)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("#1 | run_start", r.stdout)
        self.assertIn("lane=L2", r.stdout)

    def test_record_requires_begin(self):
        r = run("record", "--run-dir", self.dir, "--type", "stage_result", "--verdict", "PASS")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("台账不存在", r.stderr)

    def test_bad_stage_rejected(self):
        run("begin", "--run-dir", self.dir, "--demand", "加导出")
        r = run("record", "--run-dir", self.dir, "--type", "stage_result", "--stage", "99",
                "--verdict", "PASS")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--stage 只能是", r.stderr)


if __name__ == "__main__":
    unittest.main()
