"""Unit tests for DE-075 multi-format JSON+CSV ingestion, YAML contracts, fault scenarios, and ML risk scoring."""

import tempfile
from pathlib import Path
import unittest

from backend.config.settings import get_settings
from backend.data_engineering.ingestion import MultiFormatManufacturingIngestor
from backend.data_engineering.medallion import MedallionExecutor
from backend.data_engineering.validation import load_contracts_yaml


class TestDE075DataEngineering(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contracts = load_contracts_yaml(get_settings().contracts_path)

    def _run_scenario(self, scenario: str, seed: int = 75) -> dict:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            ingestor = MultiFormatManufacturingIngestor(root / "sources")
            payload = ingestor.ingest(run_id=f"TEST-{scenario}", days=20, seed=seed, scenario=scenario)
            executor = MedallionExecutor(root)
            return executor.execute(
                run_id=f"TEST-{scenario}",
                raw_payload=payload,
                contracts=self.contracts,
                trigger_type="unit_test",
                scenario=scenario,
            )

    def test_happy_path_and_ml_validation_metrics(self) -> None:
        res = self._run_scenario("happy_path")
        run = res["run_record"]
        self.assertEqual(run.quarantined_rows, 0)
        self.assertEqual(run.duplicates_removed, 0)
        self.assertTrue(res["schema_passed"])
        self.assertEqual(run.recon_match_pct, 100.0)
        ml = res["ml_validation"]
        self.assertGreater(ml["f1_score"], 0.7)
        self.assertEqual(len(res["top_feature_attributions"]), 4)

    def test_schema_drift_detected_and_classified(self) -> None:
        res = self._run_scenario("schema_drift")
        self.assertFalse(res["schema_passed"])
        self.assertIn("SCHEMA_EVOLUTION", res["root_causes_detected"])
        self.assertTrue(any(a.rule_id == "CTR-001" for a in res["approvals"]))

    def test_duplicate_batch_idempotent_deduplication(self) -> None:
        res = self._run_scenario("duplicate_batch")
        run = res["run_record"]
        self.assertEqual(run.duplicates_removed, 36)
        self.assertIn("TRANSIENT_TECHNICAL_RETRY", res["root_causes_detected"])
        self.assertEqual(run.silver_rows, run.bronze_rows - 36)

    def test_malformed_values_quarantined_without_silent_loss(self) -> None:
        res = self._run_scenario("malformed_values")
        run = res["run_record"]
        self.assertEqual(run.quarantined_rows, 3)
        self.assertIn("SOURCE_DATA_DEFECT", res["root_causes_detected"])
        self.assertEqual(len(res["quarantined_df"]), 3)

    def test_late_arrival_and_orphan_reconciliation_failure(self) -> None:
        res = self._run_scenario("late_arrival_and_orphan")
        run = res["run_record"]
        self.assertEqual(run.orphan_rows, 12)
        self.assertLess(run.recon_match_pct, 98.0)
        self.assertIn("DOWNSTREAM_DEPENDENCY", res["root_causes_detected"])


if __name__ == "__main__":
    unittest.main()
