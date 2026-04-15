from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from review_pipeline.highlight_representation.builder import build_r1_payload, write_highlight_representation_bundle


@dataclass(frozen=True)
class HighlightRuntimeFixture:
    root: Path
    config_path: Path
    run_dir: Path
    topic_dir: Path
    papers_file: Path


def create_highlight_runtime_fixture(
    root: Path,
    *,
    name: str,
    representation: str = "r1",
    injection_mode: str = "planner_and_section_writer",
    paper_count: int = 2,
    write_highlight_bundle: bool = True,
) -> HighlightRuntimeFixture:
    slug = _slugify(name)
    workspace_dir = root / "runs" / "_tmp_tests" / slug
    run_dir = root / "runs" / "_mock" / f"{slug}__mock"
    config_path = root / "configs" / f"_tmp_{slug}.yaml"

    shutil.rmtree(workspace_dir, ignore_errors=True)
    shutil.rmtree(run_dir, ignore_errors=True)
    if config_path.exists():
        config_path.unlink()

    topic_dir = workspace_dir / "topic_input"
    topic_dir.mkdir(parents=True, exist_ok=True)
    papers_file = topic_dir / "papers.jsonl"
    papers = _build_test_papers(paper_count=paper_count)
    _write_jsonl(papers_file, papers)

    if write_highlight_bundle:
        payloads = {
            "r1": build_r1_payload(topic_id="topic_001", papers=papers),
            "r3": _build_r3_payload(topic_id="topic_001", papers=papers),
            "r5": _build_r5_payload(topic_id="topic_001", papers=papers),
        }
        write_highlight_representation_bundle(
            output_dir=topic_dir / "highlight_representations",
            papers_file=papers_file,
            payloads=payloads,
            builder_model="test-fixture",
            builder_prompt_version="test-fixture",
        )

    base_config_text = (root / "configs" / "run.yaml").read_text(encoding="utf-8")
    config_text = base_config_text.replace(
        "data/topics/topic_001/papers.jsonl",
        papers_file.as_posix(),
        1,
    )
    config_text = config_text.replace("run_id: dev_topic001", f"run_id: {slug}", 1)
    config_text = config_text.replace("strategy_id: hs_r1_psw_v1", f"strategy_id: hs_{representation}_{slug}", 1)
    config_text = config_text.replace("representation: r1", f"representation: {representation}", 1)
    config_text = config_text.replace(
        "injection_mode: planner_and_section_writer",
        f"injection_mode: {injection_mode}",
        1,
    )
    config_text = config_text.replace(
        "notes: r1 + planner_and_section_writer is the current default integration setting.",
        f"notes: test fixture for {representation} + {injection_mode}.",
        1,
    )
    config_path.write_text(config_text, encoding="utf-8")

    return HighlightRuntimeFixture(
        root=root,
        config_path=config_path,
        run_dir=run_dir,
        topic_dir=topic_dir,
        papers_file=papers_file,
    )


def cleanup_highlight_runtime_fixture(fixture: HighlightRuntimeFixture) -> None:
    shutil.rmtree(fixture.topic_dir.parent, ignore_errors=True)
    shutil.rmtree(fixture.run_dir, ignore_errors=True)
    if fixture.config_path.exists():
        fixture.config_path.unlink()


def _build_test_papers(*, paper_count: int = 2) -> list[dict[str, Any]]:
    papers = [
        {
            "paper_id": "paper_001",
            "title": "Cross-Modal Attention for Retrieval",
            "abstract": (
                "This paper studies cross-modal attention for retrieval tasks. "
                "The method improves multimodal ranking quality on benchmark datasets."
            ),
            "author_highlights": [
                "Uses cross-modal attention to fuse text and image features.",
                "Improves retrieval performance on multimodal benchmarks.",
            ],
            "auto_highlights": [
                "Uses cross-modal attention to fuse text and image features.",
                "Improves retrieval performance on multimodal benchmarks.",
            ],
            "metadata": {"year": 2024, "venue": "ACL"},
            "reference_entry": "Author A (2024). Cross-Modal Attention for Retrieval. ACL.",
        },
        {
            "paper_id": "paper_002",
            "title": "Grounded Evaluation for Review Generation",
            "abstract": (
                "This paper proposes grounded evaluation criteria for review generation. "
                "The method highlights reporting quality and evidence linkage."
            ),
            "author_highlights": [
                "Defines grounded evaluation criteria for review generation.",
                "Improves evidence linkage and reporting quality.",
            ],
            "auto_highlights": [
                "Defines grounded evaluation criteria for review generation.",
                "Improves evidence linkage and reporting quality.",
            ],
            "metadata": {"year": 2025, "venue": "EMNLP"},
            "reference_entry": "Author B (2025). Grounded Evaluation for Review Generation. EMNLP.",
        },
    ]
    if paper_count >= 3:
        papers.append(
            {
                "paper_id": "paper_003",
                "title": "Surveying Efficient Multimodal Compression",
                "abstract": (
                    "This paper surveys compression strategies for multimodal systems. "
                    "It summarizes latency-quality tradeoffs across deployment settings."
                ),
                "author_highlights": [
                    "Surveys multimodal compression strategies.",
                    "Summarizes latency-quality tradeoffs in deployment.",
                ],
                "auto_highlights": [
                    "Surveys multimodal compression strategies.",
                    "Summarizes latency-quality tradeoffs in deployment.",
                ],
                "metadata": {"year": 2023, "venue": "Findings of ACL"},
                "reference_entry": "Author C (2023). Surveying Efficient Multimodal Compression. Findings of ACL.",
            }
        )
    return papers[:paper_count]


def _build_r3_payload(topic_id: str, papers: list[dict[str, Any]]) -> dict[str, Any]:
    payload_papers: list[dict[str, Any]] = []
    for paper in papers:
        paper_id = str(paper["paper_id"])
        highlight_units = []
        for index, text in enumerate(paper["author_highlights"], start=1):
            facet = "technical_key" if index == 1 else "empirical_gain"
            highlight_units.append(
                {
                    "highlight_id": f"{paper_id}_h{index}",
                    "text": text,
                    "facet": facet,
                }
            )
        payload_papers.append({"paper_id": paper_id, "highlight_units": highlight_units})

    return {
        "topic_id": topic_id,
        "representation": "r3",
        "source": "author_highlights",
        "schema_version": "1",
        "papers": payload_papers,
    }


def _build_r5_payload(topic_id: str, papers: list[dict[str, Any]]) -> dict[str, Any]:
    payload_papers: list[dict[str, Any]] = []
    for paper in papers:
        paper_id = str(paper["paper_id"])
        abstract = str(paper["abstract"])
        claim_cards = []
        for index, text in enumerate(paper["author_highlights"], start=1):
            claim_type = "technical_key" if index == 1 else "practical_value"
            claim_cards.append(
                {
                    "claim_id": f"{paper_id}_c{index}",
                    "claim_text": text,
                    "claim_type": claim_type,
                    "evidence_refs": [
                        {
                            "source": "author_highlights",
                            "ref": f"author_highlights[{index - 1}]",
                            "text": text,
                        },
                        {
                            "source": "abstract",
                            "ref": "abstract.sentences[0]",
                            "text": abstract.split(".")[0].strip() + ".",
                        },
                    ],
                }
            )
        payload_papers.append({"paper_id": paper_id, "claim_cards": claim_cards})

    return {
        "topic_id": topic_id,
        "representation": "r5",
        "source": "author_highlights",
        "schema_version": "1",
        "papers": payload_papers,
    }


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    content = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n"
    path.write_text(content, encoding="utf-8")


def _slugify(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]+", "_", value).strip("_").lower()
