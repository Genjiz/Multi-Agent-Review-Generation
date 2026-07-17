"""生成记录的稳定身份规则。"""

from __future__ import annotations

import re


_RECORD_ID_PATTERN = re.compile(r"^review_([0-9]{3})$")


def format_record_id(sequence: int) -> str:
    """把 1 到 999 的正整数格式化为稳定记录 ID。"""

    if isinstance(sequence, bool) or not isinstance(sequence, int):
        raise TypeError("记录序号必须是整数")
    if sequence < 1 or sequence > 999:
        raise ValueError("记录序号必须位于 1 到 999")
    return f"review_{sequence:03d}"


def validate_record_id(record_id: str) -> str:
    """验证并返回规范化记录 ID。"""

    normalized = str(record_id).strip()
    match = _RECORD_ID_PATTERN.fullmatch(normalized)
    if match is None or match.group(1) == "000":
        raise ValueError(f"无效 record_id：{record_id}")
    return normalized
