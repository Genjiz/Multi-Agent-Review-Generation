from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from tests.highlight_runtime_test_helper import (
    cleanup_highlight_runtime_fixture,
    create_highlight_runtime_fixture,
)


ALL_AGENTS = (
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "auditor",
)


def build_payload() -> dict[str, object]:
    return {
        "topic_id": "topic_001",
        "representation": "r1",
        "source": "author_highlights",
        "schema_version": "1",
        "papers": [
            {
                "paper_id": "paper_001",
                "highlight_units": [
                    {
                        "highlight_id": "paper_001_h1",
                        "text": "Example highlight.",
                    }
                ],
            }
        ],
    }


def build_payload_meta() -> dict[str, str]:
    return {
        "representation": "r1",
        "source": "author_highlights",
        "schema_version": "1",
        "strategy_id": "hs_r1_test",
        "artifact_path": "data/topics/topic_001/highlight_representations/r1_author_highlights.json",
    }


class TestHighlightInjectionPolicy(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(
            self.root,
            name="test_highlight_injection_policy",
        )
        self.config_path = self.fixture.config_path
        self.run_dir = self.fixture.run_dir
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def assert_visible_agents(self, injection_mode: str, expected_visible: set[str]) -> None:
        from review_pipeline.agents.runtime import build_agent_highlight_views
        from review_pipeline.highlight_representation.policy import build_agent_visibility

        visibility = build_agent_visibility(injection_mode)
        payloads, payload_metas = build_agent_highlight_views(
            injection_mode=injection_mode,
            highlight_payload=build_payload(),
            highlight_payload_meta=build_payload_meta(),
        )

        self.assertEqual(set(visibility), set(ALL_AGENTS))
        for agent in ALL_AGENTS:
            self.assertEqual(visibility[agent], agent in expected_visible)
            if agent in expected_visible:
                self.assertIsNotNone(payloads[agent])
                self.assertIsNotNone(payload_metas[agent])
            else:
                self.assertIsNone(payloads[agent])
                self.assertIsNone(payload_metas[agent])

    def test_planner_only_only_exposes_highlight_payload_to_planner(self) -> None:
        self.assert_visible_agents("planner_only", {"planner"})

    def test_section_writer_only_only_exposes_highlight_payload_to_section_writer(self) -> None:
        self.assert_visible_agents("section_writer_only", {"section_writer"})

    def test_planner_and_section_writer_only_exposes_highlight_payload_to_two_agents(self) -> None:
        self.assert_visible_agents("planner_and_section_writer", {"planner", "section_writer"})

    def test_all_highlight_consumers_exposes_highlight_payload_to_all_agents(self) -> None:
        self.assert_visible_agents("all_highlight_consumers", set(ALL_AGENTS))

    def test_none_injection_mode_hides_highlight_payload_from_all_agents(self) -> None:
        self.assert_visible_agents("none", set())

    def test_build_agent_run_request_exposes_papers_without_raw_highlights(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )

        self.assertTrue(request.agent_papers)
        self.assertNotIn("auto_highlights", request.agent_papers[0])
        self.assertNotIn("author_highlights", request.agent_papers[0])
        self.assertIn("paper_id", request.agent_papers[0])

    def test_build_agent_run_request_loads_selected_artifact_and_applies_visibility(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request

        fixture = create_highlight_runtime_fixture(
            self.root,
            name="test_highlight_injection_policy_r5",
            representation="r5",
            injection_mode="all_highlight_consumers",
        )
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        request = build_agent_run_request(
            config_path=fixture.config_path,
            use_mock=True,
            run_dir_override=fixture.run_dir,
        )

        self.assertIsNotNone(request.highlight_payload)
        self.assertIsNotNone(request.highlight_payload_meta)
        self.assertEqual(request.highlight_payload["representation"], "r5")
        self.assertEqual(request.highlight_payload_meta["representation"], "r5")
        self.assertTrue(request.highlight_payload_meta["artifact_path"].endswith("r5_author_highlights.json"))
        for agent in ALL_AGENTS:
            self.assertEqual(request.highlight_payloads[agent], request.highlight_payload)
            self.assertEqual(request.highlight_payload_metas[agent], request.highlight_payload_meta)

    def test_build_agent_run_request_skips_highlight_loading_for_no_highlight_baseline(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request

        fixture = create_highlight_runtime_fixture(
            self.root,
            name="test_highlight_injection_policy_none",
            representation="none",
            injection_mode="none",
            write_highlight_bundle=False,
        )
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        request = build_agent_run_request(
            config_path=fixture.config_path,
            use_mock=True,
            run_dir_override=fixture.run_dir,
        )

        self.assertIsNone(request.highlight_payload)
        self.assertIsNone(request.highlight_payload_meta)
        for agent in ALL_AGENTS:
            self.assertIsNone(request.highlight_payloads[agent])
            self.assertIsNone(request.highlight_payload_metas[agent])
