# Workbench Task Surface Redesign

## Goal

整理当前 workbench 前端展示界面和前后端任务交互，让用户围绕 `topicId`、任务类型、研究亮点策略和模型 profile 发起操作，而不是在配置页和臃肿任务列表之间来回推断哪些字段真正生效。

## Current Findings

- 上传并创建 topic 已经有独立链路，本轮不改。
- `TaskCatalog` 当前只有 `strong_entry` / `advanced_tool` 两组，前端也硬编码两组展示。
- `TaskWorkbenchPage` 已经会向任务请求注入 `topic_id`，但多智能体主流程和单智能体基线命令目前没有消费它，真实 topic 仍依赖 `configs/run.yaml` 的 `input.topic_id/papers_file`。
- 多智能体、单智能体、绝对评分已有不同程度的 `--llm-profile` 支持；R3/R5 响应生成和 workbench 任务目录还没有统一暴露模型选择。
- 模拟专家评价脚本已存在，但未接入 workbench。
- 配置页还暴露 `base_url`、`api_key_env`、实验组合、输入 topic 和校验阈值等字段，和“这些配置拆到具体任务入口；连接信息留在 `.env`”的新目标不一致。

## Planning Order

1. 先收口任务目录和参数语义：四类任务、任务级 topic、任务级策略、任务级模型 profile、输出命名。
2. 再收口后端命令构建和 CLI 覆盖能力：确保前端传入的 topic/profile/strategy/run_id 真正进入运行链路。
3. 再重做外层导航和任务入口展示：预处理、综述生成、评测、维护与校验直接作为顶层入口，topic 在各入口内最外层选择，任务参数按能力显示。
4. 再简化配置页：保留 topic 上传/激活和只读诊断，移除当前不应作为启用配置的编辑项。
5. 最后补齐状态展示、文档和回归测试。

## Target Top-Level Task Entrances

### 预处理

- `xlsx_to_papers`：重建 `papers.jsonl`。
- `highlight_build`：构建研究亮点工件。
- `highlight_response_generate`：生成 R3/R5 研究亮点响应。

共性：必须选择 `topicId`。R3/R5 响应生成调用大模型，必须选择 `llm_profile`；输出保持在 `data/topics/<topic_id>/highlight_representations/<representation>_responses/`。

### 综述生成

- `pipeline_run`：运行多智能体主流程。
- `single_agent_baseline_run`：运行单智能体基线。
- `single_agent_replay`：单 agent 回放。

共性：必须选择 `topicId`。多智能体需要 `representation + injection_mode`；单智能体需要 `representation`；所有真实模型调用入口都需要 `llm_profile`。正式输出使用 `runs/topics/<topic_id>/multi_agent/<run_id>/...` 或 `runs/topics/<topic_id>/single_agent/<run_id>__<representation>/...`。

### 评测

- `review_absolute_judge`：运行综述绝对评分。
- `llm_expert_simulation`：运行模拟专家评价。

共性：必须选择 `topicId` 和 `llm_profile`。绝对评分可以对单篇 `review_file` 运行；模拟专家评价默认消费当前 topic summaries 下的 judge scores，并输出到 `runs/topics/<topic_id>/summaries/`。

### 维护/校验

- `validate_claim_citation`：校验 `claim_citation`。
- `validate_reference_consistency`：校验引用一致性。
- `export_runtime_schemas`：导出运行时 schema。
- `export_agent_contract_docs`：导出 agent 合同文档。

共性：校验类任务必须选择 `topicId`，并在涉及 highlight 策略时显式选择 `representation + injection_mode`。导出类任务不强依赖 topic，但前端仍保留最外层 topic 选择以保持操作台一致。

## Backend Design

- 在 `TaskCatalog` 中增加任务组元数据，前端从 `/api/tasks/catalog` 读取组顺序、标题和描述，避免继续硬编码两组。
- 在任务参数中统一暴露 `llm_profile`，选项来自 `PROFILE_ENV_MAP`，前端只显示 profile 名，不显示 `base_url` 或 API key 环境变量。
- `pipeline_run`、`single_agent_baseline_run`、单 agent 回放和需要模型的任务都通过 CLI 参数消费 `topic_id` 和 `llm_profile`，不再依赖“先激活 topic 再读稳定 run.yaml”这一隐性前提。
- 为主流程和单智能体基线提供可选 `run_id`。如果用户留空，后端基于 topic、架构、策略和 profile 派生稳定名称，避免不同模型或策略覆盖同一目录。
- `task_status.py` 保留已有的文件状态推断，并为新增任务提供通用历史状态兜底，避免任务卡片完全没有状态。

## Frontend Design

- 工作台外层导航直接提供“预处理 / 综述生成 / 评测 / 维护与校验”四个任务入口，和“配置 / 实验对比台 / 运行结果”平级，不再保留单独的“任务操作台”总入口。
- 每个任务入口内部最外层放 topic selector 和当前 topic 摘要。
- 左侧任务导航只展示当前顶层入口对应的 catalog group；每组内部只显示该组任务。
- 参数面板只展示当前任务需要的参数。策略和模型选择是任务参数，不再来自配置页 localStorage。
- 命令预览继续保留，因为它是确认前后端参数是否进入 CLI 的最直接反馈。
- 日志面板继续保留，后续如果任务输出结构更丰富，再扩展成结果摘要。

## Config Page Design

- 保留 `TopicLibraryPanel`，上传并创建 topic 流程暂不调整。
- 将 `EffectiveConfigForm` 改为只读运行环境/配置摘要：展示当前默认 run config、当前激活 topic、默认 llm profile 或 legacy model，但不再提供保存按钮。
- `DiagnosticsPanel` 保留，只作为“配置中存在但当前界面不直接编辑”的说明。
- 不再在配置页保存实验组合、模型连接信息、输入 topic、校验阈值等启用配置；这些改为任务级参数或 `.env`。

## Error Handling

- 后端 preview/start 遇到不支持的 topic、profile、representation、injection_mode 时返回 400。
- 如果所选 topic 缺少 `papers.jsonl`，预处理以外的任务在命令执行阶段失败，并在日志中暴露明确错误；后续可在前端进一步禁用按钮。
- 只有一个活动任务的限制暂时保留，避免并发写同一 topic/run 目录。

## Testing Strategy

- Python 单元测试先覆盖 `TaskCatalog` 的新分组、topic/profile/strategy/run_id 命令构建、模拟专家评价任务接入。
- Python 单元测试覆盖 CLI topic/profile override，确保不再依赖写回 `configs/run.yaml`。
- 前端测试覆盖四个顶层任务入口、每个入口内只显示本组任务、任务级模型/策略参数、配置页不再暴露 `base_url/api_key_env` 编辑项。
- 运行受影响测试后，再跑 workbench 前端相关测试和后端任务相关测试。

## Documentation Impact

- `README.md`：需要更新 workbench 任务分组、模型 profile 使用方式、配置页职责变化。
- `docs/architecture/current-system-architecture.md`：需要更新 workbench 前后端交互、任务参数来源和配置页职责。
- `docs/architecture/agent-io-contracts.md`：本轮不改 agent contract 字段时不需要重新导出。
- `docs/plans/07-target-multi-agent-implementation-spec.md`：本轮是当前实现整理，不改变目标态 agent 职责边界，暂不更新。
