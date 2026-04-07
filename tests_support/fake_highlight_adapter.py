"""供 highlight response CLI 测试使用的假模型适配器。"""

from __future__ import annotations

import json
import re


class FakeHighlightModel:
    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs

    def invoke(self, request: str):
        paper_id = _extract_paper_id(request)
        if "R3 facet-tagged highlights" in request:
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
        elif "R5 claim cards" in request:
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
        else:
            raise ValueError(f"Unexpected request: {request}")

        class Response:
            def __init__(self, text: str) -> None:
                self.content = text

        return Response(content)


def _extract_paper_id(request: str) -> str:
    match = re.search(r"论文\s+([^\s]+)", request)
    if not match:
        raise ValueError(f"Cannot extract paper_id from request: {request}")
    return match.group(1)
