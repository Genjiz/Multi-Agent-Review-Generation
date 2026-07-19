# Multi-Agent Review Generation

## 目录职责

本仓库用于在固定论文集上运行综述生成与评估实验。根 README 只维护项目入口、目录分工和快速命令；详细实现态见 `docs/architecture/current-system-architecture.md`，目标约束见 `docs/specifications/target-implementation-spec.md`。

| 路径 | 职责 |
|---|---|
| `methods/generation/` | 正式生成代码；按 `proposed/`、`baselines/`、`ablations/` 分类，每个目录固定方法、后端和模型 |
| `methods/evaluation/` | 正式评估代码；当前包含大模型绝对评分、模拟专家评价和无模型统计 |
| `results/generation/` | 与生成代码分类、实验单元名一一镜像的正式生成结果 |
| `results/evaluation/` | 与评估代码分类、实验单元名一一镜像的正式评估结果 |
| `data/` | 输入数据、清洗数据、主题索引、论文记录、参考答案和人工标注，不存正式运行结果 |
| `tests/` | 自动化测试、fixture 和离线 fake；目录尽量镜像正式代码归属 |
| `tmp/` | mock、调试、恢复草稿、启动日志和其他可丢弃产物 |
| `apps/workbench/` | 本地实验工作台；`backend/` 是 FastAPI 后端，`frontend/` 是 React 前端 |
| `tools/` | 数据准备、合同导出、文档渲染和本地启动等支撑工具，不承载正式实验方法 |
| `docs/` | 当前架构、目标规范、长期决策、任务计划与论文资料 |

“支撑工具”是为正式实验提供输入准备、快照导出、文档生成或启动服务的辅助程序。它们不定义生成方法或评估方法，也不把产物写入其他实验单元的正式结果目录。

## 环境

- Windows，PowerShell 7
- Conda 环境：`AutoReview`
- Python 命令统一通过 `C:\ProgramData\miniconda3\Scripts\conda.exe` 的 `conda run` 执行
- 外部模型连接从根目录 `.env` 读取；首次使用时复制 `.env.example` 并填写本机 API Key

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Copy-Item -LiteralPath ".env.example" -Destination ".env"
```

`.env` 不得提交。正式后端和具体模型已经固化在实验单元目录名中，命令行不再接受 profile、architecture、representation 或 run ID 作为实验身份。

## 数据准备

主题由 `data/topics/index.json` 将稳定 `topic_id` 映射到物理目录。准备或校验 `topic_002`：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m tools.data.prepare_topic --topic-id topic_002
```

该工具只更新对应主题下的 `papers.jsonl`、`topic_manifest.json`、`reference_registry.json` 和 R1 表征，不写入 `results/`。

## 生成实验

正式 DeepSeek proposed 单元运行一条稳定记录：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.generation.proposed.highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.run --topic-id topic_002 --record-id review_001
```

结果固定写入：

```text
results/generation/proposed/highlight_aware_multi_agent__deepseek_official__deepseek_reasoner/topic_002/
```

有效记录再次运行会在初始化模型客户端前跳过；损坏或不完整记录不会被视为完成。
截至 2026-07-20，`topic_002/review_001` 已由五阶段 proposed 流程正式完成，并验证重复运行不会改写任何结果文件。

所有生成实验单元及职责见 `methods/generation/README.md`。

## 评估实验

以 GLM-5 绝对评分为例：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.evaluation.llm_judges.absolute_judge__glm_relay__glm_5.run --generation-type proposed --generation-unit-id highlight_aware_multi_agent__deepseek_official__deepseek_reasoner --topic-id topic_002 --record-id review_001
```

聚合正式评估结果：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.evaluation.statistics.experiment_aggregation.run
```

评估默认只扫描 `results/`，不会扫描 `tmp/`。完整单元索引见 `methods/evaluation/README.md`。

## Workbench

`apps/workbench` 包含两个部分：

- `backend/`：本地 FastAPI API，枚举主题和正式生成单元，生成固定入口预览。
- `frontend/`：React + Vite + TypeScript 界面，只选择 topic、实验单元和 record，不动态拼装方法身份。

启动后端和前端：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
.\tools\start_workbench_api.bat
```

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
.\tools\start_workbench_ui.bat
```

## 合同导出与论文渲染

重新生成五阶段 agent 输出合同快照：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m tools.exports.export_agent_contracts
```

论文 Word 渲染入口已收口到 `tools/documents/render_manuscript_docx.py`；运行前必须遵循 `docs/paper_jqxb/18_general_academic_writing_constraints.md` 和 `19_jqxb_paper_specific_constraints.md`。

## 验证

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m unittest discover -s tests -t . -v
npm --prefix apps/workbench/frontend test -- --run
npm --prefix apps/workbench/frontend run build
```

正式结果不得作为测试输出。Python 测试的临时文件使用测试临时目录或 `tmp/`；前端构建目录由 Git 忽略。
