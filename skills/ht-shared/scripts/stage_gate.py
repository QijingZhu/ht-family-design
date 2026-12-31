#!/usr/bin/env python3
"""stage_gate.py — 阶段出口机器检查

只看事实：必须产物在不在、必须章节有没有、二元结论对不对。
不评价内容好坏——那是审查者和人的事。

用法：
  python3 stage_gate.py check --run-dir DIR --stage 1 [--json]
退出码：0 PASS / 1 FAIL
"""
import argparse
import json
import re
import sys
from pathlib import Path

STAGES = {
    1: {"file": "01-requirement.md", "sections": ["目标", "范围", "验收标准"], "review": True},
    2: {"file": "02-design.md", "sections": ["方案", "改动清单", "测试计划", "风险"], "review": True},
    3: {"file": "03-coding.md", "sections": ["改动文件", "验证记录"], "review": False},
    4: {"file": "04-acceptance.md", "sections": ["验收项"], "review": True, "conclusion": True},
}
VERDICTS = {"PASS", "PASS_WITH_NOTE", "REJECT", "BLOCKED"}
CONCLUSION_RE = re.compile(r"^结论：(通过|不通过)\s*$")


def headings(text):
    out = []
    for line in text.splitlines():
        if line.startswith("## "):
            out.append(line[3:].strip().strip("#").strip())
    return out


def check(run_dir, stage):
    run_dir = Path(run_dir)
    spec = STAGES[stage]
    issues = []

    target = run_dir / spec["file"]
    if not target.exists():
        issues.append(f"缺必须产物 {spec['file']}")
        return issues, {}
    text = target.read_text(encoding="utf-8")
    if len(text.strip()) < 50:
        issues.append(f"{spec['file']} 内容过短（<50 字符）")
    have = headings(text)
    for sec in spec["sections"]:
        if not any(sec in h for h in have):
            issues.append(f"{spec['file']} 缺章节「## {sec}」")

    detail = {}
    if spec.get("conclusion"):
        hits = [line.strip() for line in text.splitlines() if CONCLUSION_RE.match(line.strip())]
        if not hits:
            issues.append(f"{spec['file']} 缺二元结论（独立一行：结论：通过 / 结论：不通过）")
        else:
            detail["conclusion"] = hits[-1]

    if spec.get("review"):
        review_path = run_dir / f"review-{stage}.json"
        if not review_path.exists():
            issues.append(f"缺审查回执 review-{stage}.json（{stage} 阶段出口要有独立审查）")
            detail["review_present"] = False
        else:
            try:
                review = json.loads(review_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                issues.append(f"{review_path.name} 不是合法 JSON：{exc}")
                review = None
            if review is not None:
                verdict = review.get("verdict")
                if verdict not in VERDICTS:
                    issues.append(f"review-{stage}.json 的 verdict 非法：{verdict}")
                elif verdict == "REJECT" and not review.get("anchors"):
                    issues.append(f"review-{stage}.json 是 REJECT，但没有锚点（无效否决）")
                detail["review_verdict"] = verdict
                detail["review_present"] = True

    return issues, detail


def main(argv=None):
    ap = argparse.ArgumentParser(description="HT 家族阶段出口机器检查")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--stage", type=int, required=True, choices=sorted(STAGES))
    p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    issues, detail = check(args.run_dir, args.stage)
    ok = not issues
    if args.json:
        print(json.dumps({"ok": ok, "stage": args.stage, "issues": issues, **detail}, ensure_ascii=False))
    else:
        if ok:
            extra = ""
            if detail.get("conclusion"):
                extra = f"（{detail['conclusion']}）"
            print(f"PASS stage {args.stage}{extra}")
        else:
            print(f"FAIL stage {args.stage}（{len(issues)} 项）")
            for item in issues:
                print(f"  - {item}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
