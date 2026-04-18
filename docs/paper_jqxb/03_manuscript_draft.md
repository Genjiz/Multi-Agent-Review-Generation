# 研究亮点信息增强的自动综述生成方法研究：基于多智能体框架的实证分析

中图分类号：`[待补]`  
文献标识码：`[待补]`  
基金项目：`[待补]`  
作者信息：`[待补]`

英文题名：`Research-Highlight-Enhanced Automatic Review Generation: An Empirical Study Based on a Multi-Agent Framework`

## 摘要

自动综述生成是大模型在学术信息组织与知识服务场景中的重要应用方向。现有研究通常主要依赖论文标题、摘要等常规文本信息生成综述，但摘要并不总能充分凸显论文的核心贡献、方法创新和关键发现。相比之下，研究亮点信息以更高的信息密度概括论文的重要内容，理论上更适合作为自动综述生成的补充输入。基于此，本文面向固定论文集场景，研究将研究亮点信息引入自动综述生成系统后，是否能够提升生成综述的整体质量。本文在现有多智能体自动综述框架基础上，将“有无研究亮点信息”收敛为可直接比较的二元实验条件：无研究亮点条件下，系统仅基于摘要等常规信息生成综述；有研究亮点条件下，系统在摘要之外进一步引入 `R1` 形式的研究亮点信息，并向全部亮点消费节点开放。与此同时，本文设置单智能体与多智能体两类体系结构，形成四组对照条件，以比较研究亮点信息与生成架构对综述质量的影响。围绕生成结果，本文从关键信息覆盖、跨文献综合、结构逻辑、事实依据、学术表达等维度构建评价方案，并结合结构性自动指标、多智能体引用审计和大模型绝对评分开展综合评价。实验结果表明，在 `topic_001` 的真实流量实验中，四组条件均能生成结构完整的综述；两组多智能体结果均通过引用审计，其中 `MA-H` 将参考文献利用范围由 35 篇扩大到 50 篇，并把“研究空白提炼质量”从 4.33 分提升到 5.00 分，但其弱支撑论断比例也上升到 9.38%。研究表明，研究亮点信息更可能提升多智能体链路中的研究空白提炼和参考文献扩展能力，但在当前单主题、单次运行、绝对评分设置下，尚不足以证明稳定的总体优势。本文为研究亮点信息在自动综述生成中的应用提供了可复用的方法框架，也为情报学领域面向大模型的学术知识组织研究提供了新的实证视角。

关键词：自动综述生成；研究亮点；多智能体；学术文本生成；大模型；情报技术

## Abstract

Automatic review generation has become an important application of large language models in scholarly information organization and knowledge services. Existing approaches usually rely on conventional textual inputs such as titles and abstracts, while abstracts do not always explicitly emphasize a paper's main contributions, methodological novelties, or key findings. In contrast, research highlights provide high-density summaries of the most important points of a paper and may serve as a more effective supplementary input for review generation. This study investigates whether incorporating research highlights into an automatic review generation system can improve the quality of generated reviews in a fixed paper-set scenario. Building on an existing multi-agent review generation framework, we reduce the problem to a direct binary comparison: in the no-highlight condition, the system generates reviews using only abstracts and other standard metadata; in the highlight-enhanced condition, the system additionally receives `R1`-style research highlights and exposes them to all highlight-consuming stages. We further introduce both single-agent and multi-agent settings, resulting in four experimental conditions. The generated reviews are evaluated through structural automatic metrics, citation audit signals for the multi-agent pipeline, and repeated DeepSeek-based absolute judging. The real-traffic experiment on `topic_001` shows that all four conditions can produce structurally complete reviews. Both multi-agent conditions pass citation audit; compared with `MA-A`, `MA-H` expands the cited reference set from 35 to 50 papers and improves research-gap quality from 4.33 to 5.00, while slightly reducing coverage and grounding scores. The single-agent outputs receive ceiling scores from the judge, indicating limited discriminative power of a single absolute-judge setting on a single-topic sample. The study provides a reusable methodological framework for highlight-enhanced automatic review generation and offers preliminary empirical evidence for scholarly information organization research in the context of large language models.

Keywords: automatic review generation; research highlights; multi-agent systems; scholarly text generation; large language models

## 0 引言

随着大模型在学术信息处理场景中的持续渗透，自动综述生成逐渐成为情报学与自然语言处理交叉领域的重要研究问题。对于科研人员而言，面对快速增长的文献规模，如何在有限时间内识别主题演进、比较不同研究路径并提炼关键共识，已经成为知识获取和科研决策中的现实难题。自动综述生成技术的目标，正是在给定论文集合的前提下，生成具有一定覆盖性、综合性和可读性的综述文本，从而为研究者提供更高效的文献理解支持。

现有自动综述生成方法在输入端大多主要依赖标题、摘要、关键词或全文片段等常规信息，其中摘要是最常见的输入载体。这种做法具有获取方便、结构稳定等优势，但也存在明显局限。首先，摘要往往兼顾研究背景、方法过程和实验结果，其信息分配并不总是围绕“最值得被综述强调的贡献”展开。其次，不同论文摘要在写作风格和详细程度上差异较大，这会影响生成系统对关键信息的稳定提取。再次，在跨文献综合场景下，仅依赖摘要可能导致系统更容易停留在“逐篇概括”的层面，而难以突出论文之间的关键差异、互补关系和演进路径。

与摘要相比，研究亮点信息通常以条目化、压缩化的方式概括论文最重要的发现、创新或贡献。对于自动综述生成任务而言，研究亮点信息可能具备两方面优势：一是它能够更直接地暴露论文的核心价值点，减轻系统从长摘要中再次抽取关键信息的负担；二是它有助于在跨文献比较时快速形成“贡献维度”和“差异线索”，从而改善综述的组织方式和论述重点。因此，一个值得回答的问题是：如果在自动综述生成中引入研究亮点信息，是否能够得到质量更高的综述结果。

在当前研究基础上，本文不再将重点放在研究亮点的多种表征方式和多种注入方式的优劣筛选上，而是将问题进一步收敛为一个更适合中文期刊展开的主问题：`研究亮点信息本身是否有用`。为此，本文将有研究亮点条件固定为 `R1` 表征方式与 `all_highlight_consumers` 注入方式的组合，即在摘要之外向当前全部研究亮点消费节点提供研究亮点信息；将无研究亮点条件固定为 `representation = none` 与 `injection_mode = none` 的基线条件，即系统在整个生成链路中都不可见研究亮点信息。通过这一设计，本文避免把篇幅消耗在条件筛选上，而是聚焦于“加入研究亮点信息前后是否产生稳定增益”这一主结论。

在生成架构上，本文进一步引入单智能体与多智能体两类体系结构。多智能体框架通过规划、比较、章节写作、首尾统筹和审校等阶段化分工，适合承载长文本综述生成任务；单智能体基线则以一次性生成方式提供更直接的对照。因此，本文最终形成四组实验条件：单智能体+无研究亮点、单智能体+有研究亮点、多智能体+无研究亮点、多智能体+有研究亮点。该设计既能够观察研究亮点信息的主效应，也能够考察不同生成架构与研究亮点信息之间的关系。

基于上述思路，本文的主要贡献如下：

1. 面向固定论文集的自动综述生成任务，提出一种研究亮点信息增强的研究设定，并将“有无研究亮点”构造成可直接比较的二元实验条件。
2. 依托多智能体自动综述框架，给出研究亮点信息在自动综述生成中的输入组织方式与方法流程。
3. 构建覆盖内容质量、结构质量与可追溯性的综合评价方案，并引入单智能体与多智能体双重对照。
4. 为情报学领域围绕大模型开展自动综述、学术信息组织和知识服务研究提供一套可扩展的分析框架。

本文其余部分安排如下：第 1 节回顾相关研究与研究背景；第 2 节给出研究问题与总体思路；第 3 节介绍方法框架；第 4 节说明实验设计；第 5 节给出实验结果与分析；第 6 节讨论研究启示与局限；第 7 节总结全文并展望后续工作。

## 1 相关研究与研究背景

### 1.1 自动综述生成与学术文本生成研究

自动综述生成是科学文本生成研究中的重要分支，相关工作通常关注如何从给定文献集合中提炼主题、组织结构并生成具备概括性和可读性的综述文本。早期研究多从科学文献摘要切入，例如利用引用摘要网络生成论文摘要 [1]，或者结合 citation context 与篇章结构提升科学文章摘要质量 [2]。随着科学文本处理任务的扩展，研究进一步发展到基于 citance 的情境化科学论文摘要 [3]，说明自动综述与科学摘要生成已经从单篇压缩逐步走向面向跨文献关系的内容组织。

从当前趋势看，大模型显著增强了长文本生成能力，也为自动综述生成提供了新的技术基础。Shao 等提出的 STORM 将“检索研究 - 多视角提问 - 生成大纲”作为长文写作前置阶段，以支持从零开始的长篇知识型文章生成 [7]；Wang 等提出的 AutoSurvey 则通过检索、提纲生成、分节写作、整合与迭代的流程来自动完成综述写作 [8]；Liu 等进一步将相关工作生成任务拆分为 selector-reader-writer 三类 agent，强调全文阅读和跨论文关系建模 [9]。这些工作表明，多阶段或多智能体分工正在成为自动综述与学术长文本生成的重要方向，但现有研究主要聚焦于“如何生成”，对“哪类输入信息最适合作为综述生成的高密度线索”讨论仍不充分。

### 1.2 摘要信息在自动综述中的作用与局限

摘要长期是学术信息检索、主题识别和文献理解中的关键载体，也是自动综述生成中最容易获得、最常被使用的输入信息。其优势在于格式相对稳定、包含研究目标与主要结果，并且在大规模处理场景中具有较好的可获取性。然而，这种便利性并不意味着摘要是最适合自动综述综合的输入载体。

已有研究已经指出，仅使用标题和摘要虽然可以降低长序列处理成本，但往往会遗漏论文中的重要方面。Kontoulis 等在科学文献关键词抽取研究中明确指出，标题与摘要虽然“dense in keyphrases”，但经常遗漏论文的重要内容，因此需要借助全文摘要等方式弥补信息损失 [4]。Syed 等也指出，面向 abstracts 的科学论文摘要并不天然适合表达论文与其引用关系之间的对应信息 [3]。这意味着，在跨文献比较和贡献对齐任务中，摘要更像是“论文内部压缩表示”，而不是直接面向“跨论文综合”的高密度贡献单元。

### 1.3 研究亮点信息及其潜在价值

研究亮点信息通常以项目符号形式提炼论文最重要的贡献、发现或创新点，是一种更高密度的论文信息表达方式。与摘要相比，研究亮点更强调“这篇论文最值得记住的内容”，因此在知识组织、快速浏览和关键贡献识别等任务中可能具有独特价值。

与本文问题最接近的相关研究，主要来自“贡献导向的科学文本表示”。Hayashi 等提出 disentangled paper summarization，将 scientific paper summarization 拆分为 contribution 与 context 两类摘要，以便更清晰地暴露论文的新发现和已有背景 [5]。ScienceIE 任务则将科学文献中的 keyphrases 与关系抽取出来，用于理解论文描述的任务、过程与材料 [6]。这些工作都说明：相比面向整篇论文的统一摘要，面向“贡献单元”的结构化表达更适合后续知识组织。但现有研究更多关注自动抽取或生成贡献表示，而较少研究作者原始提供的 research highlights 是否能够直接作为综述生成的辅助输入。本文正是在这一空缺上展开实验。

### 1.4 多智能体生成框架与长文本学术写作

多智能体框架近年来被广泛用于复杂生成任务，通过将规划、分析、写作和审查拆分到不同节点，提高长文本任务的过程可控性和中间结果可审计性。在学术写作场景中，这种分工尤其适合处理“先规划、后比较、再分段写作、最后全局审校”的任务链路。前述 STORM、AutoSurvey 和 Select-Read-Write 虽然技术路径不同，但都呈现出同一个趋势：长文写作质量不仅取决于最终写作模型，还取决于前置检索、大纲组织、局部阅读和中间记忆更新等步骤 [7-9]。

但需要指出的是，多智能体并非本文唯一的研究重点。本文引入单智能体基线，正是为了避免将所有性能变化都归因于多智能体结构本身，而是进一步回答：当输入中增加研究亮点信息时，这种信息增益是否在不同架构中都能表现出来，以及其增益是否在多智能体框架中更容易被释放。换言之，本文既借鉴多智能体长文本生成的组织思想，也试图把研究重点重新收束到“输入信息层的有效性”这一问题上。

## 2 研究问题与总体思路

### 2.1 研究问题

本文围绕以下研究问题展开：

1. `RQ1`：在自动综述生成任务中，引入研究亮点信息是否能够提升生成综述的整体质量。
2. `RQ2`：多智能体框架相比单智能体生成方式是否具有稳定优势。
3. `RQ3`：研究亮点信息与生成架构之间是否存在交互作用，即研究亮点信息是否在多智能体框架中更容易发挥作用。

### 2.2 研究假设

基于上述研究问题，本文提出以下假设：

1. `H1`：在控制其他条件一致的情况下，有研究亮点输入的综述质量优于无研究亮点输入。
2. `H2`：在控制输入条件一致的情况下，多智能体框架生成的综述质量优于单智能体基线。
3. `H3`：研究亮点信息与多智能体框架可能存在正向协同关系，但该项作为检验性假设，不预设一定显著。

### 2.3 总体思路

本文不再把研究亮点的多表征、多注入作为主实验对象，而采用“变量冻结”的方式缩窄问题空间。具体而言，本文将“有研究亮点”固定为 `R1 + all_highlight_consumers`，将“无研究亮点”固定为 `none + none`。这样做的目的是把实验解释权集中到“研究亮点信息本身”上，而不是扩散到多种条件组合的筛选结果上。

与此同时，本文将多智能体和单智能体作为第二个实验因子，形成一个 `2×2` 的对照结构。基于同一批论文输入、相同的目标主题和尽量一致的输出约束，比较四组条件的输出差异，从而同时分析输入信息与生成架构的影响。

## 3 方法

### 3.1 任务定义

本文研究的任务是固定论文集场景下的自动综述生成。给定某一主题下的论文集合，系统需要生成一篇围绕共同主题展开的中文综述文本。生成结果应尽可能满足以下要求：

1. 覆盖论文集合中的主要研究方向和代表性工作。
2. 能够围绕方法、问题、结果或应用场景进行跨文献比较与综合。
3. 具备清晰的结构组织，包括引言、比较分析、研究空白、未来方向和结论等部分。
4. 尽可能保持事实可追溯和学术表达规范。

### 3.2 输入数据组织

本文的实验输入来源于固定论文集，当前项目内的论文记录至少包含以下字段：`paper_id`、`title`、`abstract`、`author_highlights`、`metadata` 和 `reference_entry`。其中，摘要是所有条件下共同可见的基础输入；研究亮点信息只在“有研究亮点”条件下额外提供。

在本文的主实验中，研究亮点信息统一采用 `R1` 表征方式。`R1` 直接保留论文原始研究亮点条目，不再进行额外的结构化加工或重写。这一选择的原因在于：`R1` 语义最直接、额外加工最少，能够更纯粹地体现“是否加入研究亮点信息”这一核心变量。

### 3.3 多智能体框架

本文使用的多智能体自动综述框架由六个阶段组成：

1. `planner`：基于主题论文集合规划综述结构，给出章节划分和覆盖范围。
2. `comparator`：围绕各章节组织跨文献比较矩阵、论断种子和证据线索。
3. `section_writer`：按章节生成正文草稿，并形成章节级论断追踪信息。
4. `intro_conclusion_writer`：生成题目、引言、结论，并完成正文前后的整体衔接。
5. `review_editor`：对全文表达层进行统一编辑，提升文风、连贯性和格式一致性。
6. `auditor`：对最终稿进行结构化审校，输出问题报告和质量统计信息。

该框架的核心优势在于将长文本综述生成拆解为规划、比较、写作和审校等环节，使不同类型的信息在线路中分阶段发挥作用。对于研究亮点信息而言，多智能体框架提供了“在生成链路中逐步消费高密度贡献线索”的自然载体。

### 3.4 研究亮点信息增强策略

在本文中，研究亮点增强策略定义为：在摘要信息之外，向生成系统注入 `R1` 研究亮点表示，并采用 `all_highlight_consumers` 策略，使当前全部亮点消费节点在各自阶段可见相应的研究亮点载荷。就当前实现而言，这些节点包括 `planner`、`comparator`、`section_writer`、`intro_conclusion_writer` 和 `auditor`。

采用该策略的原因如下：

1. 它能最大限度减少“亮点只对局部节点可见”带来的解释歧义。
2. 它把实验问题清晰地转化为“系统整体是否获得了研究亮点信息辅助”。
3. 它更符合中文期刊稿件对问题聚焦和变量清晰性的要求。

相应地，无研究亮点基线被定义为 `representation = none` 且 `injection_mode = none`。在这一条件下，系统在整个运行过程中均不可见研究亮点工件。

### 3.5 单智能体基线

为了避免将结果改进完全归因于多智能体框架，本文额外设置单智能体基线。单智能体条件下，系统不再经过规划、比较和分章节写作等多阶段处理，而是通过一次性调用大模型生成完整综述。为保证可比性，单智能体基线应尽量与多智能体条件保持以下一致：

1. 使用相同的论文集合。
2. 使用相同的摘要输入。
3. 在“有研究亮点”条件下，同样追加 `R1` 研究亮点信息。
4. 尽量使用一致的输出长度约束和章节模板。

单智能体基线的价值不在于模拟多智能体的内部机制，而在于提供一个更直接、更低结构化的生成参照，从而识别多阶段组织是否有助于释放研究亮点信息的价值。

## 4 实验设计

### 4.1 实验条件

本文设置四组实验条件：

1. `SA-A`：单智能体 + 无研究亮点
2. `SA-H`：单智能体 + 有研究亮点
3. `MA-A`：多智能体 + 无研究亮点
4. `MA-H`：多智能体 + 有研究亮点

其中，`A` 表示 abstract-only，`H` 表示 abstract + highlights。多智能体条件中的“有研究亮点”固定采用 `R1 + all_highlight_consumers`；“无研究亮点”固定采用 `none + none`。

### 4.2 数据与运行组织

本文当前先在开发主题 `topic_001` 上进行了真实流量验证。该主题的论文集包含 50 篇论文，四个实验条件各运行 1 次，分别生成 4 篇中文综述。对应条件为：`SA-A`、`SA-H`、`MA-A` 和 `MA-H`。在生成结束后，本文再对每篇综述调用 DeepSeek 绝对评分 3 次，并对结果取均值。

需要说明的是，本轮结果属于开发规模的真实运行验证，而非大样本统计实验。由于当前仅包含 1 个主题、每个条件 1 次生成，因此本文在结果分析中只报告描述性统计，不进行显著性检验，也不把当前结果表述为具有统计稳健性的因果结论。

### 4.3 评价维度

本文将围绕以下维度评价生成综述质量：

1. 关键信息覆盖度：综述是否覆盖了论文集合中的主要研究方向、方法或发现。
2. 核心贡献识别准确性：综述是否准确抓住各论文最值得强调的贡献点。
3. 跨文献综合与比较深度：综述是否超越逐篇罗列，形成有组织的横向比较。
4. 结构逻辑与篇章连贯性：综述是否具备合理的章节安排和自然的论述过渡。
5. 事实依据与可追溯性：综述论断是否有明确证据支撑，是否存在明显无依据概括。
6. 学术表达规范性：综述在语言风格、术语使用和学术写作规范上是否达标。
7. 研究启发性：综述是否能有效提炼研究空白与后续方向。

### 4.4 评分与分析流程

本轮实验评价结合三类证据：

1. 结构性自动指标：包括章节完整性、正文字符数、参考文献数量和生成耗时。
2. 多智能体引用审计：对 `MA-A` 与 `MA-H` 额外统计 claim-level citation coverage 与 unsupported claim rate。
3. 大模型辅助绝对评分：使用统一 rubric 调用 DeepSeek 对每篇综述重复评分 3 次，报告均值与文字理由。

本文将大模型评分定位为辅助证据，而不是唯一结论来源。这一处理与 Zheng 等关于 LLM-as-a-Judge 的讨论一致：LLM judge 具有可扩展性，但仍可能受到位置偏差、冗长度偏差和任务设定影响 [10]。同时，长文本 grounded generation 的研究也表明，即使在 retrieval-augmented 场景下，生成文本仍可能出现未充分扎根输入证据的句子 [11]。因此，本文在结果解释时同时参考本地引用审计结果，而不单独依赖 judge 分数。

## 5 实验结果与分析

### 5.1 主实验结果

表 1 给出了四组条件在 DeepSeek 绝对评分中的均值结果。可以看到，`MA-A` 与 `MA-H` 的总体均值相同，均为 4.71；其中 `MA-H` 在“研究空白提炼质量”上高于 `MA-A`，但在“关键信息覆盖度”和“事实依据充分性”上略低。两组单智能体结果则均被 judge 判为 5.00 满分，呈现出明显的评分饱和现象。

| 条件 | Coverage | Contribution | Synthesis | Structure | Writing | Gap | Grounding | Overall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SA-A | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 |
| SA-H | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 |
| MA-A | 4.33 | 5.00 | 4.33 | 5.00 | 5.00 | 4.33 | 5.00 | 4.71 |
| MA-H | 4.00 | 5.00 | 4.33 | 5.00 | 5.00 | 5.00 | 4.67 | 4.71 |

注：表中分数为同一候选综述 3 次 DeepSeek 绝对评分均值，Overall 为 7 个维度的算术平均值。

从自动指标看，四组结果都满足既定的五段式结构模板；但在篇幅、参考文献数量和耗时上存在明显差异。单智能体生成显著更快，而多智能体链路的优势主要体现在更强的过程可审计性。具体而言，`MA-A` 与 `MA-H` 的生成时长分别约为 19.73 分钟和 19.46 分钟，而 `SA-A` 与 `SA-H` 分别约为 2.46 分钟和 3.35 分钟。参考文献数量方面，`MA-H`、`SA-H` 相比各自的无亮点条件均有所增加。

| 条件 | 正文字符数 | 参考文献数 | 生成时长/min | 审计通过 | Citation Coverage | Unsupported Claim Rate |
|---|---:|---:|---:|---|---:|---:|
| SA-A | 10206 | 33 | 2.46 | - | - | - |
| SA-H | 13472 | 39 | 3.35 | - | - | - |
| MA-A | 12668 | 35 | 19.73 | 是 | 1.00 | 0.00 |
| MA-H | 9432 | 50 | 19.46 | 是 | 1.00 | 0.0938 |

表 2 说明：单智能体基线当前不产出与多智能体完全对齐的 claim trace，因此 Citation Coverage 与 Unsupported Claim Rate 暂无法直接计算。

### 5.2 研究亮点信息的作用分析

从多智能体条件内部比较看，研究亮点信息的作用并未简单表现为“所有维度同时提高”，而是体现为一种更偏向分析深度和文献扩展的增益模式。`MA-H` 的参考文献数量由 `MA-A` 的 35 篇增加到 50 篇，同时“研究空白提炼质量”从 4.33 提升到 5.00。这说明当研究亮点被提供给规划、比较、写作和审计链路后，系统更容易在综述后半部分提炼问题缺口，并扩大对输入论文集的使用范围。

但这种增益也伴随代价。`MA-H` 的“关键信息覆盖度”由 4.33 降至 4.00，“事实依据充分性”由 5.00 降至 4.67，而且审计报告显示其 unsupported claim rate 达到 9.38%，虽然仍低于 10% 阈值，但弱支撑论断集中出现在研究空白部分。这意味着研究亮点信息可能强化了“从贡献点外推出研究缺口”的倾向，使系统更积极地概括空白，但也更容易生成需要人工复核的推断性表述。

在单智能体条件下，研究亮点信息的作用更难从绝对评分中分离出来。`SA-H` 相比 `SA-A` 的篇幅更长、参考文献更多，但 DeepSeek judge 对二者均给出满分。这说明在当前单主题、绝对评分设定下，judge 已经出现明显 ceiling effect，无法灵敏反映研究亮点输入带来的细粒度差异。

### 5.3 单智能体与多智能体差异分析

从表面得分看，单智能体两组在本轮 judge 中均高于多智能体两组。但结合过程数据后可以发现，这一结果并不能直接解释为“单智能体整体优于多智能体”。原因主要有三点。

第一，单智能体绝对评分已明显饱和。`SA-A` 和 `SA-H` 在 7 个维度上均为 5.00，说明 judge 未能拉开区分度。因此，这一结果更能说明当前绝对评分 prompt 在单主题样本上的判别能力有限，而不能单独作为架构优劣判断依据。

第二，多智能体链路提供了单智能体当前不具备的可审计性。`MA-A` 与 `MA-H` 都能输出 claim trace、引用注册表和审计统计，从而给出 citation coverage 与 unsupported claim rate；单智能体当前只能输出最终综述和参考文献列表，缺乏与论断逐项对应的证据结构。因此，在事实可追溯性这一面向科研辅助的关键维度上，多智能体仍具有明显优势。

第三，两种架构对研究亮点信息的响应方式并不一致。多智能体条件下，亮点信息主要体现在研究空白提炼和文献扩展上；单智能体条件下，亮点信息虽然增加了篇幅和引用数量，但在 judge 结果中没有产生可分辨的增益。这说明研究亮点信息更可能通过“分阶段消费”和“中间结构约束”发挥作用，而不是简单地作为一次性提示词追加到单次生成中。

### 5.4 失败案例与误差来源

结合审计报告、judge 文字理由和最终稿内容，本轮实验主要暴露出三类误差来源。

第一类是**研究空白的推断性放大**。`MA-H` 在研究空白部分出现 3 条弱支撑论断，说明亮点增强条件更容易把“论文贡献点”外推为“领域共性空白”。这种问题并非事实性幻觉，而是从已有文献证据向领域判断跨越得过快，导致支撑力度不足。

第二类是**单智能体结果的可追溯性缺口**。单智能体基线虽然能生成可读性较高的综述，但目前缺乏 claim-level 引用映射，因此无法像多智能体一样对“某一论断是否有证据支持”做逐项审计。这种缺口会限制其在高可信科研辅助场景中的直接应用。

第三类是**绝对评分的天花板效应**。在 `SA-A` 和 `SA-H` 上，DeepSeek 连续 3 次给出全维度满分，说明当前绝对评分 prompt 更擅长识别明显低质量文本，而不擅长区分多篇都已经较流畅、较完整的综述。该问题提示后续需要引入成对比较、更多 judge 模型或人工盲评。

## 6 讨论

本轮实验虽然规模有限，但仍提供了三点值得强调的讨论结论。

首先，研究亮点信息的效用更可能体现为“分析导向的增益”，而不是“所有分数同时提升”。`MA-H` 在研究空白质量和参考文献扩展上优于 `MA-A`，说明亮点信息确实能够作为一种高密度贡献线索帮助系统组织问题缺口与后续方向；但其覆盖度和 groundedness 并未同步上升，反而提示研究亮点可能引导系统产生更大胆但更需审慎验证的综合性判断。因此，研究亮点信息的价值不应被理解为简单的“更多输入一定更好”，而应被理解为“它更适合哪些生成阶段、哪些分析任务”。

其次，多智能体框架在当前结果中的核心价值并不完全体现在更高 judge 分数，而体现在更强的过程可控性与审计能力。相较于单智能体一次性生成，多智能体流程可以保留大纲、比较矩阵、章节论断和最终审计等中间工件，从而对输出质量进行结构化复盘。这一点对于情报学场景尤其重要，因为学术信息组织工具不仅需要生成可读文本，还需要为研究者提供可解释、可复核的中间依据。

再次，评价方法本身会影响结论。Zheng 等指出 LLM-as-a-Judge 虽然具有较高可扩展性，但仍存在偏差问题 [10]；Stolfo 对 grounded long-form generation 的研究也说明，长文本即使表面流畅，仍可能在句子级别上出现未充分扎根证据的内容 [11]。本轮 `SA-A` 与 `SA-H` 的满分饱和正好说明：如果只看单一 absolute judge，实验很容易掩盖不同条件之间的真实差异。因此，面向自动综述生成的评价更适合采用“Judge + 本地审计 + 人工复核”的组合方案。

本文仍有若干局限。第一，当前只在 `topic_001` 上完成真实流量验证，无法支持统计显著性分析。第二，本文暂不比较其他研究亮点表征方式，因此结论仅适用于当前的 `R1 + all_highlight_consumers` 设定。第三，单智能体基线尚未具备与多智能体对齐的 claim trace 输出，导致部分自动指标只能在多智能体条件下计算。上述局限将作为后续研究进一步拓展的方向。

## 7 结论与展望

本文面向固定论文集自动综述生成任务，围绕“研究亮点信息是否能够提升综述质量”这一问题提出了研究亮点信息增强的实验框架。与将研究亮点表征方式和注入方式全部纳入同一篇论文相比，本文采取更收敛的处理方式：将“有研究亮点”固定为 `R1 + all_highlight_consumers`，将“无研究亮点”固定为 `none + none`，并同时设置单智能体与多智能体对照条件。这样可以更直接地回答研究亮点信息本身是否有价值，也更符合中文期刊稿件对问题聚焦和结论清晰性的要求。

在 `topic_001` 的真实流量实验中，四组条件均能生成结构完整的综述。两组多智能体结果都通过了本地引用审计；其中 `MA-H` 在研究空白提炼和参考文献利用范围上优于 `MA-A`，但其弱支撑论断比例也有所上升。单智能体两组在 DeepSeek 绝对评分中均出现满分饱和，说明当前 judge protocol 在单主题样本上的区分能力有限。综合来看，当前结果更支持以下判断：研究亮点信息可能有助于多智能体链路中的问题缺口发现和文献扩展，但要证明其稳定总体优势，仍需要更大规模、多主题、含人工评测的后续实验。

从方法上看，本文构建了一个面向自动综述生成的研究亮点信息增强框架，并提出配套的评价维度与实验方案；从研究意义上看，本文试图将“输入信息设计”这一问题从工程实现细节中剥离出来，作为自动综述生成研究中的独立议题加以讨论。后续工作将进一步扩展到不同研究亮点表征方式、不同注入策略以及不同主题数据集的稳健性比较，并补充人工盲评和成对比较，以提高结论的外部效度。

## 参考文献

[1] QAZVINIAN V, RADEV D R. Scientific paper summarization using citation summary networks[C]//Proceedings of the 22nd International Conference on Computational Linguistics. Manchester: Coling 2008 Organizing Committee, 2008: 689-696.

[2] COHAN A, GOHARIAN N. Scientific article summarization using citation-context and article's discourse structure[C]//Proceedings of the 2015 Conference on Empirical Methods in Natural Language Processing. Lisbon: Association for Computational Linguistics, 2015: 390-400.

[3] SYED S, HAKIMI A D, AL-KHATIB K, et al. Citance-contextualized summarization of scientific papers[C]//Findings of the Association for Computational Linguistics: EMNLP 2023. Singapore: Association for Computational Linguistics, 2023: 8551-8568.

[4] KONTOULIS C G, PAPAGIANNOPOULOU E, TSOUMAKAS G. Keyphrase extraction from scientific articles via extractive summarization[C]//Proceedings of the Second Workshop on Scholarly Document Processing. Online: Association for Computational Linguistics, 2021: 49-55.

[5] HAYASHI H, KRYSCINSKI W, MCCANN B, et al. What's new? Summarizing contributions in scientific literature[C]//Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics. Dubrovnik: Association for Computational Linguistics, 2023: 1019-1031.

[6] AUGENSTEIN I, DAS M, RIEDEL S, et al. SemEval 2017 task 10: ScienceIE - extracting keyphrases and relations from scientific publications[C]//Proceedings of the 11th International Workshop on Semantic Evaluation. Vancouver: Association for Computational Linguistics, 2017: 546-555.

[7] SHAO Y, JIANG Y, KANELL T, et al. Assisting in writing Wikipedia-like articles from scratch with large language models[C]//Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers). Mexico City: Association for Computational Linguistics, 2024: 6252-6278.

[8] WANG Y, GUO Q, YAO W, et al. AutoSurvey: large language models can automatically write surveys[C]//Advances in Neural Information Processing Systems 37. Red Hook: Curran Associates, 2024.

[9] LIU X, SONG R, WANG X, et al. Select, read, and write: a multi-agent framework of full-text-based related work generation[C]//Findings of the Association for Computational Linguistics: ACL 2025. Vienna: Association for Computational Linguistics, 2025: 7009-7028.

[10] ZHENG L, CHIANG W L, SHENG Y, et al. Judging LLM-as-a-judge with MT-Bench and Chatbot Arena[C]//Advances in Neural Information Processing Systems 36. Red Hook: Curran Associates, 2023.

[11] STOLFO A. Groundedness in retrieval-augmented long-form generation: an empirical study[C]//Findings of the Association for Computational Linguistics: NAACL 2024. Mexico City: Association for Computational Linguistics, 2024: 1537-1552.
