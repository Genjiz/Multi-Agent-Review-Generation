# 实验运行手册

## 1. 文档目的

本文档定义本轮“多模型生成 + 多模型主 judge + LLM 专家角色模拟评价 + 统计聚合”的正式执行顺序。

目标是保证：

1. 生成、评价和聚合脚本使用统一口径
2. 论文图表都能回溯到脚本导出的原始记录
3. mock 演练与正式 live run 的命令路径保持一致

当前评价协议补充说明：

1. 主 judge 已切换为 6 维、`1-10` 分制。
2. LLM 专家角色模拟评价已切换为 3 维、`1-10` 分制。
3. 若 `runs/` 下仍保留旧协议生成的评价结果，必须先清理再重跑，不能与新协议结果混用。

## 2. 总体阶段

本轮正式实验建议拆成 5 个阶段：

1. 准备 `.env` 模型档案与输入数据
2. 运行生成矩阵
3. 运行主 judge 矩阵
4. 运行 LLM 专家角色模拟评价
5. 聚合统计并回填论文

## 3. 阶段 1：准备模型档案与输入

### 3.1 必备输入

正式开跑前需要确认：

1. `configs/run.yaml`
2. `papers.jsonl`
3. `highlight_representations/`
4. `.env` 中的三组模型档案

### 3.2 `.env` 档案字段

本轮统一通过 `.env` 驱动模型 profile，不再在 `run.yaml` 中硬编码厂商模型。

至少需要配置：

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
```

### 3.3 主题表述

论文与结果表统一使用：

`自然语言处理关键任务与方法研究主题下的 50 篇论文`

脚本内部仍可保留 `topic_id`，但正文与汇总表不再以 `topic_001` 呈现主题。

## 4. 阶段 2：运行生成矩阵

### 4.1 mock 演练

正式 live run 前，建议先做一次 mock 演练：

```powershell
conda run -n mac_auto_review python scripts/run_generation_matrix.py --run-config configs/run.yaml --generator-profiles deepseek minimax glm --repeats 3 --topic-title "自然语言处理关键任务与方法研究" --experiment-root runs --mock
```

### 4.2 正式生成

```powershell
conda run -n mac_auto_review python scripts/run_generation_matrix.py --run-config configs/run.yaml --generator-profiles deepseek minimax glm --repeats 3 --topic-title "自然语言处理关键任务与方法研究" --experiment-root runs
```

### 4.3 预期产物

执行完成后应得到：

1. `runs/experiment_run_registry.csv`
2. 36 条生成运行记录
3. 每条记录对应的 `run_id / review_file / reference_registry_file`

## 5. 阶段 3：运行主 judge 矩阵

### 5.1 mock 演练

```powershell
conda run -n mac_auto_review python scripts/run_judge_matrix.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --run-registry runs/experiment_run_registry.csv --experiment-root runs --mock
```

### 5.2 正式评分

```powershell
conda run -n mac_auto_review python scripts/run_judge_matrix.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --run-registry runs/experiment_run_registry.csv --experiment-root runs
```

### 5.3 预期产物

执行完成后应得到：

1. `runs/judge_absolute_scores.csv`
2. `runs/judge_absolute_scores.json`
3. 共 `108` 条主评价记录
4. 所有主 judge 记录均应符合 6 维、`1-10` 分制的新协议

## 6. 阶段 4：运行 LLM 专家角色模拟评价

### 6.1 抽样原则

该阶段不对全部 36 篇综述打分，而是：

1. 先读取主 judge 结果
2. 按“生成模型 × 条件”分层
3. 每层选总分居中的 1 篇
4. 共抽样 12 篇

### 6.2 mock 演练

```powershell
conda run -n mac_auto_review python scripts/run_llm_expert_simulation.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --judge-scores runs/judge_absolute_scores.csv --experiment-root runs --mock
```

### 6.3 正式运行

```powershell
conda run -n mac_auto_review python scripts/run_llm_expert_simulation.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --judge-scores runs/judge_absolute_scores.csv --experiment-root runs
```

### 6.4 预期产物

执行完成后应得到：

1. `runs/llm_expert_simulation_scores.csv`
2. `runs/llm_expert_simulation_scores.json`
3. 共 `36` 条模拟专家评价记录
4. 所有模拟专家评价记录均应符合 3 维、`1-10` 分制的新协议

## 7. 阶段 5：聚合统计与论文回填

### 7.1 聚合命令

```powershell
conda run -n mac_auto_review python scripts/aggregate_experiment_results.py --experiment-root runs
```

### 7.2 预期产物

聚合脚本应导出：

1. `runs/aggregated/experiment_summary.json`
2. `runs/aggregated/paper_tables/condition_summary.csv`
3. `runs/aggregated/paper_tables/pairwise_tests.csv`
4. `runs/aggregated/paper_tables/audit_summary.csv`
5. `runs/aggregated/paper_tables/expert_simulation_summary.csv`

### 7.3 论文回填顺序

建议按以下顺序回填稿件：

1. 先回填 [09_result_table_templates.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/09_result_table_templates.md) 中的主表与附表
2. 再更新 [03_manuscript_draft.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/03_manuscript_draft.md) 的方法、结果、讨论与结论
3. 最后补案例分析图表与代表性 unsupported claim 案例

## 8. 检查清单

正式提交结果前，至少确认以下事项：

1. `experiment_run_registry.csv` 中共有 36 条生成记录
2. `judge_absolute_scores.csv` 中共有 108 条主评价记录
3. `llm_expert_simulation_scores.csv` 中共有 36 条补充评价记录
4. `judge_absolute_scores.csv` 不再包含旧维度字段，且总分按 6 维均值计算
5. `llm_expert_simulation_scores.csv` 不再包含旧维度字段，且总分按 3 维均值计算
6. 聚合结果中包含 `condition_summary / pairwise_tests / judge_icc / audit_summary / expert_simulation_summary`
7. 论文正文不再使用 `topic_001`、`人工盲评`、`单一 DeepSeek judge` 等旧表述
