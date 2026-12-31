# HT 家族 V1 · AI 研发交付工作流（公开版）

> 把「AI 说做完了」变成第三方可复算的证据链。
> 配套设计说明见 [docs/HT家族-设计公开版.md](docs/HT家族-设计公开版.md)：其中有 [三种运行模式（-s / -f / -x）对比](docs/HT家族-设计公开版.md#46-三种运行模式v1)、[落地机制清单（机制 → 解决什么问题）](docs/HT家族-设计公开版.md#51-落地机制清单机制--解决什么问题)、[参考的 Claude / Anthropic 官方资料](docs/HT家族-设计公开版.md#111-参考的-claude--anthropic-官方资料)。
>
> **这是 HT 家族 V1**。重新设计的 V2（单执行器 workflow lite，`-f` / `-x` 两种调度模式）在另一个仓库：[QijingZhu/ht-family-design-v2](https://github.com/QijingZhu/ht-family-design-v2)。

---

## 一、它解决什么问题

让 AI 写代码很快，但真正卡住交付的是这三件事：

| 问题 | 常见表现 | HT 家族怎么处理 |
|---|---|---|
| **结论不可信** | AI 说「测试通过」，没人能复验 | 每个阶段必须留下产物和机器凭证；台账逐笔落盘、哈希成链、随时可复算 |
| **改动不可控** | 改了什么、有没有改歪，没人把关 | 阶段契约写死三件事：必须产物 / 机器凭证 / 回执；缺一即 FAIL |
| **审查不独立** | 自己审自己，前提和盲区一起继承 | 出口审查必须换一个独立审查者；**先独立初判、再看对方自述**；`REJECT` 必须带锚点（文件:行号等） |
| **失败说不清** | 重试几次、卡在哪，事后没人说得出 | 三类失败分开计数（机器失败 / 审查否决 / 复审轮次），各自封顶，超限即 `BLOCKED` 转人 |

一句话：**它不试图让模型更聪明，而是把「AI 说它做完了」变成可复算的证据。**

---

## 二、里面有什么

| 路径 | 是什么 |
|---|---|
| `docs/HT家族-设计公开版.md` | 设计说明：三种运行模式（§4.6）、机制清单（§5.1）、参考的 Claude 官方资料（§11.1）、取舍和边界 |
| `skills/ht-req-workflow/` | 入口：一条需求走完四个阶段（编排） |
| `skills/ht-understand/` | 阶段 1：需求理解 |
| `skills/ht-design/` | 阶段 2：方案设计 |
| `skills/ht-code/` | 阶段 3：编码实施 |
| `skills/ht-acceptance/` | 阶段 4：验证交付 |
| `skills/ht-review/` | 出口审查：独立裁决 + 锚点纪律 |
| `skills/ht-shared/` | 共享内核：阶段契约 + 两个公共脚本（装好后不单独触发） |
| `skills/ht-shared/rules/stage-contract.md` | 阶段契约、裁决枚举、锚点规则 |
| `skills/ht-shared/scripts/ht_ledger.py` | 可复算台账：`begin / record / verify / show` |
| `skills/ht-shared/scripts/stage_gate.py` | 阶段出口机器检查：产物在不在、结论对不对 |
| `tests/` | 台账与门禁的自测（unittest） |
| `install.sh` | 一键安装 / 卸载 |

> 这是**公开核心版**：把完整版里可独立运行的最小闭环抽出来——四阶段 + 独立审查 + 可复算台账 + 阶段门禁。
> 完整版里依赖内部系统的能力（内部工单/日志/配置查询、公司内部审查矩阵等）不随本仓分发。
> 设计文档里写到的 `replay`、阶段 4 两席盲判、租约/多会话隔离、M1–M3 等机制也不随本仓实现，范围见文档顶部「关于这份文档与配套代码」。

---

## 三、一键安装

要求：有 `python3`（3.8+）。技能装到 Claude Code 的 skills 目录（默认 `~/.claude/skills`）。

```sh
git clone https://github.com/QijingZhu/ht-family-design.git
cd ht-family-design
./install.sh
```

装完会提示 7 个目录已就位（6 个技能 + 共享内核 `ht-shared`），重启会话即可在 Claude Code 里用（输入 `/ht-req-workflow`）。

其他用法：

```sh
./install.sh --dir <你的 skills 目录>   # 装到指定目录（如项目里的 .claude/skills）
./install.sh --uninstall                 # 卸载（只删本仓装进去的目录）
./install.sh --dry-run                   # 只打印会做什么，不写盘
```

安装是幂等的：重复跑只会覆盖本仓的技能目录，不碰其他技能。如果目标目录里已有同名目录但不是本仓装的，会先备份成 `<名字>.bak-<时间戳>` 再装，不直接覆盖。

---

## 四、怎么用

### 方式 1：一条需求走完四阶段

在已安装的会话里输入：

```
/ht-req-workflow 给待办工具加一个 JSON 导出功能
```

它会按顺序做：

```
预检 → 1 需求理解 → 出口审查 → 2 方案设计 → 出口审查 → 3 编码实施 → 4 验证交付 → 出口审查 → 收尾
```

- 每个阶段的产物落在运行目录里（`01-requirement.md`、`02-design.md`、`03-coding.md`、`04-acceptance.md`）。
- 阶段 1 结束时会停下，把需求确认摘要发给你，**等你确认**才进阶段 2。
- 审查由独立审查者（独立会话 / 独立子代理）按 `ht-review` 做；`REJECT` 必须带锚点，带不出锚点的不算 REJECT。
- 三类失败各自最多 3 次：机器失败、审查否决、复审轮次；任一超限 → `BLOCKED`，停给你。

### 方式 2：手动控每一步（台账 + 门禁）

```sh
SKILLS=~/.claude/skills                     # 安装目录

# 1) 建运行目录和台账
python3 $SKILLS/ht-shared/scripts/ht_ledger.py begin \
  --run-dir ./run-001 --demand "给待办工具加 JSON 导出" --lane L1

# 2) 阶段 1 产物 + 独立审查回执 review-1.json 到位后，跑阶段门禁
python3 $SKILLS/ht-shared/scripts/stage_gate.py check --run-dir ./run-001 --stage 1

# 3) 把阶段结论记进台账
python3 $SKILLS/ht-shared/scripts/ht_ledger.py record --run-dir ./run-001 \
  --type stage_result --stage 1 --verdict PASS

# 4) 随时验证台账没被动过（哈希链重算）
python3 $SKILLS/ht-shared/scripts/ht_ledger.py verify --run-dir ./run-001

# 5) 看当前进度
python3 $SKILLS/ht-shared/scripts/ht_ledger.py show --run-dir ./run-001
```

`stage_gate.py` 检查的是「事实」：这个阶段的必须产物在不在、非空、格式对不对、审查回执在不在、验收结论是不是二元的（`结论：通过` / `结论：不通过`）。它不评价内容好坏——那是审查和人的事。

### 方式 3：单独做一次出口审查

```
/ht-review run-dir=./run-001 stage=2
```

审查者会先只读产物写出**独立初判**（`verdict` + 至少一条锚点），再对照执行方的自述，落到 `run-001/review-2.json`。

---

## 五、跑自测

```sh
python3 -m unittest discover -s tests -v
```

覆盖：台账建/记/验、篡改检测、阶段门禁正反例。

---

## 六、边界（它不做什么）

- **不是无人值守**：阶段 1 结束必须人确认；`BLOCKED` 后转人；高风险决定人裁。
- **不做「多模型投票当门禁」**：不可重放、不可复算。
- **只检查可核对的事实**：产物在不在、结论是不是二元；不评判措辞好坏、不评判方案对错。
- **语义类问题机器拦不住**：要靠审查者和人。
- 机制有效性目前靠真实踩坑反证，尚未做消融实验。

---

## 许可

MIT License，见 [LICENSE](LICENSE)。
