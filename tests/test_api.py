"""FastAPI integration tests for DE-075 endpoints, fault injection, tracer, approvals, and exports."""

import unittest
from fastapi.testclient import TestClient

from backend.main import app


class TestDE075ApiEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_core_endpoints_and_databricks_metadata(self) -> None:
        meta = self.client.get("/api/v1/meta")
        self.assertEqual(meta.status_code, 200)
        self.assertEqual(meta.json()["databricks_catalog"], "swati_konnuri")

        overview = self.client.get("/api/v1/overview")
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(len(overview.json()["kpis"]), 6)

        arch = self.client.get("/api/v1/architecture")
        self.assertEqual(arch.status_code, 200)
        self.assertEqual(len(arch.json()["stages"]), 6)

        di = self.client.get("/api/v1/data-intelligence")
        self.assertEqual(di.status_code, 200)
        self.assertEqual(len(di.json()["contracts"]), 3)
        self.assertEqual(len(di.json()["dq_rules"]), 6)

        health = self.client.get("/api/v1/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(len(health.json()["databricks_readiness"]), 9)

    def test_fault_injection_trace_and_safe_approval_workflow(self) -> None:
        run_res = self.client.post("/api/v1/engineering/run", json={"scenario": "malformed_values"})
        self.assertEqual(run_res.status_code, 200)
        self.assertEqual(run_res.json()["quarantined_rows"], 3)

        eng = self.client.get("/api/v1/engineering").json()
        self.assertGreater(len(eng["approvals"]), 0)
        vio_id = eng["approvals"][0]["violation_id"]
        bad_rid = eng["quarantined_samples"][0]["record_id"]

        # Trace quarantined record end-to-end
        trace_res = self.client.get(f"/api/v1/trace/{bad_rid}")
        self.assertEqual(trace_res.status_code, 200)
        self.assertEqual(trace_res.json()["final_disposition"], "QUARANTINED")

        # Execute safe dry-run approval action
        act_res = self.client.post(
            f"/api/v1/approvals/{vio_id}/action",
            json={"action": "dry_run_test", "reviewer": "Swati Konnuri"},
        )
        self.assertEqual(act_res.status_code, 200)
        self.assertEqual(act_res.json()["approval"]["status"], "dry_run_validated")

        # Restore clean happy_path
        clean = self.client.post("/api/v1/engineering/run", json={"scenario": "happy_path"})
        self.assertEqual(clean.status_code, 200)

    def test_analytics_filtering_and_exports(self) -> None:
        filtered = self.client.get("/api/v1/analytics?line=Robotic-Weld-C3&days=30")
        self.assertEqual(filtered.status_code, 200)
        rows = filtered.json()["records"]
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(r["line_id"] == "Robotic-Weld-C3" for r in rows))

        csv_resp = self.client.get("/api/v1/analytics/export?format=csv&days=7")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp.headers["content-type"])
        self.assertIn("record_id,event_date", csv_resp.text)

        json_resp = self.client.get("/api/v1/analytics/export?format=json&days=7")
        self.assertEqual(json_resp.status_code, 200)
        self.assertIn("application/json", json_resp.headers["content-type"])


if __name__ == "__main__":
    unittest.main()
