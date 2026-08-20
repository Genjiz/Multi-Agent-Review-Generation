"""对作者研究亮点分级并受控路由的五角色 proposed 生成流程。"""

from __future__ import annotations

import json
import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from methods.generation.shared.paper_inputs import load_paper_inputs
from methods.generation.shared.record_identity import validate_record_id
from methods.generation.shared.topic_io import TopicPaths

from .agents import (
    run_comparator,
    run_comparator_control,
    run_evidence_verifier_initial,
    run_evidence_verifier_recheck,
    run_fulltext_coordinator_initial,
    run_fulltext_coordinator_revision,
    run_planner,
    run_section_writer,
)
from .agents.runtime import LlmClient
from .artifacts import write_workflow_bundle
from .contracts import (
    StageContractError,
    stage_output_json_schema,
    validate_stage_input,
    validate_stage_output,
)
from .contracts.planner import PlannerInput, PlannerOutput, validate_planner_handoff
from .contracts.comparator import (
    ComparatorOutput,
    ComparatorSubthemeInput,
    ComparatorSubthemeOutput,
    ComparatorSubthemeResult,
    validate_comparator_aggregate_handoff,
    validate_comparator_input_against_planner,
    validate_comparator_subtheme_handoff,
)
from .contracts.highlight_control import (
    ControlledHighlight,
    HighlightControlOutput,
    HighlightControlSubthemeInput,
    HighlightControlSubthemeOutput,
    HighlightControlSubthemeResult,
    derive_controlled_highlight_map,
    validate_highlight_control_aggregate_handoff,
    validate_highlight_control_subtheme_handoff,
)
from .contracts.planner import IncludedPaperAssignment, SubthemePlan
from .contracts.fulltext_coordinator import (
    FulltextCoordinatorInitialInput,
    FulltextCoordinatorInitialOutput,
    ReviewDocument,
    validate_fulltext_coordinator_initial_handoff,
    validate_fulltext_coordinator_input_against_upstream,
)
from .contracts.evidence_verifier import (
    EvidencePaper,
    EvidenceVerificationReport,
    EvidenceVerifierInitialInput,
    EvidenceVerifierInitialOutput,
    EvidenceVerifierRecheckInput,
    EvidenceVerifierRecheckOutput,
    RevisionIssueResponse,
    derive_verification_report,
    validate_evidence_verifier_initial_handoff,
    validate_evidence_verifier_recheck_handoff,
)
from .contracts.fulltext_revision import (
    FulltextCoordinatorRevisionInput,
    FulltextCoordinatorRevisionOutput,
    validate_fulltext_coordinator_revision_handoff,
)
from .contracts.section_writer import (
    SectionWriterOutput,
    SectionWriterSubthemeInput,
    SectionWriterSubthemeOutput,
    extract_citation_ids,
    validate_section_writer_aggregate_handoff,
    validate_section_writer_input_against_upstream,
    validate_section_writer_subtheme_handoff,
)
from .llm_client import ModelResponseError


WorkflowContractError = StageContractError
CONTENT_RETRY_LIMIT = 3
METHOD_ID = "controlled_highlight_multi_agent"
METHOD_KIND = "multi_agent"
USES_HIGHLIGHTS = True
AGENT_ORDER = (
    "planner",
    "comparator",
    "section_writer",
    "fulltext_coordinator",
    "evidence_verifier",
)
PROMPT_NAMES = (
    "planner",
    "comparator_control",
    "comparator",
    "section_writer",
    "fulltext_coordinator_initial",
    "evidence_verifier_initial",
    "fulltext_coordinator_revision",
    "evidence_verifier_recheck",
)


@dataclass(frozen=True, slots=True)
class WorkflowBundle:
    """五阶段流程完成后可提交的正式内容。"""

    review_markdown: str
    citation_map: dict[str, Any]
    stages: dict[str, dict[str, Any]]


def run_workflow(
    *,
    topic: TopicPaths,
    record_id: str,
    client: LlmClient,
    resume_dir: Path,
) -> WorkflowBundle:
    """运行固定实验身份的五个 agent，并写入恢复 bundle。"""

    normalized_record_id = validate_record_id(record_id)
    paper_inputs = load_paper_inputs(topic.papers)
    prompts = _load_prompts()
    stages: dict[str, dict[str, Any]] = {}

    planner_payload = validate_stage_input(
        "planner",
        _build_planner_input_payload(topic, paper_inputs.papers),
    )
    planner_input = PlannerInput.model_validate(planner_payload)
    planner = _run_stage_with_content_retries(
        resume_dir=resume_dir,
        agent_name="planner",
        runner=run_planner,
        client=client,
        prompt=prompts["planner"],
        payload=planner_payload,
        validate_output=lambda output: _validate_planner_handoff(
            planner_input,
            output,
        ),
    )
    stages["planner"] = planner

    planner_output = PlannerOutput.model_validate(planner)
    subtheme_controls: list[dict[str, Any]] = []
    controlled_highlight_maps: list[dict[str, list[ControlledHighlight]]] = []
    subtheme_comparisons: list[dict[str, Any]] = []
    for subtheme_index, subtheme in enumerate(
        planner_output.outline.subthemes,
        start=1,
    ):
        control_payload = validate_stage_input(
            "comparator_control",
            _build_highlight_control_subtheme_input_payload(
                topic,
                paper_inputs.papers,
                planner_output,
                subtheme,
            ),
        )
        control_input = HighlightControlSubthemeInput.model_validate(control_payload)
        control_subtheme = _run_stage_with_content_retries(
            resume_dir=resume_dir,
            agent_name="comparator_control",
            checkpoint_name=f"comparator_control__{subtheme_index:02d}",
            runner=run_comparator_control,
            client=client,
            prompt=prompts["comparator_control"],
            payload=control_payload,
            validate_output=lambda output: _validate_highlight_control_subtheme_handoff(
                control_input,
                output,
            ),
        )
        control_output = HighlightControlSubthemeOutput.model_validate(
            control_subtheme
        )
        controlled_highlight_map = derive_controlled_highlight_map(
            control_input,
            control_output,
        )
        subtheme_controls.append(
            {
                "topic_id": topic.topic_id,
                "subtheme_id": subtheme.subtheme_id,
                "classifications": control_subtheme["classifications"],
            }
        )
        controlled_highlight_maps.append(controlled_highlight_map)

        comparator_payload = validate_stage_input(
            "comparator",
            _build_comparator_subtheme_input_payload(
                topic,
                paper_inputs.papers,
                planner_output,
                subtheme,
                controlled_highlight_map,
            ),
        )
        comparator_input = ComparatorSubthemeInput.model_validate(comparator_payload)
        try:
            validate_comparator_input_against_planner(planner_output, comparator_input)
        except ValueError as exc:
            raise WorkflowContractError(
                "Comparator 输入与 Planner 交接校验失败："
                f"{exc}"
            ) from exc

        comparator_subtheme = _run_stage_with_content_retries(
            resume_dir=resume_dir,
            agent_name="comparator",
            checkpoint_name=f"comparator__{subtheme_index:02d}",
            runner=run_comparator,
            client=client,
            prompt=prompts["comparator"],
            payload=comparator_payload,
            validate_output=lambda output: _validate_comparator_subtheme_handoff(
                comparator_input,
                output,
            ),
        )
        subtheme_comparisons.append(
            {
                "topic_id": topic.topic_id,
                "subtheme_id": subtheme.subtheme_id,
                "comparison_findings": comparator_subtheme["comparison_findings"],
                "research_gaps": comparator_subtheme["research_gaps"],
            }
        )

    control_model = HighlightControlOutput.model_validate(
        {
            "topic_id": topic.topic_id,
            "subtheme_controls": subtheme_controls,
        }
    )
    try:
        validate_highlight_control_aggregate_handoff(planner_output, control_model)
    except ValueError as exc:
        raise WorkflowContractError(
            f"亮点控制聚合输出与 Planner 交接校验失败：{exc}"
        ) from exc
    stages["highlight_control"] = control_model.model_dump(mode="json")

    comparator_model = ComparatorOutput.model_validate(
        {
            "topic_id": topic.topic_id,
            "subtheme_comparisons": subtheme_comparisons,
        }
    )
    try:
        validate_comparator_aggregate_handoff(planner_output, comparator_model)
    except ValueError as exc:
        raise WorkflowContractError(
            f"Comparator 聚合输出与 Planner 交接校验失败：{exc}"
        ) from exc
    comparator = comparator_model.model_dump(mode="json")
    stages["comparator"] = comparator

    section_writer_sections: list[dict[str, Any]] = []
    for subtheme_index, (
        subtheme,
        comparator_subtheme_payload,
        controlled_highlight_map,
    ) in enumerate(
        zip(
            planner_output.outline.subthemes,
            comparator_model.subtheme_comparisons,
            controlled_highlight_maps,
            strict=True,
        ),
        start=1,
    ):
        section_writer_payload = validate_stage_input(
            "section_writer",
            _build_section_writer_subtheme_input_payload(
                topic,
                paper_inputs.papers,
                planner_output,
                subtheme,
                comparator_subtheme_payload,
                controlled_highlight_map,
            ),
        )
        section_writer_input = SectionWriterSubthemeInput.model_validate(
            section_writer_payload
        )
        try:
            validate_section_writer_input_against_upstream(
                planner_output,
                comparator_subtheme_payload,
                section_writer_input,
            )
        except ValueError as exc:
            raise WorkflowContractError(
                f"Section Writer 输入与上游交接校验失败：{exc}"
            ) from exc

        section_writer_subtheme = _run_stage_with_content_retries(
            resume_dir=resume_dir,
            agent_name="section_writer",
            checkpoint_name=f"section_writer__{subtheme_index:02d}",
            runner=run_section_writer,
            client=client,
            prompt=prompts["section_writer"],
            payload=section_writer_payload,
            validate_output=lambda output: _validate_section_writer_subtheme_handoff(
                section_writer_input,
                output,
            ),
        )
        section_writer_sections.append(
            _derive_section_writer_section(
                subtheme,
                SectionWriterSubthemeOutput.model_validate(section_writer_subtheme),
            )
        )

    section_writer_model = SectionWriterOutput.model_validate(
        {
            "topic_id": topic.topic_id,
            "subtheme_sections": section_writer_sections,
        }
    )
    try:
        validate_section_writer_aggregate_handoff(
            planner_output,
            section_writer_model,
        )
    except ValueError as exc:
        raise WorkflowContractError(
            f"Section Writer 聚合输出与 Planner 交接校验失败：{exc}"
        ) from exc
    section_writer = section_writer_model.model_dump(mode="json")
    stages["section_writer"] = section_writer
    coordinator_payload = validate_stage_input(
        "fulltext_coordinator_initial",
        _build_fulltext_coordinator_initial_input_payload(
            topic,
            planner_output,
            section_writer_model,
        ),
    )
    coordinator_input = FulltextCoordinatorInitialInput.model_validate(
        coordinator_payload
    )
    try:
        validate_fulltext_coordinator_input_against_upstream(
            planner_output,
            section_writer_model,
            coordinator_input,
        )
    except ValueError as exc:
        raise WorkflowContractError(
            f"全文统筹首次输入与上游交接校验失败：{exc}"
        ) from exc

    coordinator = _run_stage_with_content_retries(
        resume_dir=resume_dir,
        agent_name="fulltext_coordinator_initial",
        runner=run_fulltext_coordinator_initial,
        client=client,
        prompt=prompts["fulltext_coordinator_initial"],
        payload=coordinator_payload,
        validate_output=lambda output: _validate_fulltext_coordinator_initial_handoff(
            planner_output,
            coordinator_input,
            output,
        ),
    )
    stages["fulltext_coordinator_initial"] = coordinator
    coordinator_output = FulltextCoordinatorInitialOutput.model_validate(coordinator)
    current_review_document = coordinator_output.review_document

    verifier_payload = validate_stage_input(
        "evidence_verifier_initial",
        _build_evidence_verifier_initial_input_payload(
            topic,
            paper_inputs.papers,
            planner_output,
            current_review_document,
            control_model,
        ),
    )
    verifier_input = EvidenceVerifierInitialInput.model_validate(verifier_payload)
    verifier = _run_stage_with_content_retries(
        resume_dir=resume_dir,
        agent_name="evidence_verifier_initial",
        runner=run_evidence_verifier_initial,
        client=client,
        prompt=prompts["evidence_verifier_initial"],
        payload=verifier_payload,
        validate_output=lambda output: _validate_evidence_verifier_initial_handoff(
            verifier_input,
            output,
        ),
    )
    verifier_output = EvidenceVerifierInitialOutput.model_validate(verifier)
    verification_report = derive_verification_report(verifier_output)
    stages["evidence_verifier_initial"] = verification_report.model_dump(mode="json")

    final_review_document = current_review_document
    if verification_report.issues:
        revision_payload = validate_stage_input(
            "fulltext_coordinator_revision",
            _build_fulltext_coordinator_revision_input_payload(
                planner_output,
                current_review_document,
                verification_report,
                verifier_input.evidence_papers,
            ),
        )
        revision_input = FulltextCoordinatorRevisionInput.model_validate(
            revision_payload
        )
        revision = _run_stage_with_content_retries(
            resume_dir=resume_dir,
            agent_name="fulltext_coordinator_revision",
            runner=run_fulltext_coordinator_revision,
            client=client,
            prompt=prompts["fulltext_coordinator_revision"],
            payload=revision_payload,
            validate_output=lambda output: _validate_fulltext_coordinator_revision_handoff(
                planner_output,
                revision_input,
                output,
            ),
        )
        revision_output = FulltextCoordinatorRevisionOutput.model_validate(revision)
        stages["fulltext_coordinator_revision"] = revision
        final_review_document = revision_output.revised_review_document

        recheck_payload = validate_stage_input(
            "evidence_verifier_recheck",
            _build_evidence_verifier_recheck_input_payload(
                topic,
                planner_output,
                final_review_document,
                verification_report,
                revision_output.issue_responses,
                verifier_input.evidence_papers,
                verifier_input.highlight_controls,
            ),
        )
        recheck_input = EvidenceVerifierRecheckInput.model_validate(recheck_payload)
        recheck = _run_stage_with_content_retries(
            resume_dir=resume_dir,
            agent_name="evidence_verifier_recheck",
            runner=run_evidence_verifier_recheck,
            client=client,
            prompt=prompts["evidence_verifier_recheck"],
            payload=recheck_payload,
            validate_output=lambda output: _validate_evidence_verifier_recheck_handoff(
                recheck_input,
                output,
            ),
        )
        stages["evidence_verifier_recheck"] = recheck

    review_markdown = _compose_review(planner_output, final_review_document)

    if not review_markdown.strip():
        raise WorkflowContractError("最终综述正文不能为空")

    citation_map = _build_citation_map(review_markdown, paper_inputs.reference_entries)
    bundle = WorkflowBundle(
        review_markdown=review_markdown,
        citation_map=citation_map,
        stages=stages,
    )
    write_workflow_bundle(
        resume_dir=resume_dir,
        record_id=normalized_record_id,
        review_markdown=bundle.review_markdown,
        citation_map=bundle.citation_map,
        stages=bundle.stages,
    )
    return bundle


def _run_checkpointed_stage(
    *,
    resume_dir: Path,
    agent_name: str,
    checkpoint_name: str | None = None,
    runner: Any,
    client: LlmClient,
    prompt: str,
    payload: dict[str, Any],
    force_refresh: bool = False,
    validate_output: Any | None = None,
) -> dict[str, Any]:
    """按 prompt、输入和合同指纹复用已校验的临时阶段输出。"""

    checkpoint_key = checkpoint_name or agent_name
    fingerprint_payload = {
        "agent_name": agent_name,
        "checkpoint_name": checkpoint_key,
        "prompt": prompt,
        "payload": payload,
        "output_schema": stage_output_json_schema(agent_name),
    }
    fingerprint = hashlib.sha256(
        json.dumps(
            fingerprint_payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    checkpoint_path = Path(resume_dir) / "checkpoints" / f"{checkpoint_key}.json"
    if checkpoint_path.is_file() and not force_refresh:
        try:
            checkpoint = _load_json_object(checkpoint_path, f"{checkpoint_key} checkpoint")
            if checkpoint.get("input_sha256") == fingerprint:
                output = checkpoint.get("output")
                if isinstance(output, dict):
                    output = validate_stage_output(agent_name, output)
                    if validate_output is not None:
                        validate_output(output)
                    return output
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    output = runner(client=client, prompt=prompt, payload=payload)
    if validate_output is not None:
        validate_output(output)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = checkpoint_path.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "agent_name": agent_name,
                "checkpoint_name": checkpoint_key,
                "input_sha256": fingerprint,
                "output": output,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    os.replace(temporary_path, checkpoint_path)
    return output


def _run_stage_with_content_retries(
    *,
    resume_dir: Path,
    agent_name: str,
    runner: Any,
    client: LlmClient,
    prompt: str,
    payload: dict[str, Any],
    validate_output: Any,
    checkpoint_name: str | None = None,
) -> dict[str, Any]:
    """对不可解析、合同或交接失败执行最多三次无反馈独立重试。"""

    for attempt in range(CONTENT_RETRY_LIMIT + 1):
        try:
            return _run_checkpointed_stage(
                resume_dir=resume_dir,
                agent_name=agent_name,
                checkpoint_name=checkpoint_name,
                runner=runner,
                client=client,
                prompt=prompt,
                payload=payload,
                force_refresh=attempt > 0,
                validate_output=validate_output,
            )
        except (WorkflowContractError, ModelResponseError):
            if attempt >= CONTENT_RETRY_LIMIT:
                raise

    raise AssertionError("内容重试循环未返回或抛出异常")


def _load_prompts() -> dict[str, str]:
    prompt_root = Path(__file__).resolve().parent / "prompts"
    prompts: dict[str, str] = {}
    for agent_name in PROMPT_NAMES:
        path = prompt_root / f"{agent_name}.md"
        content = path.read_text(encoding="utf-8")
        if not content.strip():
            raise ValueError(f"prompt 不能为空：{path}")
        prompts[agent_name] = content
    return prompts


def _compose_review(
    planner_output: PlannerOutput,
    review_document: ReviewDocument,
) -> str:
    blocks = [
        f"# {review_document.review_title}",
        f"## 引言\n{review_document.intro_markdown}",
        (
            f"## {planner_output.outline.landscape.title}\n"
            f"{review_document.landscape_markdown}"
        ),
    ]
    for subtheme, section in zip(
        planner_output.outline.subthemes,
        review_document.subtheme_sections,
        strict=True,
    ):
        blocks.append(f"## {subtheme.title}\n{section.markdown}")
    blocks.extend(
        [
            (
                f"## {planner_output.outline.cross_theme_synthesis.title}\n"
                f"{review_document.cross_theme_synthesis_markdown}"
            ),
            (
                f"## {planner_output.outline.gaps_and_future.title}\n"
                f"{review_document.gaps_and_future_markdown}"
            ),
            f"## 结论\n{review_document.conclusion_markdown}",
        ]
    )
    return "\n\n".join(blocks).strip() + "\n"


def _build_planner_input_payload(
    topic: TopicPaths,
    papers: list[dict[str, Any]],
) -> dict[str, Any]:
    """从完整论文列表一对一构造 Planner 的摘要锚定输入。"""

    planner_papers: list[dict[str, Any]] = []
    for paper in papers:
        metadata = paper.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        journal = metadata.get("journal") or metadata.get("venue")
        planner_papers.append(
            {
                "paper_id": paper.get("paper_id"),
                "title": paper.get("title"),
                "abstract": paper.get("abstract"),
                "metadata": {
                    "year": metadata.get("year"),
                    "journal": journal,
                    "keywords": metadata.get("keywords") or "",
                },
            }
        )
    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "papers": planner_papers,
    }


def _build_highlight_control_subtheme_input_payload(
    topic: TopicPaths,
    papers: list[dict[str, Any]],
    planner_output: PlannerOutput,
    subtheme: SubthemePlan,
) -> dict[str, Any]:
    """为一个 Planner 子主题构造原始亮点分级输入。"""

    papers_by_id = {str(paper.get("paper_id")): paper for paper in papers}
    control_papers: list[dict[str, Any]] = []
    for assignment in planner_output.paper_assignments:
        if not isinstance(assignment, IncludedPaperAssignment):
            continue
        assignment_role: str | None = None
        if assignment.primary_subtheme_id == subtheme.subtheme_id:
            assignment_role = "primary"
        elif subtheme.subtheme_id in assignment.secondary_subtheme_ids:
            assignment_role = "secondary"
        if assignment_role is None:
            continue
        paper = papers_by_id.get(assignment.paper_id)
        if paper is None:
            continue
        metadata = paper.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        raw_highlights = paper.get("author_highlights")
        if not isinstance(raw_highlights, list) or not raw_highlights:
            raise WorkflowContractError(
                f"亮点控制输入缺少作者研究亮点：{assignment.paper_id}"
            )
        control_papers.append(
            {
                "paper_id": paper.get("paper_id"),
                "title": paper.get("title"),
                "abstract": paper.get("abstract"),
                "year": metadata.get("year"),
                "assignment_role": assignment_role,
                "source_highlights": [
                    {
                        "highlight_id": f"H{index:03d}",
                        "text": highlight,
                    }
                    for index, highlight in enumerate(raw_highlights, start=1)
                ],
            }
        )
    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "planning_context": {
            "topic_scope": planner_output.topic_scope,
            "narrative_spine": planner_output.narrative_spine,
            "subtheme": subtheme.model_dump(mode="json"),
        },
        "papers": control_papers,
    }


def _build_comparator_subtheme_input_payload(
    topic: TopicPaths,
    papers: list[dict[str, Any]],
    planner_output: PlannerOutput,
    subtheme: SubthemePlan,
    controlled_highlight_map: dict[str, list[ControlledHighlight]],
) -> dict[str, Any]:
    """为一个 Planner 子主题构造只含 A/B 亮点的 Comparator 输入。"""

    papers_by_id = {str(paper.get("paper_id")): paper for paper in papers}
    comparator_papers: list[dict[str, Any]] = []
    for assignment in planner_output.paper_assignments:
        if not isinstance(assignment, IncludedPaperAssignment):
            continue
        assignment_role: str | None = None
        if assignment.primary_subtheme_id == subtheme.subtheme_id:
            assignment_role = "primary"
        elif subtheme.subtheme_id in assignment.secondary_subtheme_ids:
            assignment_role = "secondary"
        if assignment_role is None:
            continue
        paper = papers_by_id.get(assignment.paper_id)
        if paper is None:
            continue
        metadata = paper.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        comparator_papers.append(
            {
                "paper_id": paper.get("paper_id"),
                "title": paper.get("title"),
                "abstract": paper.get("abstract"),
                "metadata": {
                    "year": metadata.get("year"),
                    "journal": metadata.get("journal") or metadata.get("venue"),
                    "keywords": metadata.get("keywords") or "",
                },
                "controlled_highlights": [
                    item.model_dump(mode="json")
                    for item in controlled_highlight_map.get(
                        assignment.paper_id,
                        [],
                    )
                ],
                "assignment_role": assignment_role,
            }
        )
    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "planning_context": {
            "topic_scope": planner_output.topic_scope,
            "organizing_logic": planner_output.organizing_logic,
            "narrative_spine": planner_output.narrative_spine,
            "subtheme": subtheme.model_dump(mode="json"),
        },
        "papers": comparator_papers,
    }


def _build_section_writer_subtheme_input_payload(
    topic: TopicPaths,
    papers: list[dict[str, Any]],
    planner_output: PlannerOutput,
    subtheme: SubthemePlan,
    comparator_output: ComparatorSubthemeResult,
    controlled_highlight_map: dict[str, list[ControlledHighlight]],
) -> dict[str, Any]:
    """为一个 Planner 子主题构造 Section Writer 最小充分输入。"""

    papers_by_id = {str(paper.get("paper_id")): paper for paper in papers}
    section_papers: list[dict[str, Any]] = []
    for assignment in planner_output.paper_assignments:
        if not isinstance(assignment, IncludedPaperAssignment):
            continue
        assignment_role: str | None = None
        if assignment.primary_subtheme_id == subtheme.subtheme_id:
            assignment_role = "primary"
        elif subtheme.subtheme_id in assignment.secondary_subtheme_ids:
            assignment_role = "secondary"
        if assignment_role is None:
            continue
        paper = papers_by_id.get(assignment.paper_id)
        if paper is None:
            continue
        metadata = paper.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        section_papers.append(
            {
                "paper_id": paper.get("paper_id"),
                "title": paper.get("title"),
                "abstract": paper.get("abstract"),
                "year": metadata.get("year"),
                "controlled_highlights": [
                    item.model_dump(mode="json")
                    for item in controlled_highlight_map.get(
                        assignment.paper_id,
                        [],
                    )
                ],
                "assignment_role": assignment_role,
            }
        )
    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "planning_context": {
            "topic_scope": planner_output.topic_scope,
            "narrative_spine": planner_output.narrative_spine,
            "subtheme": subtheme.model_dump(mode="json"),
        },
        "papers": section_papers,
        "comparison_findings": [
            finding.model_dump(mode="json")
            for finding in comparator_output.comparison_findings
        ],
        "research_gaps": [
            gap.model_dump(mode="json") for gap in comparator_output.research_gaps
        ],
    }


def _derive_section_writer_section(
    subtheme: SubthemePlan,
    output: SectionWriterSubthemeOutput,
) -> dict[str, Any]:
    """从最小模型输出确定性派生标题和引用集合。"""

    used_paper_ids = list(dict.fromkeys(extract_citation_ids(output.markdown)))
    return {
        "subtheme_id": subtheme.subtheme_id,
        "title": subtheme.title,
        "markdown": output.markdown,
        "used_paper_ids": used_paper_ids,
    }


def _build_fulltext_coordinator_initial_input_payload(
    topic: TopicPaths,
    planner_output: PlannerOutput,
    section_writer_output: SectionWriterOutput,
) -> dict[str, Any]:
    """从上游结果确定性构造全文统筹首次调用的最小充分输入。"""

    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "planning_context": {
            "topic_scope": planner_output.topic_scope,
            "organizing_logic": planner_output.organizing_logic,
            "narrative_spine": planner_output.narrative_spine,
            "landscape": planner_output.outline.landscape.model_dump(mode="json"),
            "cross_theme_synthesis": (
                planner_output.outline.cross_theme_synthesis.model_dump(mode="json")
            ),
            "gaps_and_future": planner_output.outline.gaps_and_future.model_dump(
                mode="json"
            ),
        },
        "subtheme_drafts": [
            {
                "subtheme": subtheme.model_dump(mode="json"),
                "section_markdown": section.markdown,
            }
            for subtheme, section in zip(
                planner_output.outline.subthemes,
                section_writer_output.subtheme_sections,
                strict=True,
            )
        ],
    }


def _build_evidence_verifier_initial_input_payload(
    topic: TopicPaths,
    papers: list[dict[str, Any]],
    planner_output: PlannerOutput,
    review_document: ReviewDocument,
    control_output: HighlightControlOutput,
) -> dict[str, Any]:
    """构造含完整 A/B/C 控制记录的全文证据核验输入。"""

    included_ids = {
        assignment.paper_id
        for assignment in planner_output.paper_assignments
        if isinstance(assignment, IncludedPaperAssignment)
    }
    evidence_papers: list[dict[str, Any]] = []
    for paper in papers:
        paper_id = str(paper.get("paper_id"))
        if paper_id not in included_ids:
            continue
        metadata = paper.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        raw_highlights = paper.get("author_highlights")
        if not isinstance(raw_highlights, list) or not raw_highlights:
            raise WorkflowContractError(
                f"证据核验输入缺少作者研究亮点：{paper_id}"
            )
        evidence_papers.append(
            {
                "paper_id": paper_id,
                "title": paper.get("title"),
                "abstract": paper.get("abstract"),
                "year": metadata.get("year"),
                "source_highlights": [
                    {
                        "highlight_id": f"H{index:03d}",
                        "text": highlight,
                    }
                    for index, highlight in enumerate(raw_highlights, start=1)
                ],
            }
        )
    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "review_scope": {
            "topic_scope": planner_output.topic_scope,
            "narrative_spine": planner_output.narrative_spine,
        },
        "review_document": review_document.model_dump(mode="json"),
        "evidence_papers": evidence_papers,
        "highlight_controls": [
            item.model_dump(mode="json")
            for item in control_output.subtheme_controls
        ],
    }


def _build_fulltext_coordinator_revision_input_payload(
    planner_output: PlannerOutput,
    review_document: ReviewDocument,
    verification_report: EvidenceVerificationReport,
    evidence_papers: list[EvidencePaper],
) -> dict[str, Any]:
    """只为核验报告关联的论文构造一次受约束修订输入。"""

    relevant_ids = {
        paper_id
        for issue in verification_report.issues
        for paper_id in issue.evidence_paper_ids
    }
    relevant_papers = [
        paper.model_dump(mode="json")
        for paper in evidence_papers
        if paper.paper_id in relevant_ids
    ]
    return {
        "topic_id": planner_output.topic_id,
        "planning_context": {
            "topic_scope": planner_output.topic_scope,
            "organizing_logic": planner_output.organizing_logic,
            "narrative_spine": planner_output.narrative_spine,
            "landscape": planner_output.outline.landscape.model_dump(mode="json"),
            "cross_theme_synthesis": (
                planner_output.outline.cross_theme_synthesis.model_dump(mode="json")
            ),
            "gaps_and_future": planner_output.outline.gaps_and_future.model_dump(
                mode="json"
            ),
        },
        "current_review_document": review_document.model_dump(mode="json"),
        "verification_report": verification_report.model_dump(mode="json"),
        "evidence_papers": relevant_papers,
    }


def _build_evidence_verifier_recheck_input_payload(
    topic: TopicPaths,
    planner_output: PlannerOutput,
    review_document: ReviewDocument,
    verification_report: EvidenceVerificationReport,
    issue_responses: list[RevisionIssueResponse],
    evidence_papers: list[EvidencePaper],
    highlight_controls: list[HighlightControlSubthemeResult],
) -> dict[str, Any]:
    """构造最终简化复核输入，不扩展证据范围。"""

    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "review_scope": {
            "topic_scope": planner_output.topic_scope,
            "narrative_spine": planner_output.narrative_spine,
        },
        "review_document": review_document.model_dump(mode="json"),
        "verification_report": verification_report.model_dump(mode="json"),
        "issue_responses": [
            response.model_dump(mode="json") for response in issue_responses
        ],
        "evidence_papers": [
            paper.model_dump(mode="json") for paper in evidence_papers
        ],
        "highlight_controls": [
            item.model_dump(mode="json") for item in highlight_controls
        ],
    }


def _validate_planner_handoff(
    planner_input: PlannerInput,
    planner_payload: Mapping[str, Any],
) -> None:
    """在进入 comparator 前核对 Planner 输出与输入全集。"""

    try:
        planner_output = PlannerOutput.model_validate(planner_payload)
        validate_planner_handoff(planner_input, planner_output)
    except ValueError as exc:
        raise WorkflowContractError(f"planner 输入输出交接校验失败：{exc}") from exc


def _validate_highlight_control_subtheme_handoff(
    control_input: HighlightControlSubthemeInput,
    control_payload: Mapping[str, Any],
) -> None:
    """核对当前子主题的每条原始亮点都完成唯一分级。"""

    try:
        control_output = HighlightControlSubthemeOutput.model_validate(
            control_payload
        )
        validate_highlight_control_subtheme_handoff(control_input, control_output)
    except ValueError as exc:
        raise WorkflowContractError(
            f"Comparator 亮点控制输入输出交接校验失败：{exc}"
        ) from exc


def _validate_comparator_subtheme_handoff(
    comparator_input: ComparatorSubthemeInput,
    comparator_payload: Mapping[str, Any],
) -> None:
    """核对单个子主题输出只使用当前 Comparator 输入。"""

    try:
        comparator_output = ComparatorSubthemeOutput.model_validate(comparator_payload)
        validate_comparator_subtheme_handoff(comparator_input, comparator_output)
    except ValueError as exc:
        raise WorkflowContractError(
            f"Comparator 子主题输入输出交接校验失败：{exc}"
        ) from exc


def _validate_section_writer_subtheme_handoff(
    section_input: SectionWriterSubthemeInput,
    section_payload: Mapping[str, Any],
) -> None:
    """核对单个子主题正文、主张和引用只使用当前输入。"""

    try:
        section_output = SectionWriterSubthemeOutput.model_validate(section_payload)
        validate_section_writer_subtheme_handoff(section_input, section_output)
    except ValueError as exc:
        raise WorkflowContractError(
            f"Section Writer 子主题输入输出交接校验失败：{exc}"
        ) from exc


def _validate_fulltext_coordinator_initial_handoff(
    planner_output: PlannerOutput,
    coordinator_input: FulltextCoordinatorInitialInput,
    coordinator_payload: Mapping[str, Any],
) -> None:
    """核对全文统筹首次输出是否保持上游结构与引用边界。"""

    try:
        coordinator_output = FulltextCoordinatorInitialOutput.model_validate(
            coordinator_payload
        )
        validate_fulltext_coordinator_initial_handoff(
            planner_output,
            coordinator_input,
            coordinator_output,
        )
    except ValueError as exc:
        raise WorkflowContractError(
            f"全文统筹首次输入输出交接校验失败：{exc}"
        ) from exc


def _validate_evidence_verifier_initial_handoff(
    verifier_input: EvidenceVerifierInitialInput,
    verifier_payload: Mapping[str, Any],
) -> None:
    """核对首次证据问题可定位且只关联输入论文。"""

    try:
        verifier_output = EvidenceVerifierInitialOutput.model_validate(
            verifier_payload
        )
        validate_evidence_verifier_initial_handoff(
            verifier_input,
            verifier_output,
        )
    except ValueError as exc:
        raise WorkflowContractError(
            f"证据核验首次输入输出交接校验失败：{exc}"
        ) from exc


def _validate_fulltext_coordinator_revision_handoff(
    planner_output: PlannerOutput,
    revision_input: FulltextCoordinatorRevisionInput,
    revision_payload: Mapping[str, Any],
) -> None:
    """核对单轮修订的问题响应、章节和引用边界。"""

    try:
        revision_output = FulltextCoordinatorRevisionOutput.model_validate(
            revision_payload
        )
        validate_fulltext_coordinator_revision_handoff(
            planner_output,
            revision_input,
            revision_output,
        )
    except ValueError as exc:
        raise WorkflowContractError(
            f"全文统筹修订输入输出交接校验失败：{exc}"
        ) from exc


def _validate_evidence_verifier_recheck_handoff(
    verifier_input: EvidenceVerifierRecheckInput,
    verifier_payload: Mapping[str, Any],
) -> None:
    """核对简化复核完整覆盖原问题且新问题可定位。"""

    try:
        verifier_output = EvidenceVerifierRecheckOutput.model_validate(
            verifier_payload
        )
        validate_evidence_verifier_recheck_handoff(
            verifier_input,
            verifier_output,
        )
    except ValueError as exc:
        raise WorkflowContractError(
            f"证据核验复核输入输出交接校验失败：{exc}"
        ) from exc


def _extract_citation_ids(markdown: str) -> list[str]:
    """只从方括号引用块提取 ID，避免把 P@1 等评价指标误判为引用。"""

    return extract_citation_ids(markdown)


def _build_citation_map(
    review_markdown: str,
    reference_entries: Mapping[str, str],
) -> dict[str, Any]:
    ordered_ids = list(dict.fromkeys(_extract_citation_ids(review_markdown)))
    return {
        "citations": [
            {
                "paper_id": paper_id,
                "reference_entry": reference_entries[paper_id],
            }
            for paper_id in ordered_ids
            if paper_id in reference_entries
        ]
    }


def _load_json_object(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"{label} 不存在：{path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{label} 必须是 JSON 对象：{path}")
    return payload
