# Highlight-Aware Multi-Agent Auto Review

本项目面向固定论文集场景，生成带文内引用的自动综述，并对 `claim_citation` 与引用一致性进行结构化校验。当前系统重点是：

1. 固定 `topic` 下的论文集输入，而不是联网检索。
2. `architecture + representation + injection_mode` 组合驱动的研究亮点实验变量；多智能体运行时会把它编译成 resolved `highlight_strategy`。
3. 可落盘、可回放、可校验的中间产物。

## 当前定位

当前仓库已经具备以下稳定能力：

1. `xlsx -> papers.jsonl` 数据预处理。
2. `papers.jsonl -> reference_registry.json` 引用注册表构建。
3. 正式支持 `none / R1 / R3 / R5` 研究亮点实验条件；其中 `representation = none` 且 `injection_mode = none` 表示无 highlight 基线。
4. 6-agent 串行主流程：`planner -> comparator -> section_writer -> intro_conclusion_writer -> review_editor -> auditor`。
5. `intro_conclusion_writer` 负责 `review_title + global_storyline + 引言 + 结论 + claim links`，runtime 负责装配 `review_structured_draft`，`review_editor` 只做全文表达层修订。
6. `claim_citation`、引用一致性与 schema 校验。
7. `comparison_matrix` 已切换为按章节组织的 `section_matrices + section_claim_seeds + evidence_bank`；`section_writer` 单次调用只消费当前章节的 `section_task / section_matrix / section_claim_seed`，最终全局 `claim_citation` 由 runtime 聚合。
8. 独立单智能体基线 runner 已可按 `representation = none / r1 / r3 / r5` 运行，并输出最小可评测综述工件。
9. 多智能体与单智能体最终综述都会在落盘前统一转成《情报学报》常用的顺序编码制 `[1]` 引文，并自动追加“参考文献”列表与 `reference_citation_map.json`。
10. 已提供基于 `.env` 模型档案的主 judge CLI，可在 `DeepSeek / MiniMax / GLM / Qwen / Kimi` 间切换，对单篇综述重复评测并聚合结果。
11. 已补齐 `run_generation_matrix / run_judge_matrix / run_llm_expert_simulation / aggregate_experiment_results` 四个正式实验脚本，可批量生成 36 篇综述、108 条主评价记录与 36 条补充性评价记录。
12. workbench 配置页已收口为只读运行配置摘要；topic、模型 profile、表征方式与注入方式改由预处理、综述生成、评测、维护与校验等顶层任务入口按任务选择。

当前单次 runner 仍是“串行编排 + 可复现落盘”的实现形态，但仓库已经补齐正式实验批处理层，不再只是单 topic / 单次运行的工程原型。
`configs/run.yaml` 已移除无实际执行语义的 `execution.seeds` 占位字段；多 seed 批处理仍属于后续能力，不在当前配置面中暴露。

## 快速开始

### 环境

所有 Python 命令统一使用 `AutoReview` 环境。首次初始化可执行：

```powershell
conda create -n AutoReview --override-channels -c conda-forge --strict-channel-priority python=3.12 pip numpy scipy pandas openpyxl pydantic fastapi uvicorn python-multipart httpx python-docx -y
conda run --no-capture-output -n AutoReview python -X utf8 -m pip install langchain-openai
conda run --no-capture-output -n AutoReview python -X utf8 -m pip check
conda run --no-capture-output -n AutoReview python -X utf8 --version
```

依赖安装原则：

1. 只使用 conda-forge 创建基础环境，并优先安装科学计算、数据处理和二进制依赖。
2. `langchain-openai` 通过 `AutoReview` 环境内的 pip 安装；安装后必须运行 `pip check`。
3. 如果企业 Code Integrity 策略阻止 conda-forge SciPy 的 `_fblas`，可只将 SciPy 替换为 PyPI wheel：

```powershell
conda remove -n AutoReview scipy -y --override-channels -c conda-forge
conda run --no-capture-output -n AutoReview python -X utf8 -m pip install scipy==1.18.0
conda run --no-capture-output -n AutoReview python -X utf8 -c "from scipy import stats; print(stats.__name__)"
```

### `.env` 模型档案

`configs/run.yaml` 现在允许通过 `runtime.llm.profile` 与运行时 `--llm-profile` 切换模型档案。正式实验前，需要在项目根目录 `.env` 中准备相应的 OpenAI-compatible 档案：

```dotenv
DEEPSEEK_MODEL=...
DEEPSEEK_BASE_URL=...
DEEPSEEK_API_KEY=...

MINIMAX_MODEL=...
MINIMAX_BASE_URL=...
MINIMAX_API_KEY=...

GLM_MODEL=...
GLM_BASE_URL=...
GLM_API_KEY=...

QWEN_MODEL=...
QWEN_BASE_URL=...
QWEN_API_KEY=...

KIMI_MODEL=...
KIMI_BASE_URL=...
KIMI_API_KEY=...
```

单次 runner、主 judge 与批量实验脚本都会复用同一套 profile 解析逻辑；当前 `Qwen / Kimi` 已接入 judge / evaluation 链路。

### 主流程运行

推荐正式入口：

```powershell
conda run --no-capture-output -n AutoReview python -m review_pipeline --run-config configs/run.yaml
```

mock 冒烟：

```powershell
conda run --no-capture-output -n AutoReview python -m review_pipeline --run-config configs/run.yaml --mock
```

兼容性入口 `scripts/run_pipeline.py` 仍可用，但不再作为首选入口。

每次主流程运行在进入第一个 agent 之前都会自动写 `runs/topics/<topic_id>/multi_agent/<run_id>/manifest.json`。`scripts/freeze_config.py` 现在只作为兼容 / 调试入口，不再是推荐的手动前置步骤。

### 主流程实验组合覆盖

主流程支持在启动时显式覆盖实验组合；workbench 的“综述生成”入口就是基于这组 CLI 参数生成命令：

```powershell
conda run --no-capture-output -n AutoReview python -m review_pipeline --run-config configs/run.yaml --highlight-representation none --highlight-injection-mode none --mock
conda run --no-capture-output -n AutoReview python -m review_pipeline --run-config configs/run.yaml --highlight-representation r1 --highlight-injection-mode planner_and_section_writer --mock
```

其中：

1. `representation = none` 且 `injection_mode = none` 表示多智能体无 highlight 基线。
2. 当前 workbench 会在任务表单中选择 `topic_id / llm_profile / representation / injection_mode`，并在任务启动时转成 CLI 覆盖；不会把这组高频实验轴回写到 `configs/run.yaml`。
3. 实际生效的组合仍会写入当次 run 的 `manifest.json` / resolved config，用于复现。

同一入口现在还支持：

1. `--llm-profile`：切换当前运行使用的模型档案
2. `--run-id`：覆盖本次运行目录和 manifest 中的 `run_id`
3. `--topic-id`：覆盖本次运行消费的 `data/topics/<topic_id>/papers.jsonl`
4. `--papers-file`：在需要时覆盖当前 topic 的论文输入文件

### 单智能体基线运行

独立单智能体基线当前使用单独 CLI，不进入多智能体 `orchestrator` 主链：

```powershell
conda run -n AutoReview python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --representation none --mock
conda run -n AutoReview python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --representation r1 --llm-profile minimax --run-id exp__minimax__sa_h__run01 --mock
```

正式 live run 只需去掉 `--mock`。当前支持四种表征：

1. `none`：仅输入裁剪后的基础论文视图，不加载 `highlight_payload`
2. `r1`：给单智能体注入统一 `R1` `highlight_payload`
3. `r3`：给单智能体注入统一 `R3` `highlight_payload`
4. `r5`：给单智能体注入统一 `R5` `highlight_payload`

论文表格中的 `SA-A / SA-H` 现在更适合作为派生标签，而不是运行时真值开关。

### 多模型主 judge 评分

当前已提供独立的绝对评分 CLI，可对单篇综述切换 judge profile 并聚合结果：

```powershell
conda run -n AutoReview python scripts/run_review_absolute_judge.py --run-config configs/run.yaml --review-file runs/topics/topic_001/multi_agent/exp__deepseek__ma_a__run01/final/review_final.md --reference-registry runs/topics/topic_001/multi_agent/exp__deepseek__ma_a__run01/final/reference_registry_final.json --topic-id topic_001 --candidate-id exp__deepseek__ma_a__run01 --condition-id MA-A --repeat-count 3 --llm-profile glm
```

说明：

1. 多智能体条件通常传 `final/reference_registry_final.json`。
2. 单智能体条件通常传运行根目录下的 `reference_registry.json`。
3. 当前主 judge 协议固定为 6 维、`1-10` 分制：`coverage / contribution_recognition / cross_paper_synthesis / structure_coherence / academic_writing / grounding`。
4. 默认输出目录为 `<run_dir>/evaluation/<judge_profile>_absolute/`，其中包含每轮请求、原始响应、`judge_result_run*.json`、`aggregate.json` 与 `aggregate.csv`。
5. workbench 的“评测”入口也已提供 `review_absolute_judge` 任务。

### 正式实验矩阵脚本

仓库当前已经补齐本轮稿件所需的四个批处理脚本：

```powershell
conda run -n AutoReview python scripts/run_generation_matrix.py --run-config configs/run.yaml --generator-profiles deepseek minimax glm --repeats 3 --topic-title "自然语言处理关键任务与方法研究" --experiment-root runs --mock
conda run -n AutoReview python scripts/run_judge_matrix.py --run-config configs/run.yaml --judge-profiles glm kimi qwen --topic-id topic_001 --experiment-root runs --mock
conda run -n AutoReview python scripts/run_llm_expert_simulation.py --run-config configs/run.yaml --judge-profiles glm kimi qwen --topic-id topic_001 --experiment-root runs --mock
conda run -n AutoReview python scripts/aggregate_experiment_results.py --experiment-root runs --topic-id topic_001
```

它们分别负责：

1. 批量生成 `36` 篇综述
2. 按主 judge 新协议批量生成 `108` 条 6 维、`1-10` 分制评价记录
3. 按专家模拟新协议对 `36` 篇候选综述做全量评价，批量生成 `108` 条 3 维、`1-10` 分制评价记录；专家模拟维度为 `research_inspiration_value / reading_efficiency_gain / scholarly_support_value`
4. 导出 `experiment_summary.json` 与 `paper_tables/*.csv`

自 `2026-04-20` 起，正式实验汇总默认写入 `runs/topics/<topic_id>/summaries/`，聚合结果默认写入 `runs/topics/<topic_id>/summaries/aggregated/`。自 `2026-04-28` 起，专家角色模拟评价不再抽样，不再输出 `llm_expert_simulation_selected_candidates.csv/json`，而是直接消费主 judge 分数表中的全量候选。旧协议下已落盘的 `runs/**/evaluation/*_absolute/`、`runs/**/evaluation/*_expert_simulation/`、`runs/judge_absolute_scores.*`、`runs/llm_expert_simulation_scores.*` 与 `runs/aggregated/` 不再与当前协议兼容，重跑前应先清理。

整理历史 `runs/` 目录可使用：

```powershell
conda run -n AutoReview python scripts/reorganize_runs_layout.py --topic-id topic_001
```

### 运行前置

运行前需要准备：

1. `data/topics/<topic_id>/source_table.xlsx`（新上传 topic 的原始表格托管位置；历史 topic 可能暂时缺失）
2. `data/topics/<topic_id>/papers.jsonl`
3. `data/topics/<topic_id>/highlight_representations/manifest.json`（研究亮点表征包索引与构建记录）
4. 与本次运行 `representation` 对应的研究亮点表征文件

当本次运行选择 `representation = none` 时，runtime 不要求研究亮点表征包；其他表征条件下若表征文件或 manifest 缺失仍会直接报错。
run 级 manifest 不属于运行前置输入，而是 shared runtime phase-0 自动生成的复现快照。

### 常用辅助命令

从 Excel 生成 `papers.jsonl`：

```powershell
conda run -n AutoReview python scripts/convert_xlsx_to_papers_jsonl.py --input-xlsx data/topics/topic_001/source_table.xlsx --output-jsonl data/topics/topic_001/papers.jsonl
```

如果是历史 topic，也仍可先用仓库外部路径或当前根目录遗留的 Excel 作为 `--input-xlsx`，但新的 workbench 上传入口会统一把表格托管到 `data/topics/<topic_id>/source_table.xlsx`。

构建默认 `R1` 研究亮点表征包：

```powershell
conda run -n AutoReview python scripts/build_highlight_representation.py --topic-id topic_001 --papers-file data/topics/topic_001/papers.jsonl --output-dir data/topics/topic_001/highlight_representations
```

逐篇批量生成 `R3` 表征缓存目录：

```powershell
conda run -n AutoReview python scripts/generate_highlight_responses.py --run-config configs/run.yaml --representation r3 --output-dir data/topics/topic_001/highlight_representations/r3_responses
```

逐篇批量生成 `R5` 表征缓存目录：

```powershell
conda run -n AutoReview python scripts/generate_highlight_responses.py --run-config configs/run.yaml --representation r5 --output-dir data/topics/topic_001/highlight_representations/r5_responses
```

`scripts/generate_highlight_responses.py` 会按论文逐篇调用模型；若模型输出不满足约定 JSON 合同，会对该论文重试，不做离线兼容修补。已生成的 `<paper_id>.json` 默认会被跳过，便于断点续跑。

批量构建 `R1/R3/R5` 研究亮点表征包：

```powershell
conda run -n AutoReview python scripts/build_highlight_representation.py --topic-id topic_001 --papers-file data/topics/topic_001/papers.jsonl --output-dir data/topics/topic_001/highlight_representations --representations r1 r3 r5 --r3-response-dir data/topics/topic_001/highlight_representations/r3_responses --r5-response-dir data/topics/topic_001/highlight_representations/r5_responses
```

运行测试：

```powershell
conda run -n AutoReview python -m unittest discover -s tests -p "test_*.py"
```

导出 schema 快照：

```powershell
conda run -n AutoReview python -m review_pipeline.agent_contracts.schema_export --output-dir schemas
```

导出 agent I/O 文档：

```powershell
conda run --no-capture-output -n AutoReview python -m review_pipeline.agent_contracts.doc_export --output docs/architecture/agent-io-contracts.md
```

## 本地可视化工作台

仓库当前已经包含第一版本地可视化工作台：

1. 后端：`review_pipeline/workbench_api/` 下的 FastAPI 本地 API
2. 前端：`workbench_ui/` 下的 React + Vite + TypeScript 工作台界面
3. 页面范围：配置、预处理、综述生成、评测、维护与校验、实验对比台、运行结果

### 启动后端

```powershell
conda run -n AutoReview python scripts/run_workbench_api.py --host 127.0.0.1 --port 8000 --reload
```

### 启动前端

首次安装依赖：

```powershell
npm --prefix workbench_ui install
```

启动开发服务器：

```powershell
npm --prefix workbench_ui run dev -- --host 127.0.0.1 --port 5173
```

说明：

1. `workbench_ui/vite.config.ts` 已将 `/api` 代理到 `http://127.0.0.1:8000`
2. 因此前后端分别启动后，浏览器访问 Vite 地址即可直接调用本地 FastAPI
3. 若只做前端验证，可继续使用：

```powershell
npm --prefix workbench_ui test -- --run
npm --prefix workbench_ui run build
```

### 一键启动（Windows）

仓库根目录提供 `start_workbench.bat`。双击后会按下面顺序自动执行：

1. 打开 `Workbench API` 窗口，并运行：
   `conda run -n AutoReview python scripts/run_workbench_api.py --host 127.0.0.1 --port 8000 --reload`
2. 打开 `Workbench UI` 窗口，并运行前端开发服务器；如果 `workbench_ui/node_modules` 不存在，会先自动执行一次 `npm --prefix workbench_ui install`
3. 轮询 `http://127.0.0.1:5173/api/health`；只有当前后端都 ready 后，才自动打开 `http://127.0.0.1:5173`
4. 若 2 分钟内仍未 ready，启动脚本会停住并提示检查 `Workbench API` 和 `Workbench UI` 两个窗口中的报错
5. API 启动脚本优先使用 PATH 中的 Conda；如果当前 CMD 未初始化 Conda，则回退到 `C:\ProgramData\miniconda3\Scripts\conda.exe`

说明：
`start_workbench.bat` 内部会分别调用 `scripts/start_workbench_api.bat` 与 `scripts/start_workbench_ui.bat`，以避免 Windows 对嵌套引号和链式命令的解析问题。

停止时直接关闭 `Workbench API` 和 `Workbench UI` 两个窗口即可。

### 配置页当前边界

当前工作台默认首先进入“配置”页，但该页不再承担运行配置编辑。它只保留：

1. “表格 Topic”面板：上传 `.xlsx`、创建新的 `topic_id`、托管 `source_table.xlsx`、生成 `papers.jsonl`，并可把某个 topic 设为当前输入。
2. “运行配置摘要”：只读展示 `project.run_id`、`runtime.llm.profile/model`、`input.topic_id/papers_file` 与 `validation.thresholds.*`。
3. “未启用配置”：只读诊断区，展示当前仍不作为 Workbench 主操作项的配置快照。

模型 `base_url / api_key` 继续通过 `.env` 中的模型档案配置，不在前端页面编辑。`experiment.architecture / representation / injection_mode` 也不再保存在配置页本地状态中，而是下放到具体任务表单。

### 顶层任务入口

工作台已将原任务操作台拆成四个顶层任务入口，和“配置”“实验对比台”“运行结果”平级；所有任务启动请求都会带上外层 `topic_id`：

1. 预处理：`生成/更新标准论文语料`、`生成 R3/R5 逐篇表征缓存`、`构建研究亮点表征包`
2. 综述生成：`运行主流程`、`运行单智能体基线`、`单 agent 回放`
3. 评测：`运行综述绝对评分`、`运行模拟专家评价`
4. 维护与校验：`校验 claim_citation`、`校验引用一致性`、`导出运行时 schema`、`导出 agent 合同文档`

其中：

1. 会受研究亮点策略影响的任务在表单内选择 `representation` 和必要的 `injection_mode`。
2. 会调用大模型的任务在表单内选择 `llm_profile`，模型 endpoint 与 key 仍从 `.env` 解析。
3. `运行主流程` 会生成 `python -m review_pipeline ... --topic-id ... --llm-profile ... --highlight-representation ... --highlight-injection-mode ...`。
4. `运行单智能体基线` 会生成 `scripts/run_single_agent_baseline.py ... --topic-id ... --llm-profile ... --representation ...`。
5. `生成 R3/R5 逐篇表征缓存` 会生成 `scripts/generate_highlight_responses.py ... --llm-profile ...`。
6. 评测汇总默认写入 `runs/topics/<topic_id>/summaries/`；维护校验默认路径也从当前 topic 下的 workbench 多智能体运行目录派生，不再使用 `runs/dev_topic001` 作为 Workbench 默认值。

以下字段只在“未启用配置”只读诊断区展示：

1. `runtime.llm.provider / adapter / extra_body / stream / stream_print`
2. `runtime.orchestrator.*`
3. `experiment.highlight_strategy.strategy_id / source / notes`
4. `graph.enabled_agents / graph.revision_loops`
5. `outputs`

说明：
1. `provider` 当前主要是标签字段，真实模型调用主要由 `adapter + model + base_url + api_key_env` 决定。
2. 诊断区里的 `experiment.highlight_strategy.*` 当前是配置快照 / 兼容字段视角，不是任务表单所选实验组合的真值来源。
3. `graph.enabled_agents` 当前还不是稳定可用的执行图裁剪入口，主流程仍固定顺序执行 6 个 agent。

## 运行目录结构

当前 `runs/` 根目录已收口为 `topics/`、`archive/`、`tmp/` 三类入口。正式多智能体、正式单智能体、topic 级 summaries、归档与临时工件分别落在不同子树中：

```text
runs/
  topics/
    <topic_id>/
      multi_agent/
        <run_id>/
          manifest.json
          run_index.json
          task_history.json
          logs/
          00_prepare/
          01_planner/
          02_comparator/
          03_sections/
          04_intro_conclusion/
          05_review_editor/
          06_auditor/
          final/
      single_agent/
        <base_run_id>__<representation>/
      summaries/
        experiment_run_registry.csv
        judge_absolute_scores.csv
        judge_absolute_scores.json
        llm_expert_simulation_scores.csv
        llm_expert_simulation_scores.json
        aggregated/
        logs/
  archive/
    <legacy_dev_or_live_run>/
  tmp/
    mock/
      topics/
        <topic_id>/
    tests/
    schema_runtime/
```

其中：

1. 正式多智能体默认写入 `runs/topics/<topic_id>/multi_agent/<run_id>/`
2. 正式单智能体默认写入 `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/`
3. topic 级汇总默认写入 `runs/topics/<topic_id>/summaries/`
4. mock 与测试目录只进入 `runs/tmp/`，不再混入正式统计树
5. `archive/` 只保留历史 dev/live run，workbench 状态面板不会把它当作当前 topic 的正式 pipeline 结果

其中：

1. `run_index.json` 仍供 workbench 列表页和对比页读取 run 摘要
2. `task_history.json` 仍供任务执行历史与运行时间线使用
3. `04_intro_conclusion/review_structured_draft_v1.md` 仍是 runtime 装配出的结构化成稿，供 `review_editor` 优先消费
4. `final/review_final.md` 仍是最终交付稿；`final/` 稳定交付路径没有变化
5. 单智能体目录中的 `input_payload.json / prompt.txt / output_raw.txt / output_parsed.json / reference_registry.json / reference_citation_map.json / review_final.md` 仍保持不变，只是物理位置切到了 topic 作用域

## 仓库补充结构

在原有主流程目录之外，当前仓库还新增：

```text
review_pipeline/single_agent_baseline.py
scripts/run_single_agent_baseline.py
prompts/single_agent_review.md
review_pipeline/workbench_api/
workbench_ui/
docs/architecture/workbench-api-overview.md
```

## 文档导航

- [current-system-architecture.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/architecture/current-system-architecture.md)：当前实现态的单一解释入口。
- [agent-io-contracts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/architecture/agent-io-contracts.md)：从合同模型自动导出的 agent 输入输出字段说明。
- [03-final-research-direction-decision.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/archive/03-final-research-direction-decision.md)：研究方向与边界。
- [04-formal-research-design.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/archive/04-formal-research-design.md)：正式研究设计。
- [docs/paper_jqxb/README.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/README.md)：面向《情报学报》的论文资料目录与草稿入口。
- [07-target-multi-agent-implementation-spec.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/07-target-multi-agent-implementation-spec.md)：目标态实现规范。
- [08-开放决策清单.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/08-%E5%BC%80%E6%94%BE%E5%86%B3%E7%AD%96%E6%B8%85%E5%8D%95.md)：当前仍未拍板的开放决策清单。
- [archive/README.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/archive/README.md)：已完成 dated 计划的归档入口。

## 仓库结构

```text
configs/
data/topics/<topic_id>/
docs/
  architecture/
  paper_jqxb/
  plans/
    archive/
prompts/
review_pipeline/
schemas/
scripts/
start_workbench.bat
tests/
```

当前职责分工：

1. `review_pipeline/` 是主流程与共享运行时的真实实现中心。
2. `scripts/` 主要承担 CLI 入口、兼容层和少量未迁移脚本。
3. `docs/architecture/` 记录当前真实实现。
4. `docs/plans/` 记录目标规范、研究设计和未决事项。

## 当前已知限制

1. 主流程仍是普通 Python 串行编排，不是 `LangGraph` 图编排。
2. `scripts/freeze_config.py` 虽仍保留，但只作为兼容 / 调试 CLI，不再作为 workbench 独立高级工具暴露。
3. 独立验证脚本尚未自动并入主流程闭环。
4. 截至 2026-04-16，`comparator` 的持久化输出虽已收口为 section-scoped `comparison_matrix`，但其模型输入仍是全量章节上下文；真实 live run 的剩余上下文上限仍需继续验证。

## 2026-04-26 顶层任务入口补充

当前四类任务入口已经进一步收口为 `topic` 驱动，而不是让普通用户手填工作目录里的文件路径。

1. 各任务入口内部会先选择当前 `topic_id`，切换后会同步调用 topic 激活接口，更新 `configs/run.yaml` 中的当前输入。
2. `生成/更新标准论文语料` 不再暴露 `input_xlsx / output_jsonl`，只针对 `data/topics/<topic_id>/source_table.xlsx -> papers.jsonl`。
3. `生成 R3/R5 逐篇表征缓存` 不再暴露 `run_config / papers_file / output_dir`，只保留 `llm_profile / representation`；`run_config` 使用后端默认的 `configs/run.yaml`。
4. `构建研究亮点表征包` 不再暴露 `papers_file / output_dir`，统一使用当前 topic 下的托管路径。
5. `运行主流程` 与 `运行单智能体基线` 直接在任务表单选择 `llm_profile` 与研究亮点参数，并把 `topic_id`、profile 和策略覆盖写进实际命令。
6. `review_absolute_judge` 与 `llm_expert_simulation` 已加入“评测”分组；专家模拟默认消费当前 topic summaries 下的 judge scores。
7. `单 agent 回放` 继续保留为“综述生成”里的回放工具，不和单智能体基线共用入口。
8. `校验 claim_citation`、`校验引用一致性`、`导出运行时 schema`、`导出 agent 合同文档` 统一放在“维护与校验”分组；校验任务默认路径从当前 topic 下的 workbench 多智能体运行目录派生。
9. 任务目录左侧会按当前 topic 显示 `未处理 / 已完成 / 已过期 / 运行中 / 失败` 状态徽标。
10. 中间摘要面板会显示当前任务的输入路径、输出路径、最近处理时间，以及 `R3/R5` 的分表征状态或主流程最近一次 `run_id`。
11. 预处理页会在命令预览下方展示当前任务产物内容；文件产物直接读取，目录产物默认读取目录中的第一个可预览文件。

状态判断当前按 topic 托管产物收口：

1. `生成/更新标准论文语料`：比较 `source_table.xlsx` 与 `papers.jsonl`
2. `生成 R3/R5 逐篇表征缓存`：比较 `papers.jsonl` 与 `r3_responses/`、`r5_responses/`
3. `构建研究亮点表征包`：比较 `papers.jsonl` 与 `highlight_representations/manifest.json`
4. `运行主流程`：比较当前 topic 的 `papers.jsonl` 与最近一次 `run_index.json`
