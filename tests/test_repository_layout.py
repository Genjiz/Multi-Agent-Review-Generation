from __future__ import annotations

import re
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNIT_PATTERN = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*__[a-z0-9]+(?:_[a-z0-9]+)*__[a-z0-9]+(?:_[a-z0-9]+)*$")
FORBIDDEN_STATE_WORDS = {"new", "latest", "final", "real", "prod", "正式版", "新版"}
LEGACY_ROOTS = (
    "configs",
    "prompts",
    "schemas",
    "review_pipeline",
    "scripts",
    "tests_support",
    "workbench_ui",
    "tmp_render_manuscript_docx.py",
)
REMOVED_WORKBENCH_PATHS = (
    "apps",
    "start_workbench.bat",
    "tools/start_workbench_api.bat",
    "tools/start_workbench_api.py",
    "tools/start_workbench_ui.bat",
    "tests/apps",
    "docs/architecture/workbench-api-overview.md",
)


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

    def test_every_formal_experiment_unit_has_run_entrypoint(self) -> None:
        category_roots = (
            PROJECT_ROOT / "methods" / "generation" / "proposed",
            PROJECT_ROOT / "methods" / "generation" / "baselines",
            PROJECT_ROOT / "methods" / "generation" / "ablations",
            PROJECT_ROOT / "methods" / "evaluation" / "llm_judges",
            PROJECT_ROOT / "methods" / "evaluation" / "expert_simulations",
            PROJECT_ROOT / "methods" / "evaluation" / "statistics",
        )
        missing: list[str] = []
        for category_root in category_roots:
            for unit_dir in category_root.iterdir():
                if unit_dir.is_dir() and not unit_dir.name.startswith("__") and not (unit_dir / "run.py").is_file():
                    missing.append(unit_dir.relative_to(PROJECT_ROOT).as_posix())

        self.assertEqual(missing, [], f"正式实验单元缺少 run.py：{missing}")

    def test_env_example_has_blank_api_keys(self) -> None:
        values: dict[str, str] = {}
        for raw_line in (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()

        api_key_names = {name for name in values if name.endswith("_API_KEY")}
        self.assertEqual(
            api_key_names,
            {
                "LLM_DEEPSEEK_OFFICIAL_API_KEY",
                "LLM_MINIMAX_OFFICIAL_API_KEY",
                "LLM_GLM_RELAY_API_KEY",
                "LLM_GLM_MAAS_API_KEY",
                "LLM_QWEN_OFFICIAL_API_KEY",
                "LLM_QWEN_MAAS_API_KEY",
                "LLM_KIMI_RELAY_API_KEY",
            },
        )
        self.assertTrue(all(values[name] == "" for name in api_key_names))

    def test_legacy_runtime_roots_are_removed(self) -> None:
        existing = [relative for relative in LEGACY_ROOTS if (PROJECT_ROOT / relative).exists()]
        self.assertEqual(existing, [], f"旧架构路径仍然存在：{existing}")

    def test_workbench_surface_is_removed(self) -> None:
        existing = [
            relative
            for relative in REMOVED_WORKBENCH_PATHS
            if (PROJECT_ROOT / relative).exists()
        ]
        self.assertEqual(existing, [], f"已停用的 Workbench 路径仍然存在：{existing}")

    def test_current_runtime_docs_do_not_reference_workbench(self) -> None:
        markers = (
            "apps/workbench",
            "start_workbench",
            "## Workbench",
            "Workbench 前端",
            "Workbench 后端",
        )
        offending: list[str] = []
        for relative in (
            "README.md",
            "docs/architecture/current-system-architecture.md",
            "docs/specifications/target-implementation-spec.md",
        ):
            text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
            for marker in markers:
                if marker in text:
                    offending.append(f"{relative}: {marker}")

        self.assertEqual(offending, [], f"现行文档仍引用已停用 Workbench：{offending}")

    def test_runtime_docs_do_not_reference_legacy_architecture(self) -> None:
        forbidden = (
            "configs/run.yaml",
            "runs/topics",
            "python -m review_pipeline",
            "workbench_ui/",
        )
        offending: list[str] = []
        for relative in (
            "README.md",
            "docs/architecture/current-system-architecture.md",
            "docs/specifications/target-implementation-spec.md",
        ):
            text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
            for marker in forbidden:
                if marker in text:
                    offending.append(f"{relative}: {marker}")

        self.assertEqual(offending, [], f"运行文档仍引用旧架构：{offending}")

    def test_generation_tree_contains_no_auditor_or_audit_artifact_contract(self) -> None:
        generation_root = PROJECT_ROOT / "methods" / "generation"
        forbidden_files: list[str] = []
        forbidden_references: list[str] = []
        for path in generation_root.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            relative = path.relative_to(PROJECT_ROOT).as_posix()
            if path.name in {"auditor.py", "auditor.md", "audit_report.schema.json"}:
                forbidden_files.append(relative)
            if path.suffix in {".py", ".md", ".json"}:
                text = path.read_text(encoding="utf-8")
                if "audit_summary" in text or "run_auditor" in text:
                    forbidden_references.append(relative)

        self.assertEqual(forbidden_files, [], f"仍存在 auditor 专属文件：{forbidden_files}")
        self.assertEqual(
            forbidden_references,
            [],
            f"生成代码仍依赖 auditor/audit_summary：{forbidden_references}",
        )


if __name__ == "__main__":
    unittest.main()
