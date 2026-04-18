# 进度日志

## 2026-04-18
- 创建 `task_plan.md`、`findings.md`、`progress.md`。
- 开始梳理综述生成、引文格式、评测链路、可视化界面与论文文件位置。
- 已阅读 `README.md`、`docs/architecture/current-system-architecture.md`、`configs/run.yaml`、`docs/paper_jqxb/*` 关键文档。
- 已定位引文格式实现点、workbench 任务目录、单智能体基线实现和引用一致性校验链路。
- 已确认 judge 相关内容当前停留在文档层，尚未落地为代码与可视化任务。
- 已补充定位 `runs/` 下 `_mock`、`_workbench`、`_tmp_*`、`single_agent` 的创建来源，并区分出手工调试遗留目录。
- 已写入 `docs/plans/2026-04-18-jqxb-review-format-judge-design.md`。
- 已写入 `docs/plans/2026-04-18-jqxb-review-format-judge-implementation.md`。
- 已复核实现现状：`review_pipeline/citation_formatting.py`、`review_pipeline/evaluation/absolute_judge.py`、`scripts/run_review_absolute_judge.py`、workbench judge 任务入口与四组正式 run / judge 产物均已存在。
- 已补齐 `docs/paper_jqxb/05_related_work_directions.md` 的真实代表性文献，不再保留“待补文献 A/B/C ...”占位。
- 已清理 `docs/paper_jqxb/03_manuscript_draft.md` 顶部重复的旧摘要与旧英文摘要占位段。
- 已删除 `runs/_mock`。
- 已尝试继续清理 `runs/_tmp_schema_runtime` 与 `runs/_tmp_tests`；其中 `tmp_2r6zir6`、`tmpayr13sf2`、`tmpfyecigyh` 受 Windows ACL 限制访问拒绝，当前会话无法删除。
- 当前 `runs/` 保留目录为：`runs/dev_topic001__ma-a__20260418_live`、`runs/dev_topic001__ma-h__20260418_live`、`runs/single_agent/dev_topic001__sa-a__20260418_live`、`runs/single_agent/dev_topic001__sa-h__20260418_live`、`runs/_workbench`，以及上述两个 ACL 残留测试目录。
- 已更新 `tests/test_workbench_config_api.py`，使其与“实验组合不再写回稳定 `run.yaml`”的当前实现保持一致。
- 已更新 `workbench_ui/src/pages/TaskWorkbenchPage.test.tsx`，使其不再把重复出现的 judge 说明文本误判为测试失败。
- 已运行 `conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"`，结果：242 tests, OK。
- 已运行 `npm --prefix workbench_ui test -- --run`，结果：6 个测试文件、14 个测试全部通过。
