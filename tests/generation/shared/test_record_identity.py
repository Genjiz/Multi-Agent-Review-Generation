from __future__ import annotations

import importlib
import importlib.util
import unittest


MODULE_NAME = "methods.generation.shared.record_identity"


class RecordIdentityTests(unittest.TestCase):
    def _load_module(self):
        spec = importlib.util.find_spec(MODULE_NAME)
        self.assertIsNotNone(spec, f"缺少稳定记录模块：{MODULE_NAME}")
        return importlib.import_module(MODULE_NAME)

    def test_first_record_id_is_review_001(self) -> None:
        record_identity = self._load_module()

        self.assertEqual(record_identity.format_record_id(1), "review_001")

    def test_record_sequence_must_be_positive_integer(self) -> None:
        record_identity = self._load_module()

        for invalid in (0, -1, True, 1.5):
            with self.subTest(invalid=invalid):
                with self.assertRaises((TypeError, ValueError)):
                    record_identity.format_record_id(invalid)

    def test_record_id_rejects_path_tokens(self) -> None:
        record_identity = self._load_module()

        for invalid in ("../review_001", "review_1", "review_000", "review_001/final"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "record_id"):
                    record_identity.validate_record_id(invalid)


if __name__ == "__main__":
    unittest.main()
