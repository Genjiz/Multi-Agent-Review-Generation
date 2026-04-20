# 情报学报论文第 3 节重构实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将论文第 3 节重构为“总体研究框架 / 多智能体协作与生成工作流 / 研究亮点信息的增强注入策略”，并同步修正图 1、图 2 的图示职责与第 4 节的实验设计边界。

**Architecture:** 本次实施只修改论文写作材料，不改动运行代码。核心做法是先调整主稿中第 3 节与第 4 节的章节边界，再同步更新插图提示词，最后核对相关文档是否仍与当前写作结构一致。

**Tech Stack:** Markdown、PowerShell UTF-8 文本检查、人工一致性核对

---

### Task 1: 重写主稿的方法章节结构

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`

**Step 1: 调整第 3 节标题与小节命名**

将以下标题改为新结构：

1. `3 研究设计与方法` -> `3 研究框架与方法`
2. `3.1 研究场景与比较思路` -> `3.1 总体研究框架`
3. `3.2 输入数据组织与研究亮点处理` -> `3.3 研究亮点信息的增强注入策略`
4. `3.3 多智能体自动综述生成框架` -> `3.2 多智能体协作与生成工作流`

**Step 2: 重写 3.1 与 3.3 的段落表述**

要求：

1. 3.1 使用宏观研究框架语言，不使用过强的实验矩阵措辞。
2. 3.3 将研究亮点写成机制补充，明确其在各阶段的消费方式。

**Step 3: 移出原 3.4 内容**

将原 `3.4 单智能体基线与可比性控制` 的内容迁移到第 4 节，并删除第 3 节中的该小节。

**Step 4: 检查图 1、图 2 占位文案**

确保图注占位与新章节意图一致，不再在图 1 中出现评价证据表述。

**Step 5: 核对结果**

Run:

```powershell
$path='docs/paper_jqxb/03_manuscript_draft.md'
$lines=Get-Content $path -Encoding utf8
for($i=0;$i -lt $lines.Length;$i++){
  if($lines[$i] -match '^(##|###) ' -or $lines[$i] -match '图 1|图 2|可比性控制'){
    '{0,4}: {1}' -f ($i+1), $lines[$i]
  }
}
```

Expected: 第 3 节只保留三个小节，图 1/图 2 占位文案与新结构一致，原 3.4 不再存在。

### Task 2: 调整实验设计章节边界

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`

**Step 1: 扩展 4.1 小节**

将 4.1 改写为同时覆盖实验条件、单智能体基线设置与可比性控制。

**Step 2: 保留当前真实结果来源说明**

确保 live 运行来源与当前结果规模说明仍保留在 4.1 中，不与方法章节混杂。

**Step 3: 核对实验章节上下文**

确认第 4 节继续承接表 1 与图 3，不与第 3 节重复解释方法机制。

### Task 3: 更新图示提示词文档

**Files:**
- Modify: `docs/paper_jqxb/11_figure_generation_prompts.md`

**Step 1: 重写图 1 说明**

要求：

1. 只保留总体研究框架内容。
2. 去掉评价证据与四组实验条件标签。

**Step 2: 重写图 2 说明**

要求：

1. 标题体现“协作生成工作流”和“研究亮点信息注入路径”双重职责。
2. 细化研究亮点进入六阶段的可视化要求。

**Step 3: 保持图 3 不变**

确保图 3 仍专门服务第 4 节实验设计与评价证据说明。

**Step 4: 核对结果**

Run:

```powershell
Get-Content docs/paper_jqxb/11_figure_generation_prompts.md -Encoding utf8 |
  Select-String '图 1|图 2|图 3|评价证据|注入路径'
```

Expected: 图 1 只描述框架，图 2 描述工作流与注入路径，图 3 继续描述实验设计。

### Task 4: 文档影响评估与收尾验证

**Files:**
- Check: `docs/paper_jqxb/README.md`
- Check: `README.md`
- Check: `docs/architecture/current-system-architecture.md`
- Check: `docs/architecture/agent-io-contracts.md`
- Check: `docs/plans/07-target-multi-agent-implementation-spec.md`

**Step 1: 逐项评估是否需要更新**

按仓库约束判断此次变更是否影响目录结构、运行方式、系统架构、agent I/O 合同或目标规范。

**Step 2: 记录结论**

在交付说明中明确哪些文档无需改动，以及原因。

**Step 3: 最终核对**

Run:

```powershell
Get-Content docs/paper_jqxb/03_manuscript_draft.md -Encoding utf8 | Select-Object -First 170
Get-Content docs/paper_jqxb/11_figure_generation_prompts.md -Encoding utf8 | Select-Object -First 220
```

Expected: 方法部分、实验部分与图示说明的分工一致，无明显旧标题残留。
