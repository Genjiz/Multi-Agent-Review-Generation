# 研究亮点信息增强的自动综述生成：单智能体与多智能体框架下的实证分析

中图分类号：`[待补]`  
文献标识码：`[待补]`  
基金项目：`[待补]`  
作者信息：`[待补]`

英文题名：`Research Highlight-Enhanced Automatic Review Generation: An Empirical Analysis under Single-Agent and Multi-Agent Frameworks`

## 摘要

自动综述生成是大模型在学术信息组织与知识服务场景中的重要应用方向。现有研究多依赖题名、摘要等常规文本信息生成综述，但这些信息未必能够稳定凸显论文的核心贡献、方法创新和关键发现。相比之下，研究亮点信息通常由作者以条目化方式概括论文最重要的发现与价值，可能为自动综述生成提供更高密度的贡献线索。基于此，本文面向固定论文集场景，考察在摘要之外补充研究亮点信息后，自动综述生成质量是否能够得到改善。本文同时设置单智能体与多智能体两类生成架构，并在每类架构下分别构造“仅使用摘要等常规信息”和“在摘要之外加入论文研究亮点信息”两种输入条件，形成 `SA-A / SA-H / MA-A / MA-H` 四组对照。当前最新真实结果来自 `topic_001` 的四条 live 运行。评价时综合采用结构性输出检查、多智能体引用审计和 DeepSeek 重复绝对评分。从结果看，四组条件均能生成结构完整的中文综述；两组多智能体结果均通过引用审计，其中加入研究亮点信息的多智能体结果将研究空白提炼质量由 `4.33` 提升到 `5.00`，但事实依据充分性由 `5.00` 降至 `4.67`，弱支撑论断比例上升至 `9.38%`。单智能体两组在绝对评分中均出现满分饱和。结果说明，研究亮点信息更可能在多阶段生成链路中改善研究空白提炼，但在当前单主题、单次运行验证下，尚不足以证明其具有稳定的总体优势。本文为研究亮点信息在自动综述生成中的应用提供了可复用的研究框架，也为情报学领域面向大模型的学术知识组织研究提供了新的阶段性实证视角。

关键词：自动综述生成；研究亮点；多智能体；学术文本生成；大模型；情报技术

## Abstract

Automatic review generation has become an important application of large language models in scholarly information organization and knowledge services. Existing approaches mainly rely on conventional textual inputs such as titles and abstracts, yet these sources do not always foreground a paper's core contributions, methodological novelties, or key findings. Research highlights, by contrast, usually provide concise author-written statements of the most important contributions of a paper and may therefore serve as denser cues for review generation. This study examines whether adding research highlights beyond abstracts can improve automatic review generation in a fixed paper-set scenario. We construct both single-agent and multi-agent settings, and under each setting compare two input conditions: using only standard information such as abstracts, and using abstracts plus research highlights. The latest real results come from four live runs on `topic_001`. Evaluation combines structural output checks, citation audit signals for the multi-agent pipeline, and repeated DeepSeek-based absolute judging. All four conditions produce structurally complete Chinese review articles. Both multi-agent outputs pass citation audit; the highlight-enhanced multi-agent condition improves research-gap quality from `4.33` to `5.00`, while grounding drops from `5.00` to `4.67` and the weakly supported claim rate rises to `9.38%`. Both single-agent conditions receive saturated full scores in the current judge setting. These findings suggest that research highlights are more likely to improve research-gap extraction in a multi-stage generation pipeline, but the current single-topic real-run validation is still insufficient for claiming a stable overall advantage.

Keywords: automatic review generation; research highlights; multi-agent systems; scholarly text generation; large language models

## 1 引言

随着大模型在学术信息处理场景中的持续渗透，自动综述生成逐渐成为情报学与自然语言处理交叉领域的重要研究问题。面对快速增长的文献规模，研究者不仅需要高效识别主题演进和代表性工作，还需要在跨文献层面比较不同研究路径、提炼研究空白并形成结构化认识。自动综述生成技术的价值，正在于在给定论文集合的前提下，生成具有一定覆盖性、综合性和可读性的综述文本，从而为研究者提供更高效的文献理解支持。

现有自动综述生成方法在输入端大多主要依赖标题、摘要、关键词或全文片段等常规信息，其中摘要是最常见的输入载体。这类信息具有获取方便、结构相对稳定等优势，但也存在明显局限。首先，摘要往往同时承担研究背景、方法过程和实验结果的压缩表达，其叙述重点不一定完全围绕“最值得被综述强调的贡献”展开。其次，不同论文摘要在写作风格和详细程度上的差异较大，容易影响生成系统对关键信息的稳定提取。再次，在跨文献综合场景下，仅依赖摘要可能使系统更容易停留在逐篇概括层面，而较难突出论文之间的关键差异、互补关系和演进路径。

与摘要相比，研究亮点信息通常以条目化、压缩化的方式概括论文最重要的发现、创新或贡献，具有更强的贡献导向性。对于自动综述生成任务而言，这类信息至少可能带来两方面价值：其一，它能够更直接地暴露论文的核心价值点，减轻系统从长摘要中再次抽取关键信息的负担；其二，它有助于在跨文献比较时更快形成贡献维度和差异线索，从而改善综述的组织方式和论述重点。因此，围绕研究亮点信息能否提升自动综述质量展开实证研究，具有明确的学术意义和应用价值。

据此，本文围绕两个问题展开：第一，在摘要之外加入论文研究亮点信息，是否有助于提升自动综述生成质量；第二，这一作用在单智能体与多智能体架构下是否表现一致。为回答上述问题，本文在固定论文集场景下构建四组对照条件：单智能体无研究亮点、单智能体有研究亮点、多智能体无研究亮点和多智能体有研究亮点。对于“有研究亮点”条件，本文统一将作者提供的研究亮点条目作为附加输入；在多智能体条件下，该信息随任务输入提供给各阶段智能体。通过这一处理，本文将分析焦点集中在“研究亮点信息本身是否有助于综述生成”，而不是将篇幅分散到不同输入组织细节的筛选比较上。

本文的主要贡献如下：

1. 面向固定论文集自动综述生成任务，提出一种研究亮点信息增强的研究设定，将摘要之外的高密度贡献线索显式纳入生成输入。
2. 在单智能体与多智能体两类架构下构造四组可直接比较的实验条件，为分析输入信息与生成架构的关系提供统一框架。
3. 构建结合结构性输出检查、多智能体引用审计与大模型绝对评分的综合评价方案，从覆盖、综合、结构、事实依据与可追溯性等维度分析生成质量。
4. 为情报学领域围绕大模型开展自动综述、学术知识组织与科研辅助研究提供一套可复用的实验思路与写作范式。

本文其余部分安排如下：第 2 节回顾相关研究与研究背景；第 3 节介绍研究设计与方法；第 4 节说明实验设计；第 5 节给出实验结果与分析；第 6 节讨论研究启示与局限；第 7 节总结全文并展望后续工作。

## 2 相关研究与研究背景

自动综述生成既关系到学术文本生成能力，也关系到学术知识组织的可操作形式。围绕本文的研究问题，第二章不再泛泛回顾大模型写作或多智能体系统，而是聚焦三个层面：其一，自动综述生成这一任务本身如何从科学摘要走向相对独立的问题域；其二，摘要、贡献摘要与研究亮点这类论文信息单元各自适合支撑什么样的跨文献综合；其三，多阶段组织框架为什么更可能释放高密度贡献线索的价值。

### 2.1 自动综述生成与科学长文本生成任务演进

自动综述生成的技术起点，与科学文本摘要和引文语境建模密切相关。早期研究主要围绕如何压缩单篇论文或利用引用信息重构论文要点展开，例如 Qazvinian 等利用 citation summary network 生成科学论文摘要 [1]，Cohan 等进一步结合 citation context 与篇章结构提升科学文章摘要质量 [2]。这一路线的共同特点是先解决“如何从科学论文中提取核心内容”，并逐步从单篇压缩走向结构化内容组织，为后续跨文献综合奠定基础。

随着任务目标从单篇摘要扩展到文献集合级组织，automatic literature review generation 开始形成相对独立的问题域。Kasanishi 等提出 SciReviewGen 数据集并系统化定义自动文献综述生成任务 [3]，说明该方向已经不再只是科学摘要任务的附属变体，而开始拥有专门的数据资源和评价场景。进入大模型阶段后，自动综述进一步呈现出显式的流程化特征。Shao 等提出的 STORM 将检索研究、多视角提问与大纲生成前置到长文写作流程中 [4]，Wang 等提出的 AutoSurvey 则通过检索、提纲生成、分节写作与整合迭代自动完成综述写作 [5]。这些工作表明，自动综述生成已经从“生成一段较长说明”演化为“围绕主题组织多阶段长文本生产”的系统性任务。

从图情语境看，生成式自动文摘研究也已积累出较为清晰的发展脉络。赵洪对生成式自动文摘深度学习方法的综述表明，学术文本压缩、信息抽取与自然语言生成正在持续融合 [6]。不过，现有自动综述与长文本生成研究的主要关注点，仍然集中在检索、规划、写作与整合等流程组织上；相较之下，对于“哪些输入信息更适合作为跨文献综合的高密度线索”，相关讨论还不充分。本文由此把问题进一步收束到输入信息层。

### 2.2 摘要、贡献摘要与研究亮点作为论文信息单元

摘要之所以长期成为自动综述生成的默认输入，一方面是因为其结构相对稳定、可获取性强，另一方面也因为它通常覆盖研究目标、方法与主要结果，能够为系统提供论文级压缩表示。然而，摘要服务的首先是单篇论文的整体概述，而不一定是跨文献比较所需的高密度贡献表达。对自动综述而言，输入信息不仅要帮助模型“知道一篇论文写了什么”，还要帮助模型“看清多篇论文之间最值得比较的差异与联系”。

已有研究显示，标题与摘要虽然信息密度较高，但并不天然足以支撑完整的跨文献综合。Kontoulis 等指出，仅依赖标题与摘要进行关键短语抽取时，经常会遗漏论文中的重要方面 [7]；Syed 等关于 citance-contextualized summarization 的研究也表明，面向 abstract 的论文压缩表示并不天然适合表达论文与外部引用语境之间的对应关系 [8]。这意味着，在综述生成场景中，摘要更像是面向单篇论文的压缩入口，而不是直接面向跨文献贡献对齐的最优信息单元。

因此，越来越多研究开始转向 contribution-oriented representation。Hayashi 等提出将科学论文摘要拆分为 contribution 与 context 两类表示，以更清晰地暴露新发现与既有背景 [9]。在中文图情语境中，温浩对科技文摘创新点语义识别与分类的研究表明，摘要中的创新贡献可以被进一步显式识别 [12]；周海晨等则直接将学术创新贡献作为全文本中的识别对象 [13]；程齐凯等关于问题与方法抽取的研究进一步说明，学术文本中的高价值功能单元可以被自动定位 [14]。这些工作共同说明，相较于统一的论文摘要，围绕创新点、贡献点和问题方法单元建立更加细粒度的表示，更有利于后续的知识组织与跨文献综合。

研究亮点信息则进一步把这一思路推进到作者原始提供的结果导向表达。Cagliero 和 La Quatra 指出，highlights 通常由作者以短句列表方式概括论文的主要发现，其目标与摘要并不完全相同，更强调结果导向与快速把握 [10]；后续基于 Transformer 的 highlights extraction 研究也说明，研究亮点已经形成相对稳定的方法积累 [11]。换言之，现有研究要么关注高价值贡献单元的自动抽取或自动生成，要么关注自动综述系统的整体流程设计，较少直接检验作者原始提供的 research highlights 能否作为自动综述生成的有效辅助输入。本文正是在这一空缺上展开实证分析。

### 2.3 多阶段/多智能体学术写作框架及其对输入增强的启发

长文本学术写作的另一条重要发展线索，是生成过程从单次生成转向显式的分阶段组织。无论是 STORM 对前写作研究与大纲规划的强调 [4]，还是 AutoSurvey 对检索、提纲、分节写作与整合流程的拆解 [5]，都说明长文本质量并不只由最终写作模型决定，而与中间步骤中的信息筛选、结构规划和局部整合密切相关。对于自动综述生成而言，这种组织方式的重要性在于，它为不同类型的信息提供了分阶段被消费和校验的机会。

与本文问题最接近的是 Liu 等提出的 Select, Read, and Write 框架。该研究将 related work generation 明确拆解为选择、阅读和写作等协同环节，并强调全文阅读、跨论文关系建模与中间表示在结果质量中的作用 [15]。这为本文提供了直接启发：研究亮点信息这类高密度贡献线索，未必会在单次生成中自动转化为更优综述，但在多阶段组织框架中，它更有可能被逐步用于比较组织、章节写作和研究空白提炼。因此，本文引入多智能体并不是为了把多智能体本身作为唯一研究对象，而是为了检验研究亮点信息是否更容易在分阶段组织框架中释放价值。

## 3 研究设计与方法

### 3.1 研究场景与比较思路

本文研究的任务是固定论文集场景下的自动综述生成。给定某一主题下的论文集合，系统需要生成一篇围绕共同主题展开的中文综述文本。生成结果不仅要覆盖主要研究方向与代表性工作，还应尽可能完成跨文献比较、研究空白提炼与结构化表达。

围绕这一任务，本文采用一个 `2×2` 对照结构。第一个实验因子是生成架构，包括单智能体与多智能体两类；第二个实验因子是输入信息，包括“仅使用摘要等常规信息”和“在摘要之外加入论文研究亮点信息”两种条件。对于有研究亮点的条件，本文统一直接使用作者提供的研究亮点条目，不再引入额外改写或复杂加工；在多智能体条件下，研究亮点信息会随任务输入提供给各阶段智能体。通过这种统一设定，本文将比较焦点集中在“是否加入研究亮点信息”这一主问题上。

> 【图 1 预留位置】研究亮点信息增强自动综述生成的总体研究框架。建议展示固定论文集、摘要与研究亮点两类输入、单智能体与多智能体两条生成路径，以及自动指标、引用审计和大模型评分三类评价证据之间的关系。

图 1 研究框架总览（预留）

### 3.2 输入数据组织与研究亮点处理

本文的实验输入来源于固定论文集，当前项目内的论文记录至少包含以下字段：paper_id、title、abstract、author_highlights、metadata 和 reference_entry。其中，摘要是所有条件下共同可见的基础输入；研究亮点信息只在“有研究亮点”条件下额外提供。

在本文的研究设定中，研究亮点信息直接保留论文原始研究亮点条目，不再进行额外的结构化加工或重写。采用这种处理方式的目的有二：一是尽量保持研究亮点信息的原始表达，避免额外加工引入新的解释变量；二是将实验解释权集中到“是否补充高密度贡献线索”这一问题上，而不是转移到其他输入改写策略上。相应地，无研究亮点条件下，系统在整个生成过程中仅使用标题、摘要及基础元数据等常规信息。

### 3.3 多智能体自动综述生成框架

本文使用的多智能体自动综述框架由六个阶段组成：

1. 规划智能体（planner）：基于主题论文集合规划综述结构，给出章节划分和覆盖范围。
2. 比较智能体（comparator）：围绕各章节组织跨文献比较矩阵、论断种子和证据线索。
3. 章节写作智能体（section_writer）：按章节生成正文草稿，并形成章节级论断追踪信息。
4. 首尾统筹智能体（intro_conclusion_writer）：生成题目、引言和结论，并完成正文前后的整体衔接。
5. 表达编辑智能体（review_editor）：统一全文表达层，提升文风、连贯性和格式一致性。
6. 审校智能体（auditor）：对最终稿进行结构化审校，输出问题报告和质量统计信息。

该框架的核心优势在于将长文本综述生成拆解为规划、比较、写作和审校等环节，使不同类型的信息在线路中分阶段发挥作用。对于研究亮点信息而言，多智能体框架提供了一个更容易逐步消费高密度贡献线索的组织载体：在有研究亮点的条件下，各阶段智能体都可以在自身任务输入中利用相应论文的研究亮点信息，以辅助比较组织、章节写作和研究空白提炼。

> 【图 2 预留位置】多智能体自动综述生成流程图。建议展示从论文集输入到规划、比较、章节写作、首尾统筹、统一编辑和审校输出的流水线，并用同色箭头标明研究亮点信息在各阶段随任务输入传递的路径。

图 2 多智能体自动综述生成流程（预留）

### 3.4 单智能体基线与可比性控制

为了避免将结果改进完全归因于多智能体框架，本文额外设置单智能体基线。单智能体条件下，系统不再经过规划、比较和分章节写作等多阶段处理，而是通过一次性调用大模型生成完整综述。为保证可比性，单智能体基线与多智能体条件保持以下一致：使用相同的论文集合、尽量一致的章节模板和输出长度约束；在有研究亮点条件下，同样在摘要之外追加论文研究亮点信息。

单智能体基线的价值不在于模拟多智能体的内部机制，而在于提供一个更直接、更低结构化的生成参照，从而帮助识别多阶段组织是否有助于释放研究亮点信息的价值。

## 4 实验设计

### 4.1 实验条件与当前结果来源

本文围绕“自然语言处理关键任务与方法研究主题下的 50 篇论文”设置四组实验条件，如表 1 所示。

表 1 四组实验条件定义

| 条件 | 架构 | 输入信息 | 条件说明 |
|---|---|---|---|
| SA-A | 单智能体 | 摘要与基础元数据 | 一次性生成完整综述 |
| SA-H | 单智能体 | 摘要、基础元数据与研究亮点 | 一次性生成完整综述 |
| MA-A | 多智能体 | 摘要与基础元数据 | 各阶段仅使用常规文本信息 |
| MA-H | 多智能体 | 摘要、基础元数据与研究亮点 | 研究亮点在多阶段链路中按运行时策略注入 |

当前可直接用于论文回填的最新真实结果，来自 `topic_001` 上的四条 live 运行：

1. `runs/single_agent/dev_topic001__sa-a__20260418_live`
2. `runs/single_agent/dev_topic001__sa-h__20260418_live`
3. `runs/dev_topic001__ma-a__20260418_live`
4. `runs/dev_topic001__ma-h__20260418_live`

因此，本稿当前结果部分仍属于开发规模的真实流量验证，而非大样本正式统计实验。四个条件各运行 1 次；其中主 judge 采用同一候选综述上的 `3` 次重复评分，以降低单次打分波动。

### 4.2 评价维度与当前证据来源

本文围绕以下 7 个维度开展主评价：

1. 关键信息覆盖度
2. 核心贡献识别准确性
3. 跨文献综合与比较深度
4. 结构逻辑与篇章连贯性
5. 学术表达规范性
6. 研究空白提炼质量
7. 事实依据充分性

当前真实结果部分综合采用三类证据：

1. 结构性输出检查：核对标题、章节模板、正文长度与参考文献条目等基础产物。
2. 多智能体引用审计：对 `MA-A` 与 `MA-H` 统计 `claim-level citation coverage`、`unsupported claim rate` 与审计是否通过。
3. 大模型绝对评分：使用同一套 rubric 调用 `DeepSeek` 对每篇综述重复评分 `3` 次，并报告维度均值与总体均值。

需要说明的是，`LLM 专家角色模拟评价` 的执行链路已在当前代码中实现，但最新真实 live 结果尚未完成该部分实跑，因此本稿暂不将其作为结果证据纳入正文结论。

> 【图 3 预留位置】四组实验条件与当前评价证据体系图。建议展示单智能体/多智能体与无研究亮点/有研究亮点四组条件，并在右侧连接结构性输出检查、多智能体引用审计和 DeepSeek 重复绝对评分三类证据。

图 3 实验条件与评价证据体系（预留）

### 4.3 结果解释边界

由于当前只有 `1` 个主题、每个条件 `1` 次真实生成，本稿结果解释遵循以下边界：

1. 主 judge 分数只作为辅助比较证据，不被当作唯一结论来源。
2. 当前仅报告维度均值、总体均值与 `95%` 置信区间，不进行显著性检验。
3. 多智能体审计指标与单智能体主 judge 分数分开解释，避免把 groundedness 风险折叠进单一总分。
4. 对于尚未真实执行的补充性评价，不预先写入表格或正文结论。

## 5 实验结果与分析

### 5.1 主 judge 结果

表 2 给出了四组条件在 DeepSeek 三次重复绝对评分中的均值结果。可以看到，`SA-A` 与 `SA-H` 在当前设置下均出现了全维度满分；`MA-A` 与 `MA-H` 的总体均值同为 `4.71`，但二者的维度分布并不相同：`MA-H` 在研究空白提炼质量上高于 `MA-A`，而在关键信息覆盖度与事实依据充分性上略低。

表 2 四组条件在 DeepSeek 重复绝对评分中的结果

| 条件 | n | 覆盖度 | 贡献识别 | 综合比较 | 结构逻辑 | 学术表达 | 研究空白 | 事实依据 | 总体均值 | 95% CI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| SA-A | 3 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00-5.00 |
| SA-H | 3 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00-5.00 |
| MA-A | 3 | 4.33 | 5.00 | 4.33 | 5.00 | 5.00 | 4.33 | 5.00 | 4.71 | 4.10-5.33 |
| MA-H | 3 | 4.00 | 5.00 | 4.33 | 5.00 | 5.00 | 5.00 | 4.67 | 4.71 | 4.36-5.07 |

从结构性产物看，四组结果均满足固定的中文综述章节模板。进一步的篇幅与引文统计见表 3。

表 3 四组条件的结构性产物统计

| 条件 | 正文字符数 | 最终参考文献条目数 | 底层引文注册表收录论文数 |
|---|---:|---:|---:|
| SA-A | 4321 | 33 | 33 |
| SA-H | 6592 | 39 | 39 |
| MA-A | 6299 | 35 | 35 |
| MA-H | 5857 | 20 | 50 |

表 3 显示，多智能体有研究亮点条件下，底层引文注册表已覆盖全部 `50` 篇输入论文，但最终成文显式列出的参考文献条目只有 `20` 条。这说明“底层利用范围”与“最终成文引用条数”并不完全等价，最终成稿对文献的显式保留仍受篇章组织与引用压缩策略影响。

### 5.2 审计指标与弱支撑论断分析

多智能体两组结果都通过了本地引用审计，且 `claim-level citation coverage` 均达到 `1.00`。差异主要体现在弱支撑论断比例上：`MA-A` 为 `0.00`，`MA-H` 上升至 `0.0938`。结合表 2 可以看到，研究亮点输入并未直接拉高多智能体总体均值，但确实将研究空白提炼质量由 `4.33` 提升到 `5.00`；同时，事实依据充分性由 `5.00` 降至 `4.67`。

表 4 多智能体审计指标结果

| 条件 | Claim n | Claim-Level Citation Coverage | Unsupported Claim Rate | Audit Pass Rate |
|---|---:|---:|---:|---:|
| MA-A | 26 | 1.00 | 0.0000 | 1.00 |
| MA-H | 32 | 1.00 | 0.0938 | 1.00 |

从 `MA-H` 的审计详情看，当前被标记为 weak 的 `3` 条论断均集中在研究空白相关表述，而非方法综述或事实性描述。这说明研究亮点信息更可能驱动系统做出更积极的跨论文概括与问题缺口归纳，但这种归纳也更容易越过直接证据边界。

### 5.3 补充性评价执行状态

截至当前最新真实结果，`LLM 专家角色模拟评价` 的脚本链路已经完成实现，但尚未对四组真实候选综述完成实跑。因此，本稿暂不回填该部分结果表，也不将补充性评价写入当前结论。待后续完成代表样本抽样与真实补充评价后，再将这一部分并入最终稿。

### 5.4 单智能体与多智能体差异分析

从表面得分看，单智能体两组在当前 judge 中均高于多智能体两组，但这一现象不能直接解释为“单智能体整体优于多智能体”。原因主要有三点。

第一，单智能体两组已经出现明显的评分天花板效应。`SA-A` 和 `SA-H` 在 `7` 个维度上均为 `5.00`，说明当前绝对评分 prompt 更擅长识别明显低质量文本，而不擅长区分多篇都已经较为流畅、较为完整的综述。

第二，多智能体链路提供了单智能体当前不具备的可审计性。`MA-A` 与 `MA-H` 都能输出 claim trace、引用注册表和审计统计，从而给出 claim-level coverage 与 unsupported claim rate；单智能体当前只能输出最终综述和参考文献列表，缺乏与论断逐项对应的证据结构。

第三，两种架构对研究亮点信息的响应方式并不一致。多智能体条件下，研究亮点信息主要体现为研究空白提炼的提升；单智能体条件下，研究亮点信息虽然带来了更长的正文和更多的参考文献条目，但在当前 judge 结果中没有产生可分辨的分数增益。

## 6 讨论

本轮真实流量验证虽然规模有限，但仍提供了三点值得强调的观察。

首先，研究亮点信息的效用更可能体现为分析导向的增益，而不是所有维度同步提升。`MA-H` 在研究空白质量上优于 `MA-A`，说明研究亮点信息确实能够作为一种高密度贡献线索帮助系统组织问题缺口与后续方向；但其覆盖度和 groundedness 并未同步上升，反而提示研究亮点可能引导系统生成更大胆、也更需要审慎验证的综合性判断。

其次，多智能体框架在当前结果中的核心价值并不完全体现在更高的 judge 分数，而体现在更强的过程可控性与审计能力。相较于单智能体一次性生成，多智能体流程可以保留大纲、比较矩阵、章节论断和最终审计等中间工件，从而对输出质量进行结构化复盘。这一点对于科研辅助场景尤其重要，因为学术信息组织工具不仅需要生成可读文本，还需要为研究者提供可解释、可复核的中间依据。

再次，评价方法本身会影响结论。当前 `SA-A` 与 `SA-H` 的满分饱和表明，如果只看单一绝对评分，实验很容易掩盖不同条件之间的真实差异。因此，面向自动综述生成的评价更适合采用“Judge + 本地审计 + 人工复核”的组合方案，而不是把单一分数当作最终结论。

本文当前仍有三点明确局限：

1. 当前只在 `topic_001` 上完成真实流量验证，无法支持统计显著性分析。
2. 单智能体基线尚未具备与多智能体对齐的 claim trace 输出，跨架构可靠性比较仍不对称。
3. `LLM 专家角色模拟评价` 和跨模型正式矩阵虽已具备执行链路，但本稿尚未纳入真实实跑结果。

## 7 结论与展望

本文围绕“研究亮点信息是否有助于自动综述生成质量提升，以及这种作用在不同生成架构下是否表现一致”这一问题，构建了研究亮点信息增强的对照实验框架，并基于最新四条真实 live 运行结果完成了阶段性验证。结果表明，四组条件均能生成结构完整的中文综述；两组多智能体结果都通过了本地引用审计，其中有研究亮点的多智能体结果在研究空白提炼上优于无研究亮点条件，但其弱支撑论断比例也有所上升。单智能体两组在 DeepSeek 重复绝对评分中均出现满分饱和，说明当前 judge protocol 在单主题样本上的区分能力有限。

从当前证据看，更稳妥的判断不是“研究亮点信息一定整体更优”，而是“研究亮点信息更可能在多阶段生成链路中提升分析性输出，尤其是研究空白提炼，但同时也会带来更高的 groundedness 风险”。后续工作将继续沿三个方向推进：一是执行跨模型正式实验矩阵并补齐统计聚合结果；二是补齐单智能体可追溯性分析；三是在资源允许时引入真实人工评审，以进一步提升结论的外部效度与应用可信度。

## 参考文献

[1] QAZVINIAN V, RADEV D R. Scientific paper summarization using citation summary networks[C]//Proceedings of the 22nd International Conference on Computational Linguistics. Manchester: Coling 2008 Organizing Committee, 2008: 689-696.

[2] COHAN A, GOHARIAN N. Scientific article summarization using citation-context and article's discourse structure[C]//Proceedings of the 2015 Conference on Empirical Methods in Natural Language Processing. Lisbon: Association for Computational Linguistics, 2015: 390-400.

[3] KASANISHI T, ISONUMA M, MORI J, et al. SciReviewGen: a large-scale dataset for automatic literature review generation[C]//Findings of the Association for Computational Linguistics: ACL 2023. Toronto: Association for Computational Linguistics, 2023: 6695-6715.

[4] SHAO Y, JIANG Y, KANELL T, et al. Assisting in writing Wikipedia-like articles from scratch with large language models[C]//Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers). Mexico City: Association for Computational Linguistics, 2024: 6252-6278.

[5] WANG Y, GUO Q, YAO W, et al. AutoSurvey: large language models can automatically write surveys[C]//Advances in Neural Information Processing Systems 37. Red Hook: Curran Associates, 2024.

[6] 赵洪. 生成式自动文摘的深度学习方法综述[J]. 情报学报, 2020, 39(3): 330-344.

[7] KONTOULIS C G, PAPAGIANNOPOULOU E, TSOUMAKAS G. Keyphrase extraction from scientific articles via extractive summarization[C]//Proceedings of the Second Workshop on Scholarly Document Processing. Online: Association for Computational Linguistics, 2021: 49-55.

[8] SYED S, HAKIMI A D, AL-KHATIB K, et al. Citance-contextualized summarization of scientific papers[C]//Findings of the Association for Computational Linguistics: EMNLP 2023. Singapore: Association for Computational Linguistics, 2023: 8551-8568.

[9] HAYASHI H, KRYSCINSKI W, MCCANN B, et al. What's new? Summarizing contributions in scientific literature[C]//Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics. Dubrovnik: Association for Computational Linguistics, 2023: 1019-1031.

[10] CAGLIERO L, LA QUATRA M. Extracting highlights of scientific articles: a supervised summarization approach[J]. Expert Systems with Applications, 2020, 160: 113659.

[11] LA QUATRA M, CAGLIERO L, BARALIS E. Transformer-based highlights extraction from scientific papers[J]. Knowledge-Based Systems, 2022, 252: 109382.

[12] 温浩. 科技文摘创新点语义识别与分类方法研究[J]. 情报学报, 2019, 38(3): 249-256.

[13] 周海晨, 郑德俊, 郦天宇. 学术全文本的学术创新贡献识别探索[J]. 情报学报, 2020, 39(8): 845-851.

[14] 程齐凯, 李鹏程, 张国标, 陆伟. 学术文本词汇功能识别——基于标题生成策略和注意力机制的问题方法抽取[J]. 情报学报, 2021, 40(1): 43-52.

[15] LIU X, SONG R, WANG X, et al. Select, read, and write: a multi-agent framework of full-text-based related work generation[C]//Findings of the Association for Computational Linguistics: ACL 2025. Vienna: Association for Computational Linguistics, 2025: 7009-7028.

## 作者简介

[待补]

## 作者贡献声明

[待补]
