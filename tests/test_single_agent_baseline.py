from __future__ import annotations

import json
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

    def test_build_single_agent_input_omits_highlight_payload_for_none(self) -> None:
        from review_pipeline.single_agent_baseline import build_single_agent_input, load_papers_jsonl

        papers = load_papers_jsonl(self.fixture.papers_file)
        payload = build_single_agent_input(
            topic_id="topic_001",
            topic_title="Test Topic",
            papers=papers,
            representation="none",
        )

        self.assertEqual(payload["representation"], "none")
        self.assertNotIn("highlight_payload", payload)
        self.assertNotIn("author_highlights", payload["papers"][0])
        self.assertIn("abstract", payload["papers"][0])

    def test_build_single_agent_input_includes_optional_highlight_payload(self) -> None:
        from review_pipeline.single_agent_baseline import build_single_agent_input, load_papers_jsonl

        papers = load_papers_jsonl(self.fixture.papers_file)
        highlight_payload = {
            "topic_id": "topic_001",
            "representation": "r3",
            "source": "author_highlights",
            "schema_version": "1",
            "papers": [{"paper_id": "paper_001", "highlight_units": [{"highlight_id": "paper_001_h1", "text": "x", "facet": "technical_key"}]}],
        }
        payload = build_single_agent_input(
            topic_id="topic_001",
            topic_title="Test Topic",
            papers=papers,
            representation="r3",
            highlight_payload=highlight_payload,
        )

        self.assertEqual(payload["representation"], "r3")
        self.assertIn("highlight_payload", payload)
        self.assertEqual(payload["highlight_payload"]["representation"], "r3")
        self.assertNotIn("author_highlights", payload["papers"][0])

    def test_build_single_agent_input_sets_required_sections_and_target_range(self) -> None:
        from review_pipeline.single_agent_baseline import build_single_agent_input, load_papers_jsonl

        papers = load_papers_jsonl(self.fixture.papers_file)
        payload = build_single_agent_input(
            topic_id="topic_001",
            topic_title="Test Topic",
            papers=papers,
            representation="none",
        )

        self.assertEqual(payload["required_sections"], ["引言", "比较分析", "研究空白", "未来方向", "结论"])
        self.assertEqual(payload["target_word_count"], {"min": 3000, "max": 5000})

    def test_resolve_single_agent_run_dir_uses_topic_scoped_layout(self) -> None:
        from review_pipeline.run_paths import resolve_single_agent_run_dir

        result = resolve_single_agent_run_dir(
            project_root=self.root,
            topic_id="topic_001",
            run_id="exp__deepseek__sa_h__run01",
            representation="r1",
            use_mock=False,
        )

        self.assertEqual(
            result,
            self.root / "runs" / "topics" / "topic_001" / "single_agent" / "exp__deepseek__sa_h__run01__r1",
        )

    def test_resolve_single_agent_run_dir_uses_topic_mock_layout(self) -> None:
        from review_pipeline.run_paths import resolve_single_agent_run_dir

        result = resolve_single_agent_run_dir(
            project_root=self.root,
            topic_id="topic_001",
            run_id="exp__deepseek__sa_h__run01",
            representation="r1",
            use_mock=True,
        )

        self.assertEqual(
            result,
            self.root
            / "runs"
            / "tmp"
            / "mock"
            / "topics"
            / "topic_001"
            / "single_agent"
            / "exp__deepseek__sa_h__run01__r1__mock",
        )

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

    def test_parse_single_agent_output_accepts_h1_required_sections_and_normalizes_to_h2(self) -> None:
        from review_pipeline.single_agent_baseline import parse_single_agent_output

        payload = _sample_output()
        payload["review_markdown"] = (
            "# 引言\n内容 A [@paper_001]\n\n"
            "# 比较分析\n内容 B [@paper_001][@paper_002]\n\n"
            "# 研究空白\n内容 C [@paper_002]\n\n"
            "# 未来方向\n内容 D [@paper_001]\n\n"
            "# 结论\n内容 E [@paper_002]\n"
        )

        normalized = parse_single_agent_output(payload)

        self.assertIn("## 引言", normalized["review_markdown"])
        self.assertIn("## 比较分析", normalized["review_markdown"])
        self.assertIn("## 研究空白", normalized["review_markdown"])
        self.assertIn("## 未来方向", normalized["review_markdown"])
        self.assertIn("## 结论", normalized["review_markdown"])

    def test_run_single_agent_baseline_writes_expected_artifacts(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        result = run_single_agent_baseline(
            config_path=self.fixture.config_path,
            representation="r1",
            use_mock=True,
            run_dir_override=self.run_dir,
        )

        self.assertEqual(result["section_order"], ["引言", "比较分析", "研究空白", "未来方向", "结论"])
        self.assertTrue((self.run_dir / "input_payload.json").exists())
        self.assertTrue((self.run_dir / "prompt.txt").exists())
        self.assertTrue((self.run_dir / "output_raw.txt").exists())
        self.assertTrue((self.run_dir / "output_parsed.json").exists())
        self.assertTrue((self.run_dir / "review_final.md").exists())
        review_text = (self.run_dir / "review_final.md").read_text(encoding="utf-8")
        self.assertIn("## 参考文献", review_text)
        self.assertIn("[1]", review_text)
        self.assertIn("[1,2]", review_text)
        self.assertNotIn("@paper_001", review_text)

    def test_run_single_agent_baseline_uses_topic_scoped_default_run_dir(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        result = run_single_agent_baseline(
            config_path=self.fixture.config_path,
            representation="r1",
            use_mock=True,
            run_id="exp__deepseek__sa_h__run01",
        )
        self.addCleanup(lambda: shutil.rmtree(Path(result["run_dir"]), ignore_errors=True))

        self.assertEqual(
            Path(result["run_dir"]),
            self.root
            / "runs"
            / "tmp"
            / "mock"
            / "topics"
            / "topic_001"
            / "single_agent"
            / "exp__deepseek__sa_h__run01__r1__mock",
        )
        self.assertTrue((Path(result["run_dir"]) / "review_final.md").exists())

    def test_run_single_agent_baseline_mock_supports_none_and_r3(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        none_dir = self.root / "runs" / "_mock" / "test_single_agent_baseline__none"
        r3_dir = self.root / "runs" / "_mock" / "test_single_agent_baseline__r3"
        shutil.rmtree(none_dir, ignore_errors=True)
        shutil.rmtree(r3_dir, ignore_errors=True)
        self.addCleanup(lambda: shutil.rmtree(none_dir, ignore_errors=True))
        self.addCleanup(lambda: shutil.rmtree(r3_dir, ignore_errors=True))

        run_single_agent_baseline(
            config_path=self.fixture.config_path,
            representation="none",
            use_mock=True,
            run_dir_override=none_dir,
        )
        run_single_agent_baseline(
            config_path=self.fixture.config_path,
            representation="r3",
            use_mock=True,
            run_dir_override=r3_dir,
        )

        none_payload = json.loads((none_dir / "input_payload.json").read_text(encoding="utf-8"))
        r3_payload = json.loads((r3_dir / "input_payload.json").read_text(encoding="utf-8"))
        self.assertNotIn("highlight_payload", none_payload)
        self.assertIn("highlight_payload", r3_payload)
        self.assertNotIn("author_highlights", r3_payload["papers"][0])
        self.assertTrue((none_dir / "review_final.md").exists())
        self.assertTrue((r3_dir / "review_final.md").exists())
        self.assertIn("## 参考文献", (none_dir / "review_final.md").read_text(encoding="utf-8"))
        self.assertIn("## 参考文献", (r3_dir / "review_final.md").read_text(encoding="utf-8"))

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
                        representation="none",
                        use_mock=False,
                        run_dir_override=self.run_dir,
                    )

        self.assertEqual(captured["agent_name"], "single_agent_review")
        self.assertEqual(captured["format_instructions"], "Representation: none")
        self.assertTrue(bool(captured.get("stream")))
        self.assertEqual((captured["request_dump_path"]).name, "prompt.txt")
        self.assertEqual((captured["response_dump_path"]).name, "output_raw.txt")

    def test_run_single_agent_baseline_prepends_title_when_markdown_lacks_h1(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        response = _sample_output()
        response["review_markdown"] = str(response["review_markdown"]).replace("# 测试综述标题\n\n", "", 1)

        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "test-key"}, clear=False):
            with patch("review_pipeline.single_agent_baseline.create_model", return_value=object()):
                with patch("review_pipeline.single_agent_baseline.invoke_json", return_value=response):
                    run_single_agent_baseline(
                        config_path=self.fixture.config_path,
                        representation="none",
                        use_mock=False,
                        run_dir_override=self.run_dir,
                    )

        review_text = (self.run_dir / "review_final.md").read_text(encoding="utf-8")
        self.assertTrue(review_text.startswith("# 测试综述标题\n\n"))

    def test_mock_single_agent_with_llm_profile_does_not_require_profile_env(self) -> None:
        from review_pipeline.single_agent_baseline import run_single_agent_baseline

        with patch("review_pipeline.single_agent_baseline.load_dotenv_if_exists", return_value=None):
            with patch.dict("os.environ", {}, clear=True):
                result = run_single_agent_baseline(
                    config_path=self.fixture.config_path,
                    representation="none",
                    use_mock=True,
                    llm_profile="glm",
                    run_dir_override=self.run_dir,
                )

        self.assertEqual(result["run_id"], self.run_dir.name)
        self.assertTrue((self.run_dir / "review_final.md").exists())


if __name__ == "__main__":
    unittest.main()
