# 评估实验代码

## 目录职责

本目录是正式评估流程代码的唯一位置，不保存生成实现、测试、正式结果或临时产物。本 README 维护实际评估分类、分类职责和当前评估单元索引。

## 当前分类

- `llm_judges/`：外部大模型绝对评价。
- `expert_simulations/`：外部大模型模拟专家评价。
- `statistics/`：不依赖具体模型的统计与聚合。
- `shared/`：与评价方法、后端和模型无关，并被多数评估单元稳定复用的模块。

调用外部模型的单元使用 `<EVALUATION_ID>__<BACKEND_ID>__<MODEL_ID>`；无模型单元使用语义明确的 `<EVALUATION_ID>`。

## 当前评估单元

- `llm_judges/absolute_judge__glm_relay__glm_5/`
- `llm_judges/absolute_judge__qwen_official__qwen3_5_plus/`
- `llm_judges/absolute_judge__kimi_relay__kimi_k2_5/`
- `expert_simulations/expert_simulation__glm_relay__glm_5/`
- `expert_simulations/expert_simulation__qwen_official__qwen3_5_plus/`
- `expert_simulations/expert_simulation__kimi_relay__kimi_k2_5/`
- `statistics/experiment_aggregation/`
