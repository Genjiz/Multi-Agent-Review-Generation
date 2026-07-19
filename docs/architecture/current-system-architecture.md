# 当前系统架构

## 1. 文档定位

本文只记录已经落地并通过代码检查或自动化测试的实现态。目标约束见 `docs/specifications/target-implementation-spec.md`，快速命令见根 `README.md`。

## 2. 系统边界

项目在固定论文集上生成学术综述，并对正式生成结果进行大模型评价或无模型统计。系统不负责在线论文检索，也不把一次命令的可变参数当成实验身份。实验身份由稳定目录完整表达：方法或评价流程、API 后端和具体模型任一变化，都对应独立实验单元。

端到端边界为：

```text
data/topics/index.json + topic 输入工件
  -> methods/generation/<type>/<unit>/run.py
  -> results/generation/<type>/<unit>/<topic_id>/
  -> methods/evaluation/<type>/<unit>/run.py
  -> results/evaluation/<type>/<unit>/<topic_id>/
```

测试、恢复草稿、调试日志和 mock 不进入这条正式结果链，统一留在 `tests/` 或 `tmp/`。

## 3. 目录分层

| 路径 | 当前职责 |
|---|---|
| `methods/generation/proposed/` | 本文提出的方法；当前是固定 R1 注入的五阶段 highlight-aware 多智能体流程 |
| `methods/generation/baselines/` | 多智能体无研究亮点、单智能体无研究亮点、单智能体带 R1 三类正式基线 |
| `methods/generation/ablations/` | 消融分类已建立；当前没有已实现的正式消融单元 |
| `methods/generation/shared/` | 主题解析、稳定记录身份、结果校验和提交等与模型无关的稳定模块 |
| `methods/evaluation/llm_judges/` | GLM-5、Qwen3.5-Plus、Kimi-K2.5 三个独立绝对评分单元 |
| `methods/evaluation/expert_simulations/` | 同三种后端/模型的模拟专家评价单元 |
| `methods/evaluation/statistics/` | 不依赖外部模型的正式结果聚合 |
| `methods/evaluation/shared/` | 候选稳定身份和评估结果追加存储 |
| `results/` | 唯一正式结果树，代码分类和实验单元名与 `methods/` 一一镜像 |
| `data/topics/` | topic 索引、源表、论文 JSONL、参考注册表、R1 表征和元数据 |
| `apps/workbench/` | 本地 FastAPI 后端与 React 前端；只投影正式 topic 和固定实验单元 |
| `tools/` | 数据准备、合同导出、论文渲染和 Workbench 启动工具 |
| `tests/` | 离线单元、集成、fixture 与 fake client |
| `tmp/` | 可清理的恢复、调试和日志目录 |

## 4. 生成实验单元

当前共有 12 个生成单元：3 个 proposed 与 9 个 baseline。后端/模型组合为：

- `deepseek_official__deepseek_reasoner`
- `minimax_official__minimax_m2_7`
- `glm_relay__glm_5`

方法组合为：

- `highlight_aware_multi_agent`：五阶段 proposed，固定加载 R1。
- `multi_agent_no_highlight`：五阶段多智能体基线，不加载表征。
- `single_agent_no_highlight`：单次调用基线，不加载表征。
- `single_agent_with_highlight`：单次调用基线，固定加载 R1。

每个单元独立保留 `config.py`、`llm_client.py`、请求参数、重试和解析逻辑；没有统一模型客户端。单元入口只接收 `topic_id`、`record_id`，需要时允许显式重试损坏记录。

### 4.1 proposed 五阶段流

DeepSeek proposed 当前固定顺序为：

```text
planner -> comparator -> section_writer -> intro_conclusion_writer -> review_editor
```

R1 研究亮点注入 planner、comparator、section writer 和 intro/conclusion writer；review editor 不接收 R1。五阶段输出由实验单元内 Pydantic 合同校验，快照由 `tools/exports/export_agent_contracts.py` 生成。流程不调用独立审计智能体，正式提交由结构合同、正文长度、主张数量、注册引用和 citation map 等确定性校验控制。

### 4.2 正式生成结果

一个 topic 的一个 record 产生：

```text
results/generation/<type>/<unit>/<topic_id>/
├── records/<record_id>.json
├── reviews/<record_id>.md
├── artifacts/<record_id>__reference_registry.json
├── artifacts/<record_id>__claim_citation.json
├── artifacts/<record_id>__citation_map.json
└── stages/<record_id>__<stage>.json
```

恢复内容先写入 `tmp/resume/generation/<unit>/<topic_id>/<record_id>/`。DeepSeek proposed 单元为五个阶段分别保存包含 prompt、输入和输出合同指纹的已校验检查点；指纹一致时重试复用，任一输入、prompt 或合同变化时只重跑受影响阶段及其下游。确定性校验未通过的 bundle 只保留在恢复区供诊断，不提交 completed record。

所有必需工件通过校验后，正式工件逐项替换并最后写 completed record；有效 completed record 默认跳过。损坏记录默认报错，只有显式重试才会移入 `tmp/debug/quarantine/`。DeepSeek proposed 会在正式提交前拒绝错误的 section 字段、空正文、过少可核查主张、过短终稿和被 editor 全部删除的 `@paper_id` 引用。

## 5. 数据输入

`data/topics/index.json` 是 topic ID 到物理目录的唯一解析入口，代码不会根据名称猜目录。每个可运行 topic 至少需要：

- `source_table.xlsx`
- `papers.jsonl`
- `topic_manifest.json`
- `reference_registry.json`
- `highlight_representations/r1_author_highlights.json`（带 R1 的方法需要）

`tools.data.prepare_topic` 负责从源表生成或校验这些数据工件。该工具只写 `data/`，不写正式结果。

## 6. 评估

评估候选身份固定为：

```text
generation_type + generation_unit_id + topic_id + record_id
```

LLM 评估单元读取对应正式生成记录，结果追加到：

```text
results/evaluation/<evaluation_type>/<evaluation_unit_id>/<topic_id>/
├── scores.jsonl
├── requests/
└── responses/
```

已有 completed 候选默认跳过。`experiment_aggregation` 只用 Python 标准库扫描 `results/evaluation/**/scores.jsonl`，不会导入 NumPy/SciPy，也不会扫描 `tmp/`。

## 7. Workbench

Workbench 不是实验方法代码：

- 后端从 `data/topics/index.json` 枚举主题。
- 后端从 `methods/generation/{proposed,baselines,ablations}/` 枚举带 `run.py` 的稳定实验单元。
- 命令预览只包含固定模块入口、topic ID 和 record ID。
- 前端展示实验身份和正式结果边界，不提供动态 profile、架构或表征组合。
- 启动与轮询日志写入 `tmp/logs/workbench/`。

## 8. 配置与网络

每个调用外部模型的单元通过自己的 `config.py` 集中读取 `.env` 中对应后端/模型变量。`.env.example` 提供 Base URL、API style 和具体模型名；所有 API Key 示例值为空。

DeepSeek、MiniMax、GLM relay、Qwen 和 Kimi relay 运行时不设置本机 HTTP 代理。只有未来或现存的 Gemini official 单元可以按 AGENTS.md 在当前进程设置本机代理。

## 9. 已验证状态与限制

截至 2026-07-20，已验证：

- 12 个生成单元的入口、固定方法行为和配置身份测试。
- 6 个 LLM 评估单元与 1 个无模型统计单元的离线测试。
- `topic_001` 使用 50 篇真实输入和 fake client 的新 proposed 端到端回归。
- Workbench 后端测试、前端 14 项测试和 TypeScript 生产构建。
- Windows `AutoReview` 环境可通过绝对 Conda 路径启动，避免依赖 CMD 的 PATH 初始化。
- DeepSeek official proposed 单元已使用五阶段恢复检查点正式提交 `topic_002/review_001`：终稿 4970 字符，登记 50 篇论文，包含 66 条主张和 47 个唯一正文引用；正文引用、claim-citation 与 citation map 均未出现未登记 ID。
- `topic_002/review_001` 的正式目录包含 1 篇 review、1 条 completed record、3 个结构化 artifact 和 5 个 stage 文件，不包含 auditor 或 audit artifact；重复运行返回 `skipped`，前后 10 个文件的 SHA-256 均未变化。

旧 `runs/` 运行树已在上述正式结果验收后删除。当前生成质量门禁属于确定性结构与引用校验，不等同于事实正确性或证据蕴含判断；未来若引入会驱动受约束修订的证据核验智能体，应建立新的方法身份和实验单元。
