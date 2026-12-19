"""FastAPI integration tests covering all /api/v1 endpoints, filtering, pipeline trigger, and exports."""

import unittest
from fastapi.testclient import TestClient

from backend.main import app


class TestApiEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_meta_overview_architecture_and_health(self) -> None:
        meta = self.client.get("/api/v1/meta")
        self.assertEqual(meta.status_code, 200)
        self.assertTrue(meta.json()["is_synthetic"])

        overview = self.client.get("/api/v1/overview")
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(len(overview.json()["kpis"]), 6)

        arch = self.client.get("/api/v1/architecture")
        self.assertEqual(arch.status_code, 200)
        self.assertEqual(len(arch.json()["stages"]), 6)
        self.assertEqual(len(arch.json()["edges"]), 5)

        di = self.client.get("/api/v1/data-intelligence")
        self.assertEqual(di.status_code, 200)
        self.assertGreaterEqual(len(di.json()["dq_rules"]), 5)

        health = self.client.get("/api/v1/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(len(health.json()["databricks_readiness"]), 9)

    def test_trigger_pipeline_and_ai_query(self) -> None:
        run_res = self.client.post("/api/v1/engineering/run", json={"scenario": "high_volume"})
        self.assertEqual(run_res.status_code, 200)
        self.assertEqual(run_res.json()["scenario"], "high_volume")

        ai_res = self.client.post(
            "/api/v1/ai/query",
            json={"question": "What is our business impact?", "analysis_type": "copilot_qa"},
        )
        self.assertEqual(ai_res.status_code, 200)
        self.assertEqual(ai_res.json()["engine_mode"], "rule_based_analytical_engine")

    def test_analytics_filtering_and_exports(self) -> None:
        filtered = self.client.get("/api/v1/analytics?workstream=Risk%20%26%20Fraud%20Scoring&days=30")
        self.assertEqual(filtered.status_code, 200)
        rows = filtered.json()["records"]
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(r["workstream"] == "Risk & Fraud Scoring" for r in rows))

        csv_resp = self.client.get("/api/v1/analytics/export?format=csv&days=7")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp.headers["content-type"])
        self.assertIn("event_date,workstream", csv_resp.text)

        json_resp = self.client.get("/api/v1/analytics/export?format=json&days=7")
        self.assertEqual(json_resp.status_code, 200)
        self.assertIn("application/json", json_resp.headers["content-type"])


if __name__ == "__main__":
    unittest.main()
