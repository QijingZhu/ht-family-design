---
name: "ht-code"
description: "HT 家族阶段 3：编码实施。按 02-design.md 的改动清单和测试计划改代码，写 03-coding.md（改动文件 / 验证记录）。当 /ht-req-workflow 进入阶段 3，或用户要求按已确认方案实施改动时使用。"
---

# ht-code：阶段 3 编码实施

## 目标

按已确认的方案改代码，**改完马上验证**，并把改动和验证记录写下来。

## 输入

- `<运行目录>/01-requirement.md`（验收标准）
- `<运行目录>/02-design.md`（改动清单 + 测试计划）

## 必须产物

`<运行目录>/03-coding.md`，必须包含以下章节：

```markdown
# 编码实施

## 改动文件
| 文件 | 改了什么 |
|---|---|
| `path/to/a.py` | …… |

## 验证记录
| 命令 | 退出码 | 结果摘要 |
|---|---|---|
| `python3 -m unittest …` | 0 | 12 条通过 |

## 偏离说明
（实施时如果和 02-design.md 不一致，写清为什么；没有就写「无」）
```

## 怎么做

1. 严格按 `02-design.md` 的改动清单动手；不做清单外的改动。
2. 边改边验证：跑测试计划里的命令，把**真实输出**记录进「验证记录」（命令、退出码、结果）。
3. 没跑过的命令不要写进验证记录；没验证的就写「未验证」。
4. 做完跑机器检查：

```sh
python3 <skills>/ht-shared/scripts/stage_gate.py check --run-dir <运行目录> --stage 3
```

5. 记台账：`ht_ledger.py record --run-dir <运行目录> --type stage_result --stage 3 --verdict PASS`。

## 红线

- 不改 `02-design.md` 没列的文件；发现必须改 → 回阶段 2 补方案。
- 测试失败就如实写失败，不写「基本通过」。
- 不做顺手重构。
