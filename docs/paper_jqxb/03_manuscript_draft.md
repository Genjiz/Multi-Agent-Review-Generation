# 多智能体驱动与研究亮点增强的综述自动生成研究

中图分类号：`[待补]`  
文献标识码：`[待补]`  
基金项目：`[待补]`  
作者信息：`[待补]`

英文题名：`A Study of Multi-Agent-Driven and Research Highlight-Enhanced Automatic Literature Review Generation`

## 摘要

文献综述自动生成（automatic literature review generation）是大模型在学术信息组织与知识服务场景中的重要应用方向。现有研究多依赖题名、摘要等常规文本信息生成综述，但这些信息未必能够稳定凸显论文的核心贡献、方法创新和关键发现。研究亮点信息通常由作者以条目化方式概括论文最重要的发现与价值，可能为综述自动生成提供更高密度的贡献线索。基于此，本文面向固定论文集场景，考察在摘要之外补充研究亮点信息后，会对综述自动生成质量的哪些维度产生影响，以及这一作用在单智能体与多智能体架构下有何差异。本文以“自然语言处理关键任务与方法研究”主题下的 `50` 篇 Elsevier 论文为样本，构造 `SA-A / SA-H / MA-A / MA-H` 四个实验组合；生成侧采用 `deepseek-reasoner / glm-5 / MiniMax-M2.7` 三类模型生成候选综述，评价侧以 `glm-5 / kimi-k2.5 / qwen3.5-plus` 三种评价器构成大模型多维评分体系，并结合全量模拟专家评价与典型案例分析，对不同实验组合的分维度变化、增益路径与风险边界进行复核。结果表明，四个实验组合的总体差异有限；研究亮点输入在单智能体实验组合中更容易改善贡献识别、跨文献综合和结构组织，但这类变化主要体现为分维度增益而非总体均值的稳定抬升；在多智能体实验组合中，其作用更依赖亮点与主题主线的一致性以及后续阶段的消歧与约束。全量模拟专家评价和案例分析进一步表明，文本整体质量与科研辅助可用性并不完全等价，研究亮点增强既可能帮助形成更清晰的贡献链条，也可能放大主题偏航风险。本文为综述自动生成中的输入信息设计与评价提供了一个可复用的实证分析框架，也为研究亮点信息的谨慎引入提供了经验依据。

关键词：综述自动生成；研究亮点；多智能体；学术文本生成；大模型；情报技术

## Abstract

Automatic literature review generation has become an important application of large language models in scholarly information organization and knowledge services. Existing approaches mainly rely on conventional textual inputs such as titles and abstracts, yet these sources do not always foreground a paper's core contributions, methodological novelties, or key findings. Research highlights, by contrast, usually provide concise author-written statements of the most important findings and contributions of a paper and may therefore serve as denser cues for literature review generation. This study investigates which quality dimensions of review generation are affected when research highlights are added beyond abstracts in a fixed paper-set scenario, and how such effects differ between single-agent and multi-agent settings. Using 50 Elsevier papers on key tasks and methods in natural language processing, we construct four experimental combinations (`SA-A / SA-H / MA-A / MA-H`). Candidate reviews are generated with `deepseek-reasoner`, `glm-5`, and `MiniMax-M2.7`, and then evaluated by `glm-5`, `kimi-k2.5`, and `qwen3.5-plus` under a multi-judge scoring framework, complemented by full-coverage simulated expert evaluation and case analysis. Results show only limited overall differences across the four combinations. Highlight input tends to improve contribution recognition, cross-paper synthesis, and structural organization in single-agent settings, but these changes appear more as dimension-specific gains than as stable overall score increases; in multi-agent settings, its effectiveness depends more strongly on the alignment between highlights and the topical backbone as well as on how later stages constrain and disambiguate the injected signals. Simulated expert evaluation further suggests that review-like writing quality and research-assistance usefulness are not fully equivalent. This study provides a reusable empirical framework for studying input design and evaluation in automatic literature review generation.

Keywords: automatic literature review generation; research highlights; multi-agent systems; scholarly text generation; large language models

## 1 引言

随着大模型在学术信息处理与知识服务场景中的持续渗透，综述自动生成逐渐成为情报学与自然语言处理交叉领域的重要研究问题。已有研究表明，该任务已经从科学文本摘要的延伸场景发展为具有独立数据集、流程设计与专门评测需求的问题域[1]；进入大模型阶段后，相关系统又持续向长篇、结构化和可迭代的综述写作框架演化[2-3]。面对快速增长的文献规模，研究者不仅需要更高效地识别主题演进和代表性工作，还需要在跨文献层面比较不同研究路径、提炼研究空白并形成结构化认识。因此，如何生成具有覆盖性、综合性和可读性的综述文本，已成为学术知识组织研究中的一个重要问题。

现有综述自动生成研究更关注检索、规划、写作和整合等流程组织，而在输入端多主要依赖标题、摘要、关键词或全文片段等常规信息，其中摘要尤为常见[7]。然而，摘要首先服务于单篇论文的整体概述，并不天然等同于跨文献综合所需的高密度贡献表达。已有研究指出，仅依赖标题与摘要容易遗漏论文的重要方面[8]；以摘要为核心的压缩表示也未必能够充分表达论文与外部引用语境之间的对应关系[9]；而将科学论文内容拆分为“贡献”和“背景”两类表示的研究，则进一步说明贡献概括与背景压缩并不是完全重合的语义任务[10]。相比之下，研究亮点信息通常由作者以条目化方式概括论文最重要的发现、创新或贡献[11-12]，在中文图情语境中也可与创新点识别、问题与方法抽取等高价值语义单元研究形成呼应[13-15]。因此，有必要单独考察：当综述自动生成系统在摘要之外接入研究亮点时，究竟会对贡献识别、跨文献综合和结构组织等关键维度产生何种影响。

围绕这一问题，本文聚焦两个研究问题：第一，在摘要之外加入作者提供的研究亮点信息，会对综述自动生成质量的哪些维度产生影响；第二，这一作用在单智能体与多智能体架构下有何差异。为此，本文在固定论文集场景下构建 `SA-A / SA-H / MA-A / MA-H` 四个实验组合，以“自然语言处理关键任务与方法研究”主题下的 `50` 篇 Elsevier 论文为样本，由 `deepseek-reasoner / glm-5 / MiniMax-M2.7` 生成候选综述，并以 `glm-5 / kimi-k2.5 / qwen3.5-plus` 评价器构成大模型多维评分体系，同时结合全量模拟专家评价与典型案例分析，对不同实验组合的分维度变化、增益路径与风险边界进行复核。当前结果表明，四个实验组合的总体差异有限；研究亮点输入在单智能体实验组合中更容易改善贡献识别、跨文献综合和结构组织，但这些变化主要体现为分维度增益而非总体均值的稳定抬升；在多智能体实验组合中，其作用更依赖亮点与主题主线的一致性以及后续阶段的消歧与约束。模拟专家评价进一步显示，“写得更像综述”与“更适合科研辅助使用”并不完全等价。

本文的主要贡献如下：

1. 面向固定论文集综述自动生成任务，提出一种研究亮点信息增强的研究设定，将摘要之外的高密度贡献线索显式纳入生成输入。
2. 在单智能体与多智能体两类架构下构造四个可直接比较的实验组合，为分析输入信息与生成架构的关系提供统一框架。
3. 构建“以大模型多维评分为主、全量模拟专家评价与典型案例分析为辅”的证据链，用于比较不同实验组合的增益路径与风险边界。
4. 为情报学语境下综述自动生成的输入信息设计与评价提供一个可复用的实证分析框架。

本文其余部分安排如下：第 2 节回顾相关研究与研究背景；第 3 节介绍研究框架与方法；第 4 节说明实验设计；第 5 节给出实验结果与分析；第 6 节讨论结果含义、研究边界与局限；第 7 节总结全文并展望后续工作。

## 2 相关研究与研究背景

围绕上述两个研究问题，本文从任务演进、输入信息单元和多阶段组织启发三个方面梳理相关研究，以说明研究亮点增强与生成架构比较的理论背景。具体而言，第一节关注综述自动生成如何从科学摘要和相关工作生成的延伸场景逐步发展为相对独立的问题域；第二节讨论摘要与研究亮点分别能够为跨文献综合提供何种信息支持；第三节则说明多阶段写作框架为何可能影响研究亮点这类高密度输入的作用方式与结果边界。

### 2.1 综述自动生成任务演进

综述自动生成的技术起点，与科学文本摘要和引文语境建模密切相关。早期研究主要围绕如何压缩单篇论文或利用引用信息重构论文要点展开，例如 Qazvinian 等利用引文摘要网络生成科学论文摘要[16]，Cohan 等进一步结合引文语境与篇章结构提升科学文章摘要质量[17]。这一路线的共同特点是先解决“如何从科学论文中提取核心内容”，并逐步从单篇压缩走向结构化内容组织，为后续跨文献综合奠定基础。

随着任务目标从单篇摘要扩展到文献集合级组织，文献综述自动生成开始形成相对独立的问题域。Kasanishi 等提出 SciReviewGen 数据集并系统化定义自动文献综述生成任务[1]，说明该方向已经不再只是科学摘要任务的附属变体，而开始拥有专门的数据资源和评价场景。进入大模型阶段后，综述自动生成进一步呈现出显式的流程化特征。Shao 等提出的 STORM 将检索研究、多视角提问与大纲生成前置到长文写作流程中[2]，Wang 等提出的 AutoSurvey 则通过检索、提纲生成、分节写作与整合迭代自动完成综述写作[3]。Gao 等面向类维基风格综述生成的评测研究以及 Bao 等关于质量感知综述生成的工作进一步表明，综述自动生成已经开始同时关注“能否生成”与“如何评价生成质量”两个问题[5-6]。

从图情语境看，生成式自动文摘研究也已积累出较为清晰的发展脉络。赵洪对生成式自动文摘深度学习方法的综述表明，学术文本压缩、信息抽取与自然语言生成正在持续融合[4]。不过，现有综述自动生成与长文本生成研究的主要关注点，仍然集中在检索、规划、写作与整合等流程组织上；相较之下，对于“哪些输入信息更适合作为跨文献综合的高密度线索”，相关讨论还不充分。本文由此把问题进一步收束到输入信息层。

### 2.2 摘要与研究亮点信息单元

摘要之所以长期成为综述自动生成的默认输入，一方面是因为其结构相对稳定、可获取性强，另一方面也因为它通常覆盖研究目标、方法与主要结果，能够为系统提供论文级压缩表示。然而，摘要服务的首先是单篇论文的整体概述，而不一定是跨文献比较所需的高密度贡献表达。对综述自动生成而言，输入信息不仅要帮助模型“知道一篇论文写了什么”，还要帮助模型“看清多篇论文之间最值得比较的差异与联系”。

已有研究显示，标题与摘要虽然信息密度较高，但并不天然足以支撑完整的跨文献综合。Kontoulis 等指出，仅依赖标题与摘要进行关键短语抽取时，经常会遗漏论文中的重要方面[8]；Syed 等关于引文语境化摘要的研究也表明，面向摘要的论文压缩表示并不天然适合表达论文与外部引用语境之间的对应关系[9]。这意味着，在综述生成场景中，摘要更像是面向单篇论文的压缩入口，而不是直接面向跨文献贡献对齐的最优信息单元。

因此，越来越多研究开始转向面向贡献的表示。Hayashi 等提出将科学论文摘要拆分为“贡献”和“背景”两类表示，以更清晰地暴露新发现与既有背景[10]。在中文图情语境中，温浩对科技文摘创新点语义识别与分类的研究表明，摘要中的创新贡献可以被进一步显式识别[13]；周海晨等则直接将学术创新贡献作为全文本中的识别对象[14]；程齐凯等关于问题与方法抽取的研究进一步说明，学术文本中的高价值功能单元可以被自动定位[15]。进一步地，围绕研究方法实体和研究方法句的抽取研究也表明，全文中的高价值功能单元可以被稳定识别并重组，用于支撑更细粒度的知识组织[18-19]。这些工作共同说明，相较于统一的论文摘要，围绕创新点、贡献点和问题方法单元建立更加细粒度的表示，更有利于后续的知识组织与跨文献综合。

研究亮点信息则进一步把这一思路推进到作者原始提供的结果导向表达。Cagliero 和 La Quatra 指出，研究亮点通常由作者以短句列表方式概括论文的主要发现，其目标与摘要并不完全相同，更强调结果导向与快速把握[11]；后续基于 Transformer 的研究亮点抽取研究也说明，研究亮点已经形成相对稳定的方法积累[12]。换言之，现有研究要么关注高价值贡献单元的自动抽取或自动生成，要么关注综述自动生成系统的整体流程设计，较少直接检验作者原始提供的研究亮点能否作为综述自动生成的有效辅助输入。本文正是在这一空缺上展开实证分析。

### 2.3 多阶段写作框架的启发

长文本学术写作的另一条重要发展线索，是生成过程从单次生成转向显式的分阶段组织。无论是 STORM 对前写作研究与大纲规划的强调[2]，还是 AutoSurvey 对检索、提纲、分节写作与整合流程的拆解[3]，抑或 Select, Read, and Write 与 SurveyGen-I 对相关工作生成和综述生成中间表示的强调[20-21]，都说明长文本质量并不只由最终写作模型决定，而与中间步骤中的信息筛选、结构规划和局部整合密切相关。对于综述自动生成而言，这种组织方式的重要性在于，它为不同类型的信息提供了分阶段被消费和校验的机会。

与本文问题最接近的是 Liu 等提出的 Select, Read, and Write 框架。该研究将相关工作生成明确拆解为选择、阅读和写作等协同环节，并强调全文阅读、跨论文关系建模与中间表示在结果质量中的作用[20]。SurveyGen-I 进一步说明，计划演化和记忆机制有助于维持长篇综述中的跨节一致性与引用覆盖[21]。这为本文提供了一个可供检验的机制性假设：研究亮点信息这类高密度贡献线索，未必会在单次生成中自动转化为更优综述，但在多阶段组织框架中，可能拥有更多被筛选、比较、约束和整合的机会。与此同时，这种机会并不等于稳定增益，其最终效果仍取决于亮点与综述主题主线的一致程度，以及规划、比较和写作阶段能否对其进行消歧和控制。因此，本文引入多智能体并不是为了把多智能体本身作为唯一研究对象，而是为了检验研究亮点信息在不同组织方式下会呈现何种作用差异与边界。

## 3 研究框架与方法

### 3.1 总体研究框架

本文研究的任务是固定论文集场景下的综述自动生成。给定某一主题下的论文集合，系统需要生成一篇围绕共同主题展开的中文综述文本。生成结果不仅要覆盖主要研究方向与代表性工作，还应尽可能完成跨文献比较、研究空白提炼与结构化表达。与 SciReviewGen 所代表的任务定义工作相比[1]，本文不再扩展任务边界；与 Select, Read, and Write 和 SurveyGen-I 所代表的流程化综述生成路线相比[20-21]，本文把研究焦点压缩到“输入信息增强会改变哪些质量维度，以及这种变化在不同组织方式下如何展开”这一更清晰的问题上。

围绕这一任务，本文从“生成架构”和“输入信息”两个维度构建总体研究框架。在生成架构维度上，本文考察单智能体与多智能体两类生成方式；在输入信息维度上，本文区分“仅使用摘要等常规信息”和“在摘要之外补充研究亮点信息”两类知识供给方式。研究亮点信息被视为相对于摘要更为凝练的贡献表达，在本文中作为独立的信息增强源参与综述自动生成；对于多智能体框架，在本文设计中，该信息还可沿阶段化工作流持续参与后续任务组织与文本生成。这一设定既吸收了 STORM 与 AutoSurvey 对流程组织的强调[2-3]，也借鉴了 Select, Read, and Write 与 SurveyGen-I 关于阶段协同和中间表示的启发[20-21]。与此同时，本文仍延续了面向贡献的表示研究[10]，并把研究亮点增强的思路作为独立的信息设计变量[11-12]。

因此，本文并非单纯比较不同提示词配置，而是试图从宏观上考察：当生成架构的组织方式发生变化时，研究亮点信息这一高密度输入能否以不同机制影响综述的结构组织、比较展开与贡献概括。如图 1 所示，固定论文集首先被组织为常规信息与研究亮点信息两类输入，其中前者构成共享基础知识源，后者作为增强信号进入单智能体与多智能体两类生成架构，并最终共同作用于中文综述输出。

![图 1 研究亮点信息增强综述自动生成的总体研究框架](图1.png)

图 1 研究亮点信息增强综述自动生成的总体研究框架

### 3.2 多智能体协作与生成工作流

本文采用的多智能体综述自动生成框架，按照综述写作的认知过程拆分为六个相互衔接的阶段。该设计吸收了 STORM 与 AutoSurvey 在规划、检索、比较、写作和整合方面的流程思想[2-3]，也参考了 Select, Read, and Write 与 SurveyGen-I 对全文阅读、中间表示和跨节一致性的强调[20-21]，但在本文中被重新收束为服务固定论文集综述自动生成的最小可比结构：

1. 规划阶段：基于主题论文集合规划综述结构，给出章节划分、覆盖范围与叙述主线。
2. 比较阶段：围绕各章节组织跨文献比较维度、论断种子与证据线索。
3. 章节写作阶段：按章节生成正文草稿，并形成章节级论断与证据对应关系。
4. 首尾统筹阶段：生成题目、引言和结论，建立正文前后的整体呼应关系。
5. 表达编辑阶段：统一全文表达层，提升文风、连贯性与格式一致性。
6. 审校阶段：对最终稿进行结构化审查，输出问题报告与质量统计信息。

与一次性生成整篇综述的方式相比，这一工作流将长文本生成拆解为“先规划、再比较、后写作、再统筹、再编辑、再审校”的阶段化协作过程，使章节结构、比较关系和表达修订能够在不同环节中逐步收敛。各阶段不仅接收论文集合本身，还会继承前一阶段形成的中间结果，从而构成可追踪、可协调的生成链路。

这一框架的关键价值在于：它为多文献比较、研究空白提炼和篇章一致性维护提供了专门的任务位置，也为后续引入研究亮点信息提供了一个可被持续消费和校验的机制载体。如图 2 所示，摘要与基础元数据沿主流程持续支撑六阶段协作，研究亮点信息则作为可选增强线索在规划、比较、写作、统筹、编辑与审校环节中被持续传递和消费。

![图 2 多智能体协作生成工作流与研究亮点信息注入路径](图2.png)

图 2 多智能体协作生成工作流与研究亮点信息注入路径

### 3.3 研究亮点信息的增强注入策略

本文输入的论文记录至少包含题名、摘要、作者研究亮点与基础元数据等信息。其中，摘要等常规信息构成所有实验组合共享的基础知识源；研究亮点信息则作为额外增强信号，在相应实验组合中与常规信息共同进入生成流程。之所以不再对研究亮点进行规则重写或二次标注，是因为现有研究已经从多个角度说明不同高价值信息单元在信息密度和组织功能上存在差异。研究亮点抽取研究已表明作者原始研究亮点本身具有独立的方法价值[11-12]。中文图情领域关于创新点识别的研究也提示，创新贡献可以被进一步显式抽取[13-14]；问题与方法抽取研究则说明，高价值功能单元并不等同于统一摘要[15]。进一步地，基于全文的研究方法实体和研究方法句识别工作表明，这类功能单元还具有稳定的可定位性[18-19]。因此，本文需要优先检验作者原始研究亮点字段本身的实验价值。

在具体处理上，本文直接保留作者提供的原始研究亮点条目，不再额外进行结构化重写、标签抽取或规则重组。这样做的目的，是让研究亮点以相对独立的信息源进入方法框架，并保留其对论文核心贡献、方法特点与实验发现的高密度压缩特征。

在多智能体工作流中，研究亮点信息并不是附着在输入端的一次性补丁，而是贯穿于多个阶段的增强线索：在规划阶段，它有助于识别主题脉络和章节焦点；在比较阶段，它为不同论文之间的可比维度、优势差异和代表性贡献提供浓缩线索；在章节写作与首尾统筹阶段，它能够强化对关键贡献、技术脉络和研究空白的概括；在表达编辑与审校阶段，它又可以被用于检查关键贡献是否遗漏、概括是否偏移以及全文表述是否保持一致。

因此，本文所强调的“研究亮点信息增强”并非简单增加一列输入字段，而是将研究亮点作为高密度贡献线索嵌入到多阶段协作机制之中，使其在规划、比较、写作和审校等不同环节中有机会被逐步消费、传递和整合，这也与图 2 中所示的跨阶段注入路径保持一致。

## 4 实验设计

### 4.1 实验数据与样本来源

本文的实验数据选取自“自然语言处理关键任务与方法研究”主题下的 `50` 篇论文。样本均来自 Elsevier 平台，且记录中包含题名、摘要、作者提供的研究亮点以及基础元数据。之所以采用这一样本集合，一方面是为了保证研究亮点字段在样本层面的可得性和表达口径相对一致，另一方面也是为了在不额外引入自动抽取误差的前提下，直接检验作者原始研究亮点能否作为综述自动生成的有效增强输入。这一处理也与现有研究亮点抽取研究所强调的“作者原始研究亮点具备独立信息价值”的认识保持一致[11-12]。

在本文设定中，摘要等常规信息构成所有实验组合共享的基础知识源，而研究亮点仅在“有研究亮点”实验组合中被额外提供。这样做的目标，是把实验解释权集中在“是否补充高密度贡献线索”这一核心问题上，而非转移到研究亮点的自动抽取策略或人工重写策略上。

### 4.2 实验矩阵与可比性控制

为识别生成架构与输入信息两类因素的作用，本文设置单智能体与多智能体两类生成架构，并在每类架构下分别设置“无研究亮点”和“有研究亮点”两种输入水平，形成 `SA-A / SA-H / MA-A / MA-H` 四个实验组合。单智能体实验组合通过一次性调用大模型生成完整综述；多智能体实验组合采用第 3 节所述的阶段化协作链路，使研究亮点信息能够在规划、比较、写作与审校等环节中持续参与。

正式实验围绕四个实验组合、三类生成模型和三类评价模型展开。生成侧采用 `deepseek-reasoner / glm-5 / MiniMax-M2.7` 三类模型，在每个实验组合下各运行 `3` 次，共形成 `9` 篇候选综述；评价侧采用 `glm-5 / kimi-k2.5 / qwen3.5-plus` 三个评价器，对每个实验组合下的 `9` 篇候选综述分别进行评分，因此各实验组合最终对应 `27` 条评分记录。这样可以构成跨模型、跨架构、跨输入信息设置的对照体系。各实验组合之间尽量保持以下一致：使用同一论文集合、同一主题表述、相近的章节模板、统一的输出长度约束，以及一致的基础元数据供给方式；在引入研究亮点输入的实验组合中，单智能体与多智能体均使用同一来源的作者原始研究亮点条目。通过这种控制方式，本文将比较重点限定在“输入信息差异”和“生成组织差异”两类因素上，而不再引入额外的评价层混杂变量。这一控制思路与 STORM 和 AutoSurvey 所代表的流程化综述生成设置保持一致[2-3]，也与 Select, Read, and Write 以及 SurveyGen-I 对阶段一致性的强调相呼应[20-21]。

表 1 给出了本文的正式实验矩阵。

表 1 正式实验矩阵

| 实验组合 | 架构 | 输入信息 | 生成模型 | 重复次数 |
|---|---|---|---|---:|
| SA-A | 单智能体 | 摘要与基础元数据 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |
| SA-H | 单智能体 | 摘要、基础元数据与研究亮点 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |
| MA-A | 多智能体 | 摘要与基础元数据 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |
| MA-H | 多智能体 | 摘要、基础元数据与研究亮点 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |

### 4.3 大模型多维评分设计

结合当前实验完成度，本文采用大模型多维评分作为正式结果依据。该设计参考了开放式文本任务中的大模型评价器研究与长文本生成评测研究：一方面，MT-Bench 与 G-Eval 证明强评价器模型可以在开放式文本质量判断中形成较高的人类对齐度[22-23]；另一方面，后续实证研究也指出评价器存在泛化性不足和偏置敏感等问题[24-25]。面向人机协同设计的研究进一步提醒，评分准则设定本身也会影响裁判稳定性[26]；针对长文本生成的替代性评测与证据扎实度分析则强调，应避免让单一评价器主导最终结论[27-28]。针对长篇综述这一任务，本文还参考了 `ICC` 报告规范[29]，并结合大模型评价器综述和评分推断研究[30-31]，以便在评分完成后保持后续统计扩展的一致性。

基于上述考虑，本文采用 `glm-5 / kimi-k2.5 / qwen3.5-plus` 三个模型分别对每篇候选综述进行一次评分，并统一使用 `1-10` 分制。评分维度固定为六项：关键信息覆盖度、核心贡献识别准确性、跨文献综合与比较深度、结构逻辑与篇章连贯性、学术表达规范性和事实依据充分性。表 2 给出了本文采用的评分维度定义。

表 2 大模型多维评分维度定义

| 维度 | 核心含义 | 评分关注点 | 典型失分表现 |
|---|---|---|---|
| 关键信息覆盖度 | 是否覆盖主题下主要研究方向与代表性工作 | 是否遗漏关键类别、代表性论文与主要技术脉络 | 只罗列局部论文或忽略重要方向 |
| 核心贡献识别准确性 | 是否准确概括各论文的主要贡献与差异 | 是否把背景叙述误当作贡献，是否存在贡献混淆 | 贡献错配、贡献泛化过度 |
| 跨文献综合与比较深度 | 是否形成跨论文比较而非逐篇罗列 | 是否能概括共性、差异、演进关系与研究空白 | 只有串行摘要，缺少比较句 |
| 结构逻辑与篇章连贯性 | 是否具备清晰章节组织与上下文衔接 | 是否存在结构跳跃、段落失衡或论述断裂 | 章节失衡、过渡生硬 |
| 学术表达规范性 | 是否符合综述写作风格与学术语言要求 | 是否表述准确、克制、规范且避免口语化 | 口语化、主观化或模板化表达 |
| 事实依据充分性 | 论述是否与输入论文内容保持一致 | 是否存在过度概括、事实漂移或支撑不足 | 超出原文信息、结论漂移 |

正式结果部分优先报告实验组合级均值、标准差、`95%` 置信区间和关键成对比较。关键成对比较统一采用 `Welch t` 检验，并以效应量 `d` 报告差异幅度。考虑到当前评分记录层结果与真实评价流程最直接对应，正文主表采用“候选综述 × 评价器”的评分记录层口径。

### 4.4 模拟专家评价设计

仅依赖一般性文本质量维度，仍难以充分回答“候选综述是否值得作为科研辅助材料进一步采用”这一问题。为此，本文在大模型多维评分之外增加一层全量模拟专家评价，但明确将其定位为补充证据，而非替代正式结果。与大模型多维评分相比，模拟专家评价不再重复考察覆盖度、结构连贯性和语言表达等一般性质量，而是从科研阅读与选题支持视角，聚焦研究启发价值、阅读效率增益和科研辅助价值三个维度，并以三维均值形成总体分。

表 3 模拟专家评价维度设置

| 维度 | 核心含义 | 评分关注点 | 典型失分表现 |
|---|---|---|---|
| 研究启发价值 | 是否能够启发研究者理解主题脉络、发现潜在问题与形成后续研究设想 | 是否提供有辨识度的研究线索、问题意识和可继续追问的分析入口 | 只复述常识，缺少可延展的研究启发 |
| 阅读效率增益 | 是否能够帮助研究者更快把握文献集合的重点、差异与阅读顺序 | 是否能降低筛选和比较成本，是否突出关键论文、任务和方法脉络 | 信息堆砌、重点不清，仍需读者重新梳理 |
| 科研辅助价值 | 是否值得作为后续阅读、选题和文献梳理的起点材料 | 是否兼具启发性、可读性和基本稳健性，能否支持后续研究决策 | 有启发但不够稳健，难以直接用于后续研究 |

具体而言，本文对四个实验组合下的全部 `36` 篇候选综述执行模拟专家评价。每篇候选综述仍由 `glm-5 / kimi-k2.5 / qwen3.5-plus` 三个评价器分别评价一次，因此共得到 `108` 条补充评价记录。该设置与大模型多维评分保持相同的“候选综述 × 评价器”记录层口径，有助于在同一候选集合上比较一般文本质量评价与科研辅助使用评价的差异。

基于这一分工，本文在第五章中先用大模型多维评分报告四个实验组合的总体质量趋势，再用模拟专家评价检验这些结果在科研辅助使用视角下是否仍能形成一致判断。

## 5 实验结果与分析

### 5.1 实验组合级总体结果

本节报告四个实验组合在 `glm-5 / kimi-k2.5 / qwen3.5-plus` 三类评价器上的大模型多维评分结果，并从实验组合级总体均值和分维度均值两个层面比较研究亮点信息与生成架构的影响。每个实验组合包含 `27` 条评分记录，对应 `3` 个生成模型、`3` 次重复和 `3` 个评价器的组合。

表 4 四个实验组合的大模型多维评分结果

| 实验组合 | 评分记录数 | 覆盖度 | 贡献识别 | 跨文献综合 | 结构连贯 | 学术表达 | 事实依据 | 总体均值 | 95% 置信区间 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| SA-A | 27 | 9.15 | 7.52 | 7.96 | 8.74 | 8.74 | 7.11 | 8.20 | [7.88, 8.53] |
| SA-H | 27 | 8.93 | 7.89 | 8.30 | 9.11 | 9.04 | 7.22 | 8.41 | [8.10, 8.73] |
| MA-A | 27 | 8.67 | 8.19 | 7.96 | 8.96 | 8.96 | 7.63 | 8.40 | [8.05, 8.74] |
| MA-H | 27 | 8.52 | 8.07 | 8.00 | 8.93 | 8.89 | 7.52 | 8.32 | [7.99, 8.65] |

从总体结果看，四个实验组合的总体均值均落在 `8.20-8.41` 区间，说明无论是单智能体还是多智能体、是否引入研究亮点，生成结果整体都已达到较高可用水平。其中，`SA-H` 的总体均值最高（`8.41`），`MA-A` 紧随其后（`8.40`），`MA-H` 和 `SA-A` 分别为 `8.32` 与 `8.20`。但四个实验组合的 `95%` 置信区间高度重叠，表明当前样本下实验组合间总体差异有限，尚不足以支持稳定的显著优势判断。

从分维度看，结构连贯性和学术表达规范性是四个实验组合的共同强项，得分基本稳定在 `8.74-9.11` 区间；事实依据充分性则是相对薄弱维度，仅为 `7.11-7.63`。这说明当前系统更容易生成结构完整、语言规范的综述文本，但在将论断稳定锚定到输入文献事实上仍存在改进空间。研究亮点输入也未形成一致的总体均值抬升：在单智能体架构下，`SA-H` 相对 `SA-A` 有 `0.21` 分的正向差值，而在多智能体架构下，`MA-H` 反而较 `MA-A` 低 `0.07` 分。这意味着，与其把研究亮点增强理解为统一主效应，不如更关注它在不同维度和不同架构下呈现出的差异化作用。

### 5.2 分维度结果与生成架构差异分析

在总体结果之外，本文还围绕关键实验组合对展开比较，以识别研究亮点信息究竟主要影响哪些类型的综述能力，并分析生成架构是否在不同输入信息水平下形成稳定差异。这里的解释仍以大模型多维评分为依据，但会重点观察不同实验组合中哪些维度出现同向变化，哪些维度存在明显权衡。

表 5 关键成对比较结果

| 实验组合对 | 比较重点 | 均值(A) | 均值(B) | 差值 | t 值 | p 值 | 效应量(d) |
|---|---|---:|---:|---:|---:|---:|---:|
| MA-H vs MA-A | 研究亮点在多智能体中的增益 | 8.3210 | 8.3951 | -0.0741 | -0.3193 | 0.7508 | -0.0869 |
| SA-H vs SA-A | 研究亮点在单智能体中的增益 | 8.4136 | 8.2037 | 0.2099 | 0.9586 | 0.3422 | 0.2609 |
| MA-H vs SA-H | 架构差异在引入研究亮点输入时的表现 | 8.3210 | 8.4136 | -0.0926 | -0.4206 | 0.6758 | -0.1145 |
| MA-A vs SA-A | 架构差异在未引入研究亮点输入时的表现 | 8.3951 | 8.2037 | 0.1914 | 0.8289 | 0.4110 | 0.2256 |

表 5 显示，四个关键成对比较统一采用 `Welch t` 检验后，`p` 值均高于 `0.34`，且效应量 `d` 的绝对值位于 `0.09-0.26` 区间，整体仍属小效应。相对而言，`SA-H vs SA-A` 呈现出最明显的正向趋势，均值提升 `0.2099`，效应量 `d` 为 `0.2609`；`MA-A vs SA-A` 也表现出一定的正向趋势，均值提升 `0.1914`，效应量 `d` 为 `0.2256`。这提示研究亮点输入在单智能体架构下、以及多智能体组织在未引入研究亮点输入时，均可能带来一定改善，但当前证据仍未达到显著水平。相比之下，`MA-H vs MA-A` 的差值接近零且方向为负，表明研究亮点增强在多智能体链路中并未自动转化为总体质量提升。

更具体地看，研究亮点输入在单智能体实验组合中的正向变化主要集中在贡献识别（`+0.37`）、跨文献综合（`+0.34`）、结构连贯（`+0.37`）和学术表达（`+0.30`），而覆盖度略有下降（`-0.22`）。这说明研究亮点在单智能体中更像是在帮助模型把摘要中的零散信息重新组织成“任务-方法-贡献”链条，而不是简单扩大论述覆盖面。换言之，它的主要作用不是让文本“写得更多”，而是让文本更容易突出各论文的贡献焦点。

从生成架构差异看，在未引入研究亮点时，`MA-A` 相对 `SA-A` 的提升主要体现在贡献识别（`+0.67`）和事实依据（`+0.52`），但覆盖度下降（`-0.48`）。这表明多智能体链路的价值并不在于所有维度同步抬升，而更像是通过阶段化组织把注意力收束到更清晰的贡献比较与论据锚定上，因此可能以部分覆盖范围为代价换取更强的结构化表达。相比之下，`MA-H` 相对 `MA-A` 并未形成同方向增益，提示研究亮点进入多阶段链路后是否有效，取决于其与主题主线的兼容性，以及后续规划、比较和写作阶段是否能够对其进行约束和消歧。

综合来看，本节结果更适合用于识别研究亮点输入与生成架构可能影响哪些质量维度，以及这些影响在不同实验组合中如何发生分化，而不宜将小幅分差直接上升为确定性优劣结论。

### 5.3 模拟专家评价的补充结果

为从科研辅助使用视角观察不同实验组合的可用性差异，本文进一步对全部 `36` 篇候选综述进行模拟专家评价，并由 `glm-5 / kimi-k2.5 / qwen3.5-plus` 三个评价器分别评分，因此每个实验组合对应 `27` 条评分记录。

表 6 全量模拟专家评价结果

| 实验组合 | 评分记录数 | 总体均值 | 研究启发价值 | 阅读效率增益 | 科研辅助价值 | 95% 置信区间 |
|---|---:|---:|---:|---:|---:|---|
| MA-A | 27 | 7.2099 | 7.2222 | 7.5185 | 6.8889 | [6.8704, 7.5493] |
| MA-H | 27 | 7.2963 | 7.3333 | 7.5185 | 7.0370 | [6.9139, 7.6787] |
| SA-A | 27 | 7.0617 | 7.1481 | 7.2222 | 6.8148 | [6.6168, 7.5067] |
| SA-H | 27 | 7.0617 | 6.9259 | 7.4444 | 6.8148 | [6.6289, 7.4945] |

从全量结果看，四个实验组合的模拟专家总体均值集中在 `7.0617-7.2963` 区间，差异比大模型多维评分中的总体差异更小。`MA-H` 获得最高总体均值（`7.2963`），但相对 `MA-A` 仅提升 `0.0864`；`SA-H` 与 `SA-A` 的总体均值完全持平。分维度看，研究亮点输入在多智能体实验组合中带来很弱的正向变化，主要体现在研究启发价值（`+0.1111`）和科研辅助价值（`+0.1481`）；在单智能体实验组合中则表现为阅读效率增益上升（`+0.2222`）但研究启发价值下降（`-0.2222`）。

与同一批候选综述上的大模型多维评分对照，模拟专家评价对四个实验组合的给分均更严格，差值介于 `-1.0247` 与 `-1.3519` 之间。两套评价总体均值的相关系数仅为 `0.1808`（`p=0.0612`），说明“写作质量较高”与“科研阅读辅助价值较高”并不完全等价。其中 `SA-H` 的差值最大：它在大模型多维评分中是总体均值最高的实验组合，但在模拟专家评价中并未高于 `SA-A`。这一现象提示，研究亮点输入可能改善结构完整性、表达顺畅度和贡献识别等一般质量维度，却不一定同步转化为更强的科研辅助价值。

同时，本节结论也需要放在评价目标差异下解释：模拟专家评价已经覆盖全部候选综述，但其维度更偏向科研阅读、选题启发和文献梳理效率，因此适合检验候选综述能否作为研究起点材料，而不宜直接替代大模型多维评分对一般文本质量的判断。

### 5.4 典型案例与边界分析

结合大模型多维评分与模拟专家评价，本节进一步通过三个代表性案例说明研究亮点信息在不同实验组合中的作用路径。案例分析不用于替代实验组合级统计，而是用于回答三个更具体的问题：亮点增强何时会帮助模型形成更清晰的贡献链条；何时会产生覆盖度与贡献识别、事实依据之间的权衡；以及多阶段链路何时会放大主题偏航风险。

表 7 代表性案例与两类评价证据对照

| 类型 | 实验组合与样本 | 代表性现象 | 大模型多维评分变化 | 模拟专家评价变化 | 机制解释 |
|---|---|---|---|---|---|
| 正向增益 | `SA-H` vs `SA-A`<br>`glm/run03` | 研究亮点集中于预处理任务、特征选择和图对比学习等方法贡献，生成文本沿“文本分类-情感分析-主题建模”主线组织。 | 总体均值由 `7.2778` 升至 `8.7778`；贡献识别由 `5.6667` 升至 `8.6667`；事实依据由 `5.3333` 升至 `8.0000`。 | 模拟专家总体均值提升 `+1.5556`；研究启发价值、阅读效率增益、科研辅助价值分别提升 `+1.0000`、`+1.6667`、`+2.0000`。 | 两类评价同向支持该案例。高密度亮点被转写为“任务-方法-贡献”链条，既改善一般文本质量，也提高科研辅助可用性。 |
| 中间态权衡 | `MA-H` vs `MA-A`<br>`deepseek/run03` | `H` 版本仍覆盖文本分类、情感分析等核心任务，但在研究空白和未来方向中引入竞争对手识别、作者分析、公共政策等跨域议题。 | 总体均值由 `8.7778` 降至 `8.3333`；覆盖度 `+0.3333`；贡献识别 `-1.0000`；事实依据 `-1.0000`。 | 模拟专家总体均值提升 `+0.2222`；研究启发价值和科研辅助价值均提升 `+0.3333`，阅读效率增益持平。 | 两类评价出现轻微分化。亮点并未让文本完全跑题，却把部分分析中心从可比贡献链转向跨场景议题，因而一般质量评分下降；但跨场景线索仍可能带来有限研究启发。 |
| 反向偏航 | `MA-H` vs `MA-A`<br>`deepseek/run02` | `H` 版本将竞争对手识别、健康谣言检测和智能预算等应用议题推进到研究空白与未来方向主轴。 | 总体均值由 `8.6667` 降至 `7.6667`；覆盖度由 `8.6667` 降至 `6.3333`；事实依据由 `9.0000` 降至 `6.6667`。 | 模拟专家总体均值小幅提升 `+0.1111`；研究启发价值和科研辅助价值均提升 `+0.3333`，阅读效率增益下降 `-0.3333`。 | 两类评价给出混合信号。应用导向亮点在多阶段链路中被持续放大，削弱主题主线和证据锚定；但其应用联想又可能被模拟专家视角识别为有限启发，因此不能把偏航风险简单等同于科研辅助价值同步下降。 |

这三个案例共同说明，研究亮点信息的作用并非简单的“加了就更好”或“加了就更差”。当亮点条目能够与主题主线在同一层级上对齐，并且能够被稳定转写为贡献比较线索时，它确实有助于同时提升一般文本质量和科研辅助可用性；但当亮点更偏应用场景、宏观价值或跨域议题时，多阶段链路可能把这些信号持续放大，最终导致主题主线漂移。更值得注意的是，两类评价并不总是同步变化：大模型多维评分更敏感于覆盖度、贡献识别和事实依据的削弱，模拟专家评价则可能对跨场景应用线索给出一定研究启发或科研辅助价值。因此，边界情形往往不是“彻底跑题”或“全面失效”，而是覆盖度、贡献链条、证据锚定和科研辅助价值之间出现局部错位。

因此，研究亮点增强的研究价值并不只在于判断“是否加入”，更在于识别它主要影响哪些质量维度、在何种架构下更容易形成正向作用，以及亮点是否与当前综述主题的任务层级相匹配。生成架构能否在后续规划、比较和写作阶段对这些高密度信号进行约束和消歧，是解释差异的重要前提。

## 6 讨论与局限

### 6.1 研究亮点的分维度作用

从当前结果看，研究亮点输入的主要价值并不在于带来统一主效应，而在于改变部分关键质量维度，尤其是贡献识别、跨文献综合和结构组织。在单智能体实验组合中，这种变化表现得最为明显：研究亮点更像是在帮助模型把摘要中的零散信息压缩为更清晰的“任务-方法-贡献”链条，而不是简单扩大论述覆盖面。这一结果与面向贡献的表示研究和高价值语义单元研究形成呼应[10-15,18-19]，也说明研究亮点更适合作为分析导向线索理解，而不应被期待为对所有维度同步生效的统一增强信号。

### 6.2 生成架构差异的含义

多智能体框架的作用更像是改变高密度输入被消费的方式，而不是稳定优于单智能体的普适结论。`MA-A` 相对 `SA-A` 在贡献识别和事实依据上的优势，说明阶段化组织有助于把注意力收束到更清晰的比较维度和论据锚定上；但 `MA-H` 是否受益于研究亮点输入，又高度依赖亮点与主题主线的一致程度。换言之，多阶段框架的价值不在于“天然更高分”，而在于为高密度信号提供了筛选、比较、消歧和再组织的机会；一旦输入信号本身偏向应用场景或跨域议题，这种机会同样可能被转化为偏航放大器。

### 6.3 两类评价证据的互补意义

第五章两类评价结果的分化表明，大模型多维评分与模拟专家评价揭示的是同一文本的不同侧面。前者更容易捕捉结构完整性、表达流畅性和贡献概括效果；后者更关注研究启发、阅读效率和后续科研使用价值。正因如此，`SA-H` 在大模型多维评分中取得最高总体均值，但在全量模拟专家评价中并未高于 `SA-A`。这说明在解释研究亮点输入时，不能只看“写得像不像综述”，还需要同时关注“是否有助于研究者更快理解文献集合、形成后续研究判断”。

### 6.4 研究边界与局限

本文的研究边界主要体现在三个方面。其一，实验场景限定为固定论文集综述自动生成，而非开放域检索与写作任务。其二，样本来自 Elsevier，且均显式提供作者研究亮点，因此当前结论主要适用于研究亮点字段可直接获得的论文集合。其三，实验主题限定为“自然语言处理关键任务与方法研究”，当前结果首先反映的是这一主题下研究亮点输入与生成架构的作用关系。

在上述边界之外，本文还存在若干局限。首先，当前只围绕一个主题展开实验，尚不能证明相同结论能够稳定迁移到其他学科主题或其他文献集合。其次，模拟专家评价虽然已经覆盖全部候选综述，但仍由大模型评价器模拟专家视角完成，不能等同于真实人工专家评阅。再次，当前证据链仍未覆盖系统性引用审计和人工专家评阅，评价器之间的一致性也偏弱，因此本文更适合提出趋势性证据和机制解释，而不宜据此上升到更强的普适性结论。

## 7 结论与展望

本文围绕“研究亮点信息会对综述自动生成质量的哪些维度产生影响，以及这种影响在不同生成架构下有何差异”这一问题，构建了四个实验组合的对照框架，并通过大模型多维评分与全量模拟专家评价两层证据进行分析。结果表明，研究亮点输入并未带来统一方向的总体增益，但会在部分关键维度上产生差异化作用：在单智能体实验组合中更容易改善贡献识别、跨文献综合和结构组织，在多智能体实验组合中则更依赖亮点与主题主线的一致性以及后续阶段的消歧与约束。

全量模拟专家评价进一步表明，“写得更像综述”和“更值得作为科研辅助材料采用”并不完全等价。研究亮点输入既可能帮助模型形成更清晰的贡献链条，也可能在多阶段链路中放大应用导向或跨域信号，进而影响研究启发、阅读效率和科研辅助价值。因此，评价研究亮点增强的有效性，不应只看是否加入研究亮点，还应同时关注亮点内容本身及其在不同生成架构中的消费方式。

后续工作可沿四个方向继续推进：一是引入真实人工专家评阅，并与系统性引用审计结合，形成更完整的证据链；二是进一步分析不同生成模型对研究亮点输入和多阶段组织的响应差异，以澄清模型偏好与输入增强之间的交互机制；三是改进多智能体工作流，在规划或比较前增加“研究亮点适配判断”环节，根据亮点与主题主线的一致程度决定是否注入、注入到哪些阶段以及是否需要压缩改写，以降低偏航风险；四是面向未显式提供研究亮点的论文，尝试基于摘要或全文自动生成候选研究亮点，再将其接入当前综述自动生成框架，以检验机器生成研究亮点在更广泛论文集合上的适用性。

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
