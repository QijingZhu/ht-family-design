import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "skills" / "ht-shared" / "scripts" / "stage_gate.py"


def run(*args):
    return subprocess.run([sys.executable, str(GATE), *args], capture_output=True, text=True)


def write(path, text):
    Path(path).write_text(text, encoding="utf-8")


class StageGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_stage1_pass(self):
        write(Path(self.dir) / "01-requirement.md",
              "# 需求说明\n\n## 目标\n加一个导出功能，方便分享。\n\n## 范围\n- 做：导出 JSON\n- 不做：导出 CSV\n\n## 验收标准\n1. 导出文件能解析\n")
        write(Path(self.dir) / "review-1.json", json.dumps({"stage": 1, "verdict": "PASS"}))
        r = run("check", "--run-dir", self.dir, "--stage", "1")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS stage 1", r.stdout)

    def test_review_receipt_required(self):
        write(Path(self.dir) / "01-requirement.md",
              "# 需求说明\n\n## 目标\n加一个导出功能，方便分享。\n\n## 范围\n- 做：导出 JSON\n- 不做：导出 CSV\n\n## 验收标准\n1. 导出文件能解析\n")
        r = run("check", "--run-dir", self.dir, "--stage", "1")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("缺审查回执 review-1.json", r.stdout)

    def test_stage1_missing_section(self):
        write(Path(self.dir) / "01-requirement.md", "# 需求说明\n\n## 目标\n加一个导出功能，方便分享。\n\n## 范围\n- 做：导出 JSON\n")
        r = run("check", "--run-dir", self.dir, "--stage", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("缺章节「## 验收标准」", r.stdout)

    def test_stage1_missing_file(self):
        r = run("check", "--run-dir", self.dir, "--stage", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("缺必须产物", r.stdout)

    def test_stage4_conclusion_required(self):
        body = "# 验收报告\n\n## 验收项\n| # | 验收标准 | 结果 |\n|---|---|---|\n| 1 | 导出能解析 | 通过 |\n\n"
        write(Path(self.dir) / "04-acceptance.md", body)
        write(Path(self.dir) / "review-4.json", json.dumps({"stage": 4, "verdict": "PASS"}))
        r = run("check", "--run-dir", self.dir, "--stage", "4")
        self.assertEqual(r.returncode, 1)
        self.assertIn("缺二元结论", r.stdout)

        write(Path(self.dir) / "04-acceptance.md", body + "结论：通过\n")
        r = run("check", "--run-dir", self.dir, "--stage", "4")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("结论：通过", r.stdout)

    def test_review_reject_needs_anchor(self):
        write(Path(self.dir) / "02-design.md",
              "# 方案设计\n\n## 方案\n直接写文件。\n\n## 改动清单\n| 文件 | 改什么 | 为什么 |\n|---|---|---|\n| a.py | 加函数 | 需求 |\n\n## 测试计划\n| 验收 | 怎么验 | 命令 | 期望 |\n|---|---|---|---|\n| 1 | 单测 | ptest | ok |\n\n## 风险\n- 无\n")
        write(Path(self.dir) / "review-2.json", json.dumps({"stage": 2, "verdict": "REJECT"}))
        r = run("check", "--run-dir", self.dir, "--stage", "2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("没有锚点", r.stdout)

        write(Path(self.dir) / "review-2.json",
              json.dumps({"stage": 2, "verdict": "REJECT", "anchors": ["02-design.md#测试计划"]}))
        r = run("check", "--run-dir", self.dir, "--stage", "2")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_stage3_needs_no_review(self):
        write(Path(self.dir) / "03-coding.md",
              "# 编码实施\n\n## 改动文件\n| 文件 | 改了什么 |\n|---|---|\n| a.py | 加函数 |\n\n## 验证记录\n| 命令 | 退出码 | 结果 |\n|---|---|---|\n| ptest | 0 | 4 条通过 |\n")
        r = run("check", "--run-dir", self.dir, "--stage", "3")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_json_output(self):
        write(Path(self.dir) / "03-coding.md",
              "# 编码实施\n\n## 改动文件\n- a.py：新增导出函数 export_json，读取待办并写出 JSON 文件\n\n## 验证记录\n- 单测 4 条通过，退出码 0\n- 手工跑一次导出，文件内容能解析\n")
        r = run("check", "--run-dir", self.dir, "--stage", "3", "--json")
        self.assertEqual(r.returncode, 0, r.stdout)
        data = json.loads(r.stdout)
        self.assertTrue(data["ok"])


if __name__ == "__main__":
    unittest.main()
