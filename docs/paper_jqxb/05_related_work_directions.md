# 第二章相关研究写作底稿

本文件直接服务 `docs/paper_jqxb/03_manuscript_draft.md` 第 2 章写作，不再只是“补充方向”清单。

使用方式如下：

1. 先按本文档的 `2.1 / 2.2 / 2.3` 结构重组主稿第二章。
2. 优先使用“必引文献”，必要时再从“补强文献”中扩展。
3. 对评价、judge 和 groundedness 相关文献，优先转移到第 4 章或第 5 章，不再占用第二章篇幅。

## 1. 第二章推荐定位

第二章的任务，是围绕本文两个研究问题组织相关工作，并与引言中的背景、研究问题和方法概览形成清晰分工：

1. 在摘要之外补充研究亮点信息，会对自动综述生成质量的哪些维度产生影响。
2. 这种影响在单智能体与多阶段/多智能体框架下有何差异。

因此，第二章建议固定为三段式结构：

1. `2.1 自动综述生成任务演进`
2. `2.2 摘要与研究亮点信息单元`
3. `2.3 多阶段写作框架的启发`

对应关系应保持清楚：

1. `2.1` 回答“自动综述生成发展到了什么阶段”。
2. `2.2` 回答“为什么摘要不够，研究亮点为何值得单独研究”。
3. `2.3` 回答“多阶段组织可能如何影响这种输入增益的作用方式与结果边界”。
4. 引言负责简要交代本文的实验框架、评价证据与主要发现方向，第二章不再重复承担这些职责。

## 2. 推荐文献数

建议第二章最终控制在 `15-16` 条唯一参考文献左右，最多不超过 `18` 条。

更稳妥的全文分布是：

1. 第 1 章：`2-3` 条
2. 第 2 章：`15-16` 条
3. 第 3 章：`2-3` 条
4. 第 4 章：`5-6` 条
5. 第 5 章与第 6 章：`3-5` 条

按这一分布，全文最终落在 `28-32` 条更自然；不建议把全文参考文献数全部压到第二章完成。

## 3. 第二章推荐结构与文献配置

### 3.1 `2.1 自动综述生成任务演进`

#### 章节职责

本节只做一件事：说明自动综述生成已经从“科学文摘/相关工作生成的局部任务”发展为相对独立的问题域，并在大模型条件下走向系统化长文本生成。

#### 建议段落推进

建议写成三段：

1. 从早期 scientific paper summarization 与 citation-based summarization 讲起，说明任务起点。
2. 过渡到 literature review generation / survey generation，说明该方向已经出现专门数据集、基线和系统。
3. 以中文图情语境文献作锚点，收束到“现有研究更关注如何生成，对输入信息单元的讨论相对不足”。

#### 必引文献

1. [Qazvinian V, Radev D R. Scientific Paper Summarization Using Citation Summary Networks](https://aclanthology.org/C08-1087/)
   用途：早期引文网络式科学论文摘要研究，适合放在本节开头。
2. [Cohan A, Goharian N. Scientific Article Summarization Using Citation-Context and Article's Discourse Structure](https://aclanthology.org/D15-1045/)
   用途：支撑“科学文本生成从单篇压缩走向结构化内容组织”。
3. [Kasanishi T, Isonuma M, Mori J, et al. SciReviewGen: A Large-scale Dataset for Automatic Literature Review Generation](https://aclanthology.org/2023.findings-acl.418/)
   用途：说明 automatic literature review generation 已成为专门任务。
4. [Shao Y, Jiang Y, Kanell T, et al. Assisting in Writing Wikipedia-like Articles From Scratch with Large Language Models](https://aclanthology.org/2024.naacl-long.347/)
   用途：说明长文本生成已进入显式前写作规划阶段。
5. [Wang Y, Guo Q, Yao W, et al. AutoSurvey: Large Language Models Can Automatically Write Surveys](https://proceedings.neurips.cc/paper_files/paper/2024/hash/d07a9fc7da2e2ec0574c38d5f504d105-Abstract-Conference.html)
   用途：支撑 survey generation pipeline 化。
6. [赵洪. 生成式自动文摘的深度学习方法综述](https://qbxb.istic.ac.cn/CN/abstract/abstract279.shtml)
   用途：为《情报学报》读者补入中文图情语境锚点。

#### 补强文献

1. [Bao T, Nayeem M T, Rafiei D, et al. SurveyGen: Quality-Aware Scientific Survey Generation with Large Language Models](https://aclanthology.org/2025.emnlp-main.136/)
   用途：若本节想进一步强调“生成与评价共同演化”，可补入；若篇幅紧，也可转移到第 4 章。

#### 本节结尾建议

本节结尾建议显式落一句：

`现有自动综述与长文本生成研究已经较充分回答了“如何组织生成流程”，但对“哪些输入信息更适合作为跨文献综合的高密度线索”讨论仍不充分。`

### 3.2 `2.2 摘要与研究亮点信息单元`

#### 章节职责

本节是第二章的核心。目标是说明：

1. 摘要为何成为自动综述生成最常见输入。
2. 摘要为何不一定是最适合跨文献综合的输入单元。
3. contribution-oriented representation 与 research highlights 为何值得单独研究。

#### 建议段落推进

建议写成四段：

1. 先承认摘要的标准化、可获取性与高频使用地位。
2. 再指出摘要在贡献对齐、差异比较和研究空白提炼上的局限。
3. 接着引入贡献摘要、创新点识别、研究方法抽取等“高价值语义单元”研究。
4. 最后自然落到 research highlights：它是作者原始提供的高密度贡献表达，值得作为自动综述辅助输入单独检验。

#### 必引文献

1. [Kontoulis C G, Papagiannopoulou E, Tsoumakas G. Keyphrase Extraction from Scientific Articles via Extractive Summarization](https://aclanthology.org/2021.sdp-1.6/)
   用途：支撑“标题与摘要虽密集，但会遗漏重要方面”。
2. [Syed S, Hakimi A D, Al-Khatib K, et al. Citance-Contextualized Summarization of Scientific Papers](https://arxiv.org/abs/2311.02408)
   用途：支撑“abstract 不天然表达论文与其引用关系之间的对应信息”。
3. [Hayashi H, Kryscinski W, McCann B, et al. What's New? Summarizing Contributions in Scientific Literature](https://aclanthology.org/2023.eacl-main.72/)
   用途：贡献摘要与背景摘要可分离，是本节关键桥梁文献。
4. [Cagliero L, La Quatra M. Extracting Highlights of Scientific Articles: A Supervised Summarization Approach](https://doi.org/10.1016/j.eswa.2020.113659)
   用途：直接支撑研究亮点作为结果导向短句的独特性。
5. [La Quatra M, Cagliero L, Baralis E. Transformer-based Highlights Extraction from Scientific Papers](https://doi.org/10.1016/j.knosys.2022.109382)
   用途：说明 highlights extraction 已形成独立问题域。
6. [温浩. 科技文摘创新点语义识别与分类方法研究](https://qbxb.istic.ac.cn/fileup/HTML/2019-3-249.shtml)
   用途：支撑中文图情语境下“摘要中创新点语义可以被识别与分类”。
7. [学术全文本的学术创新贡献识别探索](https://qbxb.istic.ac.cn/CN/abstract/abstract325.shtml)
   用途：支撑“学术创新贡献可以作为显式识别对象”。
8. [程齐凯, 李鹏程, 张国标, 陆伟. 学术文本词汇功能识别——基于标题生成策略和注意力机制的问题方法抽取](https://qbxb.istic.ac.cn/CN/abstract/abstract378.shtml)
   用途：支撑“问题/方法等核心功能单元可被显式抽取”。

#### 补强文献

1. [章成志, 张颖怡. 基于学术论文全文的研究方法实体自动识别研究](https://qbxb.istic.ac.cn/CN/10.3772/j.issn.1000-0135.2020.06.003)
   用途：支撑“全文中的研究方法实体可以作为高价值语义单元被抽取”。
2. [张颖怡, 章成志. 基于学术论文全文的研究方法句自动抽取研究](https://qbxb.istic.ac.cn/CN/10.3772/j.issn.1000-0135.2020.06.008)
   用途：支撑“全文中的方法句可以作为句级知识单元被抽取”。
3. [Chamorro-Padial J, Rodríguez-Sánchez R. The Relevance of Title, Abstract, and Keywords for Scientific Paper Quality and Potential Impact](https://doi.org/10.1007/s11042-023-14451-9)
   用途：如果需要更温和地肯定摘要价值，可在本节第一段补入。

#### 本节结尾建议

本节结尾建议明确写出本文的研究空白：

`现有研究要么关注学术文本中高价值贡献单元的自动抽取或自动生成，要么关注自动综述系统的整体生成流程，较少直接考察作者原始提供的 research highlights 能否作为自动综述生成的有效辅助输入。`

### 3.3 `2.3 多阶段写作框架的启发`

#### 章节职责

本节只回答一个问题：多阶段组织框架为何会成为研究亮点这类高密度输入的潜在作用载体。

#### 建议段落推进

建议写成两段：

1. 第一段回指 `STORM` 与 `AutoSurvey`，指出长文本写作正在从“单次生成”走向“检索、规划、分节写作、整合”的分阶段组织。
2. 第二段突出与本文最接近的 related work generation / multi-agent 写作工作，说明多阶段框架的价值在于结构控制、过程可审计性和中间语义单元的逐步消费，同时明确这只是本文要检验的机制性假设，而不是已被当前结果预先证实的结论。

#### 必引文献

1. [Liu X, Song R, Wang X, et al. Select, Read, and Write: A Multi-Agent Framework of Full-Text-based Related Work Generation](https://aclanthology.org/2025.findings-acl.366/)
   用途：本节最贴近本文问题的直接支撑文献，应作为核心文献保留。

#### 使用说明

1. `STORM` 与 `AutoSurvey` 在本节以“回指”方式出现即可，不需要再次展开为本节主文献堆。
2. 本节不要把“多智能体很重要”写成全文主结论，而要落回“多阶段组织为输入增强提供了可被检验的作用载体”。
3. 正文中不要直接写“更可能释放价值”这类带有预设结果色彩的判断，应改写为“可能提供更多被筛选、比较、约束和整合的机会”。

#### 本节结尾建议

本节结尾建议用一句话收束：

`因此，本文引入多智能体并不是为了把多智能体本身作为唯一研究对象，而是为了检验研究亮点信息这种高密度输入，是否会在分阶段组织框架中呈现不同的作用方式与结果边界。`

## 4. 建议从第二章移出的文献

以下文献不建议占用第二章篇幅，应优先转移到第 4 章或第 5 章：

1. [Bao T, Nayeem M T, Rafiei D, et al. SurveyGen: Quality-Aware Scientific Survey Generation with Large Language Models](https://aclanthology.org/2025.emnlp-main.136/)
   原因：更适合支撑评价资源、quality-aware generation 和实验设计。
2. [Zheng L, Chiang W-L, Sheng Y, et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://proceedings.neurips.cc/paper_files/paper/2023/hash/91f18a1287b398d378ef22505bf41832-Abstract-Conference.html)
   原因：属于评价方法文献，更适合放第 4 章。
3. [Stolfo A. Groundedness in Retrieval-augmented Long-form Generation: An Empirical Study](https://aclanthology.org/2024.findings-naacl.100/)
   原因：更适合放在第 4 章评价设计或第 5 章 groundedness 风险分析中使用。

## 5. 第二章到全文的参考文献分布建议

若按本文件执行，第二章建议形成如下组合：

1. 必引：`15` 条左右
2. 补强：`3-4` 条
3. 转移：`3` 条

全文建议分布如下：

1. 第 1 章继续补 `2-3` 条中文图情或学术知识组织背景文献。
2. 第 4 章补 `5-6` 条评价、judge、groundedness 和统计分析文献。
3. 第 5 章和第 6 章补 `3-5` 条结果解释与科研辅助价值文献。

这样可以让全文更自然地达到 `28-32` 条，而不是让第二章单独承担参考文献数量压力。

## 6. 写作时的硬性提醒

1. 不要让 `2.1` 和 `2.3` 再次共用同一套展开文献。
2. 不要把第二章写成“多智能体系统综述”，研究主角仍然是研究亮点信息。
3. 不要把评价文献塞进第二章凑数量，评价问题应优先留在第 4 章。
4. 第二章每一节结尾都要显式回扣本文研究问题，而不是停留在背景介绍。
