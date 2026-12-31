#!/usr/bin/env python3
"""ht_ledger.py — 可复算台账

events only、append-only、哈希成链：任何一条被改动，verify 立刻对不上。

用法：
  python3 ht_ledger.py begin  --run-dir DIR --demand "需求一句话" [--lane L0|L1|L2]
  python3 ht_ledger.py record --run-dir DIR --type stage_result --stage 1 --verdict PASS [--anchor file:line ...] [--note "..."]
  python3 ht_ledger.py verify --run-dir DIR
  python3 ht_ledger.py show   --run-dir DIR
"""
import argparse
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

LEDGER_NAME = "ledger.jsonl"
VERDICTS = {"PASS", "PASS_WITH_NOTE", "REJECT", "BLOCKED"}


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(prev, payload):
    return hashlib.sha256((prev + "\n" + canonical(payload)).encode("utf-8")).hexdigest()


def read_ledger(run_dir):
    path = Path(run_dir) / LEDGER_NAME
    if not path.exists():
        raise SystemExit(f"台账不存在：{path}（先跑 begin）")
    records = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"台账第 {lineno} 行不是合法 JSON：{exc}")
    return records


def verify_chain(records):
    prev = ""
    for idx, rec in enumerate(records, 1):
        if rec.get("seq") != idx:
            return False, f"seq 不连续：第 {idx} 条写的是 {rec.get('seq')}"
        if rec.get("prev") != prev:
            return False, f"第 {idx} 条 prev 对不上（前面被改过或插过记录）"
        payload = {k: v for k, v in rec.items() if k != "hash"}
        if rec.get("hash") != digest(prev, payload):
            return False, f"第 {idx} 条 hash 对不上（这一条被改过）"
        prev = rec["hash"]
    return True, f"链完整，共 {len(records)} 条"


def append_record(run_dir, rec):
    path = Path(run_dir) / LEDGER_NAME
    records = []
    if path.exists():
        records = read_ledger(run_dir)
        ok, msg = verify_chain(records)
        if not ok:
            raise SystemExit(f"台账已损坏，拒绝继续写入：{msg}")
    prev = records[-1]["hash"] if records else ""
    rec = dict(rec)
    rec["seq"] = len(records) + 1
    rec["prev"] = prev
    rec["hash"] = digest(prev, rec)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def cmd_begin(args):
    run_dir = Path(args.run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    if (run_dir / LEDGER_NAME).exists():
        raise SystemExit("台账已存在：不重开；续跑直接 record")
    rec = append_record(run_dir, {
        "type": "run_start",
        "run_id": uuid.uuid4().hex[:12],
        "demand": args.demand,
        "lane": args.lane,
        "ts": now_iso(),
    })
    print(f"begin OK run_id={rec['run_id']} lane={args.lane} -> {run_dir / LEDGER_NAME}")


def cmd_record(args):
    if args.verdict and args.verdict not in VERDICTS:
        raise SystemExit(f"裁决只能是 {'/'.join(sorted(VERDICTS))}，收到：{args.verdict}")
    if args.stage is not None and args.stage not in (1, 2, 3, 4):
        raise SystemExit(f"--stage 只能是 1/2/3/4，收到：{args.stage}")
    if not (Path(args.run_dir) / LEDGER_NAME).exists():
        raise SystemExit(f"台账不存在：{Path(args.run_dir) / LEDGER_NAME}（先跑 begin）")
    rec = {"type": args.type, "ts": now_iso()}
    if args.stage is not None:
        rec["stage"] = args.stage
    if args.verdict:
        rec["verdict"] = args.verdict
    if args.anchor:
        rec["anchors"] = list(args.anchor)
    if args.note:
        rec["note"] = args.note
    out = append_record(args.run_dir, rec)
    print(f"record OK seq={out['seq']} hash={out['hash'][:12]}")


def cmd_verify(args):
    records = read_ledger(args.run_dir)
    ok, msg = verify_chain(records)
    print(("VERIFY OK " if ok else "VERIFY FAIL ") + msg)
    sys.exit(0 if ok else 1)


def cmd_show(args):
    records = read_ledger(args.run_dir)
    for rec in records:
        parts = [f"#{rec.get('seq')}", rec.get("type", "?")]
        if "stage" in rec:
            parts.append(f"stage={rec['stage']}")
        if "verdict" in rec:
            parts.append(f"verdict={rec['verdict']}")
        if rec.get("anchors"):
            parts.append("anchors=" + ",".join(rec["anchors"]))
        if rec.get("note"):
            parts.append(f"note={rec['note']}")
        if rec.get("demand"):
            parts.append(f"demand={rec['demand']}")
        if rec.get("lane"):
            parts.append(f"lane={rec['lane']}")
        print(" | ".join(parts))


def build_parser():
    ap = argparse.ArgumentParser(description="HT 家族可复算台账")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("begin", help="新建运行目录与台账")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--demand", required=True)
    p.add_argument("--lane", default="L1", choices=["L0", "L1", "L2"])
    p.set_defaults(func=cmd_begin)

    p = sub.add_parser("record", help="追加一条台账记录")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--type", required=True)
    p.add_argument("--stage", type=int)
    p.add_argument("--verdict")
    p.add_argument("--anchor", action="append")
    p.add_argument("--note")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("verify", help="重算哈希链")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("show", help="打印台账摘要")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(func=cmd_show)

    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
