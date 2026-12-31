---
name: "ht-shared"
description: "HT 家族的共享内核：阶段契约与两个公共脚本（可复算台账 ht_ledger.py、阶段门禁 stage_gate.py）。不单独触发，由 ht-req-workflow 等其他技能按路径引用。"
---

# ht-shared：共享内核

不是给用户直接调用的技能，而是 HT 家族其他技能共享的契约和脚本。安装时和其他技能一起复制到 `~/.claude/skills/ht-shared/`。

## 里面有什么

| 路径 | 是什么 |
|---|---|
| `rules/stage-contract.md` | 阶段契约：四个阶段的必须产物、裁决枚举、锚点规则、独立性、三计数器 |
| `scripts/ht_ledger.py` | 可复算台账：`begin / record / verify / show`（append-only，sha256 哈希链） |
| `scripts/stage_gate.py` | 阶段出口机器检查：产物在不在、非空、章节对不对、结论是不是二元 |

## 怎么被引用

其他技能里用 `<skills>/ht-shared/scripts/...` 调用（`<skills>` = 安装目录，通常是 `~/.claude/skills`）。例如：

```sh
python3 ~/.claude/skills/ht-shared/scripts/ht_ledger.py begin --run-dir ./run-001 --demand "一句话需求"
python3 ~/.claude/skills/ht-shared/scripts/stage_gate.py check --run-dir ./run-001 --stage 1
```
