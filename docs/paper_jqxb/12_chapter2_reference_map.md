# 第二章文献映射表

本文件用于把第二章候选文献固定为“文献 -> 章节落位 -> 支撑论点 -> 优先级”的可检索映射。

使用规则：

1. `文献编号` 仅供内部写作管理使用，不对应最终投稿版参考文献编号。
2. `必引` 表示建议直接进入第二章正式正文。
3. `补强` 表示视篇幅与论证需要补入。
4. `转移` 表示建议保留在全文文献体系中，但不放在第二章，而转到第 4 章或第 5 章使用。

## 1. 第二章必引文献

| 文献编号 | 文献 | 建议落位 | 主要支撑论点 | 优先级 | 使用备注 |
| --- | --- | --- | --- | --- | --- |
| R01 | [Qazvinian V, Radev D R. Scientific Paper Summarization Using Citation Summary Networks](https://aclanthology.org/C08-1087/) | `2.1` | 早期 citation-based scientific summarization 路线 | 必引 | 适合放在第二章最前面，作为任务起点 |
| R02 | [Cohan A, Goharian N. Scientific Article Summarization Using Citation-Context and Article's Discourse Structure](https://aclanthology.org/D15-1045/) | `2.1` | 科学摘要已进入 citation context 与篇章结构组织 | 必引 | 与 `R01` 连用，完成“从单篇摘要到结构化内容组织”的过渡 |
| R03 | [Kasanishi T, Isonuma M, Mori J, et al. SciReviewGen: A Large-scale Dataset for Automatic Literature Review Generation](https://aclanthology.org/2023.findings-acl.418/) | `2.1` | automatic literature review generation 已形成专门任务与数据集 | 必引 | 用来支撑“自动综述生成已成为独立问题域” |
| R04 | [Shao Y, Jiang Y, Kanell T, et al. Assisting in Writing Wikipedia-like Articles From Scratch with Large Language Models](https://aclanthology.org/2024.naacl-long.347/) | `2.1` | 长文本写作进入“研究 - 规划 - 写作”分阶段流程 | 必引 | 在 `2.3` 中只做回指，不再展开 |
| R05 | [Wang Y, Guo Q, Yao W, et al. AutoSurvey: Large Language Models Can Automatically Write Surveys](https://proceedings.neurips.cc/paper_files/paper/2024/hash/d07a9fc7da2e2ec0574c38d5f504d105-Abstract-Conference.html) | `2.1` | survey generation 已进入 pipeline 化阶段 | 必引 | 与 `R04` 组成“大模型时代系统化综述生成”证据组 |
| R06 | [赵洪. 生成式自动文摘的深度学习方法综述](https://qbxb.istic.ac.cn/CN/abstract/abstract279.shtml) | `2.1` | 中文图情语境下的自动文摘与生成式方法综述 | 必引 | 作为《情报学报》读者的中文锚点文献 |
| R07 | [Kontoulis C G, Papagiannopoulou E, Tsoumakas G. Keyphrase Extraction from Scientific Articles via Extractive Summarization](https://aclanthology.org/2021.sdp-1.6/) | `2.2` | 标题与摘要虽高密度，但会遗漏重要方面 | 必引 | 用于支撑“摘要不是唯一最优输入” |
| R08 | [Syed S, Hakimi A D, Al-Khatib K, et al. Citance-Contextualized Summarization of Scientific Papers](https://arxiv.org/abs/2311.02408) | `2.2` | abstract 不天然适合表达引用关系与跨文献对应信息 | 必引 | 适合放在“摘要局限”段尾部 |
| R09 | [Hayashi H, Kryscinski W, McCann B, et al. What's New? Summarizing Contributions in Scientific Literature](https://aclanthology.org/2023.eacl-main.72/) | `2.2` | contribution 与 context 可被分离建模 | 必引 | 是从“摘要局限”转向“贡献表达”的桥梁文献 |
| R10 | [Cagliero L, La Quatra M. Extracting Highlights of Scientific Articles: A Supervised Summarization Approach](https://doi.org/10.1016/j.eswa.2020.113659) | `2.2` | research highlights 是不同于 abstract 的高密度贡献表达 | 必引 | 直接服务本文的 research highlights 论证 |
| R11 | [La Quatra M, Cagliero L, Baralis E. Transformer-based Highlights Extraction from Scientific Papers](https://doi.org/10.1016/j.knosys.2022.109382) | `2.2` | highlights extraction 已形成稳定方法积累 | 必引 | 与 `R10` 配套使用 |
| R12 | [温浩. 科技文摘创新点语义识别与分类方法研究](https://qbxb.istic.ac.cn/fileup/HTML/2019-3-249.shtml) | `2.2` | 中文图情语境下可对文摘中的创新点进行语义识别与分类 | 必引 | 为“摘要中的创新贡献可被识别”提供中文支撑 |
| R13 | [学术全文本的学术创新贡献识别探索](https://qbxb.istic.ac.cn/CN/abstract/abstract325.shtml) | `2.2` | 学术创新贡献可作为显式识别对象 | 必引 | 直接支撑“贡献导向表示” |
| R14 | [程齐凯, 李鹏程, 张国标, 陆伟. 学术文本词汇功能识别——基于标题生成策略和注意力机制的问题方法抽取](https://qbxb.istic.ac.cn/CN/abstract/abstract378.shtml) | `2.2` | 问题/方法等核心功能单元可被自动识别 | 必引 | 适合用来支撑“高价值语义单元抽取” |
| R15 | [Liu X, Song R, Wang X, et al. Select, Read, and Write: A Multi-Agent Framework of Full-Text-based Related Work Generation](https://aclanthology.org/2025.findings-acl.366/) | `2.3` | 多智能体 related work generation 对本文最直接 | 必引 | 是 `2.3` 的主文献，应单独突出 |

## 2. 第二章补强文献

| 文献编号 | 文献 | 建议落位 | 主要支撑论点 | 优先级 | 使用备注 |
| --- | --- | --- | --- | --- | --- |
| R16 | [章成志, 张颖怡. 基于学术论文全文的研究方法实体自动识别研究](https://qbxb.istic.ac.cn/CN/10.3772/j.issn.1000-0135.2020.06.003) | `2.2` | 全文中的研究方法实体可被抽取为高价值知识单元 | 补强 | 如果 `2.2` 需要更强的全文语义识别支撑，可加入 |
| R17 | [张颖怡, 章成志. 基于学术论文全文的研究方法句自动抽取研究](https://qbxb.istic.ac.cn/CN/10.3772/j.issn.1000-0135.2020.06.008) | `2.2` | 方法句可作为句级知识单元被自动抽取 | 补强 | 适合与 `R16` 二选一或成组出现 |
| R18 | [Chamorro-Padial J, Rodríguez-Sánchez R. The Relevance of Title, Abstract, and Keywords for Scientific Paper Quality and Potential Impact](https://doi.org/10.1007/s11042-023-14451-9) | `2.2` | 标题、摘要与关键词对快速判断论文质量仍有价值 | 补强 | 适合放在 `2.2` 第一段，平衡对摘要的评价 |

## 3. 建议转移到其他章节的文献

| 文献编号 | 文献 | 建议落位 | 主要支撑论点 | 优先级 | 使用备注 |
| --- | --- | --- | --- | --- | --- |
| R19 | [Bao T, Nayeem M T, Rafiei D, et al. SurveyGen: Quality-Aware Scientific Survey Generation with Large Language Models](https://aclanthology.org/2025.emnlp-main.136/) | 第 `4` 章 | quality-aware generation、评价基准与资源 | 转移 | 若第二章篇幅紧，不建议留在第 2 章 |
| R20 | [Zheng L, Chiang W-L, Sheng Y, et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://proceedings.neurips.cc/paper_files/paper/2023/hash/91f18a1287b398d378ef22505bf41832-Abstract-Conference.html) | 第 `4` 章 | LLM-as-a-Judge 的有效性与偏差问题 | 转移 | 更适合服务评价设计 |
| R21 | [Stolfo A. Groundedness in Retrieval-augmented Long-form Generation: An Empirical Study](https://aclanthology.org/2024.findings-naacl.100/) | 第 `4` 章或第 `5` 章 | groundedness 与事实支撑风险 | 转移 | 更适合放在 groundedness 风险与结果分析部分 |

## 4. 使用建议

1. 第二章正文优先从 `R01-R15` 中选取 `15` 条左右形成最终文献表。
2. 若第二章篇幅偏紧，优先保留 `R01-R15`，把 `R16-R18` 留作补强。
3. 若全文总参考文献数不足，不要继续往第二章堆文献，应优先补第 4 章和第 5 章。
4. 当前主稿第二章小标题已缩短为 `2.1 自动综述生成任务演进`、`2.2 摘要与研究亮点信息单元`、`2.3 多阶段写作框架的启发`，后续引用落位应沿用这一口径。
