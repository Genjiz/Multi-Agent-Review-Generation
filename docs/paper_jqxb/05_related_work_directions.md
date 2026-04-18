# 相关工作补充方向

本文件不直接替代正式文献综述，而是为后续补写第 1 节相关研究提供方向、检索词和需要支撑的论点。

## 1. 自动综述生成与科学文本生成

### 1.1 需要支撑的正文论点

1. 自动综述生成已经成为大模型与科学文本处理交叉研究中的重要问题。
2. 现有工作多围绕输入信息组织、篇章结构生成和引用支撑展开。
3. 多数系统仍然依赖标题、摘要、关键词或全文片段作为主要输入。

### 1.2 建议检索词

1. `automatic literature review generation`
2. `scholarly review generation`
3. `scientific survey generation`
4. `scientific document summarization review generation`
5. `LLM academic review generation`

### 1.3 代表性文献

1. [Kasanishi T, Isonuma M, Mori J, et al. SciReviewGen: A Large-scale Dataset for Automatic Literature Review Generation](https://aclanthology.org/2023.findings-acl.418/)
   说明：给出自动文献综述生成的数据集、基线与误差类型，适合支撑“自动综述生成已成为独立研究任务”。
2. [Wang Y, Guo Q, Yao W, et al. AutoSurvey: Large Language Models Can Automatically Write Surveys](https://proceedings.neurips.cc/paper_files/paper/2024/hash/d07a9fc7da2e2ec0574c38d5f504d105-Abstract-Conference.html)
   说明：提出检索、大纲生成、分节写作与整合迭代的 survey generation 流程，适合支撑“大模型综述生成已进入系统化 pipeline 阶段”。
3. [Bao T, Nayeem M T, Rafiei D, et al. SurveyGen: Quality-Aware Scientific Survey Generation with Large Language Models](https://aclanthology.org/2025.emnlp-main.136/)
   说明：强调 survey generation 不仅要生成正文，还需要质量感知检索和评价基准，适合支撑“生成与评价共同演化”的论点。

## 2. 摘要信息在学术文本处理中的作用与局限

### 2.1 需要支撑的正文论点

1. 摘要是当前最常见、最标准的论文压缩表达。
2. 摘要适合主题识别和粗粒度理解，但不一定最适合自动综述中的贡献对齐与跨文献比较。
3. 摘要存在篇幅有限、写法异质、贡献聚焦不足等局限。

### 2.2 建议检索词

1. `abstract-based scientific summarization`
2. `using abstracts for review generation`
3. `limitations of abstracts in scientific summarization`
4. `academic abstract information extraction`

### 2.3 代表性文献

1. [Cohan A, Goharian N. Scientific Article Summarization Using Citation-Context and Article’s Discourse Structure](https://aclanthology.org/D15-1045/)
   说明：代表了依赖摘要、引文上下文与篇章结构的科学文本摘要路线，可支撑“摘要及其近邻结构是常见输入来源”。
2. [Chamorro-Padial J, Rodríguez-Sánchez R. The relevance of title, abstract, and keywords for scientific paper quality and potential impact](https://doi.org/10.1007/s11042-023-14451-9)
   说明：表明标题、摘要与关键词已能支持研究者快速判断论文质量，适合支撑“摘要是学术信息组织中的高频压缩表达”。
3. [Hayashi H, Kryscinski W, McCann B, et al. What’s New? Summarizing Contributions in Scientific Literature](https://aclanthology.org/2023.eacl-main.72/)
   说明：明确指出直接把论文摘要当作科学摘要任务目标存在局限，适合支撑“摘要不一定最适合贡献对齐与跨文献比较”的论点。

## 3. 研究亮点、贡献摘要与结构化贡献表达

### 3.1 需要支撑的正文论点

1. 研究亮点是一种高密度的贡献表达方式。
2. 与摘要相比，研究亮点更强调论文的关键创新、发现或应用价值。
3. 研究亮点信息可能更适合作为自动综述生成的辅助输入。

### 3.2 建议检索词

1. `research highlights scientific papers`
2. `author highlights Elsevier`
3. `contribution statements scientific articles`
4. `structured contribution representation scholarly papers`
5. `key contribution extraction scientific literature`

### 3.3 代表性文献

1. [Cagliero L, La Quatra M. Extracting highlights of scientific articles: A supervised summarization approach](https://doi.org/10.1016/j.eswa.2020.113659)
   说明：把 highlights 定义为由作者给出的结果导向短句，并区分其与 abstract 的作用差异，适合支撑“研究亮点是高密度贡献表达”。
2. [La Quatra M, Cagliero L, Baralis E. Transformer-based highlights extraction from scientific papers](https://doi.org/10.1016/j.knosys.2022.109382)
   说明：说明 highlights extraction 已形成独立研究问题，适合支撑“关键贡献抽取与结构化贡献表示存在方法积累”。
3. [Hayashi H, Kryscinski W, McCann B, et al. What’s New? Summarizing Contributions in Scientific Literature](https://aclanthology.org/2023.eacl-main.72/)
   说明：直接围绕 contribution/context disentanglement 建模，适合支撑“贡献摘要可被单独建模为不同于普通摘要的表示对象”。

## 4. 多智能体长文本生成与学术写作支持

### 4.1 需要支撑的正文论点

1. 多智能体框架适合处理规划、比较、写作和审校分阶段展开的长文本任务。
2. 相比单智能体，多智能体在结构控制和过程可审计性方面具有潜在优势。
3. 多智能体方法适合作为研究亮点信息的分阶段消费载体。

### 4.2 建议检索词

1. `multi-agent long-form generation`
2. `multi-agent academic writing`
3. `LLM multi-agent document generation`
4. `planning writing reviewing agents`

### 4.3 代表性文献

1. [Shao Y, Jiang Y, Kanell T, et al. Assisting in Writing Wikipedia-like Articles From Scratch with Large Language Models](https://aclanthology.org/2024.naacl-long.347/)
   说明：STORM 通过多视角检索、对话与大纲阶段支撑长文写作，适合支撑“长文本生成需要显式前写作规划”的论点。
2. [Wang Y, Guo Q, Yao W, et al. AutoSurvey: Large Language Models Can Automatically Write Surveys](https://proceedings.neurips.cc/paper_files/paper/2024/hash/d07a9fc7da2e2ec0574c38d5f504d105-Abstract-Conference.html)
   说明：展示多阶段 survey generation pipeline，适合支撑“学术写作支持可以被分解为检索、纲要、写作和整合多个阶段”。
3. [Liu X, Song R, Wang X, et al. Select, Read, and Write: A Multi-Agent Framework of Full-Text-based Related Work Generation](https://aclanthology.org/2025.findings-acl.366/)
   说明：直接采用 selector-reader-writer 多智能体结构处理相关工作生成，适合支撑“多智能体适合承载分阶段阅读、比较与写作”的论点。

## 5. 自动综述质量评价与 LLM-as-a-Judge

### 5.1 需要支撑的正文论点

1. 自动综述质量评价需要同时关注覆盖、综合、结构和事实依据。
2. 仅看表面流畅度无法代表综述质量。
3. 大模型辅助评分可以作为评价工具，但不能成为唯一证据来源。

### 5.2 建议检索词

1. `survey quality evaluation`
2. `scientific summarization evaluation`
3. `LLM as a judge academic text`
4. `multi-dimensional evaluation long-form generation`
5. `citation grounding evaluation generated text`

### 5.3 代表性文献

1. [Bao T, Nayeem M T, Rafiei D, et al. SurveyGen: Quality-Aware Scientific Survey Generation with Large Language Models](https://aclanthology.org/2025.emnlp-main.136/)
   说明：给出 quality-aware survey generation 与配套评价资源，适合支撑“综述质量评价需要多维指标与基准”的论点。
2. [Zheng L, Chiang W-L, Sheng Y, et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://proceedings.neurips.cc/paper_files/paper/2023/hash/91f18a1287b398d378ef22505bf41832-Abstract-Conference.html)
   说明：是 LLM-as-a-Judge 方向的代表工作，适合支撑“大模型辅助评分可以作为评价工具，但存在偏差与稳定性问题”。
3. [Stolfo A. Groundedness in Retrieval-augmented Long-form Generation: An Empirical Study](https://aclanthology.org/2024.findings-naacl.100/)
   说明：直接讨论长文本生成的 groundedness 问题，适合支撑“引用或事实支撑不能只看表面流畅度”的论点。

## 6. 建议最终写法

相关研究部分建议不要写成简单的“文献堆砌”，而应围绕以下逻辑收束：

1. 先说明自动综述生成的研究进展。
2. 再指出摘要作为主输入的普遍性与局限性。
3. 接着引入研究亮点信息作为更高密度的候选输入。
4. 最后说明多智能体框架为何适合承载这种输入增强。

这样可以自然把文献回顾收束到本文的研究问题，而不是变成松散的背景介绍。
