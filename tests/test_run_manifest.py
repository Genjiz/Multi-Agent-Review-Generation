from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from review_pipeline.config import load_run_config
from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


class TestRunManifest(unittest.TestCase):
    def test_collect_prompt_hashes_reads_agents_prompt_bindings(self) -> None:
        from review_pipeline.run_manifest import collect_prompt_hashes

        root = Path(__file__).resolve().parents[1] / "runs" / "_tmp_manifest_tests" / "prompt_hash_sources"
        shutil.rmtree(root, ignore_errors=True)
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))

        config_path = root / "configs" / "run.yaml"
        planner_prompt = root / "prompts" / "planner.md"
        auditor_prompt = root / "prompts" / "auditor.md"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        planner_prompt.parent.mkdir(parents=True, exist_ok=True)
        planner_prompt.write_text("planner prompt\n", encoding="utf-8", newline="\n")
        auditor_prompt.write_text("auditor prompt\n", encoding="utf-8", newline="\n")

        config = {
            "agents": {
                "planner": {"prompt": "prompts/planner.md"},
                "auditor": {"prompt": "prompts/auditor.md"},
            },
            "paths": {
                "prompts": {
                    "legacy": "prompts/legacy.md",
                }
            },
        }

        prompt_file_hashes, prompt_hash = collect_prompt_hashes(config=config, config_path=config_path)

        expected_planner_hash = hashlib.sha256(b"planner prompt\n").hexdigest()
        expected_auditor_hash = hashlib.sha256(b"auditor prompt\n").hexdigest()
        expected_aggregate = hashlib.sha256(
            f"auditor:{expected_auditor_hash}|planner:{expected_planner_hash}".encode("utf-8")
        ).hexdigest()

        self.assertEqual(
            prompt_file_hashes,
            {
                "auditor": expected_auditor_hash,
                "planner": expected_planner_hash,
            },
        )
        self.assertEqual(prompt_hash, expected_aggregate)

    def test_script_wrapper_and_package_writer_emit_same_manifest(self) -> None:
        from review_pipeline.run_manifest import write_run_manifest
        from scripts import freeze_config

        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_run_manifest_wrapper")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        package_output = fixture.run_dir / "manifest_package.json"
        wrapper_output = fixture.run_dir / "manifest_wrapper.json"
        resolved_config = load_run_config(fixture.config_path)

        write_run_manifest(
            raw_config=resolved_config["raw"],
            resolved_config=resolved_config,
            config_path=fixture.config_path,
            output_path=package_output,
        )

        with patch.object(
            sys,
            "argv",
            [
                "freeze_config.py",
                "--run-config",
                str(fixture.config_path),
                "--output-manifest",
                str(wrapper_output),
            ],
        ):
            with redirect_stdout(io.StringIO()):
                freeze_config.main()

        package_manifest = json.loads(package_output.read_text(encoding="utf-8"))
        wrapper_manifest = json.loads(wrapper_output.read_text(encoding="utf-8"))
        self.assertNotIn("planner_view", package_manifest["experiment"]["highlight_strategy"])
        self.assertNotIn("planner_view", wrapper_manifest["experiment"]["highlight_strategy"])
        package_manifest["generated_at_utc"] = "__IGNORED__"
        wrapper_manifest["generated_at_utc"] = "__IGNORED__"
        self.assertEqual(wrapper_manifest, package_manifest)

    def test_build_manifest_prefers_resolved_experiment_strategy(self) -> None:
        from review_pipeline.run_manifest import build_run_manifest

        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_run_manifest_override")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        resolved_config = load_run_config(fixture.config_path)
        resolved_config["experiment"] = {
            "highlight_strategy": {
                "strategy_id": "hs_none_none_v1",
                "representation": "none",
                "source": "author_highlights",
                "injection_mode": "none",
                "notes": "derived for test",
            }
        }
        manifest = build_run_manifest(
            raw_config=resolved_config["raw"],
            resolved_config=resolved_config,
            config_path=fixture.config_path,
            output_path=fixture.run_dir / "manifest.json",
        )

        self.assertEqual(manifest["experiment"]["highlight_strategy"]["strategy_id"], "hs_none_none_v1")
        self.assertEqual(manifest["experiment"]["highlight_strategy"]["representation"], "none")
        self.assertEqual(manifest["experiment"]["highlight_strategy"]["injection_mode"], "none")


if __name__ == "__main__":
    unittest.main()
