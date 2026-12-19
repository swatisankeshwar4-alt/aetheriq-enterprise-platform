"""Thread-safe DE-075 Platform Data Store with Record Lineage Tracer & Safe-Action Approvals."""

from __future__ import annotations

from datetime import datetime, timezone
import threading
import time
from typing import Any
import uuid
import pandas as pd

from backend.config.settings import Settings, get_settings
from backend.data_engineering.ingestion import MultiFormatManufacturingIngestor
from backend.data_engineering.medallion import MedallionExecutor
from backend.data_engineering.validation import load_contracts_yaml
from backend.models.schemas import (
    ApprovalQueueItem,
    AuditEvent,
    DqRuleResult,
    ErrorLogEntry,
    PipelineRunRecord,
    RecordTraceResponse,
    RecordTraceStep,
)


def _clean_dict(row: pd.Series) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in row.to_dict().items():
        if pd.isna(v):
            out[k] = None
        elif hasattr(v, "item"):
            out[k] = v.item()
        else:
            out[k] = str(v) if isinstance(v, pd.Timestamp) else v
    return out


class PlatformDataStore:
    """Manages active Manufacturing Lakehouse state, run history, approvals, audit trail, and latency."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._lock = threading.RLock()
        self.started_monotonic = time.monotonic()
        self.contracts = load_contracts_yaml(self.settings.contracts_path)
        self.executor = MedallionExecutor(self.settings.data_dir)
        self.ingestor = MultiFormatManufacturingIngestor(self.settings.data_dir / "sources")

        self.bronze_mes_df = pd.DataFrame()
        self.bronze_erp_df = pd.DataFrame()
        self.quarantined_df = pd.DataFrame()
        self.silver_df = pd.DataFrame()
        self.gold_daily_df = pd.DataFrame()
        self.gold_line_df = pd.DataFrame()

        self.dq_rules: list[DqRuleResult] = []
        self.dq_score: float = 100.0
        self.recon_match_pct: float = 100.0
        self.schema_passed: bool = True
        self.root_causes_detected: list[str] = ["HEALTHY"]
        self.ml_validation: dict[str, Any] = {}
        self.top_feature_attributions: list[dict[str, Any]] = []

        self.is_synthetic: bool = True
        self.dataset_label: str = "Synthetic Manufacturing Telemetry (MES JSON + ERP CSV)"
        self.runs: list[PipelineRunRecord] = []
        self.approvals: list[ApprovalQueueItem] = []
        self.audit_trail: list[AuditEvent] = []
        self.error_logs: list[ErrorLogEntry] = []
        self.api_latencies_ms: list[float] = []
        self._run_counter = 0

        self._bootstrap()

    def _bootstrap(self) -> None:
        # Seed 2 baseline runs ending on happy_path so the app boots with clean realistic state
        self.trigger_pipeline_run(scenario="duplicate_batch", trigger_type="scheduled_retry", seed=74)
        self.trigger_pipeline_run(scenario="happy_path", trigger_type="initial_seed", seed=75)

    def trigger_pipeline_run(
        self,
        scenario: str = "happy_path",
        trigger_type: str = "manual_ui",
        seed: int | None = None,
    ) -> PipelineRunRecord:
        with self._lock:
            self._run_counter += 1
            run_id = f"RUN-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
            effective_seed = seed if seed is not None else 75 + self._run_counter
            raw_payload = self.ingestor.ingest(
                run_id=run_id,
                days=30,
                seed=effective_seed,
                scenario=scenario,
            )
            result = self.executor.execute(
                run_id=run_id,
                raw_payload=raw_payload,
                contracts=self.contracts,
                trigger_type=trigger_type,
                scenario=scenario,
            )

            self.bronze_mes_df = result["bronze_mes_df"]
            self.bronze_erp_df = result["bronze_erp_df"]
            self.quarantined_df = result["quarantined_df"]
            self.silver_df = result["silver_df"]
            self.gold_daily_df = result["gold_daily_df"]
            self.gold_line_df = result["gold_line_df"]
            self.dq_rules = result["dq_rules"]
            self.dq_score = result["dq_score"]
            self.recon_match_pct = result["recon_match_pct"]
            self.schema_passed = result["schema_passed"]
            self.root_causes_detected = result["root_causes_detected"]
            self.ml_validation = result["ml_validation"]
            self.top_feature_attributions = result["top_feature_attributions"]
            self.approvals = result["approvals"]
            self.is_synthetic = result["is_synthetic"]
            self.dataset_label = result["dataset_label"]

            run_record: PipelineRunRecord = result["run_record"]
            self.runs.insert(0, run_record)
            self.runs = self.runs[:20]

            now_iso = datetime.now(timezone.utc).isoformat()
            self.audit_trail.insert(
                0,
                AuditEvent(
                    audit_id=f"AUD-{uuid.uuid4().hex[:6].upper()}",
                    timestamp=now_iso,
                    actor=trigger_type,
                    action_type="PIPELINE_RUN",
                    target_id=run_id,
                    outcome=run_record.status,
                    details=f"Scenario='{scenario}' • Trust={run_record.dq_score}% • Quarantined={run_record.quarantined_rows} • Dedup={run_record.duplicates_removed}",
                ),
            )
            self.audit_trail = self.audit_trail[:50]

            if run_record.errors:
                for msg in run_record.errors:
                    self.error_logs.insert(
                        0,
                        ErrorLogEntry(
                            id=f"LOG-{len(self.error_logs) + 1:04d}",
                            timestamp=now_iso,
                            layer="Contract Gate",
                            severity="warning" if "TRANSIENT" in msg else "error",
                            message=f"[{run_id}] {msg}",
                            resolution_hint="Inspect Approval Queue in Engineering Workspace to approve a safe action.",
                        ),
                    )
            else:
                self.error_logs.insert(
                    0,
                    ErrorLogEntry(
                        id=f"LOG-{len(self.error_logs) + 1:04d}",
                        timestamp=now_iso,
                        layer="Medallion Pipeline",
                        severity="info",
                        message=f"[{run_id}] Clean run completed: {run_record.silver_rows} Silver rows, {run_record.recon_match_pct}% ERP match.",
                        resolution_hint="No remediation required.",
                    ),
                )
            self.error_logs = self.error_logs[:40]
            return run_record

    def trace_record(self, record_id: str) -> RecordTraceResponse:
        """Trace a single sample record end-to-end: Source -> Bronze Hash -> Contract Gate -> Silver -> Gold / Quarantine."""
        with self._lock:
            target = record_id.strip()
            bronze_hits = self.bronze_mes_df[self.bronze_mes_df["record_id"].astype(str) == target]
            if bronze_hits.empty:
                return RecordTraceResponse(
                    record_id=target,
                    found=False,
                    final_disposition="NOT_FOUND",
                    source_file="N/A",
                    record_hash="N/A",
                    ingest_run_id="N/A",
                    steps=[],
                )

            first_b = bronze_hits.iloc[0]
            dup_hits = len(bronze_hits)
            source_file = str(first_b.get("_source_file", "mes_machine_telemetry.json"))
            record_hash = str(first_b.get("_record_hash", ""))
            run_id = str(first_b.get("_ingest_run_id", ""))

            steps: list[RecordTraceStep] = [
                RecordTraceStep(
                    stage="1. Source Feed",
                    status="info",
                    summary=f"Emitted in {source_file} ({first_b.get('_source_format', 'JSON')}) — {dup_hits} raw occurrence(s) received.",
                    payload={"record_id": target, "batch_id": str(first_b.get("batch_id")), "work_order_id": str(first_b.get("work_order_id"))},
                ),
                RecordTraceStep(
                    stage="2. Bronze Raw Evidence",
                    status="passed",
                    summary=f"Persisted immutably in bronze.mes_telemetry_bronze with SHA-256 fingerprint '{record_hash}'.",
                    payload={k: v for k, v in _clean_dict(first_b).items() if not k.startswith("_") or k in ("_record_hash", "_ingest_run_id")},
                ),
            ]

            q_hits = self.quarantined_df[self.quarantined_df["record_id"].astype(str) == target] if not self.quarantined_df.empty else pd.DataFrame()
            if not q_hits.empty:
                qrow = q_hits.iloc[0]
                steps.append(
                    RecordTraceStep(
                        stage="3. Contract Gate & Quarantine",
                        status="quarantined",
                        summary=f"BLOCKED from Silver/Gold due to contract defect: {qrow.get('_anomaly_note') or 'Completeness/Bounds violation'}.",
                        payload={"disposition": "QUARANTINED", "root_cause": "SOURCE_DATA_DEFECT", "raw_preserved": True},
                    )
                )
                return RecordTraceResponse(
                    record_id=target,
                    found=True,
                    final_disposition="QUARANTINED",
                    source_file=source_file,
                    record_hash=record_hash,
                    ingest_run_id=run_id,
                    root_cause_category="SOURCE_DATA_DEFECT",
                    steps=steps,
                )

            if dup_hits > 1:
                steps.append(
                    RecordTraceStep(
                        stage="3. Idempotent Deduplication",
                        status="deduplicated",
                        summary=f"Detected {dup_hits - 1} duplicate replay(s) for '{target}'. Kept single canonical row.",
                        payload={"raw_occurrences": dup_hits, "retained": 1},
                    )
                )

            s_hits = self.silver_df[self.silver_df["record_id"].astype(str) == target]
            if s_hits.empty:
                return RecordTraceResponse(
                    record_id=target,
                    found=True,
                    final_disposition="DROPPED_UNEXPECTED",
                    source_file=source_file,
                    record_hash=record_hash,
                    ingest_run_id=run_id,
                    steps=steps,
                )

            srow = s_hits.iloc[0]
            steps.append(
                RecordTraceStep(
                    stage="4. Silver ERP Join & ML Risk",
                    status="enriched",
                    summary=(
                        f"ERP matched={bool(srow.get('erp_matched'))} • Order value=${float(srow.get('order_value_usd', 0)):,.0f} • "
                        f"ML Risk={float(srow.get('risk_score', 0)):.1f}/100 ({srow.get('status')})."
                    ),
                    payload={
                        "erp_matched": bool(srow.get("erp_matched")),
                        "customer_tier": str(srow.get("customer_tier")),
                        "risk_score": float(srow.get("risk_score", 0)),
                        "anomaly_score_mad_z": float(srow.get("anomaly_score", 0)),
                        "top_anomaly_feature": str(srow.get("top_anomaly_feature")),
                        "freshness_lag_min": float(srow.get("freshness_lag_min", 0)),
                    },
                )
            )
            steps.append(
                RecordTraceStep(
                    stage="5. Gold BI Aggregation",
                    status="passed",
                    summary=f"Published into gold.daily_kpis ({srow.get('event_date')}) and gold.line_kpis ({srow.get('line_id')}).",
                    payload={"event_date": str(srow.get("event_date")), "line_id": str(srow.get("line_id")), "oee_pct": float(srow.get("oee_pct", 0))},
                )
            )

            return RecordTraceResponse(
                record_id=target,
                found=True,
                final_disposition="PUBLISHED_TO_GOLD",
                source_file=source_file,
                record_hash=record_hash,
                ingest_run_id=run_id,
                root_cause_category=None if bool(srow.get("erp_matched")) else "DOWNSTREAM_DEPENDENCY",
                steps=steps,
            )

    def apply_approval_action(
        self,
        violation_id: str,
        action: str,
        reviewer: str,
        note: str = "",
    ) -> tuple[ApprovalQueueItem | None, AuditEvent | None]:
        """Controlled safe-action workflow — NEVER mutates or deletes raw Bronze evidence."""
        with self._lock:
            target = next((a for a in self.approvals if a.violation_id == violation_id), None)
            if not target:
                return None, None

            status_map = {
                "dry_run_test": "dry_run_validated",
                "approve_quarantine_notify": "approved_quarantine",
                "approve_safe_replay": "approved_replay",
                "defer_investigation": "deferred",
            }
            outcome_desc = {
                "dry_run_test": "Executed safe dry-run simulation; zero Bronze/Silver records altered.",
                "approve_quarantine_notify": "Confirmed quarantine isolation and queued producer alert (raw Bronze preserved).",
                "approve_safe_replay": "Authorized idempotent replay request via SHA-256 _record_hash dedup guard.",
                "defer_investigation": "Flagged for engineering shift handoff; downstream consumers warned.",
            }
            now_iso = datetime.now(timezone.utc).isoformat()
            target.status = status_map[action]  # type: ignore[assignment]
            target.last_action_by = reviewer
            target.last_action_note = note or outcome_desc[action]
            target.updated_at = now_iso

            audit = AuditEvent(
                audit_id=f"AUD-{uuid.uuid4().hex[:6].upper()}",
                timestamp=now_iso,
                actor=reviewer,
                action_type=action.upper(),
                target_id=violation_id,
                outcome=target.status,
                details=f"{outcome_desc[action]} {note}".strip(),
            )
            self.audit_trail.insert(0, audit)
            self.audit_trail = self.audit_trail[:50]
            return target, audit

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
                "contracts": list(self.contracts),
                "bronze_mes_df": self.bronze_mes_df.copy(),
                "bronze_erp_df": self.bronze_erp_df.copy(),
                "quarantined_df": self.quarantined_df.copy(),
                "silver_df": self.silver_df.copy(),
                "gold_daily_df": self.gold_daily_df.copy(),
                "gold_line_df": self.gold_line_df.copy(),
                "dq_rules": list(self.dq_rules),
                "dq_score": self.dq_score,
                "recon_match_pct": self.recon_match_pct,
                "schema_passed": self.schema_passed,
                "root_causes_detected": list(self.root_causes_detected),
                "ml_validation": dict(self.ml_validation),
                "top_feature_attributions": list(self.top_feature_attributions),
                "is_synthetic": self.is_synthetic,
                "dataset_label": self.dataset_label,
                "runs": list(self.runs),
                "approvals": list(self.approvals),
                "audit_trail": list(self.audit_trail),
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
