"""本实验单元合同的公共模型。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class StageOutputModel(BaseModel):
    """允许保留模型返回的附加审计字段。"""

    model_config = ConfigDict(extra="allow")

    topic_id: str


JsonObject = dict[str, Any]
