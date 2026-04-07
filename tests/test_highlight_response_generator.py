from __future__ import annotations

import json
import shutil
from pathlib import Path
from unittest import TestCase


class _CountingModel:
    def __init__(self, representation: str) -> None:
        self.representation = representation
        self.calls: list[str] = []

    def invoke(self, request: str):
        self.calls.append(request)
        paper_id = request.split("论文 ", 1)[1].split(" ", 1)[0]
        if self.representation == "r3":
            content = json.dumps(
                {
                    "highlight_units": [
                        {
                            "highlight_id": f"{paper_id}_h1",
                            "text": f"Generated highlight for {paper_id}.",
                            "facet": "technical_key",
                        }
                    ]
                },
                ensure_ascii=False,
            )
        else:
            content = json.dumps(
                {
                    "claim_cards": [
                        {
                            "claim_id": f"{paper_id}_c1",
                            "claim_text": f"Generated claim for {paper_id}.",
                            "claim_type": "technical_key",
                            "evidence_refs": [
                                {
                                    "source": "author_highlights",
                                    "ref": "author_highlights[1]",
                                    "text": f"Generated highlight for {paper_id}.",
                                }
                            ],
                        }
                    ]
                },
                ensure_ascii=False,
            )

        class Response:
            def __init__(self, text: str) -> None:
                self.content = text

        return Response(content)


class _RetryingR3Model:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def invoke(self, request: str):
        self.calls.append(request)
        paper_id = request.split("论文 ", 1)[1].split(" ", 1)[0]
        if len(self.calls) == 1:
            content = json.dumps(
                {
                    "highlights": [
                        {
                            "highlight_id": 1,
                            "text": f"Generated highlight for {paper_id}.",
                            "facet": "technical_key",
                        }
                    ]
                },
                ensure_ascii=False,
            )
        else:
            content = json.dumps(
                {
                    "highlight_units": [
                        {
                            "highlight_id": f"{paper_id}_h1",
                            "text": f"Generated highlight for {paper_id}.",
                            "facet": "technical_key",
                        }
                    ]
                },
                ensure_ascii=False,
            )

        class Response:
            def __init__(self, text: str) -> None:
                self.content = text

        return Response(content)


class _AlwaysInvalidR3Model:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def invoke(self, request: str):
        self.calls.append(request)
        paper_id = request.split("论文 ", 1)[1].split(" ", 1)[0]
        content = json.dumps(
            {
                "highlights": [
                    {
                        "highlight_id": 1,
                        "text": f"Generated highlight for {paper_id}.",
                        "facet": "technical_key",
                    }
                ]
            },
            ensure_ascii=False,
        )

        class Response:
            def __init__(self, text: str) -> None:
                self.content = text

        return Response(content)


class TestHighlightResponseGenerator(TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.temp_root = self.root / "runs" / "_tmp_tests" / "highlight_response_generator"
        shutil.rmtree(self.temp_root, ignore_errors=True)
        self.temp_root.mkdir(parents=True, exist_ok=True)
        self.papers = [
            {
                "paper_id": "paper_001",
                "title": "Example Paper One",
                "abstract": "Example abstract one.",
                "author_highlights": ["First highlight."],
            },
            {
                "paper_id": "paper_002",
                "title": "Example Paper Two",
                "abstract": "Example abstract two.",
                "author_highlights": ["Second highlight."],
            },
        ]

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_root, ignore_errors=True)

    def test_generate_r3_responses_writes_one_response_file_per_paper(self) -> None:
        from review_pipeline.highlight_representation.generator import generate_highlight_responses

        output_dir = self.temp_root / "r3_responses"
        model = _CountingModel("r3")

        summary = generate_highlight_responses(
            model=model,
            representation="r3",
            papers=self.papers,
            output_dir=output_dir,
        )

        self.assertEqual(summary["generated"], 2)
        self.assertEqual(summary["skipped"], 0)
        self.assertEqual(len(model.calls), 2)
        payload = json.loads((output_dir / "paper_001.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["highlight_units"][0]["facet"], "technical_key")

    def test_generate_r5_responses_skips_existing_files_by_default(self) -> None:
        from review_pipeline.highlight_representation.generator import generate_highlight_responses

        output_dir = self.temp_root / "r5_responses"
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "paper_001.json").write_text(
            json.dumps(
                {
                    "claim_cards": [
                        {
                            "claim_id": "paper_001_c1",
                            "claim_text": "Existing claim.",
                            "claim_type": "technical_key",
                            "evidence_refs": [
                                {
                                    "source": "author_highlights",
                                    "ref": "author_highlights[1]",
                                    "text": "Existing evidence.",
                                }
                            ],
                        }
                    ]
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        model = _CountingModel("r5")

        summary = generate_highlight_responses(
            model=model,
            representation="r5",
            papers=self.papers,
            output_dir=output_dir,
        )

        self.assertEqual(summary["generated"], 1)
        self.assertEqual(summary["skipped"], 1)
        self.assertEqual(len(model.calls), 1)
        payload = json.loads((output_dir / "paper_002.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["claim_cards"][0]["claim_type"], "technical_key")

    def test_generate_r3_responses_retries_when_response_violates_contract(self) -> None:
        from review_pipeline.highlight_representation.generator import generate_highlight_responses

        output_dir = self.temp_root / "r3_retry_responses"
        model = _RetryingR3Model()

        summary = generate_highlight_responses(
            model=model,
            representation="r3",
            papers=self.papers[:1],
            output_dir=output_dir,
        )

        self.assertEqual(summary["generated"], 1)
        self.assertEqual(summary["skipped"], 0)
        self.assertEqual(len(model.calls), 2)
        payload = json.loads((output_dir / "paper_001.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["highlight_units"][0]["facet"], "technical_key")

    def test_generate_r3_responses_raises_after_retry_budget_exhausted(self) -> None:
        from review_pipeline.highlight_representation.generator import generate_highlight_responses

        output_dir = self.temp_root / "r3_invalid_responses"
        model = _AlwaysInvalidR3Model()

        with self.assertRaises(RuntimeError):
            generate_highlight_responses(
                model=model,
                representation="r3",
                papers=self.papers[:1],
                output_dir=output_dir,
            )

        self.assertEqual(len(model.calls), 3)
