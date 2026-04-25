# 情报学报论文第四、五章双轨改写 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将论文第四、五章重构为正式实验框架，并同步维护过程文档与最终 `.docx` 成稿的双轨口径。

**Architecture:** 仓库内 Markdown 论文材料与配套文档采用 `B` 方案，保留实验执行状态说明；最终 `.docx` 成稿采用 `A` 方案，删除阶段性措辞，仅保留正式占位结构。文档之间通过统一章节结构、术语口径和表格编号保持一致。

**Tech Stack:** Markdown、DOCX（`python-docx`）、PowerShell、Python 3.11（`mac_auto_review` 环境）

---

### Task 1: 重写论文主稿第四、五章骨架

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`

**Step 1: 梳理现有第四、五章中需要删除的旧口径**

检查并移除：

1. `主 judge`
2. `topic_001`
3. 单主题阶段性结果主导正文的写法
4. 将执行态说明混入正式结果段的写法

**Step 2: 重写第四章为正式实验设计结构**

目标章节：

1. `4.1 实验数据与样本来源`
2. `4.2 实验矩阵与可比性控制`
3. `4.3 评价体系与统计报告方式`

**Step 3: 重写第五章为可伸缩结果结构**

目标章节：

1. `5.1 多模型评价器绝对评分结果`
2. `5.2 分维度结果与生成架构差异分析`
3. `5.3 补充性证据分析`
4. `5.4 典型案例与边界讨论`

**Step 4: 在主稿中保留 B 方案执行状态说明**

仅在合适位置写明：

1. 当前三种模型真实流量实验仍在推进
2. 部分多模型评价器结果已产生
3. 专家角色模拟评价尚未完成

**Step 5: 人工检查章节标题、表格编号与术语一致性**

检查关键词：

1. `Elsevier`
2. `自然语言处理关键任务与方法研究`
3. `多模型评价器绝对评分`
4. `专家角色模拟评价`

### Task 2: 更新配套论文材料文档

**Files:**
- Modify: `docs/paper_jqxb/02_outline_and_claims.md`
- Modify: `docs/paper_jqxb/09_result_table_templates.md`
- Modify: `docs/paper_jqxb/10_experiment_runbook.md`
- Modify: `docs/paper_jqxb/README.md`

**Step 1: 更新提纲文档**

同步第四、五章新结构、图表职责和当前状态。

**Step 2: 更新结果表模板**

确保正式表格体系覆盖：

1. 实验矩阵
2. 评价体系
3. 多模型评价器结果
4. 成对比较
5. 审计结果
6. 专家角色模拟评价
7. 一致性与稳定性

**Step 3: 更新实验运行手册**

改写为“正式实验如何执行 + 当前哪些部分已完成/未完成”的 `B` 方案口径。

**Step 4: 更新目录说明**

在 `README.md` 中说明第四、五章已经重构为正式实验框架稿，具体数值待回填。

### Task 3: 同步更新最终 `.docx` 成稿

**Files:**
- Modify: `docs/paper_jqxb/output/多智能体驱动与研究亮点增强的综述自动生成研究_模板成稿.docx`
- Create/Delete (temporary): `tmp_update_paper_docx.py`

**Step 1: 编写最小脚本更新 `.docx` 段落**

脚本职责：

1. 定位第四、五章相关段落
2. 用 `A` 方案终稿口径替换正文
3. 保留表格/分析占位
4. 删除阶段性执行说明

**Step 2: 在 `mac_auto_review` 环境运行脚本**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python tmp_update_paper_docx.py
```

Expected:

1. `.docx` 成功保存
2. 第四、五章替换完成

**Step 3: 删除临时脚本**

避免将一次性 DOCX 更新脚本残留在仓库中。

### Task 4: 验证修改结果

**Files:**
- Verify: `docs/paper_jqxb/03_manuscript_draft.md`
- Verify: `docs/paper_jqxb/02_outline_and_claims.md`
- Verify: `docs/paper_jqxb/09_result_table_templates.md`
- Verify: `docs/paper_jqxb/10_experiment_runbook.md`
- Verify: `docs/paper_jqxb/README.md`
- Verify: `docs/paper_jqxb/output/多智能体驱动与研究亮点增强的综述自动生成研究_模板成稿.docx`

**Step 1: 验证 Markdown 关键语句**

Run targeted search to confirm：

1. 删除旧术语 `主 judge`
2. 删除 `topic_001`
3. 新增 `Elsevier`
4. 新增主题全称

**Step 2: 验证 `.docx` 关键段落**

使用 `python-docx` 检查：

1. 第四、五章标题存在
2. 不再出现阶段性措辞
3. 新术语存在

**Step 3: 检查 git diff**

确认仅修改目标文档，不误触其他实现文件。
