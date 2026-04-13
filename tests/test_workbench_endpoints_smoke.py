from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from review_pipeline.workbench_api.app import create_app


class TestWorkbenchEndpointsSmoke(unittest.TestCase):
    def test_workbench_api_exposes_core_routes(self) -> None:
        client = TestClient(create_app())

        self.assertEqual(client.get("/api/health").status_code, 200)
        self.assertEqual(client.get("/api/tasks/catalog").status_code, 200)
        self.assertEqual(client.get("/api/config/effective").status_code, 200)
        self.assertEqual(client.get("/api/topics").status_code, 200)


if __name__ == "__main__":
    unittest.main()
