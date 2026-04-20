# runs 目录重构设计

## 1. 背景

当前 `runs/` 目录同时承载了以下几类内容：

1. 正式多智能体运行结果
2. 正式单智能体运行结果
3. mock 运行结果
4. 测试临时目录
5. topic 级统计汇总文件
6. 临时保留的 dev/live 目录
7. 各类日志、恢复脚本与临时工件

这种扁平混放方式已经带来三类直接问题：

1. `topic_id` 维度没有物理隔离，后续多 topic 并行时会快速失控。
2. 正式结果、临时结果、mock 结果与测试垃圾目录混在一起，清理动作风险高。
3. 统计脚本、judge 脚本与 workbench 既消费 run 目录，又消费根目录下的汇总文件，路径语义不一致。

## 2. 设计目标

本轮重构目标如下：

1. 让 `runs/` 按 `topic_id` 形成清晰的物理分区。
2. 让多智能体与单智能体目录结构在 topic 内对齐。
3. 让 topic 级汇总文件与该 topic 的运行结果放在同一棵子树下。
4. 把 archive 与 tmp/mock/test 产物从正式统计路径中剥离出去。
5. 让新运行只写入新结构，不再继续向旧路径写数据。
6. 对必要的旧路径读取保留最小兼容，并把这些兼容点明确记账，后续删除。

## 3. 非目标

本轮不处理以下事项：

1. 不修改 `run_id` 语义本身。
2. 不重设计 `run_index.json` 的数据结构。
3. 不改变多智能体与单智能体的业务逻辑。
4. 不在本轮引入数据库或对象存储来管理运行产物。
5. 不保留旧 mock 结果作为正式实验输入。

## 4. 目标目录结构

目标结构如下：

```text
runs/
  topics/
    <topic_id>/
      multi_agent/
        <run_id>/
      single_agent/
        <run_id>__<representation>/
      summaries/
        experiment_run_registry.csv
        judge_absolute_scores.csv
        judge_absolute_scores.json
        llm_expert_simulation_scores.csv
        llm_expert_simulation_scores.json
        aggregated/
          experiment_summary.json
          paper_tables/
        logs/
          generation_matrix_*.log
          judge_matrix_*.log
          expert_simulation_*.log
  archive/
    <legacy_dev_or_live_run>/
  tmp/
    mock/
      topics/
        <topic_id>/
          multi_agent/
            <run_id>__mock/
          single_agent/
            <run_id>__<representation>__mock/
    tests/
    schema_runtime/
```

补充约束：

1. 正式多智能体运行一律进入 `runs/topics/<topic_id>/multi_agent/`。
2. 正式单智能体运行一律进入 `runs/topics/<topic_id>/single_agent/`。
3. topic 级汇总文件一律进入 `runs/topics/<topic_id>/summaries/`。
4. mock 与测试目录不再进入正式统计树。

## 5. 迁移规则

### 5.1 正式保留并迁移的目录

以下目录属于后续统计与复盘会继续使用的正式结果，应迁入 topic 目录：

1. `runs/exp__*__ma_*` -> `runs/topics/topic_001/multi_agent/`
2. `runs/single_agent/exp__*__sa_*` -> `runs/topics/topic_001/single_agent/`
3. `runs/aggregated/` -> 不直接迁移保留，先清理后按新路径重跑到 `runs/topics/topic_001/summaries/aggregated/`
4. `runs/experiment_run_registry.csv` -> 不直接迁移保留，先清理后按新路径重跑到 `runs/topics/topic_001/summaries/experiment_run_registry.csv`
5. `runs/judge_absolute_scores.*` -> 不直接迁移保留，先清理后按新路径重跑
6. `runs/llm_expert_simulation_scores.*` -> 不直接迁移保留，先清理后按新路径重跑

### 5.2 仅归档保留的目录

以下目录不会进入后续正式统计路径，应迁入 `runs/archive/`：

1. `runs/dev_topic001__ma-a__20260418_live`
2. `runs/dev_topic001__ma-h__20260418_live`
3. `runs/single_agent/dev_topic001__sa-a__20260418_live`
4. `runs/single_agent/dev_topic001__sa-h__20260418_live`

### 5.3 直接清理的目录

以下目录或文件应被视为临时产物，直接清理：

1. 所有 `evaluation/*_absolute/`
2. 所有 `evaluation/*_expert_simulation/`
3. `runs/_mock/`
4. `runs/single_agent/*__mock`
5. `runs/tmp_artifacts/`
6. `runs/_tmp_tests/`
7. `runs/_tmp_schema_runtime/`
8. 其他只服务于测试或短期恢复的临时目录

### 5.4 日志迁移规则

对仍有保留价值的 topic 级日志，统一迁入：

`runs/topics/<topic_id>/summaries/logs/`

例如：

1. `generation_matrix_20260420.log`
2. 后续可能新增的 judge/expert/aggregate 批处理日志

恢复脚本与恢复日志不属于 topic 正式结果，优先迁入 `runs/tmp/` 或仓库其他更合适位置。

## 6. 代码架构方案

本轮不应继续在各个模块里手写 `Path("runs") / ...`。建议新增一层集中路径规划：

1. 新增 `review_pipeline/run_paths.py`
2. 所有正式运行目录、mock 目录、topic summaries 目录、topic logs 目录都通过该模块解析
3. `review_pipeline/agents/runtime.py` 与 `review_pipeline/single_agent_baseline.py` 只负责请求运行，不再自己拼接 topic 目录结构
4. `review_pipeline/experiments/*.py` 与相关 CLI 默认路径也统一从该模块导出

建议提供的核心接口：

1. `resolve_multi_agent_run_dir(project_root, topic_id, run_id, use_mock)`
2. `resolve_single_agent_run_dir(project_root, topic_id, run_id, representation, use_mock)`
3. `resolve_topic_summaries_dir(project_root, topic_id)`
4. `resolve_topic_logs_dir(project_root, topic_id)`
5. `resolve_topic_summary_file(project_root, topic_id, summary_name)`
6. `resolve_archive_dir(project_root)`
7. `resolve_tmp_dir(project_root, bucket_name)`

这样可以把路径变更集中在一处，并降低后续删除兼容逻辑的成本。

## 7. 过渡兼容清单

本轮允许保留最小兼容读取，但必须显式记账，并在代码中统一加中文注释 `过渡兼容：...`。

当前允许存在的兼容点只有：

1. CLI 如果显式传入旧的 `runs/experiment_run_registry.csv`、`runs/judge_absolute_scores.csv`、`runs/llm_expert_simulation_scores.csv` 等旧路径，脚本仍可读取。
2. workbench 继续通过扫描 `runs/**/run_index.json` 列表化运行结果，因此能同时看见旧 run 与新 run。
3. 一次性迁移脚本执行前，部分旧 run 目录可能仍在旧位置；迁移工具需要能识别这些旧目录并搬运。

当前不允许的兼容点：

1. 新运行同时写新路径和旧路径。
2. 批处理脚本长期默认回退到 `runs/` 根目录旧 summaries。
3. 为旧 mock 目录保留永久读取逻辑。

兼容代码删除条件：

1. 所有正式 `topic_001` 结果迁移完毕。
2. workbench 与实验脚本已不再依赖任何旧 root summaries。
3. 迁移脚本执行完成并经用户确认后。

## 8. 受影响模块

至少会影响以下实现：

1. `review_pipeline/agents/runtime.py`
2. `review_pipeline/single_agent_baseline.py`
3. `review_pipeline/experiments/generation_matrix.py`
4. `review_pipeline/experiments/judge_matrix.py`
5. `review_pipeline/experiments/expert_simulation_matrix.py`
6. `review_pipeline/experiments/aggregation.py`
7. `scripts/run_generation_matrix.py`
8. `scripts/run_judge_matrix.py`
9. `scripts/run_llm_expert_simulation.py`
10. `scripts/aggregate_experiment_results.py`
11. `review_pipeline/workbench_api/task_status.py`
12. `review_pipeline/workbench_api/run_index.py`
13. `README.md`
14. `docs/architecture/current-system-architecture.md`

## 9. 测试与验证策略

本轮需要至少补齐以下验证：

1. 多智能体正式 run 默认写入 `runs/topics/<topic_id>/multi_agent/`
2. 单智能体正式 run 默认写入 `runs/topics/<topic_id>/single_agent/`
3. 多智能体 mock 默认写入 `runs/tmp/mock/topics/<topic_id>/multi_agent/`
4. 单智能体 mock 默认写入 `runs/tmp/mock/topics/<topic_id>/single_agent/`
5. generation/judge/expert/aggregate 默认 summaries 路径切到 `runs/topics/<topic_id>/summaries/`
6. CLI 对显式传入旧路径仍可读取
7. workbench 扫描 `run_index.json` 后仍能列出新路径下的运行结果
8. 迁移脚本能正确搬运正式 run、归档 dev/live run、清理 mock 与临时目录

## 10. 风险与约束

主要风险如下：

1. 目录迁移后，如果登记表中的 `run_dir / review_file / reference_registry_file` 不同步重写，后续 judge 与聚合会直接失效。
2. workbench 当前很多状态推断逻辑依赖 `run_index.json` 扫描和现有目录习惯，需要确认不会误把 archive/tmp 结果当成正式结果。
3. 旧路径清理顺序如果放在代码改造之前，可能导致中间阶段无法回放或无法比对。

因此执行顺序必须是：

1. 先改代码默认写新路径
2. 再补测试
3. 然后执行一次性迁移与清理
4. 最后重跑新的 summaries 与 aggregated 结果

## 11. 结论

本轮采用方案 A：

1. `runs/` 根目录只保留 `topics/`、`archive/`、`tmp/` 三级入口
2. 正式结果按 `topic_id` 收口
3. 统计汇总按 topic 收口
4. dev/live 目录移入 archive
5. mock/test/schema-runtime 目录移入 tmp
6. 兼容读取只保留最小集合，并在实现与文档中明确记录为待删债务
