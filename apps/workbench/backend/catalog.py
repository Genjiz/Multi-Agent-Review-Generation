"""从正式目录合同投影 Workbench topic 与实验单元。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path


_UNIT_PATTERN = re.compile(r"^[a-z0-9_]+__[a-z0-9_]+__[a-z0-9_]+$")


@dataclass(frozen=True, slots=True)
class Topic:
    topic_id: str
    title: str
    directory: str


@dataclass(frozen=True, slots=True)
class GenerationUnit:
    generation_type: str
    unit_id: str
    module: str


def load_topics(*, project_root: Path) -> list[Topic]:
    index_path = Path(project_root).resolve() / "data" / "topics" / "index.json"
    payload = json.loads(index_path.read_text(encoding="utf-8"))
    topics = payload.get("topics")
    if not isinstance(topics, dict):
        raise ValueError(f"主题索引缺少 topics：{index_path}")
    rows: list[Topic] = []
    for topic_id, entry in sorted(topics.items()):
        if not isinstance(entry, dict):
            raise ValueError(f"主题索引项必须是对象：{topic_id}")
        rows.append(
            Topic(
                topic_id=topic_id,
                title=str(entry.get("title", "")).strip(),
                directory=str(entry.get("directory", "")).strip(),
            )
        )
    return rows


def discover_generation_units(*, project_root: Path) -> list[GenerationUnit]:
    generation_root = Path(project_root).resolve() / "methods" / "generation"
    rows: list[GenerationUnit] = []
    for generation_type in ("proposed", "baselines", "ablations"):
        category_root = generation_root / generation_type
        if not category_root.is_dir():
            continue
        for unit_root in sorted(category_root.iterdir(), key=lambda path: path.name):
            if (
                not unit_root.is_dir()
                or _UNIT_PATTERN.fullmatch(unit_root.name) is None
                or not (unit_root / "run.py").is_file()
            ):
                continue
            rows.append(
                GenerationUnit(
                    generation_type=generation_type,
                    unit_id=unit_root.name,
                    module=f"methods.generation.{generation_type}.{unit_root.name}.run",
                )
            )
    return rows


def build_generation_command(
    *,
    unit: GenerationUnit,
    topic_id: str,
    record_id: str,
) -> list[str]:
    """只为目录扫描登记过的固定模块构造命令。"""

    return [
        "conda",
        "run",
        "--no-capture-output",
        "-n",
        "AutoReview",
        "python",
        "-X",
        "utf8",
        "-m",
        unit.module,
        "--topic-id",
        topic_id,
        "--record-id",
        record_id,
    ]


def workbench_log_root(*, project_root: Path) -> Path:
    return Path(project_root).resolve() / "tmp" / "logs" / "workbench"
