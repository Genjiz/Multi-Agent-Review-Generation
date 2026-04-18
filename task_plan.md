# 任务计划

## 目标
- 完成综述参考文献格式改造，覆盖单智能体与多智能体输出。
- 确认并补齐大模型评测链路，并接入可视化界面。
- 清理历史实验记录，基于真实流量重跑四组实验并完成 DeepSeek 三次评测。
- 基于实验与评测结果补全文论文实验章节、相关章节实验段落与相关工作章节。

## 阶段
| 阶段 | 状态 | 说明 |
| --- | --- | --- |
| 1. 上下文梳理 | 已完成 | 已完成代码、文档、runs 与最近提交梳理 |
| 2. 需求确认与设计 | 已完成 | 已确认引用格式、主实验口径、judge 范围、实验规模与论文补写边界 |
| 3. 计划编写 | 已完成 | 已输出 design doc 与 implementation plan |
| 4. 实现与测试 | 已完成 | 顺序编码制引用、absolute judge、workbench 入口与相关回归测试均已落地；`python -m unittest discover -s tests -p "test_*.py"` 通过 242 项测试，`npm --prefix workbench_ui test -- --run` 通过 14 项测试 |
| 5. 实验与评测 | 已完成（有残留） | `MA-A / MA-H / SA-A / SA-H` 四组真实生成与四组 judge 聚合结果均已落盘；`runs/_mock` 已清理，但 `_tmp_schema_runtime` 与 `_tmp_tests` 中有 3 个子目录受 Windows ACL 限制无法删除 |
| 6. 论文补全 | 已完成 | 主稿实验章节、摘要/Abstract、相关工作方向文档与参考文献快照均已补齐 |

## 已知约束
- Python 命令统一使用 `conda run -n mac_auto_review python ...`。
- 文本读写统一显式使用 UTF-8。
- 非真实大模型调用代码需执行 TDD。
- 每次改动后需评估 `README.md`、架构文档、agent I/O 合同文档与目标规范文档是否更新。

## 待确认
- 是否将 `docs/plans/2026-04-18-jqxb-review-format-judge-design.md` 与 `docs/plans/2026-04-18-jqxb-review-format-judge-implementation.md` 归档到 `docs/plans/archive/`。

## 已确认
- 最终综述引用采用顺序编码制 `[1]`，文末自动追加参考文献列表。
- 内部运行时继续使用 `paper_id` 追踪引用，最终导出阶段再做确定性格式化。
- 主实验固定为 `MA-A / MA-H / SA-A / SA-H` 四组。
- `MA-H` 固定为 `r1 + all_highlight_consumers`。
- 只实现并接入 DeepSeek 绝对评分 judge，不做 pairwise。
- 只基于 `topic_001` 执行 4 组真实生成，每篇综述做 3 次 judge 评分。
- `runs/` 仅保留 `runs/_workbench` 和本轮新生成的四组正式结果。
- 论文仅补实验相关内容、相关工作内容和参考文献，不补无法从仓库确定的元数据。

## 错误记录
- `runs/_tmp_schema_runtime/tmp_2r6zir6`、`runs/_tmp_tests/highlight_builder_r1/tmpayr13sf2`、`runs/_tmp_tests/highlight_builder_r3_r5/tmpfyecigyh` 存在 Windows ACL 访问拒绝，当前会话无法完成删除，需要手工清理或更高权限处理。
