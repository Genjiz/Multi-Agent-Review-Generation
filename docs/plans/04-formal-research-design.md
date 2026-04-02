# 正式研究设计稿（RQ/H/变量/实验协议/结果表模板）

## 0. 说明：这是不是“通用模板”？

这是学术实证研究中非常常见的一套结构，但不是机械统一格式。  
它的通用性在于：`研究问题 -> 可检验假设 -> 可操作变量 -> 可复现实验协议 -> 可比较结果表`。  
不同学科会在指标、统计方法、伦理规范上做适配；本稿是面向你当前 IPM 目标的定制版本。

---

## 1. 研究问题（RQ）与假设（H）

## 1.1 研究问题（RQ）

1. `RQ1`：在自动综述任务中，引入 research highlights 是否能显著提升综述质量（覆盖、综合、结构、可靠性）？
2. `RQ2`：多智能体框架相比单代理是否能显著提升自动综述质量？
3. `RQ3`：highlights 与多智能体之间是否存在交互效应？
4. `RQ4`：在固定框架下，哪种 highlights 表征与注入机制组合最有效？
5. `RQ5`：该系统是否能为科研人员提供可感知的阅读与认知辅助价值？

## 1.2 假设（H）

1. `H1`：`abstract + highlights` 相较 `abstract-only` 在关键维度上表现更好。
2. `H2`：多智能体框架相较单代理在关键维度上表现更好。
3. `H3`：highlights 与多智能体存在正向交互效应（检验项，不预设必然显著）。
4. `H4`：结构化程度更高、证据约束更强的表征（如 R5）在引用可靠性上优于低结构化表征（如 R1）。
5. `H5`：在 A 粒度引用约束下，所提框架在“可追溯性+可读性”两方面可同时维持优势。

---

## 2. 变量定义与操作化（Variables）

## 2.1 自变量（Independent Variables）

1. `Architecture`：Single-Agent vs Multi-Agent
2. `Input Setting`：Abstract-only vs Abstract+Highlights
3. `Representation`（开发阶段）：R1 / R3 / R5
4. `Injection`（开发阶段）：I2 / I3 / I4

## 2.2 因变量（Dependent Variables）

1. 覆盖质量：coverage
2. 贡献识别：contribution recognition
3. 跨文献综合：cross-paper synthesis
4. 结构质量：structure quality
5. 研究空白质量：research gap quality
6. 事实可靠性：faithfulness/grounding
7. 学术可读性：academic readability
8. 引用质量：
   - claim-level citation coverage
   - unsupported claim rate
   - citation correctness
   - citation placement quality
   - reference consistency

## 2.3 控制变量（Control Variables）

1. topic 范围与语料规模（每 topic 30-50 篇）
2. 输出长度（3000-5000 词）
3. 输出结构模板（引言/主题比较/关键发现/空白/未来方向/结论）
4. A 粒度引用约束与统一引用校验规则
5. 基础模型版本、温度、max tokens、系统提示词版本
6. 局部循环最大轮次

## 2.4 协变量/分层因素（可选）

1. topic 难度（边界清晰 vs 交叉复杂）
2. 论文集规模（30 / 40 / 50）
3. 是否存在作者原始 highlights

---

## 3. 数据与样本设计

## 3.1 Topic 采样建议

1. 主实验 topic 数量：12-20
2. 人工评测 topic 数量：6-8（从主实验抽样）
3. 每个 topic 论文数：30-50

## 3.2 数据拆分

1. `Development Set`：用于 3×3 粗筛和精筛
2. `Main Evaluation Set`：用于 2×2 主实验，禁止反向调参
3. `Optional Subset`：有作者原始 highlights 的子集（补充实验）

## 3.3 数据记录字段（最小集合）

1. paper_id
2. title
3. abstract
4. auto_highlights
5. (optional) author_highlights
6. metadata（year, venue, doi）
7. reference_entry（用于文末参考文献表）

---

## 4. 实验协议（Protocol）

## 4.1 阶段 A：机制开发实验（必做）

### A1. 3×3 粗筛

组合：

1. 表征：R1/R3/R5
2. 注入：I2/I3/I4

执行：

1. 在固定多智能体骨架下跑 9 组组合
2. 默认运行完整综述流程
3. 每组至少 3 次独立运行（不同随机种子）
4. 记录多维指标，特别是引用质量指标

输出：

1. 粗筛结果表
2. Top 组合候选（默认保留 Top-3，资源紧张可保留 Top-2）

### A2. 两阶段精筛

1. 精筛 A：在领先组合周围细化表征配置
2. 精筛 B：固定最佳表征后细化注入细节

建议停止准则（可调整）：

1. 连续两轮改动整体核心指标增益 < 1%
2. 或达到预设最大精筛轮次

## 4.2 阶段 B：主实验（必做）

采用 2×2 因子实验：

1. 单代理 + abstract-only
2. 单代理 + abstract+highlights
3. 多智能体 + abstract-only
4. 多智能体 + abstract+highlights

每个条件建议：

1. 每 topic 至少 3 次运行
2. 固定提示词与配置版本
3. 输出需满足 A 粒度引用约束与一致性校验

## 4.3 阶段 C：补充实验（建议）

1. 作者原始 highlights vs 自动生成 highlights（子集）
2. 跨模型鲁棒性（至少 1 个额外模型家族）
3. topic 难度与规模敏感性分析

---

## 5. 局部循环执行协议

## 5.1 Loop A（规划循环）

触发：

1. 覆盖缺失
2. 章节冲突
3. 引用槽位不足

动作：

1. Auditor 产出结构问题单
2. Planner 重写大纲与章节目标

## 5.2 Loop B（章节循环）

触发：

1. 章节偏题
2. claim 支撑不足
3. 关键论断漏引/错引

动作：

1. Auditor 产出章节问题单
2. Section Writer 仅修订对应章节

## 5.3 Loop C（全局叙事循环）

触发：

1. 引言/结论与正文不一致
2. 引言/结论存在无支撑引用

动作：

1. Auditor 产出全局一致性报告
2. Intro/Conclusion Writer 局部修订

建议最大轮次：

1. Loop A：2
2. Loop B：每章 2
3. Loop C：1-2

---

## 6. 评测协议

## 6.1 自动评测

1. 结构与覆盖类指标
2. 语义综合类指标
3. 引用质量自动指标

## 6.2 人工评测

评分维度建议（Likert 1-5）：

1. 覆盖完整性
2. 跨文献比较深度
3. 结构逻辑性
4. 研究空白质量
5. 事实可靠性
6. 引用准确性
7. 学术可读性
8. 科研辅助价值

评测要求：

1. 双评审以上
2. 报告一致性（如 Cohen’s kappa 或 Krippendorff’s alpha）

## 6.3 引用专项抽检

对每篇综述抽样关键论断，人工核验：

1. 是否有引用
2. 引用是否指向正确文献
3. 引用位置是否对应论断
4. 文内与文末是否一致

---

## 7. 统计分析计划

## 7.1 主分析

1. 2×2 因子效应分析（主效应 + 交互效应）
2. 多指标比较时做多重比较校正（如 FDR）
3. 报告均值、标准差、置信区间与效应量

## 7.2 稳健性分析

1. topic 分层分析
2. seed 波动分析
3. 引用质量与整体质量相关性分析

---

## 8. 结果表模板（可直接用于论文）

## 8.1 表 1：数据集统计

| Topic | #Papers | Year Range | #With Author Highlights | #With Auto Highlights |
|---|---:|---|---:|---:|
| T1 |  |  |  |  |
| ... |  |  |  |  |

## 8.2 表 2：3×3 粗筛结果

| Representation | Injection | Coverage | Synthesis | Structure | Citation Correctness | Unsupported Claim Rate | Overall Rank |
|---|---|---:|---:|---:|---:|---:|---:|
| R1 | I2 |  |  |  |  |  |  |
| R1 | I3 |  |  |  |  |  |  |
| ... | ... |  |  |  |  |  |  |

## 8.3 表 3：主实验 2×2 结果

| Condition | Coverage | Synthesis | Structure | Grounding | Citation Quality Composite | Human Overall | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| Single + Abstract |  |  |  |  |  |  |  |
| Single + Abs+HL |  |  |  |  |  |  |  |
| Multi + Abstract |  |  |  |  |  |  |  |
| Multi + Abs+HL |  |  |  |  |  |  |  |

## 8.4 表 4：主效应与交互效应统计

| Metric | Architecture Main Effect | Input Main Effect | Interaction Effect | p-value | Effect Size |
|---|---:|---:|---:|---:|---:|
| Coverage |  |  |  |  |  |
| Synthesis |  |  |  |  |  |
| Citation Correctness |  |  |  |  |  |

## 8.5 表 5：引用专项评测

| Condition | Claim-level Citation Coverage | Citation Correctness | Citation Placement Quality | Reference Consistency | Unsupported Claim Rate |
|---|---:|---:|---:|---:|---:|
| Single + Abstract |  |  |  |  |  |
| ... |  |  |  |  |  |

## 8.6 表 6：人工评测

| Condition | Completeness | Comparative Depth | Logic | Gap Quality | Citation Accuracy | Readability | Research Utility |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single + Abstract |  |  |  |  |  |  |  |
| ... |  |  |  |  |  |  |  |

## 8.7 表 7：失败案例分类

| Error Type | Definition | Frequency | Typical Trigger | Mitigation |
|---|---|---:|---|---|
| Missing Citation | 关键论断漏引 |  |  |  |
| Wrong Citation | 引错文献 |  |  |  |
| Unsupported Claim | 无支撑论断 |  |  |  |
| Structural Drift | 章节偏题 |  |  |  |

---

## 9. 复现与交付清单

1. 固定版本的 prompts 与配置
2. 每轮实验的输入清单和输出日志
3. claim-citation 映射中间文件
4. 评测脚本与评分 rubric
5. 主要结果表与失败案例库

---

## 10. 从本稿到论文的映射

1. 本稿第1-2节 -> 论文中的 Research Questions / Hypotheses / Method Overview
2. 本稿第3-5节 -> 论文中的 Data / Framework / Experimental Setup
3. 本稿第6-8节 -> 论文中的 Evaluation / Results / Analysis
4. 本稿第9节 -> 论文中的 Reproducibility / Appendix

