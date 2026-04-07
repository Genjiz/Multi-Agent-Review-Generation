from __future__ import annotations

import json
import shutil
from pathlib import Path
from unittest import TestCase


class TestHighlightRepresentationBuilderR3R5(TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixtures_dir = self.root / "tests" / "fixtures" / "highlight_representation"
        self.temp_root = self.root / "runs" / "_tmp_tests" / "highlight_builder_r3_r5"
        shutil.rmtree(self.temp_root, ignore_errors=True)
        self.temp_root.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_root, ignore_errors=True)

    def test_build_r3_prompt_describes_tagset_and_author_highlights(self) -> None:
        from review_pipeline.highlight_representation.builder import build_r3_prompt

        prompt = build_r3_prompt(
            paper={
                "paper_id": "paper_001",
                "title": "Example Paper",
                "abstract": "Example abstract.",
                "author_highlights": ["First highlight.", "Second highlight."],
            }
        )

        self.assertIn("technical_key", prompt)
        self.assertIn("author_highlights[1]", prompt)
        self.assertIn("paper_001", prompt)
        self.assertIn("highlight_units", prompt)
        self.assertIn("不要返回数组", prompt)
        self.assertIn("highlight_id 必须直接使用 author_highlights[n] 字符串", prompt)

    def test_parse_r3_response_returns_facet_tagged_units(self) -> None:
        from review_pipeline.highlight_representation.builder import parse_r3_response

        fixture_text = (self.fixtures_dir / "r3_response.json").read_text(encoding="utf-8")
        paper_payload = parse_r3_response(paper_id="paper_001", response_text=fixture_text)

        self.assertEqual(paper_payload["paper_id"], "paper_001")
        self.assertEqual(paper_payload["highlight_units"][0].facet, "technical_key")

    def test_parse_r5_response_returns_claim_cards_and_evidence_refs(self) -> None:
        from review_pipeline.highlight_representation.builder import parse_r5_response

        fixture_text = (self.fixtures_dir / "r5_response.json").read_text(encoding="utf-8")
        paper_payload = parse_r5_response(paper_id="paper_001", response_text=fixture_text)

        self.assertEqual(paper_payload["paper_id"], "paper_001")
        self.assertTrue(paper_payload["claim_cards"][0].claim_text)
        self.assertEqual(paper_payload["claim_cards"][0].evidence_refs[0].source, "author_highlights")
        self.assertEqual(paper_payload["claim_cards"][0].evidence_refs[1].source, "abstract")

    def test_build_r5_prompt_requires_claim_cards_object_contract(self) -> None:
        from review_pipeline.highlight_representation.builder import build_r5_prompt

        prompt = build_r5_prompt(
            paper={
                "paper_id": "paper_001",
                "title": "Example Paper",
                "abstract": "Example abstract.",
                "author_highlights": ["First highlight.", "Second highlight."],
            }
        )

        self.assertIn("claim_cards", prompt)
        self.assertIn("不要返回数组", prompt)
        self.assertIn("claim_id 必须是字符串", prompt)

    def test_build_r3_payload_from_response_dir_aggregates_papers_in_input_order(self) -> None:
        from review_pipeline.highlight_representation.builder import build_r3_payload_from_responses

        response_dir = self.temp_root / "r3_responses"
        response_dir.mkdir(parents=True, exist_ok=True)
        fixture_text = (self.fixtures_dir / "r3_response.json").read_text(encoding="utf-8")
        (response_dir / "paper_001.json").write_text(fixture_text, encoding="utf-8")

        payload = build_r3_payload_from_responses(
            topic_id="topic_001",
            papers=[
                {
                    "paper_id": "paper_001",
                    "title": "Example Paper",
                    "abstract": "Example abstract.",
                    "author_highlights": ["First highlight.", "Second highlight."],
                }
            ],
            response_dir=response_dir,
        )

        self.assertEqual(payload["representation"], "r3")
        self.assertEqual(payload["papers"][0]["paper_id"], "paper_001")
        self.assertEqual(payload["papers"][0]["highlight_units"][0]["facet"], "technical_key")

    def test_build_r5_payload_from_response_dir_aggregates_claim_cards(self) -> None:
        from review_pipeline.highlight_representation.builder import build_r5_payload_from_responses

        response_dir = self.temp_root / "r5_responses"
        response_dir.mkdir(parents=True, exist_ok=True)
        fixture_text = (self.fixtures_dir / "r5_response.json").read_text(encoding="utf-8")
        (response_dir / "paper_001.json").write_text(fixture_text, encoding="utf-8")

        payload = build_r5_payload_from_responses(
            topic_id="topic_001",
            papers=[
                {
                    "paper_id": "paper_001",
                    "title": "Example Paper",
                    "abstract": "Example abstract.",
                    "author_highlights": ["First highlight.", "Second highlight."],
                }
            ],
            response_dir=response_dir,
        )

        self.assertEqual(payload["representation"], "r5")
        self.assertEqual(payload["papers"][0]["paper_id"], "paper_001")
        self.assertEqual(payload["papers"][0]["claim_cards"][0]["claim_type"], "technical_key")

    def test_load_highlight_payload_reads_selected_representation_file(self) -> None:
        from review_pipeline.highlight_representation.loader import load_highlight_payload

        output_dir = self.temp_root / "loader_case"
        output_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "topic_id": "topic_001",
            "representation": "r3",
            "source": "author_highlights",
            "schema_version": "1",
            "papers": [
                {
                    "paper_id": "paper_001",
                    "highlight_units": [
                        {
                            "highlight_id": "paper_001_h1",
                            "text": "Example highlight.",
                            "facet": "technical_key",
                        }
                    ],
                }
            ],
        }
        (output_dir / "r3_author_highlights.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        loaded = load_highlight_payload(output_dir=output_dir, representation="r3")

        self.assertEqual(loaded["representation"], "r3")
        self.assertEqual(loaded["papers"][0]["highlight_units"][0]["facet"], "technical_key")
