# Agent Contract Model Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 agent 输入输出结构收口到 Python 合同模型，并逐步把 prompt 降为行为说明层、schema 降为派生物或兼容层。

**Architecture:** 在 `review_pipeline/agent_contracts/` 下建立以 `Pydantic BaseModel` 为核心的合同模型层，先复用通用结构，再按 `planner -> comparator -> section_writer -> intro_conclusion_writer -> auditor` 顺序逐步迁移。`adapter` 负责从输出合同模型生成格式说明并解析模型输出；`orchestrator` 负责用输入合同模型组装 payload 并保留现有串行编排。

**Tech Stack:** Python, Pydantic, unittest, 现有 `review_pipeline` 包层、现有 prompt 与 schema 兼容层

## 2026-03-22 修订说明

本实施计划默认采用以下新决策：

1. `PlannerOutput` 不再包含 `claim_slots`。
2. `CoveragePlanItem` 不再包含 `comparison_dimensions`。
3. `Planner` 仅保留 `sections / coverage_plan / constraints` 三类核心输出。
4. `Comparator` 负责最终比较维度与比较性论断组织：
   - `ComparatorOutput.dimensions` 保留为最终比较维度真值
   - `ComparisonMatrixItem` 不再使用 `source_claim_ids`
   - `ComparisonMatrixItem` 与 `ClaimBankItem` 改为显式带 `section_id`
5. 本文后续如仍出现旧的 `claim_slots / source_claim_ids / coverage_plan.comparison_dimensions` 示例，应以本修订说明为准。

---

### Task 1: 准备合同模型基础设施

**Files:**
- Create: `review_pipeline/agent_contracts/__init__.py`
- Create: `review_pipeline/agent_contracts/common.py`
- Test: `tests/test_agent_contracts_common.py`

**Step 1: 写失败测试，锁定通用模型的基本约束**

```python
from unittest import TestCase

from review_pipeline.agent_contracts.common import HighlightStrategy, PaperRecord


class TestCommonContracts(TestCase):
    def test_highlight_strategy_requires_core_fields(self):
        with self.assertRaises(Exception):
            HighlightStrategy(strategy_id="x")

    def test_paper_record_accepts_basic_topic_input(self):
        record = PaperRecord(
            paper_id="paper_001",
            title="Example",
            abstract="Abstract",
            auto_highlights=["a", "b"],
        )
        self.assertEqual(record.paper_id, "paper_001")
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_common -v
```

Expected:

```text
FAIL or ERROR because review_pipeline.agent_contracts.common does not exist yet
```

**Step 3: 写最小实现**

```python
from typing import Any, Literal

from pydantic import BaseModel, Field


class HighlightStrategy(BaseModel):
    strategy_id: str = Field(description="本次高亮策略的唯一标识")
    representation: Literal["raw_bullets", "compressed_claims", "hybrid"] = Field(
        description="高亮信息的表征方式"
    )
    source: Literal["auto_highlights", "author_highlights", "mixed"] = Field(
        description="高亮来源"
    )
    injection_mode: str = Field(description="高亮注入到哪些 agent")
    planner_view: str | None = Field(
        default=None,
        description="planner 如何组合使用 abstract 与 highlights",
    )
    notes: str | None = Field(default=None, description="补充说明")


class PaperRecord(BaseModel):
    paper_id: str = Field(description="论文唯一标识")
    title: str = Field(description="论文标题")
    abstract: str = Field(description="论文摘要")
    auto_highlights: list[str] | None = Field(default=None, description="自动生成的高亮")
    author_highlights: list[str] | None = Field(default=None, description="作者原始高亮")
    metadata: dict[str, Any] | None = Field(default=None, description="论文元数据")
    reference_entry: str | None = Field(default=None, description="参考文献条目文本")
```

**Step 4: 运行测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_common -v
```

Expected:

```text
PASS
```

**Step 5: 提交**

当前工作区不是 git 仓库，跳过提交。  
如果后续进入 git 仓库，建议提交信息：

```bash
git commit -m "feat: add common agent contract models"
```

---

### Task 2: 增加格式说明与 schema 导出辅助层

**Files:**
- Create: `review_pipeline/agent_contracts/format_instructions.py`
- Create: `review_pipeline/agent_contracts/schema_export.py`
- Test: `tests/test_agent_contract_format_instructions.py`

**Step 1: 写失败测试，锁定格式说明与 schema 导出行为**

```python
from unittest import TestCase

from review_pipeline.agent_contracts.common import HighlightStrategy
from review_pipeline.agent_contracts.format_instructions import render_model_instructions
from review_pipeline.agent_contracts.schema_export import export_model_schema


class TestContractHelpers(TestCase):
    def test_render_model_instructions_includes_field_descriptions(self):
        text = render_model_instructions(HighlightStrategy)
        self.assertIn("strategy_id", text)
        self.assertIn("本次高亮策略的唯一标识", text)

    def test_export_model_schema_returns_object_schema(self):
        schema = export_model_schema(HighlightStrategy)
        self.assertEqual(schema["type"], "object")
        self.assertIn("properties", schema)
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_format_instructions -v
```

Expected:

```text
FAIL or ERROR because helper modules do not exist yet
```

**Step 3: 写最小实现**

```python
from pydantic import BaseModel


def export_model_schema(model_cls: type[BaseModel]) -> dict:
    return model_cls.model_json_schema()


def render_model_instructions(model_cls: type[BaseModel]) -> str:
    schema = model_cls.model_json_schema()
    lines = ["Output must be a single JSON object with these fields:"]
    for name, spec in schema.get("properties", {}).items():
        desc = spec.get("description", "")
        lines.append(f"- {name}: {desc}".rstrip())
    return "\n".join(lines)
```

**Step 4: 运行测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_format_instructions -v
```

Expected:

```text
PASS
```

**Step 5: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "feat: add contract instruction and schema export helpers"
```

---

### Task 3: 迁移 `planner` 合同模型并打通调用链

**Files:**
- Create: `review_pipeline/agent_contracts/planner.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/llm/adapter.py`
- Modify: `prompts/planner.md`
- Test: `tests/test_agent_contracts_planner.py`
- Test: `tests/test_pipeline_orchestrator.py`
- Test: `tests/test_llm_adapter.py`

**Step 1: 写失败测试，锁定 `planner` 输入输出模型**

```python
from unittest import TestCase

from review_pipeline.agent_contracts.planner import ClaimSlot, PlannerInput, PlannerOutput


class TestPlannerContracts(TestCase):
    def test_claim_slot_description_is_required(self):
        with self.assertRaises(Exception):
            ClaimSlot(slot_id="slot_1", section_id="sec_1", claim_type="comparison", must_cite=True)

    def test_planner_output_accepts_sections_coverage_and_claim_slots(self):
        output = PlannerOutput(
            version=1,
            topic_id="topic_001",
            generated_at_utc="2026-01-01T00:00:00Z",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "raw_bullets",
                "source": "auto_highlights",
                "injection_mode": "planner_and_writer",
            },
            sections=[],
            coverage_plan=[],
            claim_slots=[],
            constraints={"target_words_min": 3000, "target_words_max": 5000, "required_sections": []},
        )
        self.assertEqual(output.version, 1)
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_planner -v
```

Expected:

```text
FAIL or ERROR because planner contract module does not exist yet
```

**Step 3: 写最小实现并接入 `planner` 调用链**

实现要点：

```python
# review_pipeline/agent_contracts/planner.py
class PlannerConstraints(BaseModel): ...
class SubsectionPlan(BaseModel): ...
class SectionPlan(BaseModel): ...
class CoveragePlanItem(BaseModel): ...
class ClaimSlot(BaseModel): ...
class PlannerInput(BaseModel): ...
class PlannerOutput(BaseModel): ...
```

```python
# review_pipeline/llm/adapter.py
def invoke_json(..., format_instructions: str | None = None) -> dict[str, Any]:
    request = (
        f"{prompt_text}\n\n"
        f"{format_instructions}\n\n"
        f"# Runtime Input ({agent_name})\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n"
        "Return ONLY one JSON object."
    )
```

```python
# review_pipeline/orchestrator.py
planner_input = PlannerInput(...)
planner_out = PlannerOutput.model_validate(
    invoke_stage("planner", planner_input.model_dump(mode="json"))
)
```

`prompts/planner.md` 中要删除手写完整 JSON 模板，保留：

1. agent 角色
2. 行为规则
3. 对 `sections / coverage_plan / claim_slots` 的语义提醒

**Step 4: 运行相关测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_planner tests.test_pipeline_orchestrator tests.test_llm_adapter -v
```

Expected:

```text
PASS
```

**Step 5: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "feat: migrate planner to contract models"
```

---

### Task 4: 迁移 `comparator` 与 `section_writer`

**Files:**
- Create: `review_pipeline/agent_contracts/comparator.py`
- Create: `review_pipeline/agent_contracts/section_writer.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/llm/adapter.py`
- Modify: `prompts/comparator.md`
- Modify: `prompts/section_writer.md`
- Test: `tests/test_agent_contracts_comparator.py`
- Test: `tests/test_agent_contracts_section_writer.py`
- Test: `tests/test_pipeline_orchestrator.py`

**Step 1: 写失败测试，锁定跨阶段共享对象边界**

```python
from unittest import TestCase

from review_pipeline.agent_contracts.comparator import ComparatorOutput
from review_pipeline.agent_contracts.section_writer import SectionWriterInput


class TestComparatorContracts(TestCase):
    def test_comparison_matrix_item_keeps_source_claim_ids(self):
        output = ComparatorOutput(...)
        self.assertEqual(output.items[0].source_claim_ids, ["slot_1"])


class TestSectionWriterContracts(TestCase):
    def test_section_writer_input_accepts_comparison_matrix_and_reference_registry(self):
        payload = SectionWriterInput(...)
        self.assertIsNotNone(payload.comparison_matrix)
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_contracts_section_writer -v
```

Expected:

```text
FAIL or ERROR because modules do not exist yet
```

**Step 3: 写最小实现并接入主流程**

实现要点：

1. `ComparatorOutput` 固定 `dimensions / items / claim_bank / evidence_bank`
2. `SectionWriterOutput` 固定 `section_drafts / claim_citation`
3. `ClaimCitation` 复用 `common.py` 中共享模型
4. `orchestrator.py` 中用 `model_dump()` 组织输入、用 `model_validate()` 解析输出
5. `prompts/comparator.md` 与 `prompts/section_writer.md` 删去冗长模板，只保留行为规则与字段语义提醒

**Step 4: 运行相关测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_contracts_section_writer tests.test_pipeline_orchestrator -v
```

Expected:

```text
PASS
```

**Step 5: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "feat: migrate comparator and section writer contracts"
```

---

### Task 5: 迁移 `intro_conclusion_writer` 与 `auditor`

**Files:**
- Create: `review_pipeline/agent_contracts/intro_conclusion_writer.py`
- Create: `review_pipeline/agent_contracts/auditor.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `prompts/intro_conclusion_writer.md`
- Modify: `prompts/auditor.md`
- Test: `tests/test_agent_contracts_intro_conclusion_writer.py`
- Test: `tests/test_agent_contracts_auditor.py`
- Test: `tests/test_pipeline_orchestrator.py`

**Step 1: 写失败测试，锁定后半段 agent 的输出合同**

```python
from unittest import TestCase

from review_pipeline.agent_contracts.auditor import AuditorOutput
from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterOutput


class TestIntroConclusionContracts(TestCase):
    def test_review_markdown_is_distinct_from_partial_outputs(self):
        output = IntroConclusionWriterOutput(...)
        self.assertIn("review_markdown", output.model_dump())


class TestAuditorContracts(TestCase):
    def test_auditor_output_requires_stats_and_details(self):
        with self.assertRaises(Exception):
            AuditorOutput(ok=True)
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_contracts_auditor -v
```

Expected:

```text
FAIL or ERROR because modules do not exist yet
```

**Step 3: 写最小实现并接入主流程**

实现要点：

1. `IntroConclusionWriterOutput` 固定 `intro_markdown / conclusion_markdown / future_directions / review_markdown / used_paper_ids`
2. `AuditorOutput` 固定 `ok / thresholds / stats / errors / warnings / details`
3. `orchestrator.py` 中引言结论与审计阶段改为使用合同模型解析
4. prompt 只保留行为约束，不再手写完整模板

**Step 4: 运行相关测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_contracts_auditor tests.test_pipeline_orchestrator -v
```

Expected:

```text
PASS
```

**Step 5: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "feat: migrate intro conclusion writer and auditor contracts"
```

---

### Task 6: 让 schema 成为合同模型的兼容层

**Files:**
- Modify: `review_pipeline/agent_contracts/schema_export.py`
- Modify: `schemas/outline.schema.json`
- Modify: `schemas/comparison_matrix.schema.json`
- Modify: `schemas/claim_citation.schema.json`
- Modify: `schemas/audit_report.schema.json`
- Test: `tests/test_pipeline_schema_runtime.py`
- Test: `tests/test_agent_contract_schema_export.py`

**Step 1: 写失败测试，锁定导出 schema 与兼容层一致**

```python
from unittest import TestCase

from review_pipeline.agent_contracts.planner import PlannerOutput
from review_pipeline.agent_contracts.schema_export import export_model_schema


class TestSchemaExport(TestCase):
    def test_planner_output_schema_contains_claim_slots(self):
        schema = export_model_schema(PlannerOutput)
        self.assertIn("claim_slots", schema["properties"])
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_schema_export -v
```

Expected:

```text
FAIL because schema export does not yet align with agent outputs
```

**Step 3: 写最小实现**

实现要点：

1. 导出脚本能够从 `PlannerOutput / ComparatorOutput / ClaimCitation / AuditorOutput` 生成 schema
2. 当前保留 `schemas/*.json`，但生成逻辑以合同模型为主
3. `schema_runtime` 继续使用这些 schema 文件，不改验证入口

**Step 4: 运行相关测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_schema_export tests.test_pipeline_schema_runtime -v
```

Expected:

```text
PASS
```

**Step 5: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "refactor: make schemas derive from contract models"
```

---

### Task 7: 收口文档与迁移期兼容说明

**Files:**
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `README.md`
- Modify: `AGENTS.md`
- Modify: `docs/architecture/agent-io-contracts.md`

**Step 1: 写文档变更清单**

文档必须同步说明：

1. Python 合同模型已成为 agent I/O 主真值
2. prompt 已降为行为说明层
3. schema 已降为派生/兼容层
4. `agent-io-contracts.md` 当前是迁移期参考文档，还是已删除/自动生成

**Step 2: 修改文档**

最小要求：

1. `README.md` 增加新目录与运行说明
2. `current-system-architecture.md` 更新“真实实现”描述
3. `07-target-multi-agent-implementation-spec.md` 更新目标目录结构
4. `AGENTS.md` 更新新目录与维护规则

**Step 3: 验证文档链路**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config tests.test_pipeline_orchestrator -v
```

Expected:

```text
PASS
```

**Step 4: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "docs: align documentation with contract model architecture"
```

---

### Task 8: 全量验证与 mock 回归

**Files:**
- Test: `tests/test_*.py`
- Verify: `runs/_mock/`

**Step 1: 运行全量测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected:

```text
PASS
```

**Step 2: 跑一次 mock 主流程**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
```

Expected:

```text
成功输出 run summary，并在 runs/_mock/<run_id>__mock/ 下生成中间产物和最终产物
```

**Step 3: 做人工 spot check**

检查：

1. `planner_outline.json`
2. `comparison_matrix.json`
3. `section_draft.json`
4. `intro_conclusion_draft.json`
5. `claim_citation_final.json`
6. `audit_summary.json`

重点确认：

1. `highlight_strategy` 仍全链路透传
2. 输出结构与合同模型一致
3. schema 兼容校验未被破坏

**Step 4: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "test: verify contract model migration end to end"
```

---

### Task 9: 依赖与环境收口

**Files:**
- Modify: `README.md`
- Modify: 现有环境声明文件（如后续新增 `environment.yml` 或 `requirements.txt`）

**Step 1: 确认 `pydantic` 是否已存在**

Run:

```powershell
conda run -n mac_auto_review python -c "import pydantic; print(pydantic.__version__)"
```

Expected:

```text
打印版本号；若失败则说明需要安装
```

**Step 2: 如缺失则按 AGENTS 约束安装**

优先顺序：

```powershell
conda install -n mac_auto_review pydantic -y
```

若默认频道失败：

```powershell
conda install -n mac_auto_review -c conda-forge pydantic -y
```

若仍失败：

```powershell
conda run -n mac_auto_review pip install pydantic
```

**Step 3: 在 `README.md` 或环境文件中记录依赖**

最小要求：

1. 把合同模型所需依赖记录清楚
2. 说明当前合同模型层的用途

**Step 4: 提交**

当前工作区不是 git 仓库，跳过提交。  
建议提交信息：

```bash
git commit -m "build: declare pydantic dependency for contract models"
```

---

## 执行备注

1. 先只在 `planner` 上打通完整链路，再扩展到其他 agent。
2. 在迁移期间允许“合同模型 + 旧 schema + 旧 prompt 模板”短暂共存，但 Python 合同模型必须明确为主真值。
3. 不要在同一轮里同时推进 `LangGraph` 图编排改造。
4. `docs/architecture/agent-io-contracts.md` 在迁移中期之前先保留；待至少 `planner + comparator + section_writer` 完成后，再决定删除或自动生成。
