# 情报学报引用格式与 Judge 接入设计

## 1. 背景

本轮任务同时覆盖六类工作：

1. 将单智能体与多智能体最终综述的正文引用，从当前 `[@paper_id]` 改为《情报学报》常见的顺序编码制。
2. 补齐当前仓库缺失的 LLM 绝对评分 judge 实现，并接入本地 workbench。
3. 清理旧的 `runs/` 实验目录。
4. 基于真实流量重跑 `topic_001` 的四组主实验。
5. 对四篇综述分别执行 3 次 DeepSeek 绝对评分。
6. 基于实验结果、judge 结果和真实论文检索结果补写论文草稿。

## 2. 已确认决策

### 2.1 引用格式

最终采用：

1. 内部运行时继续用 `paper_id` 做引用追踪与护栏校验。
2. 最终成稿阶段再把正文引用确定性格式化为顺序编码制 `[1]`、`[2]`。
3. 自动在文末追加“参考文献”列表。

不采用“端到端要求 LLM 直接输出数字引用”的方案，原因是该方案会显著放大回归风险，不利于本轮真实实验。

### 2.2 主实验口径

本轮唯一主实验条件固定为：

1. `MA-A = multi_agent + representation=none + injection_mode=none`
2. `MA-H = multi_agent + representation=r1 + injection_mode=all_highlight_consumers`
3. `SA-A = single_agent + representation=none`
4. `SA-H = single_agent + representation=r1`

### 2.3 Judge 范围

本轮只实现：

1. DeepSeek 绝对评分 `absolute judge`
2. 不实现 `pairwise judge`
3. 每篇综述固定执行 3 次重复评分并做聚合

### 2.4 实验规模与清理范围

1. 只跑当前 `topic_001`
2. 四个条件各跑 1 次真实生成
3. `runs/` 仅保留 `runs/_workbench` 和本轮新生成的四组正式结果
4. 其余旧实验、测试残留和手工调试目录统一清理

### 2.5 论文补写边界

本轮只补：

1. 实验章节
2. 其他章节中引用实验结果的段落
3. 相关工作章节
4. 文末参考文献

本轮不补：

1. `中图分类号`
2. `文献标识码`
3. `基金项目`
4. `作者信息`

## 3. 现状问题

### 3.1 引用格式当前以 `paper_id` 为主真值

当前仓库中，以下链路都以 `[@paper_id]` 作为正文引用表现层：

1. `prompts/section_writer.md`
2. `prompts/single_agent_review.md`
3. `review_pipeline/data/reference_registry.py`
4. `review_pipeline/validation/reference_consistency.py`
5. `review_pipeline/agents/review_editor.py`
6. 多智能体与单智能体 mock 输出

因此，若直接改 prompt 而不改后处理与校验链路，结果会出现：

1. 最终稿格式变化了，但 validator 失效
2. review editor 引用护栏误判
3. 历史测试大面积回归

### 3.2 Judge 当前只有文档，没有代码

仓库中已有：

1. `docs/paper_jqxb/08_judge_rubric.md`
2. `docs/paper_jqxb/09_result_table_templates.md`
3. `docs/paper_jqxb/10_experiment_runbook.md`

但当前没有：

1. 可执行 judge 模块
2. judge CLI
3. workbench judge 任务入口
4. judge 结果聚合脚本

## 4. 推荐方案

## 4.1 引用格式方案

新增一个确定性的“最终引用格式化”层，放在模型生成完成之后、最终综述落盘之前。

核心原则：

1. 模型侧与中间 JSON 继续使用 `paper_id`
2. 最终 Markdown 对用户和论文展示时改为数字引用
3. `reference_registry` 继续作为编号真值来源

### 4.1.1 具体行为

格式化层需要完成：

1. 将 `[@paper_001]` 转成 `[1]`
2. 将 `[@paper_001][@paper_002]` 或 `[@paper_001; @paper_002]` 归一化为 `[1,2]`
3. 根据 `reference_registry.ordered_paper_ids` / `citation_index` 生成稳定映射
4. 在文末追加 `## 参考文献` 及顺序编码列表
5. 额外落盘 `reference_citation_map.json`

### 4.1.2 集成位置

多智能体：

1. `review_editor` 先在原始 `paper_id` 版正文上做结构与引用护栏校验
2. 校验通过后，再把正文格式化为数字引用
3. `auditor` 与引用一致性校验改为识别数字引用

单智能体：

1. 保持模型输出仍用 `paper_id`
2. 在 `review_final.md` 落盘前做同样的格式化

### 4.1.3 风险控制

为了兼容历史 run 与调试链路：

1. validator 需要同时兼容 `paper_id` 引用和数字引用
2. tests 要覆盖两种文本形态
3. 结构化 JSON 保持原样，不做不必要合同变更

## 4.2 Judge 方案

新增 `review_pipeline/evaluation/` 包，最小落地 DeepSeek 绝对评分能力。

### 4.2.1 输入

每次 judge 调用输入：

1. `topic_id`
2. `candidate_id`
3. `condition_id`
4. `reference_registry`
5. 候选综述 Markdown
6. 固定 rubric 与 prompt version

judge 只做评分，不做改写。

### 4.2.2 输出

每次 judge 调用输出：

1. 单次结构化 JSON 评分
2. 原始响应文本
3. 聚合摘要 JSON
4. 便于论文汇总的 CSV

目录建议：

1. 多智能体：`runs/<run_id>/evaluation/deepseek_absolute/`
2. 单智能体：`runs/single_agent/<run_id>/evaluation/deepseek_absolute/`

### 4.2.3 重复评分

每个候选综述：

1. 连续执行 3 次
2. 每次结果独立落盘
3. 自动生成 `aggregate.json` 和 `aggregate.csv`
4. 聚合规则先采用均值、最小值、最大值和总体摘要

## 4.3 Workbench 接入方案

workbench 本轮至少支持“发起 judge 任务”。

后端：

1. `task_catalog.py` 新增 judge 任务
2. task 参数支持：
   - `review_file`
   - `reference_registry`
   - `topic_id`
   - `candidate_id`
   - `condition_id`
   - `repeat_count`
   - `output_dir`

前端：

1. 任务操作台显示新任务
2. 支持参数表单与命令预览
3. 支持启动后查看日志和输出目录

本轮不额外扩展 run detail 页面去专门聚合 judge 结果，避免 UI 面扩大过多。

## 4.4 实验与论文补全方案

### 4.4.1 实验执行

1. 清理旧 `runs/`
2. 重跑四组真实实验
3. 记录 run 元数据、自动校验结果与 judge 结果
4. 统一输出主题级汇总表

### 4.4.2 论文补写

1. 基于四组自动指标与 judge 均值回填实验章节
2. 在摘要、引言、讨论、结论中补入实验结论
3. 基于真实论文检索结果补写相关工作
4. 统一文末参考文献格式

## 5. 涉及文件

预计新增/重点修改文件如下。

### 5.1 引用格式化

新增：

1. `review_pipeline/citation_formatting.py`
2. `tests/test_citation_formatting.py`

修改：

1. `review_pipeline/agents/review_editor.py`
2. `review_pipeline/single_agent_baseline.py`
3. `review_pipeline/validation/reference_consistency.py`
4. `tests/test_validate_reference_consistency.py`
5. `tests/test_run_pipeline_mock.py`
6. `tests/test_single_agent_baseline.py`

### 5.2 Judge

新增：

1. `review_pipeline/evaluation/__init__.py`
2. `review_pipeline/evaluation/absolute_judge.py`
3. `scripts/run_review_absolute_judge.py`
4. `prompts/review_absolute_judge.md`
5. `tests/test_review_absolute_judge.py`

### 5.3 Workbench

修改：

1. `review_pipeline/workbench_api/task_catalog.py`
2. `tests/test_workbench_task_catalog.py`
3. `workbench_ui/src/pages/TaskWorkbenchPage.tsx`
4. `workbench_ui/src/pages/TaskWorkbenchPage.test.tsx`

### 5.4 文档与论文

修改：

1. `README.md`
2. `docs/architecture/current-system-architecture.md`
3. `docs/paper_jqxb/03_manuscript_draft.md`
4. `docs/paper_jqxb/05_related_work_directions.md`

## 6. 测试与验证策略

### 6.1 TDD 范围

以下代码必须先写测试再实现：

1. 引用格式化模块
2. judge 输出解析与聚合
3. workbench judge 任务目录接入

### 6.2 运行验证

完成后至少验证：

1. Python 单元测试
2. 前端测试
3. workbench 后端任务目录可返回 judge 任务
4. 四组真实生成可完成
5. 四组 judge 评分可完成

## 7. 风险与应对

### 7.1 数字引用导致 validator 误判

应对：

1. validator 同时支持 `paper_id` 和数字引用
2. 先补回归测试再改代码

### 7.2 DeepSeek judge 返回非 JSON

应对：

1. 复用现有 `review_pipeline.llm.adapter` 的 JSON-only 调用链
2. 对输出做二次结构校验
3. 单次失败允许按脚本级重试或显式失败记录

### 7.3 Workbench 接入面过大

应对：

1. 本轮只做任务入口，不扩大量身定制页面
2. 结果继续以文件落盘为主

## 8. 执行结论

本设计采用“内部 `paper_id`、外部顺序编码制”的低风险方案，并将 judge 功能最小化收口为 DeepSeek 绝对评分任务。该方案既满足《情报学报》稿件格式要求，也能在当前代码基线上尽快完成真实实验、评测与论文补写。
