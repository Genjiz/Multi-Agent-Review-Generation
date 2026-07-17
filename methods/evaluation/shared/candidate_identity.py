"""由生成实验稳定身份构造评估候选键。"""

from __future__ import annotations

import re
from dataclasses import dataclass


_TYPE_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
_UNIT_PATTERN = re.compile(r"^[a-z0-9_]+__[a-z0-9_]+__[a-z0-9_]+$")
_TOPIC_PATTERN = re.compile(r"^topic_[0-9]{3}$")
_RECORD_PATTERN = re.compile(r"^review_[0-9]{3,}$")


@dataclass(frozen=True, slots=True)
class CandidateIdentity:
    """一个待评综述的四轴稳定身份。"""

    generation_type: str
    generation_unit_id: str
    topic_id: str
    record_id: str

    def __post_init__(self) -> None:
        checks = (
            (self.generation_type, _TYPE_PATTERN, "generation_type"),
            (self.generation_unit_id, _UNIT_PATTERN, "generation_unit_id"),
            (self.topic_id, _TOPIC_PATTERN, "topic_id"),
            (self.record_id, _RECORD_PATTERN, "record_id"),
        )
        for value, pattern, label in checks:
            if pattern.fullmatch(value) is None:
                raise ValueError(f"无效 {label}：{value}")

    @property
    def key(self) -> str:
        return "/".join(
            (
                self.generation_type,
                self.generation_unit_id,
                self.topic_id,
                self.record_id,
            )
        )
