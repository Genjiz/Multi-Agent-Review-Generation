# 当前系统架构

## 1. 文档定位

本文只记录已经落地并通过代码检查或自动化测试的实现态。目标约束见 `docs/specifications/target-implementation-spec.md`，快速命令见根 `README.md`。

## 2. 系统边界

项目在固定论文集上生成学术综述，并对正式生成结果进行大模型评价或无模型统计。系统不负责在线论文检索，也不把一次命令的可变参数当成实验身份。实验身份由稳定目录完整表达：方法或评价流程、API 后端和具体模型任一变化，都对应独立实验单元。

端到端边界为：

```text
data/topics/index.json + topic 输入工件
  -> methods/generation/<type>/<unit>/run.py
  -> results/generation/<type>/<unit>/<topic_id>/
  -> methods/evaluation/<type>/<unit>/run.py
  -> results/evaluation/<evaluation_type>/<evaluation_unit>/<generation_type>/<generation_unit>/<topic_id>/<record_id>/[<replication_id>/]
```

测试、恢复草稿、调试日志和 mock 不进入这条正式结果链，统一留在 `tests/` 或 `tmp/`。

## 3. 目录分层

| 路径 | 当前职责 |
|---|---|
| `methods/generation/proposed/` | 本文提出的方法；包含直接路由作者研究亮点和按子主题受控路由研究亮点的多智能体流程 |
| `methods/generation/baselines/` | 多智能体无研究亮点、单智能体无研究亮点、单智能体带作者研究亮点三类正式基线 |
| `methods/generation/ablations/` | 消融分类已建立；当前没有已实现的正式消融单元 |
| `methods/generation/shared/` | 主题解析、稳定记录身份、结果校验和提交等与模型无关的稳定模块 |
| `methods/evaluation/llm_judges/` | DeepSeek V4-Flash 思考模式、Qwen 3.7 Max、GLM 5.2 的五分制与七分制独立绝对评分单元 |
| `methods/evaluation/expert_simulations/` | DeepSeek V4-Flash 思考模式、Qwen 3.7 Max、GLM 5.2 的五分制与七分制独立模拟专家评价单元 |
| `methods/evaluation/statistics/` | 不依赖外部模型的正式结果聚合 |
| `methods/evaluation/shared/` | 候选稳定身份和支持可选 `replication_id` 的评估结果追加存储 |
| `results/` | 唯一正式结果树，代码分类和实验单元名与 `methods/` 一一镜像 |
| `data/topics/` | topic 索引、源表和唯一标准化生成输入 `papers.jsonl`；旧 topic 中的历史派生文件不再被读取 |
| `tools/` | 数据准备、合同导出和论文渲染工具 |
| `tests/` | 离线单元、集成、fixture 与 fake client |
| `tmp/` | 可清理的恢复、调试和日志目录 |

## 4. 生成实验单元

当前共有 11 个生成单元：2 个 proposed 与 9 个 baseline。baseline 覆盖三种后端/模型组合：

- `deepseek_official__deepseek_reasoner`：保留的实验兼容身份；实际 API 模型名现为 `deepseek-v4-flash`，使用默认启用的思考模式和默认 `high` 推理强度。
- `minimax_official__minimax_m2_7`
- `glm_relay__glm_5`

方法组合为：

- `highlight_aware_multi_agent`：五阶段 proposed，从 `papers.jsonl` 直接路由作者研究亮点；当前仅有保留 `deepseek_reasoner` 身份的 DeepSeek V4-Flash 思考模式单元。
- `controlled_highlight_multi_agent`：五角色 proposed，按 Planner 子主题对作者研究亮点执行 A/B/C 分类并受控路由；当前仅有保留 `deepseek_reasoner` 身份的 DeepSeek V4-Flash 思考模式单元。
- `multi_agent_no_highlight`：五角色多智能体基线，不向任何 agent 注入作者研究亮点。
- `single_agent_no_highlight`：单个 Single Writer 一次生成，不注入作者研究亮点。
- `single_agent_with_highlight`：单个 Single Writer 一次生成，把原始作者研究亮点内嵌到对应论文。

五个 DeepSeek 生成单元与四个 DeepSeek 评价单元统一读取 `LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL`。2026-07-25 起该变量由 `deepseek-reasoner` 更新为 `deepseek-v4-flash`；单元目录和结果目录不改名。DeepSeek 官方说明旧 `deepseek-reasoner` 在退役前对应 `deepseek-v4-flash` 的思考模式，而 V4-Flash 当前 `thinking` 默认 `enabled`、常规请求的 `reasoning_effort` 默认 `high`。项目据此把这次变化作为 API 名称迁移而非实验模型变更，不显式添加与默认值相同的请求参数，并允许复用迁移前已通过合同校验的 V4-Flash 思考模式检查点。

每个单元独立保留 `config.py`、`llm_client.py`、请求参数、重试和解析逻辑；没有统一模型客户端。单元入口只接收 `topic_id`、`record_id`，需要时允许显式重试损坏记录。

### 4.1 直接亮点 proposed 五智能体条件闭环

DeepSeek proposed 当前包含五个智能体角色，并按核验结果采用条件调用：

```text
planner -> comparator -> section_writer -> fulltext_coordinator_initial
    -> evidence_verifier_initial
    -> [fulltext_coordinator_revision -> evidence_verifier_recheck]
```

运行时从 `papers.jsonl` 构造前三个智能体输入。planner 的每个论文对象内嵌对应 `author_highlights`；comparator 按 planner 的 3—5 个有序子主题分别接收主要或次要归属的 included 论文；section writer 接收当前子主题论文内嵌的作者研究亮点。首次全文统筹只接收 Planner 全文规划和 Section Writer 子主题正文，不接收论文记录、研究亮点、Comparator 输出或逐字主张。第五个智能体已由直接改写正文的 Review Editor 改为只提出问题的证据核验智能体。各调用模式均有独立严格合同，快照由 `tools/exports/export_agent_contracts.py` 生成。

DeepSeek proposed 的 planner Prompt 当前以精炼的正向任务说明规划 3—5 个子主题、主题边界、章节核心问题和全文叙述主线，并为输入论文建立规划记录。Prompt 要求所有自然语言字段使用中文，同时保持 JSON 字段名、合同枚举和稳定 ID 不变。`PlannerInput` 严格限定 topic 和自包含论文对象；`PlannerOutput` 严格限定总体格局、有序子主题、跨主题综合、研究空白和可辨识的 included/excluded 论文分配，所有模型均拒绝合同外字段。工作流继续校验 topic、3—5 个唯一且可执行的子主题、结构和枚举；论文遗漏、未知论文分配和覆盖不足不再阻断，未知分配不会被路由到下游。Planner 输出无法解析为 JSON、未通过必要 Schema 或结构无法消费时，使用完全相同的 Prompt 和输入最多独立重试 3 次，不携带错误信息、首次响应或对话历史。

Comparator 不再生成逐论文文献画像。工作流按 Planner 子主题顺序建立 3—5 个 `ComparatorSubthemeInput`：规划上下文只含当前 `subtheme`，论文只含当前子主题的主要或次要归属 included 论文、作者研究亮点和 `assignment_role`。每次模型只输出 `comparison_findings` 和 `research_gaps`，二者都允许为空；有比较发现时合同仍要求固定关系枚举和至少两条证据记录。Prompt 继续要求证据使用输入中的稳定 ID，但证据 ID 错误被视为比较质量问题，不再触发重试。`topic_id` 和 `subtheme_id` 由工作流按 Planner 顺序绑定并聚合为 `topic_id + subtheme_comparisons[]`。Comparator 不承担跨主题综合；响应无法解析为 JSON、必要 Schema 或结构无法消费时才以原 Prompt 和原输入最多独立重试 3 次。

Section Writer 同样按 Planner 子主题顺序调用 3—5 次。单次 `SectionWriterSubthemeInput` 只包含主题范围、叙述主线、当前子主题、当前子主题 included 论文的题名、摘要、年份、作者研究亮点与 `primary | secondary` 角色，以及对应 Comparator 的局部比较发现和研究空白；不发送完整 Planner、完整 Comparator、`reference_entry`、顶层亮点映射或单列引用白名单。模型单次只输出非空 `markdown`，所有自然语言内容要求中文；`topic_id`、`subtheme_id`、标题、使用论文列表和聚合顺序由程序派生。工作流仍从正文提取引用用于阶段记录，但数字引用、未知或跨子主题引用、无引用和 primary 覆盖不足均原样保留，不再触发内容重试。MA-H-Raw、MA-H-Controlled 与三个 MA-A 后端均使用这一合同；Section Writer 不再生成没有下游消费者的 `claims`。

首次全文统筹使用严格的 `FulltextCoordinatorInitialInput` 与 `FulltextCoordinatorInitialOutput`。输入只包含 topic、Planner 的主题范围、组织逻辑、叙述主线和三个全文级章节计划，以及按 Planner 顺序排列的 `subtheme + section_markdown`；输出为包含题名、引言、总体格局、有序子主题、跨主题综合、总体研究空白与未来方向、结论的结构化 `ReviewDocument`。工作流继续校验 topic、章节身份、子主题集合与顺序和必需正文非空，并依据 Planner 标题确定性组装 Markdown。引用集合漂移、数字或未知引用以及 included 覆盖缺失作为全文统筹质量保留，不再阻断或触发内容重试；响应无法解析为 JSON、必要 Schema 或结构无法消费时才以原 Prompt 和原输入最多独立重试 3 次。流程不再构造跨阶段 `claim_citation`。

首次证据核验一次接收完整 `ReviewDocument`、Planner 主题范围与叙述主线，以及所有 included 论文的题名、摘要、年份和作者研究亮点；excluded 论文和其他中间阶段结果不进入输入。模型只输出最多 10 条实质性问题，问题类型限定为无依据论断、过度概括、错误归因、来源冲突、主题偏航和全文内部矛盾；问题必须用章节 ID 和正文逐字片段定位，纯表达偏好不得进入报告。问题 ID 由工作流稳定派生。问题列表为空时直接形成最终正文，不调用修订或复核。

存在问题时，全文统筹只修订一次，并逐项返回 `addressed | not_addressed`；修订输入只附带问题实际关联的原始论文证据，输出仍为完整 `ReviewDocument`，且必须保持章节身份与顺序。逐子主题引用集合漂移和 included 覆盖不足不会阻断修订结果。随后证据核验智能体简化复核一次，将原问题标为 `resolved | unresolved`，并最多登记 3 条修订新引入的实质问题。复核结果只保存，不触发第二轮修订。

### 4.2 受控亮点 proposed

`controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner` 从直接亮点 DeepSeek 单元复制后独立维护，作为 MA-H-Controlled；原 `highlight_aware_multi_agent__deepseek_official__deepseek_reasoner` 保持 MA-H-Raw 方法身份。两者使用相同论文输入、后端、具体模型、五个智能体角色、全文统筹和证据核验闭环，主要实验变量是作者研究亮点进入规划、比较与写作的方式。

受控单元不增加第六个智能体，而是让 Comparator 承担两种具有独立 Prompt、合同和检查点的任务模式：

```text
planner（不可见作者研究亮点）
  -> 对每个子主题：comparator_control -> comparator
  -> 对每个子主题：section_writer
  -> fulltext_coordinator_initial
  -> evidence_verifier_initial
  -> [fulltext_coordinator_revision -> evidence_verifier_recheck]
```

Planner 只接收 `paper_id`、题名、摘要和基础元数据，据此产生主题范围、叙述主线、3—5 个子主题及逐论文归属。工作流随后仅为当前子主题纳入的论文构造 `HighlightControlSubthemeInput`：每条原始作者亮点按论文内原顺序确定性获得 `H001`、`H002` 等稳定 `highlight_id`，并保留原文。Comparator 的控制模式针对当前子主题输出 A/B/C 分类以及主题适配、摘要支持、跨文献可比性三个维度；当前 `topic_id + subtheme_id` 由工作流绑定，同一亮点在不同子主题下可以得到不同分类。

A 类目标语义为核心适配、摘要完整支持且跨文献可比性高；B 类表示邻近适配、摘要至少部分支持且可比性有限或无，只允许作为受限补充；C 类不进入后续比较和写作输入。分类模型不得改写原亮点；工作流校验分类身份唯一，并由代码按原文连接已知分类、过滤 C、忽略未知分类，再生成只含 A/B 的 `controlled_highlights`。遗漏分类按 C 等价处理而不路由，A/B 分类维度不一致作为控制质量问题保留。C 类或未授权原始亮点进入 Comparator/Section Writer 仍是硬失败，因为这会破坏方法处理条件。

完整 A/B/C 分类按 Planner 子主题顺序聚合为正式 `highlight_control` 阶段。Comparator 和 Section Writer 只看到当前子主题的 A/B 亮点；证据核验仍接收 included 论文的完整原始亮点以及全部控制记录，可报告 `b_highlight_overreach` 和 `c_highlight_reintroduction`，并用 `paper_id + highlight_id + subtheme_id` 精确引用受控记录。C 类因此是“对生成隐藏、对核验保留”，而不是从可审计状态中删除。

当前控制记录表达的是每条亮点在当前子主题下的“可用权限”，Comparator 与 Section Writer 输出没有逐条声明最终实际使用了哪些亮点。因此系统能够审计 A/B/C 分类与可见性边界，但不能仅凭 `highlight_control` 阶段把某条 A/B 亮点认定为已被正文实际采用。

若 Planner 产生 `S` 个子主题，无内容失败且无核验问题时受控单元逻辑调用数为 `3 + 3S`，有问题时为 `5 + 3S`；`S=3` 时分别为 12 次和 14 次。每个 `comparator_control__NN` 与对应比较、写作调用都有独立检查点；响应无法解析为 JSON、分类输出的必要结构或结构性交接校验失败时，才使用原 Prompt 和原输入最多无反馈独立重试 3 次。该单元已通过完整离线测试和 topic4 真实全流程验证。

### 4.3 三类 baseline

`multi_agent_no_highlight`（MA-A）以当前 DeepSeek `highlight_aware_multi_agent`（MA-H-Raw）为母本重建，再复制为 MiniMax 与 GLM 独立单元。三个单元保留相同的五个智能体角色、逐子主题 Comparator 与 Section Writer、全文统筹双模式、证据核验双模式、无反馈内容重试、检查点和条件单轮修订闭环。Planner、Comparator、Section Writer、Evidence Verifier 的论文合同与输入构造删除 `author_highlights`；全文统筹原本就不接收论文或亮点，因此保持不变。若 Planner 产生 `S` 个子主题，无问题路径仍为 `3 + 2S` 次逻辑调用，有问题路径仍为 `5 + 2S` 次。这样 MA-A 与 MA-H-Raw 的团队结构、调用拓扑和确定性边界一致，主要差异只剩作者原始亮点是否进入多智能体流程。

`single_agent_no_highlight`（SA-A）和 `single_agent_with_highlight`（SA-H）均保持一个 `single_writer` 角色和一次成功业务调用，不增加规划、比较、全文统筹或证据核验角色。两类单元使用同构的严格 `SingleWriterInput` / `SingleWriterOutput`、运行时 JSON Schema、最多 3 次无反馈内容重试以及输入与合同指纹检查点。输入统一为 `topic_id + topic_title + papers[]`；SA-A 的论文对象只含 `paper_id`、题名、摘要与基础元数据，SA-H 在同一论文对象中额外包含原始 `author_highlights`，不使用顶层亮点映射或单列允许引用 ID。

Single Writer 只输出非空 `review_markdown`，topic 身份由工作流绑定。工作流确定性提取正文中可解析的 `[@paper_id]` 并派生 citation map；数字引用、未知 ID、无引用和过短正文会保留为正式结果，不触发内容重试。SA-A 与 SA-H 不再要求模型额外构造旧 `claim_citation`，避免把与正文生成无关的结构化任务混入亮点实验变量。三个 backend 的配置、客户端、网络重试和结果身份仍在各单元独立维护。

因此当前主要实验对照为：

- SA-A 与 SA-H：在单智能体架构内检验原始作者亮点。
- MA-A 与 MA-H-Raw：在多智能体架构内检验原始作者亮点。
- SA-A 与 MA-A：在无亮点条件下检验多智能体架构。
- SA-H 与 MA-H-Raw：在原始亮点条件下检验多智能体架构。
- MA-H-Raw 与 MA-H-Controlled：检验直接亮点与受控亮点路由。

### 4.4 正式生成结果

一个 topic 的一个 record 产生：

```text
results/generation/<type>/<unit>/<topic_id>/
├── records/<record_id>.json
├── reviews/<record_id>.md
├── artifacts/<record_id>__citation_map.json
└── stages/<record_id>__<stage>.json
```

上图是当前 11 个正式生成单元的新记录工件集合。共享结果存储由实验单元声明所需 JSON 工件；两类 proposed 与九个 baseline 的新记录均不再要求或提交最终 `claim_citation`。旧正式记录中的历史 claim-citation 快照不因此删除或改写。

恢复内容先写入 `tmp/resume/generation/<unit>/<topic_id>/<record_id>/`。当前多智能体单元为每次逻辑调用保存包含 prompt、输入和输出合同指纹的已校验检查点；Comparator 与 Section Writer、受控单元额外的 Comparator Control 均按子主题使用 `__01` 至 `__05` 后缀，全文统筹和核验模式分别使用 `fulltext_coordinator_initial`、`evidence_verifier_initial`、可选 `fulltext_coordinator_revision` 与可选 `evidence_verifier_recheck`。单智能体基线使用 `single_writer.json` 检查点。指纹一致时重试复用，任一输入、prompt 或合同变化时重新执行对应调用。确定性校验未通过的 bundle 只保留在恢复区供诊断，不提交 completed record。

所有必需工件通过校验后，正式工件逐项替换并最后写 completed record；有效 completed record 默认跳过。损坏记录默认报错，只有显式重试才会移入 `tmp/debug/quarantine/`。当前生成单元在正式提交前拒绝错误的必要阶段结构、不可执行的子主题、空正文、受控亮点处理泄漏以及不完整工件；不再因过短终稿、数字或未知引用、无引用、论文覆盖缺失而拒绝提交。completed 表示结果完整可评价，不表示内容质量合格。

## 5. 数据输入

`data/topics/index.json` 是 topic ID 到物理目录的唯一解析入口，代码不会根据名称猜目录。主题数据分为：

- `source_table.xlsx`：原始来源和人工核对依据，数据转换器读取；
- `papers.jsonl`：正式生成单元唯一读取的持久化主题内容输入。

`tools.data.convert_xlsx_to_papers_jsonl` 按稳定 topic ID 从源表生成 `papers.jsonl`。该工具只写对应主题目录中的这一个文件，不生成 topic manifest、reference registry 或独立亮点表征，也不写正式结果。

生成流程通过 `methods.generation.shared.paper_inputs` 一次加载论文记录，并在内存中派生有序论文 ID、`paper_id -> reference_entry` 映射、`paper_id -> author_highlights` 映射以及不含研究亮点的基础模型论文视图。带亮点方法把作者亮点内嵌到对应论文或构造受控子主题视图；无亮点方法不会把它放入任何模型 payload。最终正文中的未知和数字引用原样保留；`citation_map` 只保存正文中能够由本次 `papers.jsonl` 解析的稳定引用及对应 `reference_entry`，不会为错误引用伪造条目。

五个主题的 `source_table.xlsx` 均固定为同一组有序列：

```text
url, pii, title, authors, year, journal, doi, abstract, highlights, keywords
```

转换器不再兼容其他表头别名。`year` 必须是 Excel 中的整数，`doi` 直接读取并只清理首尾空白，来源期刊统一写入 `metadata.journal`。标准论文记录只保留 `author_highlights`，不再复制生成 `auto_highlights`。

源表 `authors` 已统一截断首次出现的 `Abstract` 及其后误拼接摘要。转换 highlights 时先丢弃首个 `•`、`●`、`▪` 或 `·` 之前的标题或噪声，再按项目符号、分号和换行拆分；任一论文处理后没有研究亮点会立即终止数据准备并报告对应行。

截至 2026-07-23，五个源表已按上述作者规则更新；`topic_003` 和 `topic_004` 已用当前转换器分别生成并验证 50 条 `papers.jsonl` 记录，均未生成任何平行输入文件。topic4 的 50 条记录包含 50 个唯一 `paper_id`，每篇含 3—7 条非空研究亮点，共 226 条。`topic_001` 和 `topic_002` 已有的 `papers.jsonl` 尚未重新生成，仍反映旧转换版本；它们目录中的旧 reference registry、R1 和 topic manifest 作为历史遗留文件保留但已被新代码完全忽略。2026-07-20 的 topic2 旧正式结果后来已移出当前正式结果树；2026-07-24 重新生成的当前记录只提交 review、citation map 和阶段输出。

## 6. 评估

评估候选身份固定为：

```text
generation_type + generation_unit_id + topic_id + record_id
```

LLM 评估单元读取对应正式生成记录，每个候选独立写入：

```text
results/evaluation/<evaluation_type>/<evaluation_unit_id>/
└── <generation_type>/<generation_unit_id>/<topic_id>/<record_id>/
    └── <replication_id>/
        ├── request.json
        ├── response.json
        └── score.json
```

DeepSeek 七分制绝对评价和模拟专家评价启用上述重复测量内层；尚未启用重复测量轴的单次评价仍直接在 `<record_id>/` 保存三文件，统计时按 `replication_001` 解释。`record_id` 始终属于生成候选身份，`replication_id` 只属于评价测量身份，两者不得互换。

两类 LLM 评价共用确定性的匿名输入装配边界。代码先确认候选 completed，再根据 `data/topics/index.json` 加载对应 `papers.jsonl`，向模型只发送匿名 `review_id`、topic ID 与题名、全部论文的稳定 ID、题名、摘要、作者研究亮点、年份和引用条目，以及待评价综述。生成类型、生成单元、候选键和生成记录不进入模型输入，但仍由结果存储在模型调用边界之外记录四轴候选身份。

绝对评分采用 `llm_review_quality_5_point_v1` 合同：内容覆盖与代表性、证据忠实与论断校准、跨文献综合与解释深度、主题聚焦与边界控制、批判性分析与研究空白合理性、结构组织与学术表达共 6 个正式维度。每个维度必须输出 1—5 整数、非空理由和主要证据或问题；程序严格核对字段全集并计算六维算术平均。

模拟专家评价采用 `expert_research_use_value_5_point_v1` 合同：文献理解支持、可信研究启发和科研使用可靠性是 3 个正式维度，总体使用意愿是辅助项。程序只根据三个正式维度计算 `overall_score`，辅助项独立保存。两套合同都拒绝缺字段、额外字段、非整数或越界分数、空理由和错误 review ID。

两个 DeepSeek 七分制评价单元由对应五分制单元复制而来，分别采用 `llm_review_quality_7_point_v1` 和 `expert_research_use_value_7_point_v1`。匿名输入、维度字段、DeepSeek V4-Flash 配置、网络重试和结果三文件存储保持不变；完整七档锚点进入各自 Prompt，单元内合同只接受 1—7 整数。总体分仍由代码确定性计算，专家总体使用意愿仍作为辅助项排除。七分制使用独立评价单元和结果目录，不覆盖五分制结果。

DeepSeek 七分制重复评价复用同一绝对评价单元和同一模拟专家评价单元，通过 CLI 的 `--replication-id replication_NNN` 区分独立测量。结果在同一候选目录下按 `replication_id` 分层，`score.json` 同时保存该身份；完成检测以四轴候选身份加 `replication_id` 为边界。同一次运行增量跳过，新的重复次数会发起独立模型调用，不把重复评价计作新的生成候选，也不复制评价代码、Prompt、合同或客户端。

Qwen 3.7 Max 与 GLM 5.2 各自具有五分制绝对评价、五分制模拟专家评价、七分制绝对评价和七分制模拟专家评价四个独立单元。它们分别读取 `QWEN_MAAS` 与 `GLM_MAAS` 后端配置，共用用户指定的阿里云 MaaS OpenAI 兼容端点，但不复用彼此或既有 `QWEN_OFFICIAL`、`GLM_RELAY` 的实验身份。8 个新单元从对应 DeepSeek 量表母本复制后独立维护，匿名输入、严格评分合同、900 秒单次超时、最多 2 次网络重试、三文件原子提交和 completed 增量跳过边界保持一致。真实调用验证后，两个 MaaS 模型均通过 `extra_body` 显式设置 `enable_thinking=false`；Qwen 另固定 `max_tokens=4096`。七分制 Qwen 模拟专家 Prompt 仅增加模型兼容性约束，明确 `overall_use_willingness` 虽不参与均值但不得省略；量表锚点、评分字段语义和确定性均值算法不变。

结果目录同时镜像评价单元与被评价生成单元，每个候选以稳定 topic/record 独立成目录。结果存储先在评价单元根下的短暂存目录写齐三个 JSON，再一次移动到最终目录；`score.json` 最后形成 completed 标志。Windows 下最终路径可能超过传统 260 字符限制，存储和扫描使用扩展路径前缀，同时保留完整、可读的实验单元名。

已有 completed 评价默认按候选身份和 `replication_id` 跳过。`experiment_aggregation` 只用 Python 标准库扫描 `results/evaluation/**/score.json`，不会导入 NumPy/SciPy，也不会扫描 `tmp/`。聚合入口同时识别旧式单次评价目录和候选内层的 `replication_*`：`aggregates.json`、`aggregates.csv` 和 `all_scores.html` 保持五分制兼容口径，`aggregates_by_rubric.json` 保存逐量表统计；`all_scores_7_point.html` 是七分制唯一报告文件，在同一自包含页面内动态生成全部重复次数的详细视图和横向汇总视图。详细视图呈现绝对评价与专家模拟评价的全部正式维度及辅助项并支持独立筛选；汇总视图按同一候选和方法展示每次正式总体分，不把专家总体使用意愿计入专家总体分，也不把重复测量视作新候选。聚合刷新时继续清理历史独立报告。

## 7. 配置与网络

每个调用外部模型的单元通过自己的 `config.py` 集中读取 `.env` 中对应后端/模型变量。`.env.example` 提供 Base URL、API style 和具体模型名；所有 API Key 示例值为空。

11 个正式生成单元把内容重试与网络重试分开：模型响应无法解析为 JSON、必要 Schema、必要结构或结构性交接校验失败时，使用原 Prompt 与原输入最多触发 3 次新的独立业务调用，即最多 4 次内容尝试；引用、覆盖和长度等质量问题不触发重试。每个模型客户端独立维护网络重试；DeepSeek official 每次业务调用遇到超时、连接错误、429 或服务端错误时，最多进行 3 次 HTTP 尝试，即初始请求 1 次加网络重试最多 2 次。

DeepSeek、MiniMax、GLM relay、Qwen、Kimi relay 以及两个 MaaS 后端运行时不设置本机 HTTP 代理。DeepSeek、Qwen 3.7 Max 与 GLM 5.2 评价客户端每次业务调用最多进行 3 次 HTTP 尝试，单次超时为 900 秒，以容纳 50 篇论文参考材料和完整综述的长上下文评价。只有未来或现存的 Gemini official 单元可以按 AGENTS.md 在当前进程设置本机代理。

## 8. 已验证状态与限制

截至 2026-08-20，已验证：

- 已移除不再使用的本地前后端应用、服务启动器、专属测试和过时架构概览；正式生成、评估、数据、合同导出与论文渲染入口不依赖这些路径。仓库结构回归测试覆盖已删除路径和现行文档引用，完整 Python 测试 241 项通过。
- 2026-08-03，DeepSeek 七分制第二次独立评价已覆盖 MA-H-Raw、MA-H-Controlled、MA-A、SA-A、SA-H 在 `topic_001` 至 `topic_005` 的全部 25 个 `review_001` 候选：绝对评价 25 条、模拟专家评价 25 条，共 50 条 completed 正式记录。执行期间多个 DeepSeek reasoner 请求出现 15—30 分钟长尾，最后一条绝对评价首次三次读取均超时，单记录增量恢复后成功；completed 结果未被覆盖。50 条记录的 `request.json + response.json + score.json`、四轴身份、rubric ID、维度集合、1—7 整数范围、辅助项和确定性总体均值均逐条通过校验；两个统一入口复跑均为 25/25 `skipped`、0 失败。第二次绝对评价均值为 4.626668，模拟专家总体分均值为 4.653336，两类联合均值为 4.640002。2026-08-04，七分制报告收口为单一 `all_scores_7_point.html`，页面内包含两次完整明细和汇总对照三个可切换视图，旧的两个独立七分制页面由聚合入口清理；三个视图均通过本机 Edge 实际渲染检查。评价定向测试 23 项通过。
- 2026-08-04，DeepSeek 七分制第三次独立评价通过统一的两个评价单元完成同一批 25 个 `review_001`：绝对评价 25 条、模拟专家评价 25 条。执行期间出现 DeepSeek 15—45 分钟长尾、`APITimeoutError`、`APIConnectionError`，以及一次模型响应通过合同后 Windows 最终目录替换的瞬时 `WinError 5`；批处理按候选增量恢复，未覆盖 completed 结果，也未把不完整记录计为完成。三轮两类评价共 150 条正式记录逐条通过路径、候选身份、`replication_id`、量表合同、标准化响应和确定性总体分校验；50 个“评价类型 × 候选”组合的三轮 `request.json` SHA-256 一致。第三次绝对评价均值为 4.633332，模拟专家总体分均值为 4.560008。最终 `all_scores_7_point.html` 在一个文件内提供汇总及三次完整详情，第三次两类明细均为 25/25，汇总页和第三次详情页通过本机 Edge 实际渲染检查；完整 Python 测试 231 项通过。
- 2026-08-03，五分制与七分制的绝对评价、模拟专家评价分别新增 Qwen 3.7 Max 与 GLM 5.2，共 8 个正式单元。两个模型使用独立 `QWEN_MAAS`、`GLM_MAAS` 配置和固定结果身份，不改变既有 Qwen/GLM 后端。真实七分制冒烟先复现默认思考模式的长延迟和 Qwen 末尾字段缺失，随后以模型专属非思考参数、Qwen 4096 输出上限和严格合同完成 Red → Green 修正；最终完整 Python 测试 229 项通过。当前四个七分制单元共有 64 条 completed 正式记录，三文件、量表 ID、1—7 分数和总体均值已验证；剩余 36 条因阿里云返回 `403 insufficient_quota` 暂停，额度恢复后由同一入口增量补跑。
- 生成层 178 项测试通过，覆盖两个 proposed 与九个 baseline。MA-A DeepSeek 在 3 个子主题 fixture 上与 MA-H-Raw 同为 9 次无问题路径调用，所有嵌套模型输入均不含作者亮点；MiniMax 与 GLM 单元具有相同五角色合同和独立客户端。SA-A/SA-H 六个单元均使用严格 Single Writer 必要结构合同，DeepSeek 对照载荷除逐论文 `author_highlights` 外一致，结构重试和检查点恢复测试通过。九个 baseline 的正式入口均已用 fake client 完成提交，record 工件集合统一为 review 与 citation map。
- 生成可执行性门禁与内容质量评价已完成解耦：离线回归确认 Planner 遗漏或未知分配、Comparator 未知证据、Section Writer/全文统筹/修订的错误引用与覆盖不足，以及最终短正文均不再触发内容重试或阻断提交；错误引用保留在正文，citation map 只映射已知稳定 ID。局部 Comparator、Section Writer 和 Comparator Control 的 topic/subtheme 身份均由代码绑定。受控单元的遗漏分类按 C 等价隐藏，C/原始亮点下游泄漏仍会失败。合同快照重新导出并通过 3 项导出测试；内容重试扩展后的完整 Python 测试 215 项通过。门禁改造的离线验证阶段未调用真实模型。
- 门禁解耦后，MA-H-Raw 的 `topic_001/review_001` 已完成 DeepSeek official 真实恢复式冒烟测试。运行复用 Planner、5 个 Comparator 和前 2 个 Section Writer 有效检查点，从第三个 Section Writer 继续，沙箱外恢复调用约122秒后提交 completed 记录。最终正文7028个字符，规范 `[@paper_id]` 引用19/50并形成19条 citation map；按正文中任意格式的已知 PII 提及统计实际覆盖46/50，其中另有27篇以裸 PII 出现，未出现未知 PII。证据核验报告0个问题，未触发修订与复核，共提交5个阶段文件。重复运行在模型客户端初始化前返回 `skipped`。
- 同一门禁版本的 MA-H-Raw `topic_002/review_001` 与 `topic_003/review_001` 也已完成真实测试。topic2 无检查点从零运行约8分58秒，Planner 形成3个子主题；Section Writer 聚合阶段按任意格式提及23/50个已知 PII，其中8个使用规范 `[@paper_id]`。全文统筹保留了同一组23篇论文身份，但把8个规范引用也改写为非合同格式；最终5651字符正文中8个写成 `[PII]`、15个直接裸写，未出现未知 PII，但规范引用为0，因此 citation map 为空。证据核验报告1条 `unsupported_claim` 并触发修订与复核，修订未恢复规范引用，共提交7个阶段文件。topic3 无检查点首次运行约8分26秒，在第三个 Section Writer 因响应不含有效 JSON 对象而失败；当时的旧内容重试只捕获 `StageContractError`，未捕获 `ModelResponseError`，因此没有自动重试。随后复用 Planner、4个 Comparator和前2个 Section Writer共7个检查点恢复，约1分51秒后完成；最终正文6896字符，规范引用45/50并形成45条 citation map，按任意格式的已知 PII 提及统计覆盖49/50，另有4篇以裸 PII 出现，未出现未知 PII；证据核验报告0个问题，共提交5个阶段文件。两项 completed 结果复跑均返回 `skipped`。三个真实样本的规范稳定引用覆盖分别为19/50、0/50和45/50，任意格式已知 PII 提及覆盖分别为46/50、23/50和49/50；topic2 的首个样本主要异常是 Section Writer 覆盖偏低及全文统筹破坏机器可读引用格式，而不是三个主题普遍缺少论文提及。
- `topic_002/review_002` 作为保留首个样本的诊断重复，在旧重试实现下先后两次于第二个 Section Writer 因 `ModelResponseError` 中断；Planner、4个 Comparator和第1个 Section Writer共6个检查点有效保留。统一内容重试扩展为3次并纳入解析失败后，从检查点恢复约3分43秒完成。最终正文6895字符，按任意格式准确提及50/50个输入 PII，其中规范 `[@paper_id]` 为23/50并形成23条 citation map，另27篇只以裸 PII出现，未知 PII为0；证据核验报告0个问题，共提交5个阶段文件。相同命令复跑在模型客户端初始化前返回 `skipped`。该重复说明 topic2 的23/50身份覆盖存在明显采样波动，`review_001` 不应被选择性替换，但不能代表该主题的稳定覆盖水平。
- MA-H-Raw 的 `topic_005/review_001` 已在统一内容重试版本上从零完成 DeepSeek official 真实运行，约7分50秒提交 completed 记录。Planner 形成4个子主题，4个 Comparator 与4个 Section Writer 均完成；初次证据核验报告1条位于 `st2_performance` 的 `overgeneralization`，单轮全文修订将其标记为 `addressed`，简化复核确认为 `resolved` 且未发现新问题。最终正文7237字符，按任意格式准确提及50/50个输入 PII，其中规范 `[@paper_id]` 为22/50并形成22条 citation map，24篇使用 `[PII]`，另4篇仅裸写 PII，未知 PII为0；共提交7个阶段文件。相同命令复跑在模型客户端初始化前返回 `skipped`。至此，MA-H-Raw 已为 `topic_001` 至 `topic_005` 各保留至少一条 completed 的 `review_001` 正式结果。
- 2026-07-23 的上一完整验证状态中，正式单元枚举覆盖当前 11 个生成单元；合同快照按 Raw、Controlled、MA-A、SA-A、SA-H 五个 DeepSeek 代表单元分区导出，当时完整 Python 测试共 211 项通过。
- `topic_004/review_001` 已从受控亮点正式入口完成真实全流程运行，耗时约 42 分 51 秒。Planner 规划 4 个子主题并纳入全部 50 篇论文；226 条原始作者亮点按论文归属和子主题展开为 396 条控制判断，其中 A 类 162 条、B 类 92 条、C 类 142 条。Comparator 形成 14 条比较发现和 6 条研究空白，Section Writer 登记 47 条逐字主张。首次全文统筹后，证据核验定位 1 条 `source_contradiction`：课程难度对生动性、专业知识与回访意图关系的调节方向被写反；单轮修订实际改变了 `ReviewDocument` 并移除原问题片段，简化复核标记为 `resolved`，未报告新问题。最终正文 7173 个字符，包含 50 个唯一稳定引用，citation map 同为 50 条且集合一致，无数字引用；共提交 8 个阶段文件。相同命令复跑返回 `skipped`，11 个正式结果文件的 SHA-256 哈希全部不变。
- MA-H-Controlled 的 `topic_001`、`topic_002`、`topic_003` 和 `topic_005` 也已在相同实现上完成 DeepSeek official `review_001` 正式运行。四项正文分别为7302、6716、6898、4082字符，按任意格式提及输入 PII 分别为42/50、46/50、43/50、44/50，citation map 分别为33、46、43、44条；每项均提交8个阶段文件并在成功后清理恢复目录。初次证据核验分别报告1、5、2、2条问题：topic1 为1条 `source_contradiction`，topic2 为5条 `c_highlight_reintroduction`，topic3 为2条 `c_highlight_reintroduction`，topic5 为1条 `source_contradiction` 和1条 `c_highlight_reintroduction`；唯一一轮修订后，复核将10条问题全部标记为 `resolved`，四项均无新问题。topic1 从零约22分16秒完成；topic2 与 topic3 首次分别在第二个 `comparator_control` 连续3次读取超时后退出，均保留 Planner、第一组 Comparator Control 和第一组 Comparator 共3个有效检查点，随后使用相同命令恢复完成；topic5 前两次均在 Planner 连续3次读取超时后退出且未形成检查点，第三次保持相同输入与配置完成。四个 completed 结果的统一复跑均在模型客户端初始化前返回 `skipped`。至此，MA-H-Controlled 已为 `topic_001` 至 `topic_005` 各保留一条 completed 的 `review_001` 正式结果。
- 三个 DeepSeek baseline 均已在 `topic_004/review_001` 上完成正式结果。MA-A 的 Planner 产生 4 个子主题并纳入全部 50 篇论文，四个 Comparator 均通过；首次流程中 Section Writer 持续出现主张缺少稳定引用或正文与主张引用集合不一致，因而未提交。用户随后明确授权一次额外人工恢复运行；该次运行复用有效检查点并使第三、第四节通过，初次证据核验报告 5 条 `unsupported_claim`，唯一一轮全文修订实际改变 `ReviewDocument`，复核将 5 条问题全部标记为 `resolved` 且无新问题。最终提交 6059 字符正文、50 个唯一稳定引用、50 条 citation map、7 个阶段文件和 completed record，共 10 个正式文件；相同命令复跑返回 `skipped`，全部文件的 SHA-256 与修改时间不变。SA-A 首次流程的 Single Writer 首次与唯一一次内容重试分别产生 2027 和 4644 个字符，但两次都没有稳定引用或数字引用，因而未提交；用户随后明确授权一次额外人工恢复运行，该次约 54 秒完成，提交 3164 字符正文、33 个唯一稳定引用、33 条 citation map、1 个阶段文件和 completed record，共 4 个正式文件；复跑返回 `skipped`，全部文件的 SHA-256 与修改时间不变。MA-A 与 SA-A 的完成均依赖额外人工恢复，统计调用成本、一次通过率或模型遵约稳定性时必须与首次流程状态分开。SA-H 在一次工作流运行中约 31 秒完成，提交 2798 字符正文、25 个唯一稳定引用、25 条 citation map、1 个阶段文件和 completed record；相同命令复跑返回 `skipped`，4 个正式文件的 SHA-256 与修改时间均不变。
- 2026-07-25，三个 DeepSeek baseline 的 `topic_001`、`topic_002`、`topic_003`、`topic_005` 全部补齐。MA-A 四项正文字符/citation map 条目依次为7501/26、6197/39、7135/50、6580/24；topic1 初次核验的3条问题和 topic2 的2条问题经单轮修订后全部 resolved，topic3、topic5 核验无问题，阶段文件分别为7、7、5、5。MA-A/topic1 从既有 Planner、5个 Comparator和前2个 Section Writer共8个检查点恢复；topic2 在初次全文统筹后因旧 `deepseek-reasoner` API 名称退役返回400，保留10个检查点，按 DEC-023 更新为 `deepseek-v4-flash` 后恢复完成；topic3 首次 Planner 连续3次读取超时，第二次相同条件完成；topic5 从零完成。SA-A 四项分别为5319/44、4095/37、4063/36、3307/0，SA-H 四项分别为3214/42、5036/0、3714/30、5112/43，均各提交1个阶段文件。SA-A/topic5 正文提及31/50个已知 PII、SA-H/topic2提及37/50，但均没有规范引用，citation map 为空，按生成门禁与质量评价解耦规则原样保留。12条新增记录统一复跑均在客户端初始化前返回 `skipped`。至此，MA-H-Raw、MA-H-Controlled、MA-A、SA-A、SA-H 在5个 topic 上共25条 `review_001` 全部 completed，核心 review、citation map、record 均存在，所有 completed 记录均无恢复目录。
- 当前 11 个生成单元都在不创建 registry、R1 或 manifest 文件的 fixture 上完成离线 workflow。
- `topic_003` 的当前版本 `papers.jsonl` 共 50 条记录和 50 个唯一 `paper_id`，每篇含 3—7 条非空作者研究亮点及非空 `reference_entry`；正式输入加载器可从该文件完整派生允许引用 ID、参考文献映射和作者亮点映射。
- topic3 的 50 篇真实论文已通过 `PlannerInput` 校验：50 个唯一 ID，每个 planner 论文对象都内嵌非空 `author_highlights`，且不包含 `reference_entry`；planner 输入输出合同及交接规则已纳入完整 Python 测试。
- topic3 的真实 Planner 输出已通过 Comparator 子主题分片离线交接验证：4 个调用分别包含 26、23、21、18 篇论文，主要归属数分别为 18、10、16、6；50 篇 included 论文均至少进入一个调用，输入不包含 excluded 论文内容或 `reference_entry`。次要归属会使论文进入多个相关子主题，因此四次调用合计有 88 条论文记录。
- 2026-07-22，topic3 的新版 Comparator 已通过 DeepSeek official 单阶段实测：4 个子主题各发起 1 次请求，全部在约 159 秒内完成并通过单次及聚合合同校验；共输出 22 条比较发现、9 条研究空白和 45 个局部证据链接。该次实测前三个子主题使用英文、`public-value` 使用中文；此后 Planner、Comparator 和 Section Writer Prompt 均已固定自然语言使用中文。Planner 与 Comparator 尚未重新调用验证语言修订，Section Writer 的后续真实调用已验证四段正文及全部主张均使用中文。
- 11 个生成单元的入口、固定方法行为和配置身份测试。
- 当前 4 个 DeepSeek LLM 评估单元与 1 个无模型统计单元的离线测试；五分制单元已覆盖匿名输入、严格维度合同、辅助项排除和 completed 增量跳过，两个七分制单元另覆盖每个维度的完整七档 Prompt、1—7 边界、独立 rubric ID、辅助项排除以及统计分制隔离。评估定向测试 15 项、完整 Python 测试 221 项通过。此前存在的 GLM、Qwen、Kimi 六个评价单元已由用户从当前工作树删除，未在本次任务中恢复。
- 2026-07-25，两套 DeepSeek 评价单元已覆盖 MA-H-Raw、MA-H-Controlled、MA-A、SA-A、SA-H 在 `topic_001` 至 `topic_005` 的全部 25 个 `review_001` 候选：绝对评分 25 条、模拟专家评价 25 条，共 50 条 completed 正式记录。topic1、topic2、topic3、topic5 的 40 条缺失评价先以 `deepseek-v4-flash` 补齐；模型一致性复核发现 topic4 的 10 条既有评价完成于配置切换前，遂将其完整移入 `tmp/evaluation/pre_v4_flash_topic4_backup_20260725_191100/` 并以 V4-Flash 重新评价。绝对评分中 SA-A/topic3 曾一次返回缺少顶层字段的局部维度对象，严格合同拒绝提交，单项重试后成功；其余新增与重评调用均成功。最终 50 个候选目录的 `request.json + response.json + score.json`、四轴身份、review ID 和 completed 状态全部通过矩阵核验，正式完成时间均位于本次 V4-Flash 执行窗口；两套批处理最终复跑均为 25/25 `skipped`、0 失败。统计单元扫描 50 条评分，`mean_overall_score` 为 3.636676，并生成包含全部评分与方法汇总的 `all_scores.html`。
- 2026-07-25，两个七分制 DeepSeek 评价单元也完成同一 25 个候选的全量评价：绝对评分 25 条、模拟专家评价 25 条，共 50 条 completed 正式记录，批次失败数为 0。三个 MA-H-Raw 绝对评价长响应分别约 16 分钟，其余调用多数在约 20—80 秒内完成；为避免慢项串行阻塞，topic3、topic4、topic5 使用互不重叠分片，主批次进入已有 topic3 分片后立即停止其刚启动的重复子调用，未形成重复正式结果。50 条记录的三文件、四轴身份、rubric ID、维度集合、1—7 整数范围和代码计算总体均值全部通过逐条验证；全量复跑分别为 25/25 `skipped`。七分制绝对评价均值为 4.673336，专家总体分均值为 4.546672，两类总体分联合均值为 4.610004；独立报告为 `results/evaluation/statistics/experiment_aggregation/all_scores_7_point.html`，包含 50 条七分制明细且不混入五分制结果。
- `topic_001` 使用 50 篇真实输入和 fake client 的新 proposed 端到端回归。
- 早期迁移验证中，当时既有的 `topic_002/review_001` 曾在新结果工件合同下被识别为有效 completed 记录并返回跳过，不需要读取或改写其历史 registry artifact；该旧记录后来已移出当前正式结果树。
- Windows `AutoReview` 环境可通过绝对 Conda 路径启动，避免依赖 CMD 的 PATH 初始化。
- DeepSeek official proposed 单元曾使用旧输入装配正式提交 `topic_002/review_001`：终稿 4970 字符，登记 50 篇论文，包含 66 条主张和 47 个唯一正文引用；正文引用、claim-citation 与 citation map 均未出现未登记 ID。该历史结果后来已移出当前正式结果树，不应与 2026-07-24 的当前记录混用。
- 新输入装配已经用不含任何平行派生文件的 fixture 验证全部 11 个生成单元；当前正式单元的新记录都只提交 citation map，不再要求最终 `claim_citation`。
- Planner 与按子主题调用的 Comparator 严格合同已通过定向测试、正式单元兼容回归和 topic1 真实输入离线回归；合同导出快照与源模型一致。
- 早期按子主题调用的 Section Writer 曾以 primary 引用覆盖、数字引用拒绝和逐字主张作为硬合同，并完成 topic1 离线回归与 topic3 DeepSeek official 单阶段实测；当时 4 个子主题正文共 4968 个字符，4 个最终输出共发起 8 次请求，取得 7 次响应并发生 1 次 900 秒读取超时。该历史探针暴露的 primary 遗漏、稳定引用缺失和逐字主张同步问题促成了后续合同简化；当前 Section Writer 已删除主张及局部身份回显，引用与覆盖问题不再触发第二次采样。
- 校验与网络重试策略统一后，当前 proposed DeepSeek 单元定向测试 49 项、正式单元兼容与 topic1/合同导出测试 11 项、完整 Python 测试 99 项均通过。
- 证据核验与单轮修订闭环实施后，完整离线测试增至 121 项并全部通过；3 子主题 fixture 的空问题路径为 9 次模型调用，有实质问题时增加一次全文修订和一次简化复核；topic3 的 4 子主题对应 11 次或 13 次。topic1 50 篇离线回归通过。
- `topic_004/review_001` 已从正式入口完成当前 DeepSeek proposed 真实端到端运行：Planner 规划 4 个子主题并纳入全部 50 篇论文，Comparator 与 Section Writer 各调用 4 次，首次全文统筹后证据核验报告 1 条问题，随后完成 1 次受约束修订和 1 次简化复核，共保存 7 个正式阶段文件；终稿 7249 个字符，包含 50 个唯一稳定引用，citation map 同为 50 条。第一次运行在 `section_writer__02` 的 3 次 180 秒网络尝试均读取超时后退出，重新执行同一命令成功复用 6 个既有检查点并完成剩余阶段；completed 记录再次运行会在模型初始化前返回 `skipped`。
- topic4 真实运行同时验证了当前语义闭环的限制：核验报告正确定位一条 `unsupported_claim`，修订输出将其标为 `addressed`，复核输出将其标为 `resolved`，但修订前后 `ReviewDocument` 实际完全相同，问题逐字片段仍存在于最终 Markdown；确定性校验目前只验证问题 ID 覆盖、章节/引用边界和报告可定位，不验证 `addressed` 是否对应正文变化，也不把原问题目标重新传给程序做消除检查。修订的 `issue_responses[].explanation` 还违反中文 Prompt 使用了英文，但当前合同没有自然语言检测。因此 `completed` 只代表结构与工件合同通过，不能等同于证据问题已在语义上解决。

旧 `runs/` 运行树已在上述正式结果验收后删除。当前证据核验由同一 DeepSeek proposed 单元中的第五个智能体执行，属于方法内部生成闭环；其判断仍是模型输出，确定性代码只保证输入边界、问题定位、引用范围、单轮修订次数和最终状态可审计，不把模型判断本身视为事实真值。
