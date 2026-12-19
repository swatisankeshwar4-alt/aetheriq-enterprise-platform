"""Interactive End-to-End Architecture Graph & Stage Inspector service."""

from __future__ import annotations

from typing import Any
import pandas as pd

from backend.config.domain_config import DOMAIN_CONFIG
from backend.models.schemas import (
    ArchitectureEdge,
    ArchitectureResponse,
    ArchitectureStage,
)


def _sample_dict(df: pd.DataFrame) -> dict[str, Any]:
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
            cleaned[k] = v
    return cleaned


def build_architecture_response(snapshot: dict[str, Any]) -> ArchitectureResponse:
    runs = snapshot["runs"]
    latest = runs[0]
    bronze_df: pd.DataFrame = snapshot["bronze_df"]
    silver_df: pd.DataFrame = snapshot["silver_df"]
    gold_daily_df: pd.DataFrame = snapshot["gold_daily_df"]
    gold_ws_df: pd.DataFrame = snapshot["gold_ws_df"]

    stage_exec_map = {s.stage_id: s for s in latest.stages}
    stage_meta = DOMAIN_CONFIG.stage_descriptions

    bronze_cols = list(bronze_df.columns[:8])
    silver_cols = list(silver_df.columns[:8])
    gold_cols = list(gold_daily_df.columns[:8])

    stages: list[ArchitectureStage] = [
        ArchitectureStage(
            id="source_systems",
            order=1,
            name=stage_meta["source_systems"]["name"],
            subtitle=stage_meta["source_systems"]["subtitle"],
            description=stage_meta["source_systems"]["description"],
            status=stage_exec_map["source_systems"].status,
            latency_ms=stage_exec_map["source_systems"].duration_ms,
            records_in=latest.bronze_rows,
            records_out=latest.bronze_rows,
            dropped_or_quarantined=0,
            input_summary="6 operational workstreams across 3 regions (NA-East, EU-West, APAC-South)",
            output_summary=f"{latest.bronze_rows} raw event frames emitted",
            input_schema=["event_stream_raw", "region_tag", "metric_payload"],
            output_schema=bronze_cols,
            sample_input={"stream": "telemetry.events.v1", "workstreams": 6, "regions": 3, "is_synthetic": True},
            sample_output=_sample_dict(bronze_df),
            metrics={"workstreams": len(DOMAIN_CONFIG.workstreams), "regions": len(DOMAIN_CONFIG.regions), "mode": "Synthetic Reference"},
            errors=[],
        ),
        ArchitectureStage(
            id="ingestion_layer",
            order=2,
            name=stage_meta["ingestion_layer"]["name"],
            subtitle=stage_meta["ingestion_layer"]["subtitle"],
            description=stage_meta["ingestion_layer"]["description"],
            status=stage_exec_map["ingestion_layer"].status,
            latency_ms=stage_exec_map["ingestion_layer"].duration_ms,
            records_in=latest.bronze_rows,
            records_out=latest.bronze_rows,
            dropped_or_quarantined=0,
            input_summary="Raw operational payloads via SyntheticIngestor / CSV / REST / Databricks SQL",
            output_summary=f"Standardized DataFrame ({latest.bronze_rows} rows) handed to Bronze landing",
            input_schema=bronze_cols,
            output_schema=bronze_cols,
            sample_input=_sample_dict(bronze_df.head(1)),
            sample_output=_sample_dict(bronze_df),
            metrics={"connector": "SyntheticIngestor", "batch_trigger": latest.trigger_type, "scenario": latest.scenario},
            errors=[],
        ),
        ArchitectureStage(
            id="bronze_validation",
            order=3,
            name=stage_meta["bronze_validation"]["name"],
            subtitle=stage_meta["bronze_validation"]["subtitle"],
            description=stage_meta["bronze_validation"]["description"],
            status=stage_exec_map["bronze_validation"].status,
            latency_ms=stage_exec_map["bronze_validation"].duration_ms,
            records_in=latest.bronze_rows,
            records_out=latest.bronze_rows - latest.quarantined_rows,
            dropped_or_quarantined=latest.quarantined_rows,
            input_summary=f"{latest.bronze_rows} raw landed rows in data/bronze/telemetry_bronze.parquet",
            output_summary=f"{latest.bronze_rows - latest.quarantined_rows} valid rows; {latest.quarantined_rows} quarantined",
            input_schema=bronze_cols,
            output_schema=bronze_cols,
            sample_input=_sample_dict(bronze_df),
            sample_output=_sample_dict(silver_df),
            metrics={"dq_score_pct": latest.dq_score, "rules_evaluated": len(snapshot["dq_rules"]), "quarantined": latest.quarantined_rows},
            errors=list(latest.errors),
        ),
        ArchitectureStage(
            id="silver_transform",
            order=4,
            name=stage_meta["silver_transform"]["name"],
            subtitle=stage_meta["silver_transform"]["subtitle"],
            description=stage_meta["silver_transform"]["description"],
            status=stage_exec_map["silver_transform"].status,
            latency_ms=stage_exec_map["silver_transform"].duration_ms,
            records_in=latest.bronze_rows - latest.quarantined_rows,
            records_out=latest.silver_rows,
            dropped_or_quarantined=latest.duplicates_removed,
            input_summary=f"{latest.bronze_rows - latest.quarantined_rows} validated Bronze rows",
            output_summary=f"{latest.silver_rows} deduplicated, enriched Silver Parquet rows",
            input_schema=bronze_cols,
            output_schema=silver_cols,
            sample_input=_sample_dict(bronze_df),
            sample_output=_sample_dict(silver_df),
            metrics={"duplicates_removed": latest.duplicates_removed, "anomalies_flagged": int(silver_df["is_anomaly"].sum()), "format": "Parquet"},
            errors=[],
        ),
        ArchitectureStage(
            id="gold_serving",
            order=5,
            name=stage_meta["gold_serving"]["name"],
            subtitle=stage_meta["gold_serving"]["subtitle"],
            description=stage_meta["gold_serving"]["description"],
            status=stage_exec_map["gold_serving"].status,
            latency_ms=stage_exec_map["gold_serving"].duration_ms,
            records_in=latest.silver_rows,
            records_out=latest.gold_rows,
            dropped_or_quarantined=0,
            input_summary=f"{latest.silver_rows} Silver operational telemetry rows",
            output_summary=f"{len(gold_daily_df)} daily rollups + {len(gold_ws_df)} workstream KPI tables",
            input_schema=silver_cols,
            output_schema=gold_cols,
            sample_input=_sample_dict(silver_df),
            sample_output=_sample_dict(gold_daily_df),
            metrics={"daily_rollups": len(gold_daily_df), "workstream_rollups": len(gold_ws_df), "avg_sla_pct": round(float(gold_daily_df["sla_compliance_pct"].mean()), 2)},
            errors=[],
        ),
        ArchitectureStage(
            id="ai_app_layer",
            order=6,
            name=stage_meta["ai_app_layer"]["name"],
            subtitle=stage_meta["ai_app_layer"]["subtitle"],
            description=stage_meta["ai_app_layer"]["description"],
            status=stage_exec_map["ai_app_layer"].status,
            latency_ms=stage_exec_map["ai_app_layer"].duration_ms,
            records_in=latest.gold_rows,
            records_out=latest.gold_rows,
            dropped_or_quarantined=0,
            input_summary=f"Grounded Gold aggregates + {int(silver_df['is_anomaly'].sum())} anomaly slices",
            output_summary="Interactive FastAPI / React Decision UI + Evidence-Backed AI Copilot",
            input_schema=gold_cols,
            output_schema=["observed_facts[]", "interpretations[]", "recommendations[]", "assumptions[]"],
            sample_input=_sample_dict(gold_daily_df),
            sample_output={"facts_cited": 6, "prioritized_actions": 3, "transparent_fallback": True},
            metrics={"endpoints": 11, "anomalies_indexed": int(silver_df["is_anomaly"].sum()), "grounded": True},
            errors=[],
        ),
    ]

    edges = [
        ArchitectureEdge(id="e1", source="source_systems", target="ingestion_layer", label="Event Stream", throughput_label=f"{latest.bronze_rows} rows"),
        ArchitectureEdge(id="e2", source="ingestion_layer", target="bronze_validation", label="Land & Validate", throughput_label=f"{latest.dq_score}% DQ"),
        ArchitectureEdge(id="e3", source="bronze_validation", target="silver_transform", label="Cleanse & Dedup", throughput_label=f"-{latest.duplicates_removed} dup"),
        ArchitectureEdge(id="e4", source="silver_transform", target="gold_serving", label="Aggregate KPIs", throughput_label=f"{latest.gold_rows} rollups"),
        ArchitectureEdge(id="e5", source="gold_serving", target="ai_app_layer", label="Context & Serve", throughput_label="Live API"),
    ]

    return ArchitectureResponse(
        is_synthetic=snapshot["is_synthetic"],
        dataset_label=snapshot["dataset_label"],
        last_run_id=latest.run_id,
        last_run_at=latest.finished_at,
        stages=stages,
        edges=edges,
    )
