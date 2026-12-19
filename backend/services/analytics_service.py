"""Services for Data Intelligence, Engineering Workspace, Analytics Studio, and System Health."""

from __future__ import annotations

import time
from typing import Any
import pandas as pd

from backend.ai.intelligence_service import IntelligenceService
from backend.config.domain_config import DOMAIN_CONFIG
from backend.config.settings import Settings
from backend.models.schemas import (
    AnalyticsRecord,
    AnalyticsStudioResponse,
    DataIntelligenceResponse,
    DataSourceInfo,
    DatabricksReadinessItem,
    EngineeringWorkspaceResponse,
    HealthComponent,
    LineageEdge,
    LineageNode,
    SchemaColumn,
    SystemHealthResponse,
    TableSchemaInfo,
    TrendPoint,
)


def _build_schema_columns(df: pd.DataFrame) -> list[SchemaColumn]:
    cols: list[SchemaColumn] = []
    total = max(len(df), 1)
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        non_null = df[col].dropna()
        sample_val = str(non_null.iloc[0])[:42] if not non_null.empty else "null"
        cols.append(
            SchemaColumn(
                name=str(col),
                dtype=str(df[col].dtype),
                nullable=null_count > 0,
                null_count=null_count,
                null_pct=round((null_count / total) * 100.0, 2),
                distinct_count=int(df[col].nunique(dropna=True)),
                sample_value=sample_val,
            )
        )
    return cols


def build_data_intelligence(snapshot: dict[str, Any]) -> DataIntelligenceResponse:
    bronze_df: pd.DataFrame = snapshot["bronze_df"]
    silver_df: pd.DataFrame = snapshot["silver_df"]
    gold_daily_df: pd.DataFrame = snapshot["gold_daily_df"]
    runs = snapshot["runs"]
    latest = runs[0]

    sources = [
        DataSourceInfo(
            id="src-synthetic-telemetry",
            name="Synthetic Operational Telemetry Stream",
            source_type="Seeded Generator (Parquet/Pandas)",
            is_synthetic=True,
            status="active",
            records_ingested=latest.bronze_rows,
            last_sync_at=latest.finished_at,
            cadence="On-demand / Micro-batch",
            schema_version="v1.0.0",
        ),
        DataSourceInfo(
            id="src-file-batch",
            name="Local Batch Connector (CSV / JSON / Parquet)",
            source_type="Batch File",
            is_synthetic=False,
            status="active",
            records_ingested=0,
            last_sync_at="Ready for ingestion",
            cadence="Manual / Scheduled",
            schema_version="v1.0.0",
        ),
        DataSourceInfo(
            id="src-databricks-uc",
            name="Databricks Unity Catalog SQL Connector",
            source_type="Databricks SQL Warehouse",
            is_synthetic=False,
            status="offline",
            records_ingested=0,
            last_sync_at="Awaiting workspace assignment",
            cadence="Scheduled Lakeflow Job",
            schema_version="UC-Ready",
        ),
    ]

    schemas = [
        TableSchemaInfo(
            layer="bronze",
            table_name="bronze.telemetry_raw",
            row_count=len(bronze_df),
            column_count=len(bronze_df.columns),
            columns=_build_schema_columns(bronze_df),
        ),
        TableSchemaInfo(
            layer="silver",
            table_name="silver.telemetry_cleansed",
            row_count=len(silver_df),
            column_count=len(silver_df.columns),
            columns=_build_schema_columns(silver_df),
        ),
        TableSchemaInfo(
            layer="gold",
            table_name="gold.daily_kpis",
            row_count=len(gold_daily_df),
            column_count=len(gold_daily_df.columns),
            columns=_build_schema_columns(gold_daily_df),
        ),
    ]

    lineage_nodes = [
        LineageNode(id="src", label="Telemetry Sources", layer="Source", row_count=len(bronze_df)),
        LineageNode(id="bronze", label="bronze.telemetry_raw", layer="Bronze", row_count=len(bronze_df)),
        LineageNode(id="silver", label="silver.telemetry_cleansed", layer="Silver", row_count=len(silver_df)),
        LineageNode(id="gold_daily", label="gold.daily_kpis", layer="Gold", row_count=len(gold_daily_df)),
        LineageNode(id="gold_ws", label="gold.workstream_kpis", layer="Gold", row_count=len(snapshot["gold_ws_df"])),
    ]
    lineage_edges = [
        LineageEdge(source="src", target="bronze", transformation="Batch ingest + bronze_run_id tag"),
        LineageEdge(source="bronze", target="silver", transformation="Quarantine invalid bounds + dedup + z-score"),
        LineageEdge(source="silver", target="gold_daily", transformation="Group by event_date KPI rollup"),
        LineageEdge(source="silver", target="gold_ws", transformation="Group by workstream SLA & cost rollup"),
    ]

    processing_history = [
        {
            "run_id": r.run_id,
            "finished_at": r.finished_at,
            "trigger": r.trigger_type,
            "bronze_rows": r.bronze_rows,
            "silver_rows": r.silver_rows,
            "quarantined_rows": r.quarantined_rows,
            "dq_score": r.dq_score,
            "duration_ms": r.duration_ms,
        }
        for r in runs[:10]
    ]

    return DataIntelligenceResponse(
        is_synthetic=snapshot["is_synthetic"],
        dataset_label=snapshot["dataset_label"],
        overall_dq_score=snapshot["dq_score"],
        sources=sources,
        schemas=schemas,
        dq_rules=snapshot["dq_rules"],
        lineage_nodes=lineage_nodes,
        lineage_edges=lineage_edges,
        processing_history=processing_history,
    )


def build_engineering_workspace(snapshot: dict[str, Any]) -> EngineeringWorkspaceResponse:
    runs = snapshot["runs"]
    quarantined_df: pd.DataFrame = snapshot["quarantined_df"]
    total_runs = len(runs)
    success_runs = sum(1 for r in runs if r.status != "failed")
    success_rate = round((success_runs / max(total_runs, 1)) * 100.0, 1)
    avg_dur = round(sum(r.duration_ms for r in runs) / max(total_runs, 1), 2)
    total_proc = sum(r.bronze_rows for r in runs)

    quarantined_samples = []
    if not quarantined_df.empty:
        for _, row in quarantined_df.head(10).iterrows():
            quarantined_samples.append(
                {
                    "event_id": str(row.get("event_id", "")),
                    "workstream": str(row.get("workstream", "")),
                    "records_processed": int(row.get("records_processed", 0)),
                    "avg_latency_ms": float(row.get("avg_latency_ms", 0)),
                    "cost_usd": float(row.get("cost_usd", 0)),
                    "reason": str(row.get("anomaly_hint") or "Failed non-negative range contract"),
                }
            )

    volume_trend = [
        {
            "run_id": r.run_id[-6:],
            "bronze_rows": r.bronze_rows,
            "silver_rows": r.silver_rows,
            "duration_ms": r.duration_ms,
            "dq_score": r.dq_score,
        }
        for r in reversed(runs[:10])
    ]

    return EngineeringWorkspaceResponse(
        is_synthetic=snapshot["is_synthetic"],
        dataset_label=snapshot["dataset_label"],
        active_pipeline_name="medallion_operational_telemetry_v1",
        total_runs=total_runs,
        success_rate_pct=success_rate,
        avg_duration_ms=avg_dur,
        total_records_processed=total_proc,
        runs=runs,
        quarantined_samples=quarantined_samples,
        volume_trend=volume_trend,
    )


def filter_analytics_dataframe(
    silver_df: pd.DataFrame,
    workstream: str | None = None,
    region: str | None = None,
    status: str | None = None,
    days: int = 30,
    search: str | None = None,
) -> pd.DataFrame:
    df = silver_df.copy()
    if df.empty:
        return df

    unique_dates = sorted(df["event_date"].unique())
    if days > 0 and len(unique_dates) > days:
        keep_dates = set(unique_dates[-days:])
        df = df[df["event_date"].isin(keep_dates)]

    if workstream and workstream != "ALL":
        df = df[df["workstream"] == workstream]
    if region and region != "ALL":
        df = df[df["region"] == region]
    if status and status != "ALL":
        df = df[df["status"] == status]
    if search:
        q = search.strip().lower()
        mask = (
            df["workstream"].str.lower().str.contains(q, na=False)
            | df["region"].str.lower().str.contains(q, na=False)
            | df["event_id"].str.lower().str.contains(q, na=False)
            | df["anomaly_hint"].fillna("").str.lower().str.contains(q, na=False)
        )
        df = df[mask]

    return df.sort_values(["event_date", "workstream"], ascending=[False, True])


def build_analytics_studio(
    snapshot: dict[str, Any],
    workstream: str | None = None,
    region: str | None = None,
    status: str | None = None,
    days: int = 30,
    search: str | None = None,
) -> AnalyticsStudioResponse:
    silver_df: pd.DataFrame = snapshot["silver_df"]
    filtered = filter_analytics_dataframe(
        silver_df=silver_df,
        workstream=workstream,
        region=region,
        status=status,
        days=days,
        search=search,
    )

    if filtered.empty:
        return AnalyticsStudioResponse(
            is_synthetic=snapshot["is_synthetic"],
            dataset_label=snapshot["dataset_label"],
            available_workstreams=list(DOMAIN_CONFIG.workstreams),
            available_regions=list(DOMAIN_CONFIG.regions),
            total_matching_rows=0,
            summary_stats={"total_records": 0, "avg_sla": 0.0, "avg_latency": 0.0, "total_cost": 0.0, "anomalies": 0},
            time_series=[],
            workstream_comparison=[],
            records=[],
        )

    daily = (
        filtered.groupby("event_date", as_index=False)
        .agg(
            throughput=("throughput_rps", "sum"),
            latency_ms=("avg_latency_ms", "mean"),
            error_rate_pct=("error_rate_pct", "mean"),
            sla_compliance_pct=("sla_compliance_pct", "mean"),
            cost_usd=("cost_usd", "sum"),
            quality_score=("quality_score", "mean"),
            anomaly_count=("is_anomaly", "sum"),
        )
        .sort_values("event_date")
    )

    time_series = [
        TrendPoint(
            date=str(r["event_date"]),
            throughput=round(float(r["throughput"]), 2),
            latency_ms=round(float(r["latency_ms"]), 2),
            error_rate_pct=round(float(r["error_rate_pct"]), 2),
            sla_compliance_pct=round(float(r["sla_compliance_pct"]), 2),
            cost_usd=round(float(r["cost_usd"]), 2),
            quality_score=round(float(r["quality_score"]), 2),
            anomaly_count=int(r["anomaly_count"]),
        )
        for _, r in daily.iterrows()
    ]

    ws_comp_df = (
        filtered.groupby("workstream", as_index=False)
        .agg(
            records_processed=("records_processed", "sum"),
            avg_latency_ms=("avg_latency_ms", "mean"),
            error_rate_pct=("error_rate_pct", "mean"),
            sla_compliance_pct=("sla_compliance_pct", "mean"),
            cost_usd=("cost_usd", "sum"),
            anomalies=("is_anomaly", "sum"),
        )
        .sort_values("cost_usd", ascending=False)
    )
    ws_comparison = [
        {
            "workstream": str(r["workstream"]),
            "records_processed": int(r["records_processed"]),
            "avg_latency_ms": round(float(r["avg_latency_ms"]), 1),
            "error_rate_pct": round(float(r["error_rate_pct"]), 2),
            "sla_compliance_pct": round(float(r["sla_compliance_pct"]), 2),
            "cost_usd": round(float(r["cost_usd"]), 2),
            "anomalies": int(r["anomalies"]),
        }
        for _, r in ws_comp_df.iterrows()
    ]

    records = [
        AnalyticsRecord(
            event_date=str(r["event_date"]),
            workstream=str(r["workstream"]),
            region=str(r["region"]),
            records_processed=int(r["records_processed"]),
            throughput_rps=round(float(r["throughput_rps"]), 2),
            avg_latency_ms=round(float(r["avg_latency_ms"]), 2),
            error_rate_pct=round(float(r["error_rate_pct"]), 2),
            sla_compliance_pct=round(float(r["sla_compliance_pct"]), 2),
            cost_usd=round(float(r["cost_usd"]), 2),
            quality_score=round(float(r["quality_score"]), 2),
            is_anomaly=bool(r["is_anomaly"]),
            status=str(r["status"]),
        )
        for _, r in filtered.head(120).iterrows()
    ]

    return AnalyticsStudioResponse(
        is_synthetic=snapshot["is_synthetic"],
        dataset_label=snapshot["dataset_label"],
        available_workstreams=list(DOMAIN_CONFIG.workstreams),
        available_regions=list(DOMAIN_CONFIG.regions),
        total_matching_rows=len(filtered),
        summary_stats={
            "total_records": int(filtered["records_processed"].sum()),
            "avg_sla": round(float(filtered["sla_compliance_pct"].mean()), 2),
            "avg_latency": round(float(filtered["avg_latency_ms"].mean()), 1),
            "total_cost": round(float(filtered["cost_usd"].sum()), 2),
            "anomalies": int(filtered["is_anomaly"].sum()),
        },
        time_series=time_series,
        workstream_comparison=ws_comparison,
        records=records,
    )


def build_system_health(
    snapshot: dict[str, Any],
    settings: Settings,
    ai_service: IntelligenceService,
    uptime_seconds: float,
    avg_latency_ms: float,
) -> SystemHealthResponse:
    runs = snapshot["runs"]
    latest = runs[0]
    engine_mode, engine_label = ai_service.get_engine_info()

    components = [
        HealthComponent(
            name="FastAPI Core Gateway",
            status="healthy",
            latency_ms=avg_latency_ms,
            detail="Serving REST & SPA static assets",
        ),
        HealthComponent(
            name="Medallion Pipeline Engine",
            status="healthy" if latest.status != "failed" else "degraded",
            latency_ms=latest.duration_ms,
            detail=f"Last run {latest.run_id} ({latest.status})",
        ),
        HealthComponent(
            name="Parquet Storage Layer",
            status="healthy",
            latency_ms=2.1,
            detail="Bronze / Silver / Gold snapshots persisted locally",
        ),
        HealthComponent(
            name="AI Intelligence Engine",
            status="healthy",
            latency_ms=4.8,
            detail=engine_label,
        ),
        HealthComponent(
            name="Databricks Workspace Bridge",
            status="healthy" if settings.has_databricks_workspace else "unconfigured",
            latency_ms=0.0,
            detail="Connected" if settings.has_databricks_workspace else "Awaiting tomorrow's workspace assignment",
        ),
    ]

    dq_trend = [
        {
            "run": r.run_id[-6:],
            "dq_score": r.dq_score,
            "duration_ms": r.duration_ms,
            "quarantined": r.quarantined_rows,
        }
        for r in reversed(runs[:10])
    ]

    readiness = [
        DatabricksReadinessItem(step=1, name="Verify Authentication", status="ready" if settings.has_databricks_workspace else "pending_workspace", detail="Run databricks/workspace_preflight.py once assigned"),
        DatabricksReadinessItem(step=2, name="Identify Workspace URL", status="ready" if settings.databricks_host else "pending_workspace", detail=settings.databricks_host or "Set DATABRICKS_HOST in .env"),
        DatabricksReadinessItem(step=3, name="Inspect Available Catalogs", status="pending_workspace", detail="Read-only discovery via Unity Catalog API"),
        DatabricksReadinessItem(step=4, name="Inspect Available Schemas", status="pending_workspace", detail="Discover accessible schemas before creating tables"),
        DatabricksReadinessItem(step=5, name="Check Permissions", status="pending_workspace", detail="Verify READ/USE/CREATE grants non-destructively"),
        DatabricksReadinessItem(step=6, name="Check Compute Resources", status="pending_workspace", detail="List SQL Warehouses & clusters"),
        DatabricksReadinessItem(step=7, name="Check System Tables", status="pending_workspace", detail="Inspect system.billing / system.access availability"),
        DatabricksReadinessItem(step=8, name="Check AI Model Endpoints", status="ready" if settings.has_databricks_serving else "pending_workspace", detail=settings.databricks_serving_endpoint or "Optional Model Serving fallback active"),
        DatabricksReadinessItem(step=9, name="Identify Storage Locations", status="pending_workspace", detail="Confirm Volume / External Location before write"),
    ]

    return SystemHealthResponse(
        overall_status="healthy",
        uptime_seconds=round(uptime_seconds, 1),
        avg_api_latency_ms=avg_latency_ms,
        data_freshness_minutes=0.2,
        overall_dq_score=snapshot["dq_score"],
        is_synthetic=snapshot["is_synthetic"],
        ai_engine_mode=engine_mode,
        ai_engine_label=engine_label,
        components=components,
        dq_trend=dq_trend,
        error_logs=snapshot["error_logs"],
        databricks_readiness=readiness,
    )
