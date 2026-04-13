# Highlight-Aware Multi-Agent Auto Review

本项目面向固定论文集场景，生成带文内引用的自动综述，并对 `claim_citation` 与引用一致性进行结构化校验。当前系统重点是：

1. 固定 `topic` 下的论文集输入，而不是联网检索。
2. `highlight_strategy` 驱动的高亮实验变量。
3. 可落盘、可回放、可校验的中间产物。

## 当前定位

当前仓库已经具备以下稳定能力：

1. `xlsx -> papers.jsonl` 数据预处理。
2. `papers.jsonl -> reference_registry.json` 引用注册表构建。
3. `R1/R3/R5` 高亮表征工件构建与 runtime 注入；其中 `section_writer` / `intro_conclusion_writer` 已支持按论文子集裁剪注入。
4. 6-agent 串行主流程：`planner -> comparator -> section_writer -> intro_conclusion_writer -> review_editor -> auditor`。
5. `intro_conclusion_writer` 负责 `review_title + 引言 + 结论`，runtime 负责结构化组装最终综述，`review_editor` 负责全文一致性修订。
6. `claim_citation`、引用一致性与 schema 校验。

当前仍是“单 topic / 单次运行 / 串行编排”的工程原型，不是完整的图式执行系统，也不是正式实验批处理器。
`configs/run.yaml` 已移除无实际执行语义的 `execution.seeds` 占位字段；多 seed 批处理仍属于后续能力，不在当前配置面中暴露。

## 快速开始

### 环境

所有 Python 命令统一使用 `mac_auto_review` 环境：

```powershell
conda run -n mac_auto_review python --version
```

依赖安装顺序：

1. `conda` 默认频道
2. `conda-forge`
3. `pip`
4. 如果 `pip` 仍失败，停止替代安装并改为手动安装

### 主流程运行

推荐正式入口：

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

mock 冒烟：

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
```

兼容性入口 `scripts/run_pipeline.py` 仍可用，但不再作为首选入口。

每次主流程运行在进入第一个 agent 之前都会自动写 `runs/<run_id>/manifest.json`。`scripts/freeze_config.py` 现在只作为兼容 / 调试入口，不再是推荐的手动前置步骤。

### 运行前置

运行前需要准备：

1. `data/topics/<topic_id>/papers.jsonl`
2. `data/topics/<topic_id>/highlight_representations/manifest.json`
3. 与 `experiment.highlight_strategy.representation` 对应的高亮工件文件

当前 runtime 不会回退为空 highlights 映射；工件缺失时会直接报错。
run 级 manifest 不属于运行前置输入，而是 shared runtime phase-0 自动生成的复现快照。

### 常用辅助命令

从 Excel 生成 `papers.jsonl`：

```powershell
conda run -n mac_auto_review python scripts/convert_xlsx_to_papers_jsonl.py --input-xlsx 论文详细数据_筛选后_50篇.xlsx --output-jsonl data/topics/topic_001/papers.jsonl
```

构建默认 `R1` 高亮工件：

```powershell
conda run -n mac_auto_review python scripts/build_highlight_representation.py --topic-id topic_001 --papers-file data/topics/topic_001/papers.jsonl --output-dir data/topics/topic_001/highlight_representations
```

逐篇批量生成 `R3` 离线响应目录：

```powershell
conda run -n mac_auto_review python scripts/generate_highlight_responses.py --run-config configs/run.yaml --representation r3 --output-dir data/topics/topic_001/highlight_representations/r3_responses
```

逐篇批量生成 `R5` 离线响应目录：

```powershell
conda run -n mac_auto_review python scripts/generate_highlight_responses.py --run-config configs/run.yaml --representation r5 --output-dir data/topics/topic_001/highlight_representations/r5_responses
```

`scripts/generate_highlight_responses.py` 会按论文逐篇调用模型；若模型输出不满足约定 JSON 合同，会对该论文重试，不做离线兼容修补。已生成的 `<paper_id>.json` 默认会被跳过，便于断点续跑。

批量构建 `R1/R3/R5` 高亮工件：

```powershell
conda run -n mac_auto_review python scripts/build_highlight_representation.py --topic-id topic_001 --papers-file data/topics/topic_001/papers.jsonl --output-dir data/topics/topic_001/highlight_representations --representations r1 r3 r5 --r3-response-dir data/topics/topic_001/highlight_representations/r3_responses --r5-response-dir data/topics/topic_001/highlight_representations/r5_responses
```

运行测试：

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

导出 schema 快照：

```powershell
conda run -n mac_auto_review python -m review_pipeline.agent_contracts.schema_export --output-dir schemas
```

导出 agent I/O 文档：

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agent_contracts.doc_export --output docs/architecture/agent-io-contracts.md
```

## 本地可视化工作台

仓库当前已经包含第一版本地可视化工作台：

1. 后端：`review_pipeline/workbench_api/` 下的 FastAPI 本地 API
2. 前端：`workbench_ui/` 下的 React + Vite + TypeScript 工作台界面
3. 页面范围：任务操作台、实验对比台、运行结果、配置

### 启动后端

```powershell
conda run -n mac_auto_review python scripts/run_workbench_api.py --host 127.0.0.1 --port 8000 --reload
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
```

## 运行目录结构

当前主流程运行目录已收口为按阶段分目录、按中间产物版本命名的结构，典型形态如下：

```text
runs/<run_id>/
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
```

其中：

1. `run_index.json` 供 workbench 列表页和对比页读取 run 摘要
2. `task_history.json` 供任务执行历史与运行时间线使用
3. `final/` 继续保留稳定交付路径，避免现有脚本和人工检查入口失效

## 仓库补充结构

在原有主流程目录之外，当前仓库还新增：

```text
review_pipeline/workbench_api/
workbench_ui/
docs/architecture/workbench-api-overview.md
```

## 文档导航

- [current-system-architecture.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/architecture/current-system-architecture.md)：当前实现态的单一解释入口。
- [agent-io-contracts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/architecture/agent-io-contracts.md)：从合同模型自动导出的 agent 输入输出字段说明。
- [03-final-research-direction-decision.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/archive/03-final-research-direction-decision.md)：研究方向与边界。
- [04-formal-research-design.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/archive/04-formal-research-design.md)：正式研究设计。
- [07-target-multi-agent-implementation-spec.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/07-target-multi-agent-implementation-spec.md)：目标态实现规范。
- [08-开放决策清单.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/08-%E5%BC%80%E6%94%BE%E5%86%B3%E7%AD%96%E6%B8%85%E5%8D%95.md)：当前仍未拍板的开放决策清单。
- [archive/README.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/archive/README.md)：已完成 dated 计划的归档入口。

## 仓库结构

```text
configs/
data/topics/<topic_id>/
docs/
  architecture/
  plans/
    archive/
prompts/
review_pipeline/
schemas/
scripts/
tests/
```

当前职责分工：

1. `review_pipeline/` 是主流程与共享运行时的真实实现中心。
2. `scripts/` 主要承担 CLI 入口、兼容层和少量未迁移脚本。
3. `docs/architecture/` 记录当前真实实现。
4. `docs/plans/` 记录目标规范、研究设计和未决事项。

## 当前已知限制

1. 主流程仍是普通 Python 串行编排，不是 `LangGraph` 图编排。
2. workbench 当前仍会把 `freeze_config` 暴露为独立高级工具，但它已不再是主流程必需的手动前置步骤。
3. 独立验证脚本尚未自动并入主流程闭环。
4. 截至 2026-04-06，已落地 `section_writer` / `intro_conclusion_writer` 的 scoped highlight 上下文裁剪；真实 live run 的剩余上下文上限仍需继续验证。
