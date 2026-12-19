"""DE-075 Interactive Manufacturing Lakehouse Architecture Graph service."""

from __future__ import annotations

from typing import Any
import pandas as pd

from backend.config.domain_config import DOMAIN_CONFIG
from backend.models.schemas import ArchitectureEdge, ArchitectureResponse, ArchitectureStage


def _sample(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty:
        return {}
    row = df.iloc[-1].to_dict()
    cleaned: dict[str, Any] = {}
    for k, v in list(row.items())[:8]:
        if pd.isna(v):
            cleaned[k] = None
        elif hasattr(v, "item"):
            cleaned[k] = v.item()
        else:
            cleaned[k] = str(v) if isinstance(v, pd.Timestamp) else v
    return cleaned


def build_architecture_response(snapshot: dict[str, Any]) -> ArchitectureResponse:
    latest = snapshot["runs"][0]
    mes_df: pd.DataFrame = snapshot["bronze_mes_df"]
    erp_df: pd.DataFrame = snapshot["bronze_erp_df"]
    silver_df: pd.DataFrame = snapshot["silver_df"]
    gold_daily_df: pd.DataFrame = snapshot["gold_daily_df"]
    ml_val = snapshot.get("ml_validation", {})

    stage_exec_map = {s.stage_id: s for s in latest.stages}
    meta = DOMAIN_CONFIG.stage_descriptions

    stages = [
        ArchitectureStage(
            id="source_systems",
            order=1,
            name=meta["source_systems"]["name"],
            subtitle=meta["source_systems"]["subtitle"],
            description=meta["source_systems"]["description"],
            status=stage_exec_map["source_systems"].status,
            latency_ms=stage_exec_map["source_systems"].duration_ms,
            records_in=latest.bronze_rows + latest.erp_rows,
            records_out=latest.bronze_rows + latest.erp_rows,
            dropped_or_quarantined=0,
            input_summary="4 Plants • 6 Lines emitting MES JSON + SAP ERP CSV",
            output_summary=f"{latest.bronze_rows} JSON + {latest.erp_rows} CSV source records",
            input_schema=["mes_machine_telemetry.json", "erp_work_orders.csv"],
            output_schema=list(mes_df.columns[:7]),
            sample_input={"mes_format": "JSON", "erp_format": "CSV", "scenario": latest.scenario},
            sample_output=_sample(mes_df),
            metrics={"mes_rows": latest.bronze_rows, "erp_rows": latest.erp_rows, "scenario": latest.scenario},
            errors=[],
        ),
        ArchitectureStage(
            id="ingestion_layer",
            order=2,
            name=meta["ingestion_layer"]["name"],
            subtitle=meta["ingestion_layer"]["subtitle"],
            description=meta["ingestion_layer"]["description"],
            status=stage_exec_map["ingestion_layer"].status,
            latency_ms=stage_exec_map["ingestion_layer"].duration_ms,
            records_in=latest.bronze_rows + latest.erp_rows,
            records_out=latest.bronze_rows + latest.erp_rows,
            dropped_or_quarantined=0,
            input_summary="Raw JSON stream & CSV batch drop",
            output_summary="Stamped with _ingest_run_id & SHA-256 _record_hash",
            input_schema=["record_id", "work_order_id", "telemetry_payload"],
            output_schema=["_source_file", "_source_format", "_ingest_run_id", "_record_hash"],
            sample_input=_sample(erp_df),
            sample_output={"_ingest_run_id": latest.run_id, "_record_hash": str(mes_df.iloc[-1].get("_record_hash", ""))},
            metrics={"formats": "JSON + CSV", "hashing": "SHA-256 (16 hex)"},
            errors=[],
        ),
        ArchitectureStage(
            id="bronze_validation",
            order=3,
            name=meta["bronze_validation"]["name"],
            subtitle=meta["bronze_validation"]["subtitle"],
            description=meta["bronze_validation"]["description"],
            status=stage_exec_map["bronze_validation"].status,
            latency_ms=stage_exec_map["bronze_validation"].duration_ms,
            records_in=latest.bronze_rows + latest.erp_rows,
            records_out=latest.bronze_rows + latest.erp_rows,
            dropped_or_quarantined=0,
            input_summary="Hashed MES JSON & ERP CSV DataFrames",
            output_summary="Immutable Parquet evidence in data/bronze/",
            input_schema=list(mes_df.columns[:6]),
            output_schema=["mes_telemetry_bronze.parquet", "erp_work_orders_bronze.parquet"],
            sample_input=_sample(mes_df),
            sample_output={"retained_pct": 100, "silent_drops": 0, "table": "swati_konnuri.de075_bronze"},
            metrics={"retention": "100% immutable", "catalog_target": "swati_konnuri"},
            errors=[],
        ),
        ArchitectureStage(
            id="contract_quarantine",
            order=4,
            name=meta["contract_quarantine"]["name"],
            subtitle=meta["contract_quarantine"]["subtitle"],
            description=meta["contract_quarantine"]["description"],
            status=stage_exec_map["contract_quarantine"].status,
            latency_ms=stage_exec_map["contract_quarantine"].duration_ms,
            records_in=latest.bronze_rows,
            records_out=latest.bronze_rows - latest.quarantined_rows,
            dropped_or_quarantined=latest.quarantined_rows,
            input_summary="manufacturing_contracts.yaml + Bronze raw feeds",
            output_summary=f"Trust {latest.dq_score}% • Quarantined {latest.quarantined_rows} rows",
            input_schema=["Schema", "Completeness", "Uniqueness", "Bounds", "Freshness", "Reconciliation"],
            output_schema=["valid_mes", "mes_quarantine.parquet", "approval_queue[]"],
            sample_input={"contracts_loaded": 3, "rules_evaluated": 6},
            sample_output={"root_causes": latest.root_causes_detected, "erp_match_pct": latest.recon_match_pct},
            metrics={"trust_score_pct": latest.dq_score, "quarantined": latest.quarantined_rows, "orphans": latest.orphan_rows},
            errors=list(latest.errors),
        ),
        ArchitectureStage(
            id="silver_transform",
            order=5,
            name=meta["silver_transform"]["name"],
            subtitle=meta["silver_transform"]["subtitle"],
            description=meta["silver_transform"]["description"],
            status=stage_exec_map["silver_transform"].status,
            latency_ms=stage_exec_map["silver_transform"].duration_ms,
            records_in=latest.bronze_rows - latest.quarantined_rows,
            records_out=latest.silver_rows,
            dropped_or_quarantined=latest.duplicates_removed,
            input_summary="Contract-passing MES rows + valid ERP work orders",
            output_summary=f"{latest.silver_rows} enriched, deduplicated Silver rows with Risk (0-100)",
            input_schema=["record_id", "work_order_id", "temperature_c", "vibration_mm_s"],
            output_schema=["erp_matched", "order_value_usd", "anomaly_score", "risk_score", "status"],
            sample_input=_sample(mes_df),
            sample_output=_sample(silver_df[["record_id", "line_id", "erp_matched", "risk_score", "anomaly_score", "status"]] if not silver_df.empty else silver_df),
            metrics={"dedup_removed": latest.duplicates_removed, "ml_f1": ml_val.get("f1_score", 0.0), "ml_precision": ml_val.get("precision", 0.0)},
            errors=[],
        ),
        ArchitectureStage(
            id="gold_serving",
            order=6,
            name=meta["gold_serving"]["name"],
            subtitle=meta["gold_serving"]["subtitle"],
            description=meta["gold_serving"]["description"],
            status=stage_exec_map["gold_serving"].status,
            latency_ms=stage_exec_map["gold_serving"].duration_ms,
            records_in=latest.silver_rows,
            records_out=latest.gold_rows,
            dropped_or_quarantined=0,
            input_summary="Curated Silver manufacturing events + risk attributions",
            output_summary=f"{len(gold_daily_df)} daily KPIs • {len(snapshot['approvals'])} approval items • Grounded AI",
            input_schema=["event_date", "line_id", "oee_pct", "risk_score", "value_at_risk_usd"],
            output_schema=["gold.daily_kpis", "gold.line_kpis", "AI Incident Brief", "Approval Actions"],
            sample_input=_sample(gold_daily_df),
            sample_output={"approvals_pending": sum(1 for a in snapshot["approvals"] if a.status == "pending_approval"), "ai_grounded": True},
            metrics={"daily_rollups": len(gold_daily_df), "value_at_risk_usd": round(float(silver_df["value_at_risk_usd"].sum()), 2)},
            errors=[],
        ),
    ]

    edges = [
        ArchitectureEdge(id="e1", source="source_systems", target="ingestion_layer", label="JSON+CSV", throughput_label=f"{latest.bronze_rows}+{latest.erp_rows}"),
        ArchitectureEdge(id="e2", source="ingestion_layer", target="bronze_validation", label="SHA-256", throughput_label="100% raw"),
        ArchitectureEdge(id="e3", source="bronze_validation", target="contract_quarantine", label="6 Rules", throughput_label=f"{latest.dq_score}% trust"),
        ArchitectureEdge(id="e4", source="contract_quarantine", target="silver_transform", label="Dedup+ML", throughput_label=f"-{latest.duplicates_removed} dup"),
        ArchitectureEdge(id="e5", source="silver_transform", target="gold_serving", label="BI+AI", throughput_label=f"F1 {ml_val.get('f1_score', 0)}"),
    ]

    return ArchitectureResponse(
        is_synthetic=True,
        dataset_label=snapshot["dataset_label"],
        last_run_id=latest.run_id,
        last_run_at=latest.finished_at,
        last_scenario=latest.scenario,
        stages=stages,
        edges=edges,
    )
