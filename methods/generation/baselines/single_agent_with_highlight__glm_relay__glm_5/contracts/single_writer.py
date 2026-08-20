"""Single Writer 的严格输入输出合同。"""

from __future__ import annotations

from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


NonEmptyStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
ReviewMarkdown = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=10),
]


class StrictModel(BaseModel):
    """拒绝合同之外的字段。"""

    model_config = ConfigDict(extra="forbid")


class SingleWriterPaperMetadata(StrictModel):
    """单智能体基线可见的基础元数据。"""

    year: int
    journal: NonEmptyStr
    keywords: str = ""

    @field_validator("keywords")
    @classmethod
    def strip_keywords(cls, value: str) -> str:
        return value.strip()


class SingleWriterPaper(StrictModel):
    """SA-H 可见的一篇自包含论文记录。"""

    paper_id: NonEmptyStr
    title: NonEmptyStr
    abstract: NonEmptyStr
    metadata: SingleWriterPaperMetadata
    author_highlights: list[NonEmptyStr] = Field(min_length=1)


class SingleWriterInput(StrictModel):
    """Single Writer 调用前必须通过校验的输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    papers: list[SingleWriterPaper] = Field(min_length=1)

    @model_validator(mode="after")
    def paper_ids_are_unique(self) -> SingleWriterInput:
        paper_ids = [paper.paper_id for paper in self.papers]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("single_writer 输入包含重复 paper_id")
        return self


class SingleWriterOutput(StrictModel):
    """Single Writer 只返回最终综述正文。"""

    review_markdown: ReviewMarkdown
