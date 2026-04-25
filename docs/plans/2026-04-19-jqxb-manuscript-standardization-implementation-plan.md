# 情报学报论文标准化改稿 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 完成情报学报论文材料的标准化改稿，清理内部术语、补齐图位与提示词，并产出模板版 `.docx` 成稿。

**Architecture:** 先统一改稿边界和章节结构，再同步更新正文草稿、提纲与实验说明文档，最后迁移模板并生成格式化成稿。整体以现有实验结果为基础，不新增研究结论，只改善表达、组织和成稿形态。

**Tech Stack:** Markdown、PowerShell、Python（`mac_auto_review` 环境）、`python-docx` 或等效文档处理库

---

### Task 1: 清理正文主线与章节结构

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`

**Step 1: 重构章节编号与主线**

将正文调整为更标准的期刊结构，重点把“研究问题与总体思路”融入引言和方法过渡。

**Step 2: 清理内部实现术语**

删除或自然化改写 `R1`、`all_highlight_consumers`、表征方式、注入方式等表述。

**Step 3: 提升论文体表达**

统一摘要、引言、方法、结果、讨论和结论的学术写法，减少工程口吻。

**Step 4: 自查一致性**

核对四组实验条件、结论边界和评价维度前后一致。

### Task 2: 同步更新配套 Markdown 材料

**Files:**
- Modify: `docs/paper_jqxb/02_outline_and_claims.md`
- Modify: `docs/paper_jqxb/04_experiment_design.md`
- Modify: `docs/paper_jqxb/README.md`

**Step 1: 同步提纲**

更新提纲中的章节结构建议、关键图表清单和写作注意点。

**Step 2: 同步实验文档**

将实验说明中的内部术语改写为论文读者可理解的自然语言。

**Step 3: 同步目录说明**

在论文资料 README 中补充模板位置、输出目录和图片提示词文档入口。

### Task 3: 新增图位与提示词文档

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`
- Add: `docs/paper_jqxb/11_figure_generation_prompts.md`

**Step 1: 在正文中插入图位**

为研究框架图、生成流程图、实验设计与评价图预留位置并写清图意。

**Step 2: 编写图片提示词**

为每张图提供详细生成提示词、元素清单、版式建议和负面约束。

### Task 4: 迁移模板并生成 `.docx` 成稿

**Files:**
- Move: `论文模板_中文.docx`
- Create: `docs/paper_jqxb/templates/论文模板_中文.docx`
- Create: `docs/paper_jqxb/output/多智能体驱动与研究亮点增强的综述自动生成研究_模板成稿.docx`

**Step 1: 整理目录**

创建模板与输出目录，将模板迁移到论文资料目录内。

**Step 2: 生成成稿**

使用模板要求整理题名、摘要、关键词、英文信息、正文与参考文献区块，未定信息保留 `[待补]`。

**Step 3: 进行文件级验证**

确认 `.docx` 文件可生成、目标路径存在、文件名和目录结构符合预期。

### Task 5: 完成核对与说明

**Files:**
- Review: `docs/paper_jqxb/*`
- Review: `docs/plans/2026-04-19-jqxb-manuscript-standardization-design.md`
- Review: `docs/plans/2026-04-19-jqxb-manuscript-standardization-implementation-plan.md`

**Step 1: 搜索残留术语**

检查 `R1`、`all_highlight_consumers`、表征方式、注入方式等词是否仍残留在对外论文材料中。

**Step 2: 评估文档联动更新需求**

确认是否需要同步更新 `README.md`、`docs/architecture/current-system-architecture.md`、`docs/architecture/agent-io-contracts.md` 与 `docs/plans/07-target-multi-agent-implementation-spec.md`。

**Step 3: 形成交付说明**

汇总改动内容、产物路径、验证结果与尚待补齐项。
