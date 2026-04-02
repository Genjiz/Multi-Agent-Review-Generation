from __future__ import annotations

import unittest
from pathlib import Path
import shutil

from review_pipeline.validation.schema_runtime import (
    SchemaValidationError,
    load_json_file,
    load_schema_file,
    validate_json_file,
    validate_payload,
)
from scripts.schema_runtime_validator import (
    SchemaValidationError as ScriptSchemaValidationError,
    validate_payload as script_validate_payload,
)


class TestPipelineSchemaRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.tmp_root = self.root / "runs" / "_tmp_schema_runtime"
        self.tmp_root.mkdir(parents=True, exist_ok=True)

    def test_script_wrapper_reexports_validation_api(self) -> None:
        self.assertIs(script_validate_payload, validate_payload)
        self.assertIs(ScriptSchemaValidationError, SchemaValidationError)

    def test_validate_payload_accepts_valid_object(self) -> None:
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
            "additionalProperties": False,
        }
        validate_payload({"name": "ok"}, schema, schema_name="inline")

    def test_validate_payload_rejects_invalid_object(self) -> None:
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
            "additionalProperties": False,
        }
        with self.assertRaises(SchemaValidationError):
            validate_payload({}, schema, schema_name="inline")

    def test_validate_json_file_uses_schema_from_disk(self) -> None:
        root = self.tmp_root / "case_validate_json_file_uses_schema_from_disk"
        if root.exists():
            shutil.rmtree(root)
        root.mkdir(parents=True, exist_ok=True)
        try:
            data_path = root / "sample.json"
            schema_path = root / "sample.schema.json"
            data_path.write_text('{"name":"alpha"}', encoding="utf-8")
            schema_path.write_text(
                '{"type":"object","properties":{"name":{"type":"string"}},"required":["name"]}',
                encoding="utf-8",
            )

            payload = validate_json_file(data_path, schema_path)
            self.assertEqual(payload["name"], "alpha")
            self.assertEqual(load_json_file(data_path)["name"], "alpha")
            self.assertEqual(load_schema_file(schema_path)["type"], "object")
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
