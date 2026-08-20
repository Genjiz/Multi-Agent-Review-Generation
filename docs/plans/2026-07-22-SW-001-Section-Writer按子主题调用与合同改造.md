# Section Writer 按子主题调用与合同改造

## 1. 目标与范围

将 DeepSeek official proposed 单元的 Section Writer 从一次全主题调用改为按 Planner 的 3—5 个有序子主题分别调用，并建立严格、精简的输入输出合同和确定性交接校验。本任务只调整第三个智能体及其与现有上下游的过渡衔接，不提前重构全文统筹和编辑智能体。

## 2. 已确认决策与约束

1. Section Writer 按 Planner 子主题分别调用，每个子主题恰好一次，顺序与 Planner 一致。
2. 每次只接收主要或次要归属于当前子主题的 included 论文；excluded 论文不得进入输入。
3. 每篇 `primary` 论文必须在其主要子主题正文中至少引用一次；`secondary` 论文是否引用由写作需要决定。
4. 正文内部只允许使用稳定引用标识 `[@paper_id]` 或 `[@paper_id_1; @paper_id_2]`。
5. `@1`、`@2` 等数字引用视为无效输出，工作流不得依据论文顺序自动猜测映射。
6. 模型所有自然语言输出使用中文；JSON 字段名、稳定 ID 和固定枚举保持合同规定的形式。
7. 模型不重复输出可由程序派生的标题、使用论文列表、引用论文列表和主张编号。
8. Section Writer 只撰写当前子主题正文，不负责总体格局、跨主题综合、引言、结论或全文研究空白。

## 3. 目标合同

### 3.1 单次输入

`SectionWriterSubthemeInput` 包含：

- `topic_id`、`topic_title`；
- `planning_context.topic_scope`、`planning_context.narrative_spine` 和当前 `subtheme`；
- 当前子主题的 `papers[]`，每篇仅含 `paper_id`、`title`、`abstract`、`year`、`author_highlights` 和 `assignment_role`；
- 当前子主题 Comparator 输出的 `comparison_findings[]` 与 `research_gaps[]`。

允许引用 ID 由 `papers[].paper_id` 确定性派生，不单列 `allowed_citation_ids`；不发送 `reference_entry`、完整 Planner、完整 Comparator 聚合结果、顶层亮点映射、期刊或关键词。

### 3.2 单次模型输出

`SectionWriterSubthemeOutput` 包含：

- `topic_id`；
- `subtheme_id`；
- `markdown`；
- `claims[]`，每项只含 `claim_markdown`。

每个 `claim_markdown` 必须是 `markdown` 的逐字子串，并至少包含一个当前输入论文的稳定引用。工作流从正文和主张中提取使用论文、生成稳定主张编号，并形成现有下游暂时需要的 `section_drafts` 与 `claim_citation` 派生视图。

### 3.3 聚合输出

工作流按 Planner 顺序聚合为 `topic_id + subtheme_sections[]`。每个聚合子主题包含 Planner 提供的标题、模型正文、确定性提取的 `used_paper_ids` 和派生后的主张记录；该聚合结构不是单次模型响应合同。

## 4. 实施步骤

1. 为输入输出 Schema、子主题输入裁剪、按子主题调用、primary 引用覆盖、数字引用拒绝和派生主张映射编写失败测试。
2. 新增严格的 Section Writer 单次输入输出合同及跨阶段校验函数，并注册输入合同。
3. 精简 Section Writer Prompt，明确中文写作、职责边界、稳定 ID 引用和 primary 覆盖要求。
4. 修改 workflow：按子主题调用、保存独立检查点、聚合输出、派生下游兼容视图，并移除 Section Writer 的数字引用自动映射。
5. 更新离线 fixture 和受影响测试；保留 Review Editor 当前行为，待修改后续智能体时单独处理。
6. 重新导出 agent 合同快照，更新当前架构、目标规范、决策记录和流程交接文档。
7. 运行定向测试、相关回归、合同导出校验、完整 Python 测试和 `git diff --check`。

## 5. 当前进度

- [x] 用户确认调用粒度、primary 引用覆盖和稳定 ID 引用规则。
- [x] 完成当前 Prompt、合同、workflow 和测试基线审查。
- [x] 完成 Red 阶段失败测试。
- [x] 完成合同、Prompt 和 workflow 实现。
- [x] 完成文档提炼与合同快照导出。
- [x] 完成验证。
- [x] 用户明确授权将 topic3 数据发送给 DeepSeek official，用于单独测试 Section Writer。
- [x] 完成 topic3 的4次 Section Writer 真实调用并核验产物。

## 6. 计划偏差

为保证“最终至少引用一次”不被后续编辑破坏，除 Section Writer 子主题内 primary 覆盖外，工作流同时增加最终正文的 included 全集覆盖与 excluded 引用拒绝校验。Review Editor 的数字引用自动映射仍暂时保留，等待该智能体单独改造时处理。

2026-07-22 首次真实调用启动请求被运行环境的安全策略拒绝：topic3 论文内容属于工作区数据，发送给外部 DeepSeek API 需要用户在明确知悉数据外发风险后再次确认。拒绝发生在脚本实际运行前，输出目录中没有生成请求、响应、失败记录或部分子主题结果；不得绕过该策略。

用户随后在明确知悉数据外发与第三方处理风险的前提下再次授权。真实探针第一次执行时，前两个子主题完成，第三个子主题的首次输出未覆盖一篇 primary 论文，其第二次纠错请求又在 900 秒读取超时，因而第四个子主题尚未执行。探针随后增加有效输出复用、既有无效响应续接、请求编号续排和超时后恢复能力；恢复执行没有重发已通过的子主题，第三、第四个子主题最终均完成。该恢复改动只用于 `tmp/debug/` 中的单阶段探针，不改变正式 workflow。

真实探针完成后，用户进一步统一重试策略：现行 Planner、Comparator 和 Section Writer 首次输出校验失败时，使用原 Prompt 和原输入独立重试一次，不发送错误信息、首次响应或对话历史；DeepSeek official 每次业务调用最多进行 3 次 HTTP 尝试。该调整不改写本节记录的历史探针请求与响应。

## 7. 验证结果

- Red：新合同测试最初因缺少 `SectionWriterSubthemeInput` 而导入失败；新 workflow 测试因旧实现仍读取单次 `section_drafts` 而失败。
- Green：Section Writer 合同与 workflow 定向测试19项通过。
- proposed DeepSeek 单元测试46项通过。
- 12个正式生成单元兼容测试8项通过。
- topic1 的50篇真实输入离线回归通过。
- 合同快照重新导出并通过源合同一致性测试。
- topic3 已保存的真实 Planner 和 Comparator 结果通过纯离线 Section Writer 输入交接，4次输入分别包含26、23、21、18篇论文，其中 primary 为18、10、16、6篇。
- 经用户风险知情授权，topic3 的 4 个 Section Writer 子主题均完成 DeepSeek official 真实调用并通过输入、单次输出和聚合合同复验；没有调用后续智能体。
- 四段正文分别为 1391、1045、1224、1308 个字符，共 4968 个字符；分别派生 3、10、16、11 条主张，共 40 条。四段正文及全部主张均包含中文，所有 primary 论文均在其主要子主题被引用。
- 4 个最终输出共经历 8 次请求：7 次取得响应，1 次读取超时；第 1 个子主题首次通过，第 2—4 个子主题均至少需要一次合同纠错。合同分别捕获了主张不是正文逐字子串、遗漏 primary 论文和主张缺少稳定引用三类问题。
- 超时后恢复验证通过：已通过的第 1、2 个子主题被直接复用，第 3 个子主题从既有无效响应继续纠错，第 4 个子主题随后完成；最终目录没有残留失败标记。
- 完整 Python 测试共发现93项，其中92项通过；唯一错误为与本次改动无关的 Word 渲染测试导入 `lxml._elementpath` 时被 Windows 应用程序控制策略阻止。

## 8. 遗留问题

1. Intro/Conclusion Writer 和 Review Editor 仍沿用现有合同与职责，将在后续逐 agent 讨论时单独改造。
2. Review Editor 当前仍存在数字引用自动映射；本任务只移除 Section Writer 的自动映射，是否在后续全文阶段一并拒绝数字引用需随对应智能体确认。
3. 真实输出暴露出主张粒度不稳定：第一个子主题仅输出 3 条长段落级主张，每条包含多篇论文和多个判断；其余三个子主题的主张更接近单一可核查陈述。当前“逐字子串”合同保证可定位，但没有充分限制一个主张应包含多少独立判断。
4. 第一个子主题需要在 1391 个字符内覆盖 18 篇 primary 论文，呈现较强的逐篇罗列和引用密集倾向。primary 全覆盖门禁有效，但当单个子主题的主要论文过多时，可能压缩跨论文综合空间。
5. 4 个子主题中 3 个需要纠错，共发起 8 次请求且出现 1 次 900 秒读取超时，说明严格合同能够拦截错误，但当前逐字主张合同与纠错方式的调用成本和脆弱性仍需在进入下一智能体前评估。
