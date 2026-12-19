"""Thread-safe in-memory + Parquet-backed data store for AetherIQ."""

from __future__ import annotations

from datetime import datetime, timezone
import threading
import time
from typing import Any
import pandas as pd

from backend.config.settings import Settings, get_settings
from backend.data_engineering.ingestion import SyntheticIngestor
from backend.data_engineering.medallion import MedallionExecutor
from backend.models.schemas import DqRuleResult, ErrorLogEntry, PipelineRunRecord


class PlatformDataStore:
    """Manages active Bronze/Silver/Gold datasets, run history, latency telemetry, and logs."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._lock = threading.RLock()
        self.started_monotonic = time.monotonic()
        self.executor = MedallionExecutor(self.settings.data_dir)
        self.ingestor = SyntheticIngestor()

        self.bronze_df: pd.DataFrame = pd.DataFrame()
        self.silver_df: pd.DataFrame = pd.DataFrame()
        self.quarantined_df: pd.DataFrame = pd.DataFrame()
        self.gold_daily_df: pd.DataFrame = pd.DataFrame()
        self.gold_ws_df: pd.DataFrame = pd.DataFrame()
        self.dq_rules: list[DqRuleResult] = []
        self.dq_score: float = 100.0
        self.is_synthetic: bool = True
        self.dataset_label: str = "Synthetic Operational Telemetry (Reference Pack)"
        self.runs: list[PipelineRunRecord] = []
        self.error_logs: list[ErrorLogEntry] = []
        self.api_latencies_ms: list[float] = []
        self._run_counter = 0

        # Bootstrap initial historical runs + current active run
        self._bootstrap()

    def _bootstrap(self) -> None:
        # Run 3 deterministic baseline runs so historical pipeline charts & run history are real
        for idx, (scenario, trigger) in enumerate(
            [
                ("standard", "initial_seed"),
                ("high_volume", "scheduled_batch"),
                ("standard", "scheduled_batch"),
            ]
        ):
            self.trigger_pipeline_run(scenario=scenario, trigger_type=trigger, seed=40 + idx)

    def trigger_pipeline_run(
        self,
        scenario: str = "standard",
        trigger_type: str = "manual_ui",
        seed: int | None = None,
    ) -> PipelineRunRecord:
        with self._lock:
            self._run_counter += 1
            effective_seed = seed if seed is not None else 42 + self._run_counter
            raw_payload = self.ingestor.ingest(days=45, seed=effective_seed, scenario=scenario)
            result = self.executor.execute(
                raw_payload=raw_payload,
                trigger_type=trigger_type,
                scenario=scenario,
            )

            self.bronze_df = result["bronze_df"]
            self.silver_df = result["silver_df"]
            self.quarantined_df = result["quarantined_df"]
            self.gold_daily_df = result["gold_daily_df"]
            self.gold_ws_df = result["gold_ws_df"]
            self.dq_rules = result["dq_rules"]
            self.dq_score = result["dq_score"]
            self.is_synthetic = result["is_synthetic"]
            self.dataset_label = result["dataset_label"]

            run_record: PipelineRunRecord = result["run_record"]
            self.runs.insert(0, run_record)
            self.runs = self.runs[:25]

            # Record real validation/anomaly log entries
            now_iso = datetime.now(timezone.utc).isoformat()
            if run_record.quarantined_rows > 0:
                self.error_logs.insert(
                    0,
                    ErrorLogEntry(
                        id=f"LOG-{len(self.error_logs) + 1:04d}",
                        timestamp=now_iso,
                        layer="Bronze Validation",
                        severity="warning",
                        message=f"[{run_record.run_id}] Quarantined {run_record.quarantined_rows} out-of-bounds records.",
                        resolution_hint="Inspect upstream emitter negative metric serialization.",
                    ),
                )
            anomalies = int(self.silver_df["is_anomaly"].sum()) if not self.silver_df.empty else 0
            if anomalies > 0:
                self.error_logs.insert(
                    0,
                    ErrorLogEntry(
                        id=f"LOG-{len(self.error_logs) + 1:04d}",
                        timestamp=now_iso,
                        layer="Silver Anomaly Engine",
                        severity="info",
                        message=f"[{run_record.run_id}] Flagged {anomalies} statistical anomaly slices (z >= 1.9 or SLA < 91%).",
                        resolution_hint="Review AI Intelligence Center Root Cause tab for workstream breakdown.",
                    ),
                )
            self.error_logs = self.error_logs[:40]
            return run_record

    def record_api_latency(self, duration_ms: float) -> None:
        with self._lock:
            self.api_latencies_ms.append(round(duration_ms, 2))
            if len(self.api_latencies_ms) > 200:
                self.api_latencies_ms = self.api_latencies_ms[-200:]

    def get_avg_latency_ms(self) -> float:
        with self._lock:
            if not self.api_latencies_ms:
                return 4.5
            return round(sum(self.api_latencies_ms) / len(self.api_latencies_ms), 2)

    def get_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "bronze_df": self.bronze_df.copy(),
                "silver_df": self.silver_df.copy(),
                "quarantined_df": self.quarantined_df.copy(),
                "gold_daily_df": self.gold_daily_df.copy(),
                "gold_ws_df": self.gold_ws_df.copy(),
                "dq_rules": list(self.dq_rules),
                "dq_score": self.dq_score,
                "is_synthetic": self.is_synthetic,
                "dataset_label": self.dataset_label,
                "runs": list(self.runs),
                "error_logs": list(self.error_logs),
            }


_STORE_INSTANCE: PlatformDataStore | None = None
_STORE_LOCK = threading.Lock()


def get_data_store() -> PlatformDataStore:
    global _STORE_INSTANCE
    with _STORE_LOCK:
        if _STORE_INSTANCE is None:
            _STORE_INSTANCE = PlatformDataStore()
        return _STORE_INSTANCE
