# 评估实验代码

## 目录职责

本目录是正式评估流程代码的唯一位置，不保存生成实现、测试、正式结果或临时产物。本 README 维护实际评估分类、分类职责和当前评估单元索引。

## 当前分类

- `llm_judges/`：外部大模型绝对评价。
- `expert_simulations/`：外部大模型模拟专家评价。
- `statistics/`：不依赖具体模型的统计与聚合。
- `shared/`：与评价方法、后端和模型无关，并被多数评估单元稳定复用的候选身份、匿名输入、量表合同和结果存储模块。

调用外部模型的单元使用 `<EVALUATION_ID>__<BACKEND_ID>__<MODEL_ID>`；无模型单元使用语义明确的 `<EVALUATION_ID>`。

## 当前评估单元

- `llm_judges/absolute_judge__deepseek_official__deepseek_reasoner/`
- `llm_judges/absolute_judge__qwen_maas__qwen3_7_max/`
- `llm_judges/absolute_judge__glm_maas__glm_5_2/`
- `llm_judges/absolute_judge_7_point__deepseek_official__deepseek_reasoner/`
- `llm_judges/absolute_judge_7_point__qwen_maas__qwen3_7_max/`
- `llm_judges/absolute_judge_7_point__glm_maas__glm_5_2/`
- `expert_simulations/expert_simulation__deepseek_official__deepseek_reasoner/`
- `expert_simulations/expert_simulation__qwen_maas__qwen3_7_max/`
- `expert_simulations/expert_simulation__glm_maas__glm_5_2/`
- `expert_simulations/expert_simulation_7_point__deepseek_official__deepseek_reasoner/`
- `expert_simulations/expert_simulation_7_point__qwen_maas__qwen3_7_max/`
- `expert_simulations/expert_simulation_7_point__glm_maas__glm_5_2/`
- `statistics/experiment_aggregation/`：扫描正式逐评价 `score.json`，按 `rubric_id`、评价单元和 `replication_id` 隔离评分尺度与独立重复测量，输出兼容 JSON/CSV、分量表 JSON和两个分制报告；七分制报告在单一 HTML 内动态生成汇总视图和每个 `replication_*` 的详细视图。

## 当前量表合同

- `absolute_judge` 使用 `docs/大模型综述质量评价量表_5分制.md`：6 个正式维度均为 1—5 整数，每维必须包含理由和主要证据或问题；正式均值由代码计算。
- `absolute_judge_7_point` 使用 `docs/大模型综述质量评价量表_7分制.md`：维度与输出字段保持不变，分数改为 1—7 整数，使用独立 `llm_review_quality_7_point_v1` 合同和结果目录。
- `expert_simulation` 使用 `docs/专家科研使用价值评价量表_5分制.md`：3 个正式维度和 1 个“总体使用意愿”辅助项均为 1—5 整数；正式均值只使用 3 个正式维度。
- `expert_simulation_7_point` 使用 `docs/专家科研使用价值评价量表_7分制.md`：相同三个正式维度和辅助项均改为 1—7 整数，使用独立 `expert_research_use_value_7_point_v1` 合同；辅助项仍不进入正式均值。
- 模型输入只含匿名 `review_id`、topic、完整论文参考材料和待评价综述，不含生成类型、生成单元或生成记录。
- 模型响应必须精确符合固定 JSON 字段集合；缺字段、额外字段、非整数分数、越界分数和空理由都会被拒绝。
- 五分制与七分制结果必须按 `rubric_id` 和评价单元分别统计，不得直接合并均值。

截至 2026-07-25，两个分制均已完成五种生成方法 × 五个 topic 的 25 个 `review_001` 候选：每个分制各有 25 条绝对评价和 25 条模拟专家评价。七分制 50 条记录的三文件、四轴身份、量表合同、1—7 分数范围和确定性总体均值已逐条验证；两套七分制批处理复跑均为 25/25 `skipped`。

2026-08-04 起，DeepSeek 七分制重复评价不再复制评价代码单元。绝对评价始终使用 `absolute_judge_7_point__deepseek_official__deepseek_reasoner`，模拟专家评价始终使用 `expert_simulation_7_point__deepseek_official__deepseek_reasoner`；运行参数 `--replication-id replication_NNN` 区分同一 `review_001` 的独立评价次数。结果位于 `<topic>/<record>/<replication_id>/`，每次均独立保存三文件并增量跳过。既有第一次和第二次各 50 条结果已无损迁移为 `replication_001`、`replication_002`，迁移校验确认请求、响应和正式 score 载荷哈希不变。统计入口动态发现全部重复次数，在单个 `all_scores_7_point.html` 内提供逐次完整明细和全部重复评价汇总。

同日，`replication_003` 已完成 25 条绝对评价和 25 条模拟专家评价。三轮两类评价共 150 条记录逐条通过三文件、候选身份、重复次数身份、量表合同、标准化响应和确定性总体分校验；50 个“评价类型 × 候选”组合的三轮匿名请求哈希一致。第三轮绝对评价均值为 4.633332，模拟专家总体分均值为 4.560008；最终单页报告的汇总、第一次、第二次、第三次四个视图均通过 Edge 实际渲染检查。

2026-08-03 新增的 Qwen 3.7 Max 与 GLM 5.2 单元分别通过独立 `QWEN_MAAS`、`GLM_MAAS` 配置读取同一阿里云 MaaS OpenAI 兼容端点。两个模型均覆盖五分制、七分制的绝对评价与模拟专家评价；其 Prompt、量表合同和结果映射复制自对应 DeepSeek 母本后独立维护。真实冒烟确认两个模型默认思考会造成无界延迟或与结构化输出冲突，因此 MaaS 评价客户端显式使用非思考模式；Qwen 另固定 4096 输出 token，并在七分制模拟专家 Prompt 中强调辅助项虽不参与均值但仍为必填字段。截至当日，七分制正式结果已完成 64/100：Qwen 绝对评价 7、Qwen 模拟专家 12、GLM 绝对评价 20、GLM 模拟专家 25；其余 36 条因阿里云免费额度耗尽而暂停，可在额度恢复后增量补跑。
