from __future__ import annotations

import re
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNIT_PATTERN = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*__[a-z0-9]+(?:_[a-z0-9]+)*__[a-z0-9]+(?:_[a-z0-9]+)*$")
FORBIDDEN_STATE_WORDS = {"new", "latest", "final", "real", "prod", "正式版", "新版"}


class RepositoryLayoutTests(unittest.TestCase):
    def test_required_top_level_responsibility_directories_exist(self) -> None:
        required = (
            "methods/generation/proposed",
            "methods/generation/baselines",
            "methods/generation/ablations",
            "methods/generation/shared",
            "methods/evaluation/llm_judges",
            "methods/evaluation/expert_simulations",
            "methods/evaluation/statistics",
            "methods/evaluation/shared",
            "results/generation/proposed",
            "results/generation/baselines",
            "results/generation/ablations",
            "results/evaluation/llm_judges",
            "results/evaluation/expert_simulations",
            "results/evaluation/statistics",
            "tmp/generation",
            "tmp/evaluation",
            "tmp/logs",
            "tmp/debug",
            "tmp/resume",
        )

        missing = [relative for relative in required if not (PROJECT_ROOT / relative).is_dir()]
        self.assertEqual(missing, [], f"缺少目标职责目录：{missing}")

    def test_generation_experiment_unit_names_are_stable_snake_case(self) -> None:
        unit_roots = (
            PROJECT_ROOT / "methods" / "generation" / "proposed",
            PROJECT_ROOT / "methods" / "generation" / "baselines",
            PROJECT_ROOT / "methods" / "generation" / "ablations",
        )
        invalid: list[str] = []
        for unit_root in unit_roots:
            if not unit_root.is_dir():
                continue
            for child in unit_root.iterdir():
                if not child.is_dir() or child.name.startswith("__"):
                    continue
                tokens = set(child.name.split("__"))
                if not UNIT_PATTERN.fullmatch(child.name) or tokens.intersection(FORBIDDEN_STATE_WORDS):
                    invalid.append(child.relative_to(PROJECT_ROOT).as_posix())

        self.assertEqual(invalid, [], f"存在不稳定实验单元目录名：{invalid}")


if __name__ == "__main__":
    unittest.main()
