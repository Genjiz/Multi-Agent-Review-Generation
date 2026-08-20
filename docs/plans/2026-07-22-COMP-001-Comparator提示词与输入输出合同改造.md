# Comparator 提示词与输入输出合同改造计划

## 1. 目标与范围

本任务改造 DeepSeek official proposed 单元中的第二阶段文献比较智能体（Comparator）：取消逐论文文献画像，按照 Planner 的有序子主题分别调用 Comparator，直接生成子主题内部的跨文献比较发现和有依据的潜在研究空白。

涉及范围：

- `prompts/comparator.md`；
- `contracts/comparator.py` 与合同注册入口；
- `workflow.py` 中按子主题组装输入、调用、检查点、聚合和跨阶段校验；
- Comparator 直接相关测试、合同导出和长期文档。

不涉及范围：

- 不修改 Planner 已确认的职责、3—5 个子主题范围及论文 included/excluded 决策；
- 不修改 Section Writer 及后续智能体的合同；
- 不增加独立的跨主题 Comparator 调用；跨主题综合由后续全文协调阶段承担；
- 不加入研究亮点分级、筛选或差异化路由；
- 本轮不发起真实 DeepSeek 调用，也不运行完整五阶段正式综述。

## 2. 已确认决策与约束

### 2.1 调用边界

- Comparator 不输出逐论文文献画像。
- 工作流按照 Planner `outline.subthemes` 的顺序逐个调用 Comparator，因此每个主题产生 3—5 次 Comparator 模型调用；topic3 当前 Planner 输出包含 4 个子主题，对应 4 次调用。
- 每次调用只接收当前子主题，以及被 Planner 主要或次要分配到该子主题的 included 论文。
- excluded 论文不向任何 Comparator 调用发送题名、摘要、元数据或作者研究亮点。
- 同一 included 论文若有次要子主题，可进入多个子主题调用；在同一次调用中只能出现一次。
- 不为了固定调用预算而把 Planner 强制改成 4 个子主题。不同主题的 Comparator 调用数可能随 Planner 的 3—5 个子主题变化，该实验控制问题在形成跨方法对比方案时另行处理。

### 2.2 单次输入合同

```text
ComparatorSubthemeInput
├── topic_id
├── topic_title
├── planning_context
│   ├── topic_scope
│   ├── organizing_logic
│   ├── narrative_spine
│   └── subtheme
│       ├── subtheme_id
│       ├── title
│       ├── definition
│       ├── in_scope[]
│       ├── out_of_scope[]
│       ├── core_questions[]
│       └── narrative_role
└── papers[]
    ├── paper_id
    ├── title
    ├── abstract
    ├── metadata
    │   ├── year
    │   ├── journal
    │   └── keywords
    ├── author_highlights[]
    └── assignment_role: primary | secondary
```

约束：

- `papers` 恰好等于 Planner 分配到当前子主题的 included 论文集合；
- `assignment_role` 由该论文对当前子主题的主要或次要归属确定；
- 不传入 `reference_entry`、`status`、`assignment_reason`、完整提纲或其他子主题；
- 所有模型拒绝合同外字段，论文 ID 唯一；
- 输入由工作流确定性组装，但仍由合同和 Planner 交接校验防止代码回归或错误数据绕过。

### 2.3 单次输出与聚合合同

模型每次直接输出：

```text
ComparatorSubthemeOutput
├── topic_id
├── subtheme_id
├── comparison_findings[]
│   ├── relation_type
│   ├── statement
│   └── evidence[]
│       ├── paper_id
│       └── basis
└── research_gaps[]
    ├── statement
    ├── basis
    └── related_paper_ids[]
```

工作流确定性聚合为：

```text
ComparatorOutput
├── topic_id
└── subtheme_comparisons[]
    └── ComparatorSubthemeOutput
```

约束：

- 当前调用已经固定一个子主题，因此 finding 和 gap 不重复输出 `subtheme_ids`；
- `comparison_findings` 允许为空；有 finding 时，每条必须包含至少两篇不同论文的局部证据；
- `research_gaps` 允许为空；有 gap 时必须说明判断依据，并关联至少一篇当前调用中的论文；
- 不要求每篇输入论文都出现在 finding 或 gap 中，避免为满足覆盖率制造弱关系；
- 聚合结果必须按 Planner 子主题顺序包含全部且仅包含这些子主题，每个子主题恰好一次。

`relation_type` 固定为：

```text
commonality
difference
theoretical_continuity
theoretical_extension
methodological_improvement
methodological_alternative
contextual_transfer
result_support
result_complement
result_conflict
research_evolution
```

不要求每种关系都出现；一条 finding 只选择一个最主要关系。研究空白不属于论文关系。

### 2.4 程序校验边界

程序确定性校验：

- 单次输入 topic、规划上下文和子主题与 Planner 输出一致；
- 单次输入论文集合及 `assignment_role` 与 Planner 当前子主题归属完全一致；
- 单次输出 topic ID、subtheme ID 与当前输入一致；
- finding 证据论文和 gap 关联论文都来自当前子主题输入；
- 每条 finding 至少关联两篇不同论文；
- 聚合结果完整覆盖 Planner 的有序子主题且没有重复或未知子主题；
- 不允许合同外字段。

程序不判断自然语言 statement 是否在语义上得到摘要或研究亮点支持；该问题留给后续证据核验阶段。本任务完成时 Comparator 尚未增加合同错误重试；后续经用户确认，现行 workflow 在首次 Schema 或交接校验失败时使用原 Prompt 和原输入独立重试一次，不附加错误信息。

## 3. 实施步骤

1. 先更新失败测试，使其要求无画像的单子主题输入输出、可空比较和按子主题多次调用。
2. 运行定向测试，确认旧的画像合同和单次总调用按预期失败。
3. 实现 `ComparatorSubthemeInput`、`ComparatorSubthemeOutput`、聚合 `ComparatorOutput` 及相应交接校验。
4. 精简 Comparator Prompt，只说明当前子主题的比较、局部证据、研究空白和空数组规则。
5. 在 workflow 中按 Planner 子主题构造输入并逐次调用；为每个子主题使用独立检查点，再按原顺序聚合为一个阶段结果。
6. 保持 Section Writer 当前 payload 暂时兼容，只把聚合结果整体传给现有 `comparison_matrix` 字段；第三阶段字段命名留到 Section Writer 改造时处理。
7. 重新导出 `docs/architecture/agent-io-contracts.md`。
8. 更新当前架构、目标规范、长期决策和本计划。
9. 运行 Comparator 定向测试、proposed 单元测试、正式生成单元兼容回归、完整 Python 测试及 topic3 真实 Planner 输出的离线分片验证。

## 4. 当前进度

- [x] 完成上一版“统一文献画像 + 单次总调用”实现和离线验证。
- [x] 使用 topic3 的 50 篇论文尝试真实单次 Comparator 调用；请求在 900 秒读取超时前没有返回模型响应，未进入输出合同校验。
- [x] 确认取消文献画像，并改为按 Planner 子主题分别比较。
- [x] 更新本计划，明确单次与聚合合同、调用边界和验证范围。
- [x] 编写失败测试并确认 Red。
- [x] 实现 Prompt、合同、workflow 和检查点改造。
- [x] 重新导出合同并更新长期文档。
- [x] 完成离线验证。

## 5. 计划偏差

上一版计划采用单次调用，为全部 included 论文生成统一文献画像、比较发现和研究空白。真实 topic3 探针表明该请求在 900 秒内没有返回；随后用户确认文献画像并非下游必需。因此本计划改为无画像的子主题分片调用。该变更同时减少单次上下文和输出规模，但会把一次 Comparator 调用改成 3—5 次。

## 6. 验证结果

- 上一版实现曾通过 87 项完整 Python 测试，topic3 的单次 Comparator 输入离线组装为 50 篇论文、236 条作者研究亮点和 4 个子主题。
- 真实 DeepSeek 单次探针没有产生响应或 Comparator 输出：一次正式配置尝试未留下响应文件；随后关闭内部重试并把读取超时设为 900 秒，最终触发 `ReadTimeout`。
- Red：新合同测试首先因缺少 `ComparatorSubthemeInput` 而导入失败；workflow 测试随后因旧合同仍要求 `paper_profiles` 且只调用一次 Comparator 而失败。
- Green：Comparator 合同、Prompt、workflow 和合同导出定向测试共 24 项通过。
- Comparator、Prompt、workflow、正式运行入口、12 个正式生成单元兼容回归、topic1 真实输入离线回归和合同导出共 35 项通过。
- topic3 真实 Planner 输出离线分片验证通过：4 次调用分别包含 26、23、21、18 篇论文，主要归属数为 18、10、16、6；50 篇 included 论文全部至少进入一个调用。次要归属使四次调用合计包含 88 条论文记录。
- 完整 Python 测试运行 85 项，其中 84 项通过；唯一错误与本次 Comparator 改动无关，Word 渲染测试在导入 `lxml._elementpath` 时被 Windows 应用程序控制策略拦截。该环境错误未掩盖任何 Comparator 断言失败。
- `docs/architecture/agent-io-contracts.md` 已从正式 Pydantic 模型重新导出，并通过快照一致性测试；`git diff --check` 通过。
- 经用户再次明确授权，topic3 新版 Comparator 已完成 DeepSeek official 实测：4 个子主题各 1 次新请求，总耗时约 159 秒，全部通过单次与聚合合同校验。四个子主题分别生成 4、6、7、5 条比较发现和 1、3、2、3 条研究空白，共 45 个局部证据链接。
- 聚合输出 SHA-256 为 `314FAAC5458B58D2926F662AB44B3126314458F0C4FA2B0702D846EF5093DAEA`；运行摘要 SHA-256 为 `03A69D9604209FF16A12348931CAB459F8E716F4EDE1268C1A58F1EDC9C4BBD7`。
- 实测工件保存在 `tmp/debug/comparator_topic_003_deepseek/`，没有运行 Section Writer 或后续智能体，也没有写入正式生成结果。
- 内容抽查发现前三个子主题输出为英文、第四个子主题输出为中文；当前 Prompt 没有限定输出语言，因此合同合规但语言不统一。
- 实测后已按用户确认在 Comparator Prompt 中增加中文输出要求，并明确 JSON 字段名、关系枚举和稳定 ID 不得翻译或改写；Planner Prompt 同步采用相同规则，静态 Prompt 测试通过。未为这一确定性指令变更重复调用外部模型。

## 7. 遗留问题

- Section Writer 如何消费 `subtheme_comparisons`，以及是否继续接收原始论文和研究亮点，留到第三个智能体设计阶段确认。
- 不同主题产生 3—5 次 Comparator 调用的实验预算可比性，需要在跨方法实验控制方案中统一讨论。
- 后续受控条件中的研究亮点分级和使用权限不在本任务实现。
