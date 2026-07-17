from __future__ import annotations

import importlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.support.fake_llm import ScriptedFakeLlmClient
from tests.support.proposed_fixture import valid_responses


RUN_MODULE = (
    "methods.generation.proposed."
    "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.run"
)


class Topic001RegressionTests(unittest.TestCase):
    def test_existing_topic_inputs_complete_new_formal_bundle_offline(self) -> None:
        source_root = Path(__file__).resolve().parents[2]
        source_topics = source_root / "data" / "topics"
        source_index = json.loads((source_topics / "index.json").read_text(encoding="utf-8"))
        source_entry = source_index["topics"]["topic_001"]
        source_topic = source_topics / source_entry["directory"]

        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            target_topics = project_root / "data" / "topics"
            target_topic = target_topics / source_entry["directory"]
            (target_topic / "highlight_representations").mkdir(parents=True)
            (target_topics / "index.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "topics": {"topic_001": source_entry},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            for relative_path in (
                "source_table.xlsx",
                "papers.jsonl",
                "reference_registry.json",
                "highlight_representations/r1_author_highlights.json",
            ):
                shutil.copy2(source_topic / relative_path, target_topic / relative_path)

            registry = json.loads(
                (target_topic / "reference_registry.json").read_text(encoding="utf-8")
            )
            paper_ids = tuple(registry["ordered_paper_ids"][:2])
            self.assertEqual(len(paper_ids), 2)

            responses = valid_responses(topic_id="topic_001", paper_ids=paper_ids)
            base_claim = responses["section_writer"]["claim_citation"]["claims"][0]
            responses["section_writer"]["claim_citation"]["claims"] = [
                {**base_claim, "claim_id": f"claim_{index:03d}"}
                for index in range(1, 6)
            ]
            responses["review_editor"]["edited_review_markdown"] += (
                "\n\n该离线回归段落用于验证五十篇输入时的正式正文长度门禁。"
                f"[@{paper_ids[0]}; @{paper_ids[1]}]"
            ) * 30

            run_module = importlib.import_module(RUN_MODULE)
            outcome = run_module.execute(
                project_root=project_root,
                topic_id="topic_001",
                record_id="review_001",
                client=ScriptedFakeLlmClient(responses),
            )
            result_root = outcome.record_path.parents[1]

            self.assertEqual(outcome.status, "completed")
            self.assertTrue((result_root / "reviews" / "review_001.md").is_file())
            self.assertEqual(len(list((result_root / "stages").glob("review_001__*.json"))), 6)
            record = json.loads(outcome.record_path.read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "completed")
            for artifact_path in record["artifacts"].values():
                self.assertTrue((result_root / artifact_path).is_file())


if __name__ == "__main__":
    unittest.main()
