from __future__ import annotations

import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


def _sample_output() -> dict[str, object]:
    return {
        "review_title": "测试综述标题",
        "review_markdown": (
            "# 测试综述标题\n\n"
            "## 引言\n内容 A [@paper_001]\n\n"
            "## 比较分析\n内容 B [@paper_001][@paper_002]\n\n"
            "## 研究空白\n内容 C [@paper_002]\n\n"
            "## 未来方向\n内容 D [@paper_001]\n\n"
            "## 结论\n内容 E [@paper_002]\n"
        ),
        "section_order": ["引言", "比较分析", "研究空白", "未来方向", "结论"],
        "global_used_paper_ids": ["paper_001", "paper_002"],
        "generation_notes": [],
    }


class TestSingleAgentBaseline(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_single_agent_baseline", paper_count=2)
        self.run_dir = self.root / "runs" / "_mock" / "test_single_agent_baseline__manual"
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_build_single_agent_input_omits_highlights_for_sa_a(self) -> None:
        from review_pipeline.single_agent_baseline import build_single_agent_input, load_papers_jsonl

        papers = load_papers_jsonl(self.fixture.papers_file)
        payload = build_single_agent_input(
            topic_id="topic_001",
            topic_title="Test Topic",
            papers=papers,
            condition="SA-A",
        )

        self.assertEqual(payload["condition_id"], "SA-A")
        self.assertNotIn("author_highlights", payload["papers"][0])
        self.assertIn("abstract", payload["papers"][0])

    def test_build_single_agent_input_includes_highlights_for_sa_h(self) -> None:
        from review_pipeline.single_agent_baseline import build_single_agent_input, load_papers_jsonl

        papers = load_papers_jsonl(self.fixture.papers_file)
        payload = build_single_agent_input(
            topic_id="topic_001",
            topic_title="Test Topic",
            papers=papers,
            condition="SA-H",
        )

        self.assertEqual(payload["condition_id"], "SA-H")
        self.assertIn("author_highlights", payload["papers"][0])
        self.assertTrue(payload["papers"][0]["author_highlights"])

    def test_build_single_agent_input_sets_required_sections_and_target_range(self) -> None:
        from review_pipeline.single_agent_baseline import build_single_agent_input, load_papers_jsonl

        papers = load_papers_jsonl(self.fixture.papers_file)
        payload = build_single_agent_input(
            topic_id="topic_001",
            topic_title="Test Topic",
            papers=papers,
            condition="SA-A",
        )

        self.assertEqual(payload["required_sections"], ["引言", "比较分析", "研究空白", "未来方向", "结论"])
        self.assertEqual(payload["target_word_count"], {"min": 3000, "max": 5000})

    def test_parse_single_agent_output_requires_review_title(self) -> None:
        from review_pipeline.single_agent_baseline import parse_single_agent_output

        payload = _sample_output()
        payload.pop("review_title")

        with self.assertRaises(ValueError):
            parse_single_agent_output(payload)

    def test_parse_single_agent_output_requires_review_markdown(self) -> None:
        from review_pipeline.single_agent_baseline import parse_single_agent_output

        payload = _sample_output()
        payload.pop("review_markdown")

        with self.assertRaises(ValueError):
            parse_single_agent_output(payload)

    def test_parse_single_agent_output_requires_all_required_sections(self) -> None:
        from review_pipeline.single_agent_baseline import parse_single_agent_output

        payload = _sample_output()
        payload["review_markdown"] = str(payload["review_markdown"]).replace("## 未来方向\n内容 D [@paper_001]\n\n", "")

        with self.assertRaises(ValueError):
            parse_single_agent_output(payload)

    def test_run_single_agent_baseline_writes_expected_artifacts(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        result = run_single_agent_baseline(
            config_path=self.fixture.config_path,
            condition="SA-H",
            use_mock=True,
            run_dir_override=self.run_dir,
        )

        self.assertEqual(result["section_order"], ["引言", "比较分析", "研究空白", "未来方向", "结论"])
        self.assertTrue((self.run_dir / "input_payload.json").exists())
        self.assertTrue((self.run_dir / "prompt.txt").exists())
        self.assertTrue((self.run_dir / "output_raw.txt").exists())
        self.assertTrue((self.run_dir / "output_parsed.json").exists())
        self.assertTrue((self.run_dir / "review_final.md").exists())

    def test_run_single_agent_baseline_mock_supports_sa_a_and_sa_h(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        sa_a_dir = self.root / "runs" / "_mock" / "test_single_agent_baseline__sa_a"
        sa_h_dir = self.root / "runs" / "_mock" / "test_single_agent_baseline__sa_h"
        shutil.rmtree(sa_a_dir, ignore_errors=True)
        shutil.rmtree(sa_h_dir, ignore_errors=True)
        self.addCleanup(lambda: shutil.rmtree(sa_a_dir, ignore_errors=True))
        self.addCleanup(lambda: shutil.rmtree(sa_h_dir, ignore_errors=True))

        run_single_agent_baseline(
            config_path=self.fixture.config_path,
            condition="SA-A",
            use_mock=True,
            run_dir_override=sa_a_dir,
        )
        run_single_agent_baseline(
            config_path=self.fixture.config_path,
            condition="SA-H",
            use_mock=True,
            run_dir_override=sa_h_dir,
        )

        sa_a_input = (sa_a_dir / "input_payload.json").read_text(encoding="utf-8")
        sa_h_input = (sa_h_dir / "input_payload.json").read_text(encoding="utf-8")
        self.assertNotIn("author_highlights", sa_a_input)
        self.assertIn("author_highlights", sa_h_input)
        self.assertTrue((sa_a_dir / "review_final.md").exists())
        self.assertTrue((sa_h_dir / "review_final.md").exists())

    def test_run_single_agent_baseline_passes_runtime_stream_flag_to_invoke_json(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        captured: dict[str, object] = {}

        def fake_invoke_json(
            model: object,
            agent_name: str,
            prompt_text: str,
            payload: dict[str, object],
            format_instructions: str | None = None,
            **kwargs: object,
        ) -> dict[str, object]:
            captured["model"] = model
            captured["agent_name"] = agent_name
            captured["prompt_text"] = prompt_text
            captured["payload"] = payload
            captured["format_instructions"] = format_instructions
            captured.update(kwargs)
            return _sample_output()

        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "test-key"}, clear=False):
            with patch("review_pipeline.single_agent_baseline.create_model", return_value=object()):
                with patch("review_pipeline.single_agent_baseline.invoke_json", side_effect=fake_invoke_json):
                    run_single_agent_baseline(
                        config_path=self.fixture.config_path,
                        condition="SA-A",
                        use_mock=False,
                        run_dir_override=self.run_dir,
                    )

        self.assertEqual(captured["agent_name"], "single_agent_review")
        self.assertEqual(captured["format_instructions"], "Condition: SA-A")
        self.assertTrue(bool(captured.get("stream")))
        self.assertEqual((captured["request_dump_path"]).name, "prompt.txt")
        self.assertEqual((captured["response_dump_path"]).name, "output_raw.txt")


if __name__ == "__main__":
    unittest.main()
