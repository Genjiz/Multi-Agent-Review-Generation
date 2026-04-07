"""高亮表征工件模型与命名约定。"""

from __future__ import annotations

from pydantic import BaseModel, Field


DEFAULT_HIGHLIGHT_SOURCE = "author_highlights"
DEFAULT_SCHEMA_VERSION = "1"
DEFAULT_TAGSET_VERSION = "1"


class HighlightRepresentationManifest(BaseModel):
    """描述某个 topic 下高亮表征工件的 manifest。"""

    topic_id: str = Field(description="当前主题标识")
    source: str = Field(description="高亮来源")
    papers_file: str = Field(description="构建工件时使用的 papers.jsonl 路径")
    schema_version: str = Field(description="工件结构版本")
    tagset_version: str = Field(description="受控标签版本")
    builder_model: str | None = Field(default=None, description="构建工件所用模型标识")
    builder_prompt_version: str | None = Field(default=None, description="构建工件所用 prompt 版本")
    built_at: str = Field(description="工件构建时间")
    artifacts: dict[str, str] = Field(description="representation 到工件文件名的映射")


def artifact_filename(representation: str, source: str = DEFAULT_HIGHLIGHT_SOURCE) -> str:
    """返回某个 representation 对应的工件文件名。"""

    return f"{representation}_{source}.json"
