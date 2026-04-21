# 研究亮点信息增强的自动综述生成：单智能体与多智能体框架下的实证分析

中图分类号：`[待补]`  
文献标识码：`[待补]`  
基金项目：`[待补]`  
作者信息：`[待补]`

英文题名：`Research Highlight-Enhanced Automatic Review Generation: An Empirical Analysis under Single-Agent and Multi-Agent Frameworks`

## 摘要

自动综述生成是大模型在学术信息组织与知识服务场景中的重要应用方向。现有研究多依赖题名、摘要等常规文本信息生成综述，但这些信息未必能够稳定凸显论文的核心贡献、方法创新和关键发现。相比之下，研究亮点信息通常由作者以条目化方式概括论文最重要的发现与价值，可能为自动综述生成提供更高密度的贡献线索。基于此，本文面向固定论文集场景，考察在摘要之外补充研究亮点信息后，自动综述生成质量是否能够得到改善。本文同时设置单智能体与多智能体两类生成架构，并在每类架构下分别构造“仅使用摘要等常规信息”和“在摘要之外加入论文研究亮点信息”两种输入条件，形成 `SA-A / SA-H / MA-A / MA-H` 四组对照。实验数据选取自“自然语言处理关键任务与方法研究”主题下的 `50` 篇 Elsevier 论文，并以 `GLM / Kimi / Qwen` 三种评价器构成多模型绝对评分体系，从覆盖度、贡献识别、跨文献综合、结构连贯、学术表达和事实依据六个维度比较不同条件下综述质量的差异。本文首先给出研究框架、实验设计与结果呈现结构，以便在正式实验矩阵全部完成后回填条件级统计结果与案例分析。该研究有助于为研究亮点信息在自动综述生成中的应用提供可复用的实验框架，也为情报学领域围绕大模型开展学术知识组织研究提供方法基础。

关键词：自动综述生成；研究亮点；多智能体；学术文本生成；大模型；情报技术

## Abstract

Automatic review generation has become an important application of large language models in scholarly information organization and knowledge services. Existing approaches mainly rely on conventional textual inputs such as titles and abstracts, yet these sources do not always foreground a paper's core contributions, methodological novelties, or key findings. Research highlights, by contrast, usually provide concise author-written statements of the most important contributions of a paper and may therefore serve as denser cues for review generation. This study examines whether adding research highlights beyond abstracts can improve automatic review generation in a fixed paper-set scenario. We construct both single-agent and multi-agent settings, and under each setting compare two input conditions: using only standard information such as abstracts, and using abstracts plus research highlights. The experimental corpus consists of 50 Elsevier papers under the theme of key tasks and methods in natural language processing, and the evaluation framework is restricted to multi-model evaluator-based absolute scoring with GLM, Kimi, and Qwen as judges. This manuscript first consolidates the research framework, experimental design, and result-reporting structure so that condition-level statistics and case analyses can be filled in after the formal experiment matrix is completed. The study is expected to provide a reusable evaluation framework for highlight-enhanced automatic review generation and to support scholarly knowledge organization research in the age of large language models.

Keywords: automatic review generation; research highlights; multi-agent systems; scholarly text generation; large language models

## 1 引言

随着大模型在学术信息处理场景中的持续渗透，自动综述生成逐渐成为情报学与自然语言处理交叉领域的重要研究问题。已有研究表明，该任务已经从科学文本摘要的延伸场景发展为具有独立数据集、流程设计与专门评测需求的问题域，并持续向长篇、结构化、可迭代的综述写作系统演化[1-6]。面对快速增长的文献规模，研究者不仅需要高效识别主题演进和代表性工作，还需要在跨文献层面比较不同研究路径、提炼研究空白并形成结构化认识。自动综述生成技术的价值，正在于在给定论文集合的前提下，生成具有一定覆盖性、综合性和可读性的综述文本，从而为研究者提供更高效的文献理解支持。

现有自动综述生成方法在输入端大多主要依赖标题、摘要、关键词或全文片段等常规信息，其中摘要是最常见的输入载体。标题、摘要与关键词确实能够在有限时间内传递论文质量和主题判断所需的主要线索[7]，但它们并不天然等同于跨文献综合最需要的贡献表达。已有研究指出，仅依赖标题与摘要容易遗漏论文中的重要方面[8]，而以 abstract 为核心的压缩表示也未必能够充分表达论文与外部引用语境之间的对应关系[9]。进一步地，将科学论文内容拆分为 contribution 与 context 的研究也说明，摘要中的“背景压缩”与“贡献概括”并不是完全重合的语义任务[10]。

与摘要相比，研究亮点信息通常以条目化、压缩化的方式概括论文最重要的发现、创新或贡献，具有更强的贡献导向性。研究亮点抽取与创新贡献识别相关研究表明，这类信息既可以作为独立的高密度结果表达，也可以与论文中的创新点、问题与方法单元形成互补关系[11-15]。对于自动综述生成任务而言，这类信息至少可能带来两方面价值：其一，它能够更直接地暴露论文的核心价值点，减轻系统从长摘要中再次抽取关键信息的负担；其二，它有助于在跨文献比较时更快形成贡献维度和差异线索，从而改善综述的组织方式和论述重点。因此，围绕研究亮点信息能否提升自动综述质量展开实证研究，具有明确的学术意义和应用价值。

据此，本文围绕两个问题展开：第一，在摘要之外加入论文研究亮点信息，是否有助于提升自动综述生成质量；第二，这一作用在单智能体与多智能体架构下是否表现一致。为回答上述问题，本文在固定论文集场景下构建四组对照条件：单智能体无研究亮点、单智能体有研究亮点、多智能体无研究亮点和多智能体有研究亮点。对于“有研究亮点”条件，本文统一将作者提供的研究亮点条目作为附加输入；在多智能体条件下，该信息随任务输入提供给各阶段智能体。通过这一处理，本文将分析焦点集中在“研究亮点信息本身是否有助于综述生成”，而不是将篇幅分散到不同输入组织细节的筛选比较上。

本文的主要贡献如下：

1. 面向固定论文集自动综述生成任务，提出一种研究亮点信息增强的研究设定，将摘要之外的高密度贡献线索显式纳入生成输入。
2. 在单智能体与多智能体两类架构下构造四组可直接比较的实验条件，为分析输入信息与生成架构的关系提供统一框架。
3. 构建以 `GLM / Kimi / Qwen` 三种评价器为核心的多模型绝对评分方案，从覆盖、综合、结构、表达与事实依据等维度分析生成质量。
4. 为情报学领域围绕大模型开展自动综述、学术知识组织与科研辅助研究提供一套可复用的实验思路与写作范式。

本文其余部分安排如下：第 2 节回顾相关研究与研究背景；第 3 节介绍研究框架与方法；第 4 节说明实验设计；第 5 节给出实验结果与分析；第 6 节讨论研究启示与局限；第 7 节总结全文并展望后续工作。

## 2 相关研究与研究背景

自动综述生成既关系到学术文本生成能力，也关系到学术知识组织的可操作形式。围绕本文的研究问题，第二章不再泛泛回顾大模型写作或多智能体系统，而是聚焦三个层面：其一，自动综述生成这一任务本身如何从科学摘要走向相对独立的问题域；其二，摘要与研究亮点这类论文信息单元各自适合支撑什么样的跨文献综合；其三，多阶段组织框架为什么更可能释放高密度贡献线索的价值。

### 2.1 自动综述生成任务演进

自动综述生成的技术起点，与科学文本摘要和引文语境建模密切相关。早期研究主要围绕如何压缩单篇论文或利用引用信息重构论文要点展开，例如 Qazvinian 等利用 citation summary network 生成科学论文摘要[16]，Cohan 等进一步结合 citation context 与篇章结构提升科学文章摘要质量[17]。这一路线的共同特点是先解决“如何从科学论文中提取核心内容”，并逐步从单篇压缩走向结构化内容组织，为后续跨文献综合奠定基础。

随着任务目标从单篇摘要扩展到文献集合级组织，automatic literature review generation 开始形成相对独立的问题域。Kasanishi 等提出 SciReviewGen 数据集并系统化定义自动文献综述生成任务[1]，说明该方向已经不再只是科学摘要任务的附属变体，而开始拥有专门的数据资源和评价场景。进入大模型阶段后，自动综述进一步呈现出显式的流程化特征。Shao 等提出的 STORM 将检索研究、多视角提问与大纲生成前置到长文写作流程中[2]，Wang 等提出的 AutoSurvey 则通过检索、提纲生成、分节写作与整合迭代自动完成综述写作[3]。Gao 等面向 Wikipedia-style survey generation 的评测研究以及 Bao 等关于 quality-aware survey generation 的工作进一步表明，自动综述已经开始同时关注“能否生成”与“如何评价生成质量”两个问题[5-6]。

从图情语境看，生成式自动文摘研究也已积累出较为清晰的发展脉络。赵洪对生成式自动文摘深度学习方法的综述表明，学术文本压缩、信息抽取与自然语言生成正在持续融合[4]。不过，现有自动综述与长文本生成研究的主要关注点，仍然集中在检索、规划、写作与整合等流程组织上；相较之下，对于“哪些输入信息更适合作为跨文献综合的高密度线索”，相关讨论还不充分。本文由此把问题进一步收束到输入信息层。

### 2.2 摘要与研究亮点信息单元

摘要之所以长期成为自动综述生成的默认输入，一方面是因为其结构相对稳定、可获取性强，另一方面也因为它通常覆盖研究目标、方法与主要结果，能够为系统提供论文级压缩表示。然而，摘要服务的首先是单篇论文的整体概述，而不一定是跨文献比较所需的高密度贡献表达。对自动综述而言，输入信息不仅要帮助模型“知道一篇论文写了什么”，还要帮助模型“看清多篇论文之间最值得比较的差异与联系”。

已有研究显示，标题与摘要虽然信息密度较高，但并不天然足以支撑完整的跨文献综合。Kontoulis 等指出，仅依赖标题与摘要进行关键短语抽取时，经常会遗漏论文中的重要方面[8]；Syed 等关于 citance-contextualized summarization 的研究也表明，面向 abstract 的论文压缩表示并不天然适合表达论文与外部引用语境之间的对应关系[9]。这意味着，在综述生成场景中，摘要更像是面向单篇论文的压缩入口，而不是直接面向跨文献贡献对齐的最优信息单元。

因此，越来越多研究开始转向 contribution-oriented representation。Hayashi 等提出将科学论文摘要拆分为 contribution 与 context 两类表示，以更清晰地暴露新发现与既有背景[10]。在中文图情语境中，温浩对科技文摘创新点语义识别与分类的研究表明，摘要中的创新贡献可以被进一步显式识别[13]；周海晨等则直接将学术创新贡献作为全文本中的识别对象[14]；程齐凯等关于问题与方法抽取的研究进一步说明，学术文本中的高价值功能单元可以被自动定位[15]。进一步地，围绕研究方法实体和研究方法句的抽取研究也表明，全文中的高价值功能单元可以被稳定识别并重组，用于支撑更细粒度的知识组织[18-19]。这些工作共同说明，相较于统一的论文摘要，围绕创新点、贡献点和问题方法单元建立更加细粒度的表示，更有利于后续的知识组织与跨文献综合。

研究亮点信息则进一步把这一思路推进到作者原始提供的结果导向表达。Cagliero 和 La Quatra 指出，highlights 通常由作者以短句列表方式概括论文的主要发现，其目标与摘要并不完全相同，更强调结果导向与快速把握[11]；后续基于 Transformer 的 highlights extraction 研究也说明，研究亮点已经形成相对稳定的方法积累[12]。换言之，现有研究要么关注高价值贡献单元的自动抽取或自动生成，要么关注自动综述系统的整体流程设计，较少直接检验作者原始提供的 research highlights 能否作为自动综述生成的有效辅助输入。本文正是在这一空缺上展开实证分析。

### 2.3 多阶段写作框架的启发

长文本学术写作的另一条重要发展线索，是生成过程从单次生成转向显式的分阶段组织。无论是 STORM 对前写作研究与大纲规划的强调[2]，还是 AutoSurvey 对检索、提纲、分节写作与整合流程的拆解[3]，抑或 Select, Read, and Write 与 SurveyGen-I 对 related work generation 和 survey generation 中间表示的强调[20-21]，都说明长文本质量并不只由最终写作模型决定，而与中间步骤中的信息筛选、结构规划和局部整合密切相关。对于自动综述生成而言，这种组织方式的重要性在于，它为不同类型的信息提供了分阶段被消费和校验的机会。

与本文问题最接近的是 Liu 等提出的 Select, Read, and Write 框架。该研究将 related work generation 明确拆解为选择、阅读和写作等协同环节，并强调全文阅读、跨论文关系建模与中间表示在结果质量中的作用[20]。SurveyGen-I 进一步说明，计划演化和记忆机制有助于维持长篇综述中的跨节一致性与引用覆盖[21]。这为本文提供了直接启发：研究亮点信息这类高密度贡献线索，未必会在单次生成中自动转化为更优综述，但在多阶段组织框架中，它更有可能被逐步用于比较组织、章节写作和研究空白提炼。因此，本文引入多智能体并不是为了把多智能体本身作为唯一研究对象，而是为了检验研究亮点信息是否更容易在分阶段组织框架中释放价值。

## 3 研究框架与方法

### 3.1 总体研究框架

本文研究的任务是固定论文集场景下的自动综述生成。给定某一主题下的论文集合，系统需要生成一篇围绕共同主题展开的中文综述文本。生成结果不仅要覆盖主要研究方向与代表性工作，还应尽可能完成跨文献比较、研究空白提炼与结构化表达。与 SciReviewGen、Select, Read, and Write 以及 SurveyGen-I 所代表的相关工作相比，本文不再扩展任务边界，而是把研究焦点压缩到“输入信息增强是否有效”这一更清晰的问题上[1,20-21]。

围绕这一任务，本文从“生成架构”和“输入信息”两个维度构建总体研究框架。在生成架构维度上，本文考察单智能体与多智能体两类生成方式；在输入信息维度上，本文区分“仅使用摘要等常规信息”和“在摘要之外补充研究亮点信息”两类知识供给方式。研究亮点信息被视为相对于摘要更为凝练的贡献表达，在本文中作为独立的信息增强源参与综述生成；对于多智能体框架，该信息还会沿阶段化工作流持续参与后续任务组织与文本生成。这一设定既吸收了多阶段综述生成系统对流程组织的强调[2-3,20-21]，也延续了 contribution-oriented representation 与 research highlights 的信息增强思路[10-12]。

因此，本文并非单纯比较不同提示词配置，而是试图从宏观上考察：当生成架构的组织方式发生变化时，研究亮点信息这一高密度输入能否以不同机制影响综述的结构组织、比较展开与贡献概括。如图 1 所示，固定论文集首先被组织为常规信息与研究亮点信息两类输入，其中前者构成共享基础知识源，后者作为增强信号进入单智能体与多智能体两类生成架构，并最终共同作用于中文综述输出。

![图 1 研究亮点信息增强自动综述生成的总体研究框架](图1.png)

图 1 研究亮点信息增强自动综述生成的总体研究框架

### 3.2 多智能体协作与生成工作流

本文采用的多智能体自动综述生成框架，按照综述写作的认知过程拆分为六个相互衔接的阶段。该设计吸收了 STORM、AutoSurvey、Select, Read, and Write 与 SurveyGen-I 等工作在规划、检索、比较、写作和整合方面的流程思想，但在本文中被重新收束为服务固定论文集综述生成的最小可比结构[2-3,20-21]：

1. 规划阶段：基于主题论文集合规划综述结构，给出章节划分、覆盖范围与叙述主线。
2. 比较阶段：围绕各章节组织跨文献比较维度、论断种子与证据线索。
3. 章节写作阶段：按章节生成正文草稿，并形成章节级论断与证据对应关系。
4. 首尾统筹阶段：生成题目、引言和结论，建立正文前后的整体呼应关系。
5. 表达编辑阶段：统一全文表达层，提升文风、连贯性与格式一致性。
6. 审校阶段：对最终稿进行结构化审查，输出问题报告与质量统计信息。

与一次性生成整篇综述的方式相比，这一工作流将长文本生成拆解为“先规划、再比较、后写作、再统筹、再编辑、再审校”的阶段化协作过程，使章节结构、比较关系和表达修订能够在不同环节中逐步收敛。各阶段不仅接收论文集合本身，还会继承前一阶段形成的中间结果，从而构成可追踪、可协调的生成链路。

这一框架的关键价值在于：它为多文献比较、研究空白提炼和篇章一致性维护提供了专门的任务位置，也为后续引入研究亮点信息提供了可持续消费的机制载体。如图 2 所示，摘要与基础元数据沿主流程持续支撑六阶段协作，研究亮点信息则作为可选增强线索在规划、比较、写作、统筹、编辑与审校环节中被持续传递和消费。

![图 2 多智能体协作生成工作流与研究亮点信息注入路径](图2.png)

图 2 多智能体协作生成工作流与研究亮点信息注入路径

### 3.3 研究亮点信息的增强注入策略

本文输入的论文记录至少包含题名、摘要、作者研究亮点与基础元数据等信息。其中，摘要等常规信息构成所有条件下共享的基础知识源；研究亮点信息则作为额外增强信号，在相应条件下与常规信息共同进入生成流程。之所以不再对研究亮点进行规则重写或二次标注，是因为现有研究已经证明 highlights、本体化创新点和问题方法单元在信息密度上具有明显区别，本文需要优先检验原始 research highlights 这一现成字段本身的实验价值[11-15,18-19]。

在具体处理上，本文直接保留作者提供的原始研究亮点条目，不再额外进行结构化重写、标签抽取或规则重组。这样做的目的，是让研究亮点以相对独立的信息源进入方法框架，并保留其对论文核心贡献、方法特点与实验发现的高密度压缩特征。

在多智能体工作流中，研究亮点信息并不是附着在输入端的一次性补丁，而是贯穿于多个阶段的增强线索：在规划阶段，它有助于识别主题脉络和章节焦点；在比较阶段，它为不同论文之间的可比维度、优势差异和代表性贡献提供浓缩线索；在章节写作与首尾统筹阶段，它能够强化对关键贡献、技术脉络和研究空白的概括；在表达编辑与审校阶段，它又可以被用于检查关键贡献是否遗漏、概括是否偏移以及全文表述是否保持一致。

因此，本文所强调的“研究亮点信息增强”并非简单增加一列输入字段，而是将研究亮点作为高密度贡献线索嵌入到多阶段协作机制之中，使其在规划、比较、写作和审校等不同环节中被逐步消费、传递和整合，这也与图 2 中所示的跨阶段注入路径保持一致。

## 4 实验设计

### 4.1 实验数据与样本来源

本文的实验数据选取自“自然语言处理关键任务与方法研究”主题下的 `50` 篇论文。样本均来自 Elsevier 平台，且记录中包含题名、摘要、作者提供的 `Research Highlights` 以及基础元数据。之所以采用这一样本集合，一方面是为了保证研究亮点字段在样本层面的可得性和表达口径相对一致，另一方面也是为了在不额外引入自动抽取误差的前提下，直接检验作者原始研究亮点能否作为自动综述生成的有效增强输入。这一处理也与现有 highlights extraction 研究所强调的“作者原始 highlights 具备独立信息价值”的认识保持一致[11-12]。

在本文设定中，摘要等常规信息构成所有条件共享的基础知识源，而 `Research Highlights` 仅在“有研究亮点”条件下被额外提供。这样做的目标，是把实验解释权集中在“是否补充高密度贡献线索”这一核心问题上，而非转移到研究亮点的自动抽取策略或人工重写策略上。对于未显式提供研究亮点的论文，后续研究可先基于摘要或全文自动生成候选研究亮点，再将其接入本文框架，以检验机器生成研究亮点的增强效应。

在此基础上，本文已完成 `3` 个生成模型、`4` 个实验条件和每条件 `3` 次重复的正式实验矩阵，共得到 `36` 篇候选综述。后续结果分析全部基于该批正式产物展开，不再使用占位数据或过渡性模板。

### 4.2 实验矩阵与可比性控制

为识别生成架构与输入信息两类因素的作用，本文设置单智能体与多智能体两类生成架构，并在每类架构下分别设置“无研究亮点”和“有研究亮点”两种输入条件，形成 `SA-A / SA-H / MA-A / MA-H` 四组实验条件。单智能体条件通过一次性调用大模型生成完整综述；多智能体条件采用第 3 节所述的阶段化协作链路，使研究亮点信息能够在规划、比较、写作与审校等环节中持续参与。

正式实验矩阵在四组条件之外，还引入 `GLM / Kimi / Qwen` 三类模型作为生成器，从而构成跨模型、跨架构、跨输入条件的对照体系。各条件之间尽量保持以下一致：使用同一论文集合、同一主题表述、相近的章节模板、统一的输出长度约束，以及一致的基础元数据供给方式；在“有研究亮点”条件下，单智能体与多智能体均使用同一来源的作者原始研究亮点条目。通过这种控制方式，本文将比较重点限定在“输入信息差异”和“生成组织差异”两类因素上，而不再引入额外的评价层混杂变量[2-3,20-21]。从结果统计口径看，每个条件包含 `3` 个生成模型和 `3` 次重复，共形成 `9` 篇候选综述；再结合 `GLM / Kimi / Qwen` 三个评价器，各条件最终对应 `27` 条绝对评分记录。

表 1 给出了本文的正式实验矩阵。

表 1 正式实验矩阵

| 条件 | 架构 | 输入信息 | 生成模型 | 重复次数 |
|---|---|---|---|---:|
| SA-A | 单智能体 | 摘要与基础元数据 | GLM / Kimi / Qwen | 3 |
| SA-H | 单智能体 | 摘要、基础元数据与研究亮点 | GLM / Kimi / Qwen | 3 |
| MA-A | 多智能体 | 摘要与基础元数据 | GLM / Kimi / Qwen | 3 |
| MA-H | 多智能体 | 摘要、基础元数据与研究亮点 | GLM / Kimi / Qwen | 3 |

### 4.3 多模型评价器绝对评分设计

结合当前实验完成度，本文将多模型评价器绝对评分作为唯一正式评价层。该设计参考了 open-ended 任务中的 LLM-as-a-Judge 研究与长文本生成评测研究：一方面，MT-Bench 与 G-Eval 证明强评价器模型可以在开放式文本质量判断中形成较高的人类对齐度[22-23]；另一方面，后续研究也指出评价器存在泛化性、偏置敏感性和准则设定依赖等问题，因此需要谨慎限制评分维度，并尽量避免单一评价器主导最终结论[24-28]。针对长篇综述这一任务，本文还参考了 `ICC` 报告规范以及 LLM-as-a-Judge 综述和评分推断研究，以便在主评价完成后保持后续统计扩展的一致性[29-31]。

基于上述考虑，本文采用 `GLM / Kimi / Qwen` 三个模型分别对每篇候选综述进行一次绝对评分，并统一使用 `1-10` 分制。评分维度固定为六项：关键信息覆盖度、核心贡献识别准确性、跨文献综合与比较深度、结构逻辑与篇章连贯性、学术表达规范性和事实依据充分性。表 2 给出了本文采用的评分维度定义。

表 2 多模型评价器绝对评分维度定义

| 维度 | 核心含义 | 评分关注点 | 典型失分表现 |
|---|---|---|---|
| 关键信息覆盖度 | 是否覆盖主题下主要研究方向与代表性工作 | 是否遗漏关键类别、代表性论文与主要技术脉络 | 只罗列局部论文或忽略重要方向 |
| 核心贡献识别准确性 | 是否准确概括各论文的主要贡献与差异 | 是否把背景叙述误当作贡献，是否存在贡献混淆 | 贡献错配、贡献泛化过度 |
| 跨文献综合与比较深度 | 是否形成跨论文比较而非逐篇罗列 | 是否能概括共性、差异、演进关系与研究空白 | 只有串行摘要，缺少比较句 |
| 结构逻辑与篇章连贯性 | 是否具备清晰章节组织与上下文衔接 | 是否存在结构跳跃、段落失衡或论述断裂 | 章节失衡、过渡生硬 |
| 学术表达规范性 | 是否符合综述写作风格与学术语言要求 | 是否表述准确、克制、规范且避免口语化 | 口语化、主观化或模板化表达 |
| 事实依据充分性 | 论述是否与输入论文内容保持一致 | 是否存在过度概括、事实漂移或支撑不足 | 超出原文信息、结论漂移 |

正式结果部分报告条件级均值、标准差、`95%` 置信区间和关键成对比较。考虑到当前正式实验仅覆盖多模型绝对评分，本稿不引入引用审计与专家角色模拟评价作为正文主结果层；相关结果如需补充，将在后续版本中作为独立补充证据呈现，而不纳入当前主线统计结果。

## 5 实验结果与分析

### 5.1 条件级总体结果

本节报告四组条件在 `GLM / Kimi / Qwen` 三类评价器上的绝对评分结果，并从条件级总体均值和分维度均值两个层面比较研究亮点信息与生成架构的影响。每个条件包含 `27` 条评分记录，对应 `3` 个生成模型、`3` 次重复和 `3` 个评价器的组合。

表 3 四组条件的多模型评价器绝对评分结果

| 条件 | n | 覆盖度 | 贡献识别 | 跨文献综合 | 结构连贯 | 学术表达 | 事实依据 | 总体均值 | 95% CI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| SA-A | 27 | 9.15 | 7.52 | 7.96 | 8.74 | 8.74 | 7.11 | 8.20 | [7.88, 8.53] |
| SA-H | 27 | 8.93 | 7.89 | 8.30 | 9.11 | 9.04 | 7.22 | 8.41 | [8.10, 8.73] |
| MA-A | 27 | 8.67 | 8.19 | 7.96 | 8.96 | 8.96 | 7.63 | 8.40 | [8.05, 8.74] |
| MA-H | 27 | 8.52 | 8.07 | 8.00 | 8.93 | 8.89 | 7.52 | 8.32 | [7.99, 8.65] |

从总体结果看，四组条件的总体均值均落在 `8.20-8.41` 区间，说明无论是单智能体还是多智能体、是否引入研究亮点，生成结果整体都已达到较高可用水平。其中，`SA-H` 的总体均值最高（`8.41`），`MA-A` 紧随其后（`8.40`），`MA-H` 和 `SA-A` 分别为 `8.32` 与 `8.20`。但四组条件的 `95%` 置信区间高度重叠，表明当前样本下条件间总体差异有限，尚不足以支持稳定的显著优势判断。

从分维度看，结构连贯性和学术表达规范性是四组条件的共同强项，得分基本稳定在 `8.74-9.11` 区间；事实依据充分性则是相对薄弱维度，仅为 `7.11-7.63`。这说明当前系统更容易生成结构完整、语言规范的综述文本，但在将论断稳定锚定到输入文献事实上仍存在改进空间。研究亮点输入也未表现出一致的总体增益：在单智能体条件下，`SA-H` 相对 `SA-A` 有 `0.21` 分的正向差值，而在多智能体条件下，`MA-H` 反而较 `MA-A` 低 `0.07` 分。

### 5.2 分维度结果与生成架构差异分析

在总体结果之外，本文还围绕关键条件对展开比较，以识别研究亮点信息究竟主要影响哪些类型的综述能力，并分析生成架构是否在不同输入条件下形成稳定差异。考虑到本文当前只保留绝对评分主线，分维度结果的解释直接围绕六个评分维度展开，而不再引入额外补充证据层。

表 4 关键成对比较结果

| 条件对 | 比较重点 | Mean(A) | Mean(B) | 差值 | 统计量 | p 值 | 效应量 |
|---|---|---:|---:|---:|---:|---:|---:|
| MA-H vs MA-A | 研究亮点在多智能体中的增益 | 8.3210 | 8.3951 | -0.0741 | 347.50（MWU） | 0.7741 | 0.0466 |
| SA-H vs SA-A | 研究亮点在单智能体中的增益 | 8.4136 | 8.2037 | 0.2099 | 0.9586（Welch t） | 0.3422 | 0.2609 |
| MA-H vs SA-H | 架构差异在有研究亮点条件下的表现 | 8.3210 | 8.4136 | -0.0926 | -0.4206（Welch t） | 0.6758 | -0.1145 |
| MA-A vs SA-A | 架构差异在无研究亮点条件下的表现 | 8.3951 | 8.2037 | 0.1914 | 430.00（MWU） | 0.2589 | -0.1797 |

表 4 显示，四个关键成对比较的 `p` 值均高于 `0.25`，且效应量整体偏小，说明当前样本下无论是研究亮点增强还是多智能体协作，都未表现出稳定的显著优势。相对而言，`SA-H vs SA-A` 呈现出最明显的正向趋势，均值提升 `0.2099`，效应量为 `0.2609`，提示研究亮点输入在单智能体场景下可能更容易改善贡献识别与跨文献综合表达；但该趋势仍未达到显著水平。相比之下，`MA-H vs MA-A` 的差值接近零且方向为负，表明研究亮点增强在多智能体链路中并未自动转化为总体质量提升。

从架构差异看，`MA-H vs SA-H` 和 `MA-A vs SA-A` 的均值差分别为 `-0.0926` 和 `0.1914`，同样未形成显著差异。这意味着在当前实验规模下，多智能体协作更多体现为一种可行的组织方式，而非稳定优于单智能体的强结论。进一步地，三类评价器之间的 `ICC(2,1)` 仅为 `0.1589`，说明评价器一致性较弱；judge 稳定性方面，`Kimi` 的平均标准差为 `0.5122`，低于 `GLM` 的 `0.7614` 和 `Qwen` 的 `0.8017`。因此，本节更适合把各条件之间的差异解释为趋势性证据，而不宜将小幅分差直接上升为确定性结论。

### 5.3 典型案例与边界分析

本节通过正反两类真实案例，补充展示研究亮点信息在局部样本中的作用路径，并讨论其边界条件。案例分析不用于替代条件级统计，而是用于解释为什么“研究亮点增强”有时能够提升贡献表达，有时又会造成主题漂移或覆盖收窄。

表 5 代表性案例分析

| 条件 | 生成模型 | 原始研究亮点 | 代表性综述段落 | 说明 |
|---|---|---|---|---|
| SA-H（对照 `SA-A`，同为 `glm/run03`） | GLM | `Uysal`：选择合适预处理任务可显著提升分类准确率。<br>`Rehman`：新特征排序指标在 `60%+` 实验中优于已有方法。<br>`Yang`：`CGA2TC` 通过监督图对比学习与自适应增强获得更鲁棒的文本表示。 | “文本分类是 NLP 的基础任务……`Uysal` 讨论预处理组合，`Rehman` 给出归一化差异度量，`Yang` 将图神经网络与对比学习结合到文本分类任务中。” | 该版本把高密度亮点信号转写为“任务-方法-贡献”链条，使综述重新对齐文本分类、情感分析、主题建模等主题主线。相较同轮 `SA-A`，其跨 judge 总均值由 `7.2778` 升至 `8.7778`，贡献识别由 `5.6667` 升至 `8.6667`，事实依据由 `5.3333` 升至 `8.0000`。 |
| MA-H（对照 `MA-A`，同为 `deepseek/run02`） | DeepSeek | `Werle`：竞争对手识别需要整合多类数据源。<br>`Liu`：面向老年用户的健康谣言检测透明 AI 模型。<br>`Valle-Cruz`：AI 可用于理解公共预算配置动态。 | “战略管理中的竞争对手识别盲区……健康谣言检测……公共预算分配……” | 多阶段链路放大了应用导向亮点信号，使研究空白与未来方向偏离“NLP关键任务与方法研究”主线。相较同轮 `MA-A`，其跨 judge 总均值由 `8.6667` 降至 `7.6667`，覆盖度由 `8.6667` 降至 `6.3333`，事实依据由 `9.0000` 降至 `6.6667`。 |

这两组案例表明，研究亮点信息的作用并非单向度的“必然增益”。当亮点条目能够围绕方法贡献、性能差异和任务演进为生成模型提供压缩但仍然聚焦的线索时，它有助于提高贡献识别与 groundedness；但当亮点条目本身带有较强的应用场景导向，且在多阶段链路中被持续放大时，也可能把综述引向主题外扩展，进而削弱覆盖度与事实依据。因而，研究亮点增强的有效性还取决于输入信号与主题主线的一致程度，以及生成架构对该信号的调节方式。

## 6 讨论

待正式结果回填后，本文将围绕三个问题展开讨论。第一，研究亮点信息的增益是否主要体现在贡献识别与跨文献综合等分析导向维度，而不是所有维度同步提升。现有 contribution-oriented representation 与 highlights 研究对此提供了明确启发[10-15,18-19]。第二，多智能体框架的价值是否主要体现为结构组织与比较展开能力，而非在所有条件下都稳定优于单智能体；这需要结合多阶段相关工作对流程组织的强调来解释[20-21]。第三，在仅采用多模型绝对评分的前提下，如何控制评价器偏置并避免把模型间风格偏好误解释为真实质量差异，也是结果解读必须面对的问题[22-28,30-31]。

本文当前可以明确指出的边界至少包括以下三点。其一，实验样本来自 Elsevier 且均显式提供作者研究亮点，因此当前结论主要适用于研究亮点字段可直接获得的论文集合。其二，本文正式评价层仅保留多模型绝对评分，尚未将引文审计、人工专家评阅或专家角色模拟评价纳入正文主结果，因此当前结论更适合被理解为“基于多评价器文本质量判断的初步证据”，而不是完整证据链。其三，LLM-as-a-Judge 相关研究已经指出评分会受到判别策略、偏置控制和准则设定方式影响[24-26,30-31]，因此本文在解释条件差异时需要重点关注差异是否在多评价器下同时出现，而不能依赖单一 judge 的个别输出。

## 7 结论与展望

本文围绕“研究亮点信息是否有助于自动综述生成质量提升，以及这种作用在不同生成架构下是否表现一致”这一问题，构建了研究亮点信息增强的对照实验框架，并明确了样本来源、实验矩阵、多模型绝对评分设计与结果呈现方式。相较于此前包含多层补充评价的写法，本文进一步将正式实验结构收束为当前能够稳定完成的主评价闭环，以支持后续在 `GLM / Kimi / Qwen` 三类模型上完成统一口径的正式比较。

后续工作将沿三个方向推进：一是完成正式实验矩阵并回填条件级统计结果、关键成对比较与案例分析；二是在主评价跑通后，再逐步补入引文审计、人工专家评阅或专家角色模拟评价等补充证据，形成更完整的结果解释链；三是面向未显式提供研究亮点的论文，尝试基于摘要或全文自动生成候选研究亮点，再将其接入当前自动综述生成框架，以检验机器生成研究亮点在更广泛论文集合上的适用性。

## 参考文献

[1] KASANISHI T, ISONUMA M, MORI J, et al. SciReviewGen: a large-scale dataset for automatic literature review generation[C]//Findings of the Association for Computational Linguistics: ACL 2023. Toronto: Association for Computational Linguistics, 2023: 6695-6715.

[2] SHAO Y, JIANG Y, KANELL T, et al. Assisting in writing Wikipedia-like articles from scratch with large language models[C]//Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers). Mexico City: Association for Computational Linguistics, 2024: 6252-6278.

[3] WANG Y, GUO Q, YAO W, et al. AutoSurvey: large language models can automatically write surveys[C]//Advances in Neural Information Processing Systems 37. Vancouver: Neural Information Processing Systems Foundation, 2024: 115119-115145.

[4] 赵洪. 生成式自动文摘的深度学习方法综述[J]. 情报学报, 2020, 39(3): 330-344.

[5] GAO F, JIANG H, YANG R, et al. Evaluating large language models on Wikipedia-style survey generation[C]//Findings of the Association for Computational Linguistics: ACL 2024. Bangkok: Association for Computational Linguistics, 2024: 5405-5418.

[6] BAO T, NAYEEM M T, RAFIEI D, et al. SurveyGen: quality-aware scientific survey generation with large language models[C]//Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing. Suzhou: Association for Computational Linguistics, 2025: 2712-2736.

[7] CHAMORRO-PADIAL J, RODRÍGUEZ-SÁNCHEZ R. The relevance of title, abstract, and keywords for scientific paper quality and potential impact[J]. Multimedia Tools and Applications, 2023, 82(15): 23075-23090.

[8] KONTOULIS C G, PAPAGIANNOPOULOU E, TSOUMAKAS G. Keyphrase extraction from scientific articles via extractive summarization[C]//Proceedings of the Second Workshop on Scholarly Document Processing. Online: Association for Computational Linguistics, 2021: 49-55.

[9] SYED S, HAKIMI A D, AL-KHATIB K, et al. Citance-contextualized summarization of scientific papers[C]//Findings of the Association for Computational Linguistics: EMNLP 2023. Singapore: Association for Computational Linguistics, 2023: 8551-8568.

[10] HAYASHI H, KRYSCINSKI W, MCCANN B, et al. What's new? Summarizing contributions in scientific literature[C]//Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics. Dubrovnik: Association for Computational Linguistics, 2023: 1019-1031.

[11] CAGLIERO L, LA QUATRA M. Extracting highlights of scientific articles: a supervised summarization approach[J]. Expert Systems with Applications, 2020, 160: 113659.

[12] LA QUATRA M, CAGLIERO L, BARALIS E. Transformer-based highlights extraction from scientific papers[J]. Knowledge-Based Systems, 2022, 252: 109382.

[13] 温浩. 科技文摘创新点语义识别与分类方法研究[J]. 情报学报, 2019, 38(3): 249-256.

[14] 周海晨, 郑德俊, 郦天宇. 学术全文本的学术创新贡献识别探索[J]. 情报学报, 2020, 39(8): 845-851.

[15] 程齐凯, 李鹏程, 张国标, 等. 学术文本词汇功能识别——基于标题生成策略和注意力机制的问题方法抽取[J]. 情报学报, 2021, 40(1): 43-52.

[16] QAZVINIAN V, RADEV D R. Scientific paper summarization using citation summary networks[C]//Proceedings of the 22nd International Conference on Computational Linguistics. Manchester: Coling 2008 Organizing Committee, 2008: 689-696.

[17] COHAN A, GOHARIAN N. Scientific article summarization using citation-context and article's discourse structure[C]//Proceedings of the 2015 Conference on Empirical Methods in Natural Language Processing. Lisbon: Association for Computational Linguistics, 2015: 390-400.

[18] 章成志, 张颖怡. 基于学术论文全文的研究方法实体自动识别研究[J]. 情报学报, 2020, 39(6): 589-600.

[19] 张颖怡, 章成志. 基于学术论文全文的研究方法句自动抽取研究[J]. 情报学报, 2020, 39(6): 640-650.

[20] LIU X, SONG R, WANG X, et al. Select, read, and write: a multi-agent framework of full-text-based related work generation[C]//Findings of the Association for Computational Linguistics: ACL 2025. Vienna: Association for Computational Linguistics, 2025: 7009-7028.

[21] CHEN J, YANG Z, SHEN Y, et al. SurveyGen-I: consistent scientific survey generation with evolving plans and memory-guided writing[C]//Proceedings of the 14th International Joint Conference on Natural Language Processing and the 4th Conference of the Asia-Pacific Chapter of the Association for Computational Linguistics. Mumbai: The Asian Federation of Natural Language Processing and the Association for Computational Linguistics, 2025: 3687-3714.

[22] ZHENG L, CHIANG W-L, SHENG Y, et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena[C]//Advances in Neural Information Processing Systems 36. New Orleans: Neural Information Processing Systems Foundation, 2023.

[23] LIU Y, ITER D, XU Y, et al. G-Eval: NLG evaluation using Gpt-4 with better human alignment[C]//Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing. Singapore: Association for Computational Linguistics, 2023: 2511-2522.

[24] HUANG H, BU X, ZHOU H, et al. An empirical study of LLM-as-a-Judge for LLM evaluation: fine-tuned judge model is not a general substitute for GPT-4[C]//Findings of the Association for Computational Linguistics: ACL 2025. Vienna: Association for Computational Linguistics, 2025: 5880-5895.

[25] CHEN L, LI B, ZHENG L, et al. What factors influence LLMs' judgments? A case study on question answering[C]//Proceedings of the 2024 Joint International Conference on Computational Linguistics, Language Resources and Evaluation. Torino: ELRA and ICCL, 2024: 17473-17485.

[26] PAN Q, ASHKTORAB Z, DESMOND M, et al. Human-Centered Design Recommendations for LLM-as-a-judge[C]//Proceedings of the 1st Human-Centered Large Language Modeling Workshop. TBD: ACL, 2024: 16-29.

[27] TAN H, GUO Z, SHI Z, et al. ProxyQA: an alternative framework for evaluating long-form text generation with large language models[C]//Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers). Bangkok: Association for Computational Linguistics, 2024: 6806-6827.

[28] STOLFO A. Groundedness in retrieval-augmented long-form generation: an empirical study[C]//Findings of the Association for Computational Linguistics: NAACL 2024. Mexico City: Association for Computational Linguistics, 2024: 1537-1552.

[29] KOO T K, LI M Y. A guideline of selecting and reporting intraclass correlation coefficients for reliability research[J]. Journal of Chiropractic Medicine, 2016, 15(2): 155-163.

[30] LI D, JIANG B, HUANG L, et al. From generation to judgment: opportunities and challenges of LLM-as-a-judge[C]//Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing. Suzhou: Association for Computational Linguistics, 2025: 2757-2791.

[31] WANG V, ZHANG M J Q, CHOI E. Improving LLM-as-a-Judge inference with the judgment distribution[C]//Findings of the Association for Computational Linguistics: EMNLP 2025. Suzhou: Association for Computational Linguistics, 2025: 23173-23199.

## 作者简介

[待补]

## 作者贡献声明

[待补]
