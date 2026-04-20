# 情报学报第二章相关研究材料重构 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将第二章相关工作材料从“检索方向文档”升级为“可直接写作的章节底稿 + 文献映射索引”。

**Architecture:** 保持现有 `docs/paper_jqxb/` 目录结构不变，只重写 `05_related_work_directions.md` 的内容定位，并新增一份文献映射表。所有改动都限制在论文写作材料层，不改主稿正文和实验文档。

**Tech Stack:** Markdown、PowerShell、`rg`、仓库内现有论文材料与公开文献链接。

---

### Task 1: 写入设计与计划文档

**Files:**
- Create: `docs/plans/2026-04-20-jqxb-chapter2-related-work-design.md`
- Create: `docs/plans/2026-04-20-jqxb-chapter2-related-work-implementation-plan.md`

**Step 1: 整理已确认需求**

明确以下约束：

1. 第二章采用 `2.1 / 2.2 / 2.3` 三段式边界。
2. 文献池按 `必引 / 补强 / 转移` 管理。
3. 本轮不改主稿正文，只改材料文档。

**Step 2: 写入设计文档**

在设计文档中说明：

1. 当前问题
2. 重构目标
3. 章节边界与文献分层策略
4. 受影响文件、非目标与验收标准

**Step 3: 写入实施计划**

在实施计划中明确后续文档改动任务、检查命令与完成条件。

**Step 4: 检查文件已生成**

Run:

```powershell
Get-Content docs/plans/2026-04-20-jqxb-chapter2-related-work-design.md -Encoding utf8
Get-Content docs/plans/2026-04-20-jqxb-chapter2-related-work-implementation-plan.md -Encoding utf8
```

Expected:

1. 两份文档均存在
2. 标题、目标与范围完整

### Task 2: 重构第二章相关工作底稿

**Files:**
- Modify: `docs/paper_jqxb/05_related_work_directions.md`

**Step 1: 明确新文档结构**

新结构应包含：

1. 文档定位与使用方式
2. 第二章推荐结构
3. `2.1 / 2.2 / 2.3` 各节的论点职责、段落建议和核心文献
4. 建议移出第二章的文献
5. 全文参考文献分布建议

**Step 2: 写入重构内容**

实现要求：

1. 明确解决 `2.1` 与 `2.3` 文献重叠问题。
2. 加入中文图情语境补强文献。
3. 给出第二章目标文献数和全文参考文献分工建议。
4. 注释和说明统一使用中文。

**Step 3: 检查内容是否完成重构**

Run:

```powershell
rg -n "2.1 自动综述生成与科学长文本生成任务演进|2.2 摘要、贡献摘要与研究亮点作为论文信息单元|2.3 多阶段/多智能体学术写作框架及其对输入增强的启发|转移到第 4 章|15-16" docs/paper_jqxb/05_related_work_directions.md
```

Expected:

1. 新的三段式结构已落地
2. 已出现第二章文献数与章节转移建议

### Task 3: 新建第二章文献映射文档

**Files:**
- Create: `docs/paper_jqxb/12_chapter2_reference_map.md`

**Step 1: 设计映射表字段**

映射表至少包含：

1. 文献编号
2. 文献名称与链接
3. 建议章节落位
4. 支撑论点
5. 优先级
6. 使用备注

**Step 2: 写入核心文献映射**

实现要求：

1. 覆盖第二章建议保留的核心文献。
2. 单列建议移到第 4 章或第 5 章的文献。
3. 保证同一篇文献的职责描述清楚，不让其跨节泛用。

**Step 3: 检查映射表完整性**

Run:

```powershell
rg -n "R01|必引|补强|转移|第 4 章|第 5 章" docs/paper_jqxb/12_chapter2_reference_map.md
```

Expected:

1. 编号体系完整
2. 三类优先级已出现
3. 已包含跨章节转移说明

### Task 4: 更新 paper_jqxb 目录说明

**Files:**
- Modify: `docs/paper_jqxb/README.md`

**Step 1: 更新目录项**

需要：

1. 调整 `05_related_work_directions.md` 的用途描述。
2. 新增 `12_chapter2_reference_map.md` 条目。
3. 顺延后续编号并保持链接正确。

**Step 2: 更新当前状态说明**

增加一句说明：

1. 第二章相关工作底稿与文献映射已单独整理，可直接支持后续正文写作。

**Step 3: 检查目录说明是否一致**

Run:

```powershell
rg -n "05_related_work_directions|12_chapter2_reference_map|第二章相关工作底稿与文献映射" docs/paper_jqxb/README.md
```

Expected:

1. 新条目已登记
2. 用途描述与实际文件一致

### Task 5: 核对文档影响范围

**Files:**
- Verify: `README.md`
- Verify: `docs/architecture/current-system-architecture.md`
- Verify: `docs/architecture/agent-io-contracts.md`

**Step 1: 评估是否需要同步**

判断标准：

1. 是否新增或删除关键脚本
2. 是否改动项目结构、数据流或核心数据契约
3. 是否改动 agent 合同或文档导出规则

**Step 2: 记录结论**

若以上均未发生，则保持这些文件不改，并在最终说明中交代“已评估，无需同步更新”。

**Step 3: 最终核对**

Run:

```powershell
git diff -- docs/paper_jqxb docs/plans
```

Expected:

1. 改动只集中在论文材料与计划文档
2. 未误改主稿正文以外的无关文件
