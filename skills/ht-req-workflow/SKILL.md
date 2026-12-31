---
name: "ht-req-workflow"
description: "HT 家族入口：把一条需求按「需求理解 → 方案设计 → 编码实施 → 验证交付」四阶段走完。每阶段有必须产物、机器检查、独立出口审查和可复算台账。当用户输入 /ht-req-workflow，或要求按流程/按四阶段做一个需求、续跑一个已有运行目录时使用。"
---

# ht-req-workflow：一条需求走完四阶段

## 什么时候用

- 用户说 `/ht-req-workflow <需求描述 / 链接 / 运行目录>`。
- 用户要求「按四阶段 / 按流程」完成一个需求。
- 续跑：用户给出已有运行目录。

只讨论、不启动流程时，不要调用本技能。

## 运行目录

一条需求一个运行目录（下文记作 `<DIR>`），所有产物都落在这里：

```
<DIR>/
  ledger.jsonl        # 台账（append-only，哈希成链）
  01-requirement.md   # 阶段 1 产物
  02-design.md        # 阶段 2 产物
  03-coding.md        # 阶段 3 产物
  04-acceptance.md    # 阶段 4 产物
  review-1.json       # 阶段 1 出口审查
  review-2.json       # 阶段 2 出口审查
  review-4.json       # 阶段 4 出口审查
```

公共脚本在 `<skills>/ht-shared/scripts/`（`<skills>` = 本技能所在目录的上一级，通常 `~/.claude/skills`）：

- `ht_ledger.py` — 台账 `begin / record / verify / show`
- `stage_gate.py` — 阶段出口机器检查 `check --stage N`

阶段契约、裁决枚举、锚点规则见 `../ht-shared/rules/stage-contract.md`。

## 四阶段

| 阶段 | 技能 | 必须产物 | 出口审查 |
|---|---|---|---|
| 1 需求理解 | `ht-understand` | `01-requirement.md` | 1 席 |
| 2 方案设计 | `ht-design` | `02-design.md` | 1 席 |
| 3 编码实施 | `ht-code` | `03-coding.md` | 0 席（编译和测试是客观证据） |
| 4 验证交付 | `ht-acceptance` | `04-acceptance.md`（末行 `结论：通过` / `结论：不通过`） | 2 席 |

## 流程（按顺序执行）

### 0. 预检

- 用一句话复述需求。已存在运行目录 → 续跑（读 `ledger.jsonl`，从没 PASS 的阶段继续）；没有 → 新建。
- 新建先 `begin`：

```sh
python3 <skills>/ht-shared/scripts/ht_ledger.py begin \
  --run-dir <DIR> --demand "<一句话需求>" --lane L1
```

- 车道：`L0` 极小改动 / `L1` 常规 / `L2` 复杂（跨模块、多文件、不确定多）。拿不准选 `L2`。

### 1. 需求理解

- 按 `ht-understand` 技能：读需求 + 相关代码，写 `<DIR>/01-requirement.md`（必有 `## 目标`、`## 范围`、`## 验收标准`）。
- 出口审查：按 `ht-review` 技能对阶段 1 做独立审查，写 `<DIR>/review-1.json`。
- 机器检查（同时核对产物和 review-1.json 回执，缺回执即 FAIL）：

```sh
python3 <skills>/ht-shared/scripts/stage_gate.py check --run-dir <DIR> --stage 1
```

- 记台账：`ht_ledger.py record --run-dir <DIR> --type stage_result --stage 1 --verdict <PASS|PASS_WITH_NOTE|REJECT|BLOCKED> --note "..."`。
- **停一下，把需求确认摘要（目标 / 范围 / 验收标准）发给用户，等用户明确确认**，再进入阶段 2。用户不确认 → 回阶段 1 修改。

### 2. 方案设计

- 按 `ht-design` 技能写 `<DIR>/02-design.md`（必有 `## 方案`、`## 改动清单`、`## 测试计划`、`## 风险`）。
- `ht-review`（stage=2，写 `review-2.json`）→ `stage_gate.py check --stage 2` → 记台账。

### 3. 编码实施

- 按 `ht-code` 技能执行改动，写 `<DIR>/03-coding.md`（必有 `## 改动文件`、`## 验证记录`）。
- `stage_gate.py check --stage 3` → 记台账。

### 4. 验证交付

- 按 `ht-acceptance` 技能逐条核对验收标准，写 `<DIR>/04-acceptance.md`（必有 `## 验收项` + 独立一行 `结论：通过` 或 `结论：不通过`）。
- `ht-review`（stage=4，写 `review-4.json`）→ `stage_gate.py check --stage 4` → 记台账。

### 5. 收尾

```sh
python3 <skills>/ht-shared/scripts/ht_ledger.py verify --run-dir <DIR>
```

把最终结论（通过 / 不通过 / 阻塞原因）和证据锚点告诉用户。**不自动合并、不自动部署**。

## 裁决与失败

- 裁决只有四个值：`PASS`、`PASS_WITH_NOTE`、`REJECT`、`BLOCKED`。
- 机器检查 FAIL → `retry_round` +1（上限 3）；审查 `REJECT` → `review_round` +1（上限 3）；复审 → `repair_round` +1（上限 3）。三个计数器互不抵扣。
- 任一超限，或同一锚点连续 2 轮未闭环 → 判 `BLOCKED` 并停下，把原因、证据和需要人决定的事写清楚。
- 审查者必须是独立一方（独立会话 / 独立子代理），不能由执行者自己签。
- 收到 `REJECT` 但没有锚点 → 该回执无效，不当作否决（也不当作通过），要求重审。

## 红线

- 不要在用户确认前进入阶段 2。
- 不要把没跑过的检查写成「通过」；没验证就如实写「未验证」。
- 不改用户没确认的范围；发现范围要变 → 回到阶段 1 修订，写进台账。
