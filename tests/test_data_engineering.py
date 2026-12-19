"""Unit tests for synthetic data generation, validation, and Medallion transforms."""

import tempfile
from pathlib import Path
import unittest

from backend.data_engineering.ingestion import SyntheticIngestor
from backend.data_engineering.medallion import MedallionExecutor
from backend.data_engineering.validation import validate_bronze_dataframe


class TestDataEngineering(unittest.TestCase):
    def test_synthetic_generator_and_validation(self) -> None:
        ingestor = SyntheticIngestor()
        payload = ingestor.ingest(days=20, seed=42, scenario="standard")
        self.assertTrue(payload["is_synthetic"])
        df = payload["dataframe"]
        self.assertGreater(len(df), 100)

        validation = validate_bronze_dataframe(df)
        self.assertGreater(validation["duplicate_count"], 0)
        self.assertGreater(validation["null_remediated_count"], 0)
        self.assertEqual(int(validation["quarantine_mask"].sum()), 2)
        self.assertGreater(validation["dq_score"], 85.0)
        self.assertLessEqual(validation["dq_score"], 100.0)

    def test_medallion_execution_persists_parquet_and_deduplicates(self) -> None:
        ingestor = SyntheticIngestor()
        payload = ingestor.ingest(days=20, seed=99, scenario="standard")
        with tempfile.TemporaryDirectory() as tmpdir:
            executor = MedallionExecutor(Path(tmpdir))
            res = executor.execute(payload, trigger_type="unit_test", scenario="standard")
            run = res["run_record"]

            self.assertEqual(run.quarantined_rows, 2)
            self.assertGreater(run.duplicates_removed, 0)
            self.assertEqual(
                run.silver_rows,
                run.bronze_rows - run.quarantined_rows - run.duplicates_removed,
            )
            self.assertTrue((Path(tmpdir) / "bronze" / "telemetry_bronze.parquet").exists())
            self.assertTrue((Path(tmpdir) / "silver" / "telemetry_silver.parquet").exists())
            self.assertTrue((Path(tmpdir) / "gold" / "daily_kpis.parquet").exists())
            self.assertTrue((Path(tmpdir) / "gold" / "workstream_kpis.parquet").exists())
            self.assertGreater(int(res["silver_df"]["is_anomaly"].sum()), 0)


if __name__ == "__main__":
    unittest.main()
