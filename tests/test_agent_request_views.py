from __future__ import annotations

import unittest


class TestAgentRequestViews(unittest.TestCase):
    def test_build_model_visible_payload_strips_runtime_metadata_recursively(self) -> None:
        from review_pipeline.contracts import build_model_visible_payload

        payload = {
            "topic_id": "topic_001",
            "highlight_strategy": {
                "strategy_id": "hs_r1_psw_v1",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
                "notes": "runtime only",
            },
            "highlight_payload": {
                "topic_id": "topic_001",
                "representation": "r1",
                "source": "author_highlights",
                "schema_version": "1",
                "papers": [{"paper_id": "paper_001", "highlight_units": [{"highlight_id": "h1", "text": "x"}]}],
            },
            "highlight_payload_meta": {
                "representation": "r1",
                "source": "author_highlights",
                "schema_version": "1",
                "strategy_id": "hs_r1_psw_v1",
                "artifact_path": "artifact.json",
            },
            "planner_outline": {
                "version": 1,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "highlight_strategy": {
                    "strategy_id": "hs_r1_psw_v1",
                    "representation": "r1",
                    "source": "author_highlights",
                    "injection_mode": "planner_and_section_writer",
                    "notes": "nested",
                },
                "sections": [],
            },
        }

        visible = build_model_visible_payload(payload)

        self.assertEqual(
            visible["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )
        self.assertNotIn("highlight_payload_meta", visible)
        self.assertNotIn("schema_version", visible["highlight_payload"])
        self.assertNotIn("version", visible["planner_outline"])
        self.assertNotIn("generated_at_utc", visible["planner_outline"])
        self.assertEqual(
            visible["planner_outline"]["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )


if __name__ == "__main__":
    unittest.main()
