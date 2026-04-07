from __future__ import annotations

import json
import shutil
from pathlib import Path
from unittest import TestCase


def build_sample_papers() -> list[dict[str, object]]:
    return [
        {
            "paper_id": "paper_001",
            "title": "Example Paper",
            "abstract": "Example abstract.",
            "author_highlights": [
                "First highlight.",
                "Second highlight.",
            ],
            "metadata": {"year": 2024},
            "reference_entry": "Example entry.",
        }
    ]


class TestHighlightRepresentationBuilderR1(TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.temp_root = self.root / "runs" / "_tmp_tests" / "highlight_builder_r1"
        shutil.rmtree(self.temp_root, ignore_errors=True)
        self.temp_root.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_root, ignore_errors=True)

    def test_build_r1_payload_extracts_author_highlights_and_assigns_ids(self) -> None:
        from review_pipeline.highlight_representation.builder import build_r1_payload

        payload = build_r1_payload(topic_id="topic_001", papers=build_sample_papers())

        self.assertEqual(payload["topic_id"], "topic_001")
        self.assertEqual(payload["representation"], "r1")
        self.assertEqual(payload["source"], "author_highlights")
        self.assertEqual(payload["papers"][0]["paper_id"], "paper_001")
        self.assertEqual(payload["papers"][0]["highlight_units"][0]["highlight_id"], "paper_001_h1")
        self.assertEqual(payload["papers"][0]["highlight_units"][1]["highlight_id"], "paper_001_h2")

    def test_write_highlight_representation_bundle_writes_manifest_and_r1_artifact(self) -> None:
        from review_pipeline.highlight_representation.builder import (
            build_r1_payload,
            write_highlight_representation_bundle,
        )

        payload = build_r1_payload(topic_id="topic_001", papers=build_sample_papers())

        output_dir = self.temp_root / "bundle"
        output_dir.mkdir(parents=True, exist_ok=True)
        manifest_path, artifact_paths = write_highlight_representation_bundle(
            output_dir=output_dir,
            papers_file=Path("data/topics/topic_001/papers.jsonl"),
            payloads={"r1": payload},
        )

        self.assertTrue(manifest_path.exists())
        self.assertTrue(artifact_paths["r1"].exists())
        self.assertEqual(artifact_paths["r1"].name, "r1_author_highlights.json")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["topic_id"], "topic_001")
        self.assertEqual(manifest["source"], "author_highlights")
        self.assertEqual(manifest["artifacts"]["r1"], "r1_author_highlights.json")

        artifact = json.loads(artifact_paths["r1"].read_text(encoding="utf-8"))
        self.assertEqual(artifact["papers"][0]["highlight_units"][0]["text"], "First highlight.")
