# Highlight-Aware Multi-Agent Auto Review

本项目用于在固定论文集场景下，基于 `title / abstract / highlights / metadata / reference_entry` 生成带文内引用的自动综述，并对 `claim_citation` 与引用一致性进行结构化校验。

## 1. 当前已实现能力
- `xlsx -> papers.jsonl` 数据预处理
- `papers.jsonl -> reference_registry.json` 引用注册表构建
- 5-agent 串行主流程：`planner -> comparator -> section_writer -> intro_conclusion_writer -> auditor`
- `review_pipeline/` 包层化主流程与运行时模块
- `section_writer` 当前按章节多次调用，并在运行时聚合为最终 `section_drafts` 与 `claim_citation`
- `section_writer` 当前会对 `future` / `conclusion` 章节执行一次可选的局部 grounding 修复，优先补齐 `evidence_spans` 或删除无法落证据的 supported claim
- `section_writer` 与 `intro_conclusion_writer` 当前默认生成中文学术正文；引用标签、`paper_id`、论文标题与必要英文术语可保留原文
- 5 个 agent 的主调用链已接入 `review_pipeline/agent_contracts/*.py`，由 Python 合同模型提供结构真值与运行时格式说明
- `auditor` 当前输出中的 `errors` / `warnings` 已升级为结构化 issue 对象，支持 `type / description / location / context`
- `schemas/*.schema.json` 已与合同模型导出结果同步，兼容校验链继续从这些快照文件读取
- `docs/architecture/agent-io-contracts.md` 已改为从合同模型自动导出的字段说明文档
- 运行时 schema 校验
- 全链路 `highlight_strategy` 透传与一致性检查
- LLM JSON-only 输出门控、mock 运行与流式响应聚合

## 2. 当前目录结构
```text
configs/run.yaml
data/topics/<topic_id>/
docs/architecture/current-system-architecture.md
docs/architecture/agent-io-contracts.md
docs/plans/07-target-multi-agent-implementation-spec.md
docs/plans/2026-03-17-agent-contract-model-design.md
docs/plans/2026-03-17-agent-contract-model-implementation-plan.md
docs/plans/2026-03-15-run-yaml-v2-config-design.md
docs/plans/2026-03-22-agent-runtime-modularization-design.md
docs/plans/2026-03-22-agent-runtime-modularization-implementation-plan.md
review_pipeline/
  __main__.py
  agent_contracts/
    common.py
    planner.py
    comparator.py
    section_writer.py
    intro_conclusion_writer.py
    auditor.py
    format_instructions.py
    schema_export.py
    doc_export.py
  artifacts.py
  config.py
  contracts.py
  orchestrator.py
  runtime_env.py
  data/reference_registry.py
  llm/adapter.py
  validation/schema_runtime.py
  validation/claim_citation.py
  validation/reference_consistency.py
prompts/*.md
schemas/*.schema.json
scripts/run_pipeline.py
scripts/build_reference_registry.py
scripts/llm_adapter.py
scripts/schema_runtime_validator.py
scripts/validate_claim_citation.py
scripts/validate_reference_consistency.py
scripts/freeze_config.py
scripts/convert_xlsx_to_papers_jsonl.py
tests/test_run_pipeline_mock.py
tests/test_pipeline_*.py
```

## 3. 文档导航
- `docs/plans/03-final-research-direction-decision.md`：研究方向与边界
- `docs/plans/04-formal-research-design.md`：RQ / 假设 / 实验设计 / 评测协议
- `docs/plans/2026-03-15-run-yaml-v2-config-design.md`：`run.yaml v2` 配置设计说明
- `docs/plans/2026-03-17-agent-contract-model-design.md`：agent 输入输出契约收口到 Python 合同模型的设计说明
- `docs/plans/2026-03-17-agent-contract-model-implementation-plan.md`：agent 合同模型实施计划
- `docs/plans/2026-03-22-agent-runtime-modularization-design.md`：5 个 agent 拆成独立运行模块并复用中间产物的设计说明
- `docs/plans/2026-03-22-agent-runtime-modularization-implementation-plan.md`：agent 运行模块化重构实施计划
- `docs/architecture/current-system-architecture.md`：当前实现态架构、数据流、模块职责、限制与维护规则
- `docs/architecture/agent-io-contracts.md`：从合同模型自动导出的 5 个 agent 输入输出字段说明
- `docs/plans/07-target-multi-agent-implementation-spec.md`：目标态多智能体实现规范

## 4. 环境要求
- Python 统一使用 `mac_auto_review`
- 真实模型调用时，API Key 可放在系统环境变量或项目根目录 `.env`

```powershell
conda run -n mac_auto_review python --version
```

## 5. 依赖安装顺序
1. `conda` 默认频道
2. `conda-forge`
3. `pip`
4. 如果 `pip` 仍失败，停止替代安装并改为手动安装

## 6. 运行
### 6.1 mock 主流程
```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
```

mock 产物会写入 `runs/_mock/<run_id>__mock/`。

### 6.2 真实模型主流程
```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

兼容性 wrapper `scripts/run_pipeline.py` 目前仍可用，但不再作为首选入口。

每次 agent 调用都会自动把完整 request 与原始 response 落盘到对应 `run_dir` 下的 `logs/` 目录，文件名形如 `001_planner_request.txt` 与 `001_planner_response_raw.txt`，便于调试 prompt 和排查输出格式问题。

### 6.3 单独运行某个 agent

如果要按阶段单独调试真实模型链路，建议先运行 `planner`，随后所有下游 agent 复用同一个 `--run-dir`：

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.planner --run-config configs/run.yaml --run-dir runs/dev_topic001_agents
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.comparator --run-config configs/run.yaml --run-dir runs/dev_topic001_agents
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.section_writer --run-config configs/run.yaml --run-dir runs/dev_topic001_agents
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.intro_conclusion_writer --run-config configs/run.yaml --run-dir runs/dev_topic001_agents
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.auditor --run-config configs/run.yaml --run-dir runs/dev_topic001_agents
```

若要离线冒烟，把每条命令都加上 `--mock`。

### 6.4 测试
```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

如需从合同模型重新导出仓库内的 schema 快照：
```powershell
conda run -n mac_auto_review python -m review_pipeline.agent_contracts.schema_export --output-dir schemas
```

如需从合同模型重新导出 `agent-io-contracts.md`：
```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agent_contracts.doc_export --output docs/architecture/agent-io-contracts.md
```

## 7. 当前结构说明
- `review_pipeline/orchestrator.py` 是当前主流程编排核心。
- `review_pipeline/__main__.py` 是当前正式 CLI 入口。
- `review_pipeline/config.py` 负责加载和规范化 `run.yaml v2`。
- `review_pipeline/agent_contracts/*.py` 当前已经承载 5 个 agent 主调用链的输入输出合同模型，并通过 `format_instructions.py` 在运行时生成字段说明。
- `review_pipeline/agent_contracts/schema_export.py` 负责从合同模型导出并刷新 `schemas/*.schema.json` 快照。
- `review_pipeline/agent_contracts/doc_export.py` 负责从合同模型导出并刷新 `docs/architecture/agent-io-contracts.md`。
- `review_pipeline/llm/adapter.py`、`review_pipeline/validation/*`、`review_pipeline/data/reference_registry.py` 已在 phase-2 收口为可复用包模块。
- `scripts/run_pipeline.py`、`scripts/llm_adapter.py`、`scripts/schema_runtime_validator.py`、`scripts/build_reference_registry.py`、`scripts/validate_claim_citation.py`、`scripts/validate_reference_consistency.py` 现在主要承担兼容性 wrapper。
- `scripts/freeze_config.py` 和 `scripts/convert_xlsx_to_papers_jsonl.py` 仍保留主要实现逻辑，尚未迁入包层。

## 8. `configs/run.yaml` 中常用字段
- `runtime.orchestrator.backend`：当前为 `langgraph`
- `runtime.orchestrator.graph_profile`
- `execution.mode`
- `execution.seeds`
- `graph.enabled_agents`
- `graph.revision_loops.*`
- `agents.<agent>.prompt`
- `agents.<agent>.output_schema`
- `runtime.llm.adapter`：例如 `langchain_openai.ChatOpenAI`
- `runtime.llm.model`
- `runtime.llm.base_url`
- `runtime.llm.api_key_env`
- `runtime.llm.extra_body`
- `runtime.llm.stream`
- `runtime.llm.stream_print`
- `experiment.highlight_strategy.*`

示例：

```yaml
runtime:
  orchestrator:
    backend: langgraph
    graph_profile: focused_review_v1
  llm:
    adapter: langchain_openai.ChatOpenAI
    provider: openai_compatible
    model: your-model
    base_url: https://your-compatible-endpoint/v1
    api_key_env: DASHSCOPE_API_KEY
    stream: true
    stream_print: true
    extra_body:
      enable_thinking: true
execution:
  mode: single_run
  seeds: [42, 43, 44]
graph:
  enabled_agents:
    - planner
    - comparator
agents:
  planner:
    prompt: prompts/planner.md
    output_schema: schemas/outline.schema.json
```

`.env` 示例：

```dotenv
DASHSCOPE_API_KEY=your_dashscope_api_key_here
```
