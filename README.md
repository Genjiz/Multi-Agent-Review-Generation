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
| `tools/` | 数据准备、合同导出和文档渲染等支撑工具，不承载正式实验方法 |
| `docs/` | 当前架构、目标规范、长期决策、任务计划与论文资料 |

“支撑工具”是为正式实验提供输入准备、快照导出或文档生成的辅助程序。它们不定义生成方法或评估方法，也不把产物写入其他实验单元的正式结果目录。

## 环境

- Windows，PowerShell 7
- Conda 环境：`AutoReview`
- Python 命令统一通过 `C:\ProgramData\miniconda3\Scripts\conda.exe` 的 `conda run` 执行
- 外部模型连接从根目录 `.env` 读取；首次使用时复制 `.env.example` 并填写本机 API Key
- Qwen 3.7 Max 与 GLM 5.2 评价使用独立 `QWEN_MAAS`、`GLM_MAAS` 配置，不改写既有 Qwen/GLM 后端
- 两个 MaaS 评价后端均显式关闭思考模式；Qwen 客户端另固定 `max_tokens=4096`，以获得有界延迟并完整返回严格评分 JSON

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Copy-Item -LiteralPath ".env.example" -Destination ".env"
```

`.env` 不得提交。正式后端和具体模型已经固化在实验单元目录名中，命令行不再接受 profile、architecture、representation 或 run ID 作为实验身份。
DeepSeek 官方已停用旧 API 名称 `deepseek-reasoner`；项目保留既有 `__deepseek_official__deepseek_reasoner` 单元身份，但共享配置 `LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL` 现固定为 `deepseek-v4-flash`。官方说明旧名称在退役前对应 V4-Flash 思考模式，V4-Flash 的思考模式默认启用，常规请求默认推理强度为 `high`，因此既有请求结构无需额外切换参数。

## 数据准备

主题由 `data/topics/index.json` 将稳定 `topic_id` 映射到物理目录。将 `topic_003` 的来源表转换为标准论文输入：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m tools.data.convert_xlsx_to_papers_jsonl --topic-id topic_003
```

该工具只读取对应主题的 `source_table.xlsx` 并更新 `papers.jsonl`，不生成其他平行输入工件，也不写入 `results/`。正式生成单元只读取 `papers.jsonl`；引用 ID 集合、参考文献映射和作者研究亮点路由均在内存中派生。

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
2026-07-20 的旧版 `topic_002/review_001` 曾由五阶段 proposed 流程完成并通过幂等验证；该旧记录后来被移出当前正式结果，本页下述 2026-07-24 结果为当前版本重新生成。
截至 2026-07-23，`topic_004/review_001` 已由当前条件修订闭环正式完成并验证重复运行直接跳过；该次真实运行同时暴露出“修订声明与正文实际修改不一致仍可通过结构校验”的当前限制，详见当前架构文档。
截至 2026-07-24，MA-H-Raw 的 `topic_001/review_001` 已在生成门禁与内容质量评价解耦后完成真实恢复式冒烟测试：正式终稿7028个字符，规范 `[@paper_id]` 引用19/50并形成19条 citation map，但按正文中任意格式的已知 PII 提及统计实际覆盖46/50，未出现未知 PII。幂等复跑返回 `skipped`。
同一版本随后从零运行 `topic_002/review_001`，约8分58秒完成。Section Writer 阶段按任意格式提及23/50个已知 PII，其中只有8个使用规范 `[@paper_id]`；全文统筹保留了同一组23篇论文身份，但把8个规范引用也改写为非合同格式，最终8个写成 `[PII]`、15个直接裸写，未出现未知 PII。由于规范稳定引用为0，citation map 为空。`topic_003/review_001` 首次运行因 Section Writer 返回不可解析响应而失败，复用7个检查点恢复后完成；最终规范引用45/50，按任意格式的已知 PII 提及覆盖49/50，未出现未知 PII。两个 completed 结果复跑均返回 `skipped`。这组结果表明当前主要异常是 topic2 的 Section Writer 覆盖偏低及全文统筹引用格式失真，而不是三个主题普遍缺少论文提及；后续需区分“论文身份提及覆盖”和“规范稳定引用覆盖”。
同日追加的诊断重复 `topic_002/review_002` 在旧重试实现下两次因 Section Writer 响应不可解析而中断，保留6个有效检查点。解析失败纳入三次内容重试后，流程从检查点恢复并约3分43秒完成：最终正文6895个字符，按任意格式准确提及50/50个输入 PII，其中23个使用规范 `[@paper_id]` 并形成23条 citation map，另有27个只以裸 PII 出现，未知 PII 为0；证据核验未报告问题，共提交5个阶段文件。复跑返回 `skipped`。该重复结果说明 `review_001` 的23/50身份覆盖不是 topic2 的稳定必然结果，不能只凭单次样本推断方法的固定覆盖水平。
MA-H-Raw 的 `topic_005/review_001` 也已从零完成：约7分50秒生成7237字符正文，按任意格式准确提及50/50个输入 PII，其中22个使用规范 `[@paper_id]` 并形成22条 citation map、24个使用 `[PII]`、4个仅裸写 PII，未知 PII 为0。初次证据核验发现1条 `overgeneralization`，单轮修订后复核确认为 `resolved` 且无新增问题，共提交7个阶段文件；复跑返回 `skipped`。至此，MA-H-Raw 已为五个 topic 各保留至少一条 completed 的 `review_001` 正式结果。
当前 Planner、Comparator、Section Writer、全文统筹和证据核验的各调用模式在模型响应无法解析为 JSON、必要 Schema 或结构性交接校验失败时，均使用原 Prompt 与原输入最多独立重试 3 次，即每个逻辑任务最多 4 次内容尝试；重试不携带错误信息或上次响应。DeepSeek official 每次业务调用遇到超时、连接错误、429 或服务端错误时最多进行 3 次 HTTP 尝试，网络重试与内容重试分别计数。证据核验无问题时直接结束；有问题时全文统筹最多修订一次，并在一次简化复核后停止。
当前多智能体 Section Writer 的模型输出只包含 `markdown`，`topic_id`、`subtheme_id`、标题和聚合顺序均由工作流绑定；不再要求没有下游消费者的 `claims`。生成流程只把不可解析的必要结构、空正文、不可执行的子主题和实验处理泄漏作为阻断条件；数字引用、未知引用、无引用、论文覆盖不足和正文长度不足会原样保留在正式综述中，供后续自动评价与专家评价。`citation_map` 只收录能够由当前 `papers.jsonl` 解析的正文引用，不为错误引用伪造映射。

受控研究亮点 proposed 单元使用独立方法身份运行：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.run --topic-id topic_004 --record-id review_001
```

其结果固定写入 `results/generation/proposed/controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner/<topic_id>/`。截至 2026-07-23，`topic_004/review_001` 已完成真实全流程运行：4 个子主题、50 篇 included 论文、8 个正式阶段文件和 50 条 citation map；核验发现的 1 条来源方向矛盾经单轮修订后由复核确认解决。重复运行返回 `skipped`，11 个正式结果文件均未改写。
截至 2026-07-24，其余四个 `review_001` 也已完成 DeepSeek official 正式运行。`topic_001`、`topic_002`、`topic_003`、`topic_005` 的正文分别为7302、6716、6898、4082个字符，按任意格式提及输入 PII 分别为42/50、46/50、43/50、44/50，citation map 分别为33、46、43、44条；每项均提交8个阶段文件。四项初次证据核验分别发现1、5、2、2条问题，经唯一一轮修订后全部在复核中标记为 `resolved`，且均无新增问题。topic2 和 topic3 首次运行在第二个 Comparator Control 连续3次读取超时后退出，随后各自复用3个检查点完成；topic5 的前两次 Planner 均连续3次读取超时，第三次保持相同实验条件完成。四项 completed 记录统一复跑均返回 `skipped`。至此，MA-H-Controlled 已为五个 topic 各保留一条 completed 的 `review_001` 正式结果。

MA-A、SA-A、SA-H 三类 baseline 均已按 DeepSeek、MiniMax、GLM 三个后端建立独立单元。以 DeepSeek 为例：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.generation.baselines.multi_agent_no_highlight__deepseek_official__deepseek_reasoner.run --topic-id topic_004 --record-id review_001
```

MA-A 保留 MA-H-Raw 的当前五角色条件修订闭环，只从所有 agent 输入中移除作者亮点。SA-A 与 SA-H 均由单个 Single Writer 一次成功生成，使用相同的严格合同、最多 3 次无反馈内容重试、检查点和引用校验；两者仅在逐论文输入是否包含原始 `author_highlights` 上不同。三类 baseline 都只提交正文、citation map 和阶段快照，不再要求额外的最终 `claim_citation`。

截至 2026-07-23，三个 DeepSeek baseline 均已用 `topic_004/review_001` 完成正式结果。MA-A 首次流程被 Section Writer 的稳定引用合同阻断；经用户明确授权再执行一次额外人工恢复后完成正式提交：终稿 6059 个字符、50 个唯一稳定引用、50 条 citation map 和 7 个阶段文件，初次核验的 5 条 `unsupported_claim` 经实际修改正文后在复核中全部解决。SA-A 首次流程的两次 Single Writer 输出都没有任何引用；经用户明确授权再执行一次额外人工恢复后完成正式提交：正文 3164 个字符、33 个唯一稳定引用、33 条 citation map 和 1 个阶段文件。SA-H 在一次工作流运行中完成：正文 2798 个字符、25 个唯一稳定引用、25 条 citation map 和 1 个阶段文件。三者复跑均返回 `skipped` 且正式文件未改写；MA-A、SA-A 的首次失败与额外恢复必须在调用成本和一次通过率分析中分开记录。
截至 2026-07-25，MA-A、SA-A、SA-H 的其余四个 `review_001` 也已完成，三类 baseline 均达到5/5，连同两类 proposed 共形成25个 completed 的“方法 × topic”候选。MA-A 的 topic1、2、3、5 分别为7501/26、6197/39、7135/50、6580/24（正文字符/citation map 条目）；SA-A 分别为5319/44、4095/37、4063/36、3307/0；SA-H 分别为3214/42、5036/0、3714/30、5112/43。SA-A/topic5 与 SA-H/topic2 虽提及已知 PII，但没有规范引用，citation map 为空，作为真实质量现象保留。12条新增记录统一复跑均返回 `skipped`，25条正式记录均具有核心文件且没有残留恢复目录。

所有生成实验单元及职责见 `methods/generation/README.md`。

## 评估实验

当前绝对评分与模拟专家评价均并行保留 5 分制和 7 分制，并分别支持 DeepSeek V4-Flash 思考模式、Qwen 3.7 Max 与 GLM 5.2。绝对评分使用六个正式维度；模拟专家评价使用三个正式维度加一个总体使用意愿辅助项。两种尺度沿用相同匿名输入和维度结构，但 Prompt、分数范围、rubric ID 与正式结果目录独立，不能跨尺度直接合并均值。两类输入都会向评价模型提供相同 topic 的完整论文题名、摘要、作者研究亮点和引用信息。

以保留 DeepSeek Reasoner 兼容身份、实际调用 V4-Flash 思考模式的受控亮点综述评价为例：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.evaluation.llm_judges.absolute_judge__deepseek_official__deepseek_reasoner.run --generation-type proposed --generation-unit-id controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner --topic-id topic_004 --record-id review_001
```

同一候选的 DeepSeek 模拟专家评价：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.evaluation.expert_simulations.expert_simulation__deepseek_official__deepseek_reasoner.run --generation-type proposed --generation-unit-id controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner --topic-id topic_004 --record-id review_001
```

每个候选的单次正式评价结果包含匿名 `request.json`、标准化 `response.json` 和最后提交的 `score.json`。DeepSeek 七分制重复评价写入 `results/evaluation/<评价分类>/<评价单元>/<生成分类>/<生成单元>/<topic>/<record>/<replication_id>/`；`review_001` 始终表示被评价综述，`replication_001`、`replication_002` 等表示对它的独立评价次数。

截至 2026-08-04，DeepSeek 七分制的 `replication_001`、`replication_002`、`replication_003` 均已覆盖五种生成方法 × 五个 topic 的 25 个 `review_001`：每轮各有 25 条绝对评价和 25 条模拟专家评价。三轮共 150 条正式记录已通过目录、身份、量表合同、标准化响应和总体分校验，同一候选三轮匿名请求的 SHA-256 完全一致。第三轮绝对评价均值为 4.633332，模拟专家总体分均值为 4.560008。

同一候选运行第三次 DeepSeek 七分制绝对评价时，继续使用原评价单元，只增加重复次数参数：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.evaluation.llm_judges.absolute_judge_7_point__deepseek_official__deepseek_reasoner.run --generation-type proposed --generation-unit-id controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner --topic-id topic_004 --record-id review_001 --replication-id replication_003
```

模拟专家评价同样使用 `expert_simulation_7_point__deepseek_official__deepseek_reasoner.run` 和相同的 `--replication-id`。省略该参数时默认读取或写入 `replication_001`。

Qwen 与 GLM 的单元身份分别使用 `__qwen_maas__qwen3_7_max` 和 `__glm_maas__glm_5_2`；五分制入口为 `absolute_judge` / `expert_simulation`，七分制入口为 `absolute_judge_7_point` / `expert_simulation_7_point`。2026-08-03 已完成 8 个新单元的离线实现与验证，尚未运行真实批量评价。

截至 2026-07-25，DeepSeek 的 5 分制和 7 分制评价均已覆盖五种生成方法 × 五个 topic 的全部 25 个 `review_001` 候选。每种分制分别包含绝对评分 25 条、模拟专家评价 25 条，共 50 条 completed 正式记录，全部使用当前 `deepseek-v4-flash` 配置。5 分制总体均值为 3.636676；7 分制绝对评价均值为 4.673336、专家总体分均值为 4.546672、两类总体分联合均值为 4.610004。两种分制的全量命令复跑均为 25/25 `skipped`。

聚合正式评估结果：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m methods.evaluation.statistics.experiment_aggregation.run
```

该命令会在 `results/evaluation/statistics/experiment_aggregation/` 刷新五分制兼容聚合 `aggregates.json`、`aggregates.csv`，分量表聚合 `aggregates_by_rubric.json`，以及两个可直接用浏览器打开的分制报告：`all_scores.html` 只含 5 分制结果；`all_scores_7_point.html` 在单一自包含文件中动态提供“汇总对照”和每个已发现 `replication_*` 的详细视图。每次详细视图均包含按方法汇总、绝对评分全部六个维度、专家模拟评分三个正式维度和总体使用意愿辅助项，并支持按方法和 topic 筛选；汇总视图横向展示全部重复评价的总体分。

同命令另刷新 `method_mean_summary.html` 与配套 `method_mean_summary.json`：跨 replication 求均值的“方法均值”汇总。HTML 内含两张表——不分 topic 的方法均值（跨 topic、跨 replication）与分 topic 的方法均值（每个 topic 内跨 replication），均覆盖绝对总体、6 个绝对维度、专家总体、3 个专家维度与总体使用意愿，分 topic 表支持按方法筛选；JSON 以 `by_method`、`by_method_topic` 两个嵌套结构提供同一组数值与样本数，便于论文表格回归校验。

评估默认只扫描 `results/`，不会扫描 `tmp/`。完整单元索引见 `methods/evaluation/README.md`。

## 合同导出与论文渲染

重新生成正式 DeepSeek 代表单元的 agent 输入输出合同快照：

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m tools.exports.export_agent_contracts
```

论文 Word 渲染入口已收口到 `tools/documents/render_manuscript_docx.py`；运行前必须遵循 `docs/paper_jqxb/18_general_academic_writing_constraints.md` 和 `19_jqxb_paper_specific_constraints.md`。

## 验证

```powershell
Set-Location -LiteralPath "C:\Users\10564\Desktop\多智能体系列\多智能体自动生成综述\Multi-Agent-Review-Generation"
& "C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m unittest discover -s tests -t . -v
```

正式结果不得作为测试输出。Python 测试的临时文件使用测试临时目录或 `tmp/`。
