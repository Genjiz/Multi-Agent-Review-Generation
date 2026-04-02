from __future__ import annotations

import unittest
from pathlib import Path

from review_pipeline.data.reference_registry import build_registry
from scripts.build_reference_registry import build_registry as script_build_registry


class TestPipelineReferenceRegistry(unittest.TestCase):
    def test_script_wrapper_reexports_package_build_registry(self) -> None:
        self.assertIs(script_build_registry, build_registry)

    def test_build_registry_dedupes_ids_and_tracks_warnings(self) -> None:
        papers = [
            {
                "paper_id": "p1",
                "title": "Paper One",
                "reference_entry": "Author (2024). Paper One.",
                "metadata": {"year": 2024, "venue": "IPM", "doi": "", "authors": "A", "keywords": ""},
            },
            {
                "paper_id": "p1",
                "title": "Paper One Duplicate",
                "reference_entry": "Author (2024). Paper One Duplicate.",
                "metadata": {},
            },
            {
                "paper_id": "",
                "title": "Missing Id",
                "reference_entry": "",
                "metadata": {},
            },
        ]

        out = build_registry(papers, Path("data/topics/topic_001/papers.jsonl"))

        self.assertEqual(out["count"], 1)
        self.assertEqual(out["ordered_paper_ids"], ["p1"])
        self.assertEqual(out["entries"]["p1"]["citation_index"], 1)
        self.assertEqual(out["entries"]["p1"]["citation_tag_id"], "[@p1]")
        self.assertEqual(len(out["warnings"]), 2)


if __name__ == "__main__":
    unittest.main()
