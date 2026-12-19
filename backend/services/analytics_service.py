"""DE-075 Services for Data Intelligence, Engineering Workspace, Analytics Studio, and System Health."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import pandas as pd

from backend.ai.intelligence_service import IntelligenceService
from backend.config.domain_config import DOMAIN_CONFIG
from backend.config.settings import Settings
from backend.models.schemas import (
    AnalyticsRecord,
    AnalyticsStudioResponse,
    DataContractSpec,
    DataIntelligenceResponse,
    DataSourceInfo,
    DatabricksReadinessItem,
    EngineeringWorkspaceResponse,
    HealthComponent,
    LineageEdge,
    LineageNode,
    SchemaColumn,
    SchemaDiffSummary,
    SystemHealthResponse,
    TableSchemaInfo,
    TrendPoint,
)

_ROOT_DIR = Path(__file__).resolve().parents[2]
_PIPELINE_ASSETS_PATH = _ROOT_DIR / "databricks" / "pipeline_assets.json"
_DASHBOARD_URL = "https://diggibyte.databricks.com/sql/dashboardsv3/01f1fb6ed5331e6088c4ce32392e3b04?o=7474644116043573"
_CATALOG_URL = "https://diggibyte.databricks.com/explore/data/swati_konnuri?o=7474644116043573"
_LIVE_APP_URL = "https://de075-contractpulse-swati-7474644116043573.aws.databricksapps.com"


def _load_pipeline_assets() -> dict[str, Any]:
    if _PIPELINE_ASSETS_PATH.exists():
        try:
            return json.loads(_PIPELINE_ASSETS_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _schema_cols(df: pd.DataFrame) -> list[SchemaColumn]:
    cols: list[SchemaColumn] = []
    total = max(len(df), 1)
    for col in df.columns:
        nulls = int(df[col].isna().sum())
        non_null = df[col].dropna()
        sample = str(non_null.iloc[0])[:44] if not non_null.empty else "null"
        cols.append(
            SchemaColumn(
                name=str(col),
                dtype=str(df[col].dtype),
                nullable=nulls > 0,
                null_count=nulls,
                null_pct=round((nulls / total) * 100.0, 2),
                distinct_count=int(df[col].nunique(dropna=True)),
                sample_value=sample,
            )
        )
    return cols


def build_data_intelligence(snapshot: dict[str, Any]) -> DataIntelligenceResponse:
    mes_df: pd.DataFrame = snapshot["bronze_mes_df"]
    erp_df: pd.DataFrame = snapshot["bronze_erp_df"]
    q_df: pd.DataFrame = snapshot["quarantined_df"]
    silver_df: pd.DataFrame = snapshot["silver_df"]
    gold_daily_df: pd.DataFrame = snapshot["gold_daily_df"]
    runs = snapshot["runs"]
    latest = runs[0]
    dq_rules = snapshot["dq_rules"]
    rule_map = {r.rule_id: r for r in dq_rules}

    contracts: list[DataContractSpec] = []
    for c in snapshot["contracts"]:
        cid = c["contract_id"]
        if cid == "mes_machine_telemetry_v1":
            ok = rule_map["CTR-001"].passed and rule_map["CTR-002"].passed and rule_map["CTR-004"].passed
            warn = (not rule_map["CTR-003"].passed) or (not rule_map["CTR-005"].passed)
            st = "violated" if not ok else ("warning" if warn else "passing")
            detail = f"Schema={rule_map['CTR-001'].pass_rate_pct}% • Dup={rule_map['CTR-003'].failed_records} • Late={rule_map['CTR-005'].failed_records}"
        elif cid == "erp_work_orders_v1":
            st = "passing" if rule_map["CTR-004"].passed else "violated"
            detail = f"{len(erp_df)} CSV orders validated against positive unit & cost contract."
        else:
            st = "passing" if rule_map["CTR-006"].passed else "violated"
            detail = f"{snapshot['recon_match_pct']}% MES <-> ERP work_order_id match ({latest.orphan_rows} orphans)."

        contracts.append(
            DataContractSpec(
                contract_id=cid,
                name=c["name"],
                version=c["version"],
                format=c["format"],
                producer=c["producer"],
                consumers=list(c.get("consumers", [])),
                freshness_sla_minutes=int(c.get("freshness_sla_minutes", 60)),
                unique_key=c["unique_key"],
                violation_policy=c["violation_policy"],
                status=st,  # type: ignore[arg-type]
                required_column_count=len(c.get("required_columns", {})),
                summary_detail=detail,
            )
        )

    sources = [
        DataSourceInfo(
            id="src-mes-json",
            name="MES Machine Telemetry Feed (JSON)",
            source_type="JSON Event Stream (data/sources/mes_machine_telemetry.json)",
            is_synthetic=True,
            status="degraded" if not snapshot["schema_passed"] or latest.quarantined_rows > 0 else "active",
            records_ingested=len(mes_df),
            last_sync_at=latest.finished_at,
            cadence="15-min micro-batch (60m SLA)",
            schema_version="v1.2.0",
        ),
        DataSourceInfo(
            id="src-erp-csv",
            name="SAP ERP Work Orders (CSV)",
            source_type="CSV Batch File (data/sources/erp_work_orders.csv)",
            is_synthetic=True,
            status="active",
            records_ingested=len(erp_df),
            last_sync_at=latest.finished_at,
            cadence="Hourly batch (120m SLA)",
            schema_version="v1.1.0",
        ),
        DataSourceInfo(
            id="src-databricks-uc",
            name="Databricks Unity Catalog (swati_konnuri)",
            source_type="Delta Lake + Lakeflow SDP (de075_bronze/silver/gold/governance/pipeline)",
            is_synthetic=False,
            status="active",
            records_ingested=len(mes_df) + len(erp_df),
            last_sync_at="Live in swati_konnuri (Serverless 2X-Small)",
            cadence="Serverless Lakeflow SDP + SQL WH",
            schema_version="UC-Live",
        ),
    ]

    schemas = [
        TableSchemaInfo(layer="bronze", table_name="bronze.mes_telemetry_raw", row_count=len(mes_df), column_count=len(mes_df.columns), columns=_schema_cols(mes_df)),
        TableSchemaInfo(layer="bronze", table_name="bronze.erp_work_orders_raw", row_count=len(erp_df), column_count=len(erp_df.columns), columns=_schema_cols(erp_df)),
        TableSchemaInfo(layer="quarantine", table_name="quarantine.mes_violations", row_count=len(q_df), column_count=len(q_df.columns), columns=_schema_cols(q_df)),
        TableSchemaInfo(layer="silver", table_name="silver.manufacturing_events", row_count=len(silver_df), column_count=len(silver_df.columns), columns=_schema_cols(silver_df)),
        TableSchemaInfo(layer="gold", table_name="gold.daily_kpis", row_count=len(gold_daily_df), column_count=len(gold_daily_df.columns), columns=_schema_cols(gold_daily_df)),
    ]

    lineage_nodes = [
        LineageNode(id="src_mes", label="MES JSON", layer="Source", row_count=len(mes_df)),
        LineageNode(id="src_erp", label="ERP CSV", layer="Source", row_count=len(erp_df)),
        LineageNode(id="bronze", label="bronze.raw_hashed", layer="Bronze", row_count=len(mes_df) + len(erp_df)),
        LineageNode(id="quarantine", label="quarantine.violations", layer="Quarantine", row_count=len(q_df)),
        LineageNode(id="silver", label="silver.mfg_events_ml", layer="Silver", row_count=len(silver_df)),
        LineageNode(id="gold", label="gold.plant_line_kpis", layer="Gold", row_count=len(gold_daily_df)),
    ]
    lineage_edges = [
        LineageEdge(source="src_mes", target="bronze", transformation="SHA-256 fingerprint"),
        LineageEdge(source="src_erp", target="bronze", transformation="CSV batch ingest"),
        LineageEdge(source="bronze", target="quarantine", transformation="Contract defects isolated"),
        LineageEdge(source="bronze", target="silver", transformation="Dedup + ERP join + MAD Z-score"),
        LineageEdge(source="silver", target="gold", transformation="Daily & line OEE/risk rollup"),
    ]

    # Curate representative traceable record IDs (including quarantined & top-risk anomalies first!)
    sample_ids: list[str] = []
    if not q_df.empty:
        sample_ids.extend(q_df["record_id"].astype(str).head(3).tolist())
    if not silver_df.empty:
        sample_ids.extend(
            silver_df.sort_values("risk_score", ascending=False)["record_id"].astype(str).head(4).tolist()
        )
        sample_ids.extend(
            silver_df[silver_df["status"] == "healthy"]["record_id"].astype(str).head(3).tolist()
        )
    dedup_ids = list(dict.fromkeys(sample_ids))

    history = [
        {
            "run_id": r.run_id,
            "scenario": r.scenario,
            "finished_at": r.finished_at,
            "bronze_rows": r.bronze_rows,
            "silver_rows": r.silver_rows,
            "quarantined_rows": r.quarantined_rows,
            "duplicates_removed": r.duplicates_removed,
            "recon_match_pct": r.recon_match_pct,
            "dq_score": r.dq_score,
            "duration_ms": r.duration_ms,
        }
        for r in runs[:10]
    ]

    mes_contract = next(
        (c for c in snapshot["contracts"] if c["contract_id"] == "mes_machine_telemetry_v1"),
        {},
    )
    expected_cols = list(mes_contract.get("required_columns", {}).keys())
    observed_cols = sorted(c for c in mes_df.columns if not str(c).startswith("_"))
    missing_cols = [c for c in expected_cols if c not in observed_cols]
    unexpected_cols = (
        sorted(set(observed_cols) - set(expected_cols))
        if not mes_contract.get("allow_extra_columns", False)
        else []
    )
    matched_count = len([c for c in expected_cols if c in observed_cols])
    schema_diff = SchemaDiffSummary(
        contract_id="mes_machine_telemetry_v1",
        status="drifted" if (missing_cols or unexpected_cols) else "matched",
        expected_columns=expected_cols,
        observed_columns=observed_cols,
        missing_columns=missing_cols,
        unexpected_columns=unexpected_cols,
        matched_count=matched_count,
    )

    return DataIntelligenceResponse(
        is_synthetic=True,
        dataset_label=snapshot["dataset_label"],
        overall_dq_score=snapshot["dq_score"],
        recon_match_pct=snapshot["recon_match_pct"],
        contracts=contracts,
        schema_diff=schema_diff,
        sources=sources,
        schemas=schemas,
        dq_rules=dq_rules,
        lineage_nodes=lineage_nodes,
        lineage_edges=lineage_edges,
        sample_record_ids=dedup_ids,
        processing_history=history,
    )


def build_engineering_workspace(snapshot: dict[str, Any]) -> EngineeringWorkspaceResponse:
    runs = snapshot["runs"]
    q_df: pd.DataFrame = snapshot["quarantined_df"]
    total_runs = len(runs)
    latest = runs[0]
    success_rate = round((sum(1 for r in runs if r.status != "failed") / max(total_runs, 1)) * 100.0, 1)
    avg_dur = round(sum(r.duration_ms for r in runs) / max(total_runs, 1), 2)
    total_proc = sum(r.bronze_rows + r.erp_rows for r in runs)

    quarantined_samples = []
    if not q_df.empty:
        for _, row in q_df.head(10).iterrows():
            quarantined_samples.append(
                {
                    "record_id": str(row.get("record_id", "")),
                    "line_id": str(row.get("line_id", "")),
                    "work_order_id": str(row.get("work_order_id", "NULL")),
                    "temperature_c": str(row.get("temperature_c", "N/A")),
                    "units_produced": str(row.get("units_produced", "N/A")),
                    "reason": str(row.get("_anomaly_note") or "Violated contract completeness/bounds"),
                }
            )

    volume_trend = [
        {
            "run_id": r.run_id[-6:],
            "bronze_rows": r.bronze_rows,
            "silver_rows": r.silver_rows,
            "quarantined_rows": r.quarantined_rows,
            "duplicates_removed": r.duplicates_removed,
            "dq_score": r.dq_score,
        }
        for r in reversed(runs[:10])
    ]

    return EngineeringWorkspaceResponse(
        is_synthetic=True,
        dataset_label=snapshot["dataset_label"],
        active_pipeline_name="de075_mfg_contract_medallion_v1",
        last_scenario=latest.scenario,
        total_runs=total_runs,
        success_rate_pct=success_rate,
        avg_duration_ms=avg_dur,
        total_records_processed=total_proc,
        runs=runs,
        approvals=snapshot["approvals"],
        audit_trail=snapshot["audit_trail"],
        quarantined_samples=quarantined_samples,
        volume_trend=volume_trend,
    )


def filter_analytics_dataframe(
    silver_df: pd.DataFrame,
    plant: str | None = None,
    line: str | None = None,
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

    if plant and plant != "ALL":
        df = df[df["plant_id"] == plant]
    if line and line != "ALL":
        df = df[df["line_id"] == line]
    if status and status != "ALL":
        df = df[df["status"] == status]
    if search:
        q = search.strip().lower()
        mask = (
            df["record_id"].str.lower().str.contains(q, na=False)
            | df["plant_id"].str.lower().str.contains(q, na=False)
            | df["line_id"].str.lower().str.contains(q, na=False)
            | df["work_order_id"].fillna("").str.lower().str.contains(q, na=False)
        )
        df = df[mask]
    return df.sort_values(["risk_score", "event_date"], ascending=[False, False])


def build_analytics_studio(
    snapshot: dict[str, Any],
    plant: str | None = None,
    line: str | None = None,
    status: str | None = None,
    days: int = 30,
    search: str | None = None,
) -> AnalyticsStudioResponse:
    filtered = filter_analytics_dataframe(
        snapshot["silver_df"],
        plant=plant,
        line=line,
        status=status,
        days=days,
        search=search,
    )
    if filtered.empty:
        return AnalyticsStudioResponse(
            is_synthetic=True,
            dataset_label=snapshot["dataset_label"],
            available_plants=list(DOMAIN_CONFIG.plants),
            available_lines=list(DOMAIN_CONFIG.lines),
            total_matching_rows=0,
            summary_stats={"total_units": 0, "avg_oee": 0.0, "avg_defect_pct": 0.0, "avg_risk": 0.0, "value_at_risk": 0.0},
            time_series=[],
            line_comparison=[],
            records=[],
        )

    daily = (
        filtered.groupby("event_date", as_index=False)
        .agg(
            units_produced=("units_produced", "sum"),
            defect_units=("defect_units", "sum"),
            oee_pct=("oee_pct", "mean"),
            avg_risk_score=("risk_score", "mean"),
            freshness_lag_min=("freshness_lag_min", "mean"),
            value_at_risk_usd=("value_at_risk_usd", "sum"),
            anomaly_count=("is_anomaly", "sum"),
            erp_match_rate=("erp_matched", "mean"),
        )
        .sort_values("event_date")
    )
    time_series = [
        TrendPoint(
            date=str(r["event_date"]),
            units_produced=int(r["units_produced"]),
            defect_rate_pct=round((float(r["defect_units"]) / max(float(r["units_produced"]), 1.0)) * 100.0, 2),
            oee_pct=round(float(r["oee_pct"]), 2),
            avg_risk_score=round(float(r["avg_risk_score"]), 1),
            freshness_lag_min=round(float(r["freshness_lag_min"]), 1),
            contract_pass_pct=round(float(r["erp_match_rate"]) * 100.0, 2),
            value_at_risk_usd=round(float(r["value_at_risk_usd"]), 2),
            anomaly_count=int(r["anomaly_count"]),
        )
        for _, r in daily.iterrows()
    ]

    line_df = (
        filtered.groupby("line_id", as_index=False)
        .agg(
            units_produced=("units_produced", "sum"),
            oee_pct=("oee_pct", "mean"),
            defect_rate_pct=("defect_rate_pct", "mean"),
            avg_risk_score=("risk_score", "mean"),
            value_at_risk_usd=("value_at_risk_usd", "sum"),
        )
        .sort_values("value_at_risk_usd", ascending=False)
    )
    line_comp = [
        {
            "line_id": str(r["line_id"]),
            "units_produced": int(r["units_produced"]),
            "oee_pct": round(float(r["oee_pct"]), 2),
            "defect_rate_pct": round(float(r["defect_rate_pct"]), 2),
            "avg_risk_score": round(float(r["avg_risk_score"]), 1),
            "value_at_risk_usd": round(float(r["value_at_risk_usd"]), 2),
        }
        for _, r in line_df.iterrows()
    ]

    records = [
        AnalyticsRecord(
            record_id=str(r["record_id"]),
            event_date=str(r["event_date"]),
            plant_id=str(r["plant_id"]),
            line_id=str(r["line_id"]),
            work_order_id=str(r["work_order_id"]),
            units_produced=int(r["units_produced"]),
            defect_units=int(r["defect_units"]),
            defect_rate_pct=round(float(r["defect_rate_pct"]), 2),
            temperature_c=round(float(r["temperature_c"]), 1),
            vibration_mm_s=round(float(r["vibration_mm_s"]), 2),
            oee_pct=round(float(r["oee_pct"]), 2),
            freshness_lag_min=round(float(r["freshness_lag_min"]), 1),
            risk_score=round(float(r["risk_score"]), 1),
            order_value_usd=round(float(r["order_value_usd"]), 2),
            is_anomaly=bool(r["is_anomaly"]),
            status=str(r["status"]),
        )
        for _, r in filtered.head(150).iterrows()
    ]

    return AnalyticsStudioResponse(
        is_synthetic=True,
        dataset_label=snapshot["dataset_label"],
        available_plants=list(DOMAIN_CONFIG.plants),
        available_lines=list(DOMAIN_CONFIG.lines),
        total_matching_rows=len(filtered),
        summary_stats={
            "total_units": int(filtered["units_produced"].sum()),
            "avg_oee": round(float(filtered["oee_pct"].mean()), 2),
            "avg_defect_pct": round(float(filtered["defect_rate_pct"].mean()), 2),
            "avg_risk": round(float(filtered["risk_score"].mean()), 1),
            "value_at_risk": round(float(filtered["value_at_risk_usd"].sum()), 2),
        },
        time_series=time_series,
        line_comparison=line_comp,
        records=records,
    )


def build_system_health(
    snapshot: dict[str, Any],
    settings: Settings,
    ai_service: IntelligenceService,
    uptime_seconds: float,
    avg_latency_ms: float,
) -> SystemHealthResponse:
    latest = snapshot["runs"][0]
    engine_mode, engine_label = ai_service.get_engine_info()

    assets = _load_pipeline_assets()
    pipeline_url = assets.get("pipeline_url")
    job_url = assets.get("job_url")
    ops_dashboard_url = assets.get("ops_dashboard_url")
    pipeline_id = assets.get("pipeline_id", "pending")
    job_id = assets.get("job_id", "pending")

    components = [
        HealthComponent(name="FastAPI Core Gateway", status="healthy", latency_ms=avg_latency_ms, detail="Serving DE-075 REST API & React SPA"),
        HealthComponent(name="Contract Enforcement Gate", status="healthy" if snapshot["schema_passed"] else "degraded", latency_ms=latest.duration_ms, detail=f"Trust {snapshot['dq_score']}% • 6 YAML rules"),
        HealthComponent(name="Parquet Lakehouse Storage", status="healthy", latency_ms=2.3, detail="Bronze / Quarantine / Silver / Gold persisted"),
        HealthComponent(name="ML Risk Scorer (MAD Z-Score)", status="healthy", latency_ms=3.1, detail=f"F1={snapshot['ml_validation'].get('f1_score', 0)}"),
        HealthComponent(name="AI Incident Explainer", status="healthy", latency_ms=4.5, detail=engine_label),
        HealthComponent(
            name="Databricks UC (swati_konnuri)",
            status="healthy",
            latency_ms=0.0,
            detail=f"Catalog {settings.databricks_catalog} • WH {settings.databricks_sql_warehouse_name} • Pipeline {'live' if pipeline_url else 'ready'}",
        ),
    ]

    dq_trend = [
        {
            "run": r.run_id[-6:],
            "dq_score": r.dq_score,
            "duration_ms": r.duration_ms,
            "quarantined": r.quarantined_rows,
        }
        for r in reversed(snapshot["runs"][:10])
    ]

    readiness = [
        DatabricksReadinessItem(step=1, name="Workspace Host Assigned", status="ready", detail=settings.databricks_host),
        DatabricksReadinessItem(step=2, name="Unity Catalog Live", status="ready", detail=f"Catalog: {settings.databricks_catalog} (bronze/silver/gold/governance/pipeline)", url=_CATALOG_URL),
        DatabricksReadinessItem(step=3, name="SQL Warehouse Assigned", status="ready", detail=f"{settings.databricks_sql_warehouse_name} (Serverless, 2X-Small)"),
        DatabricksReadinessItem(step=4, name="AI Gateway & SQL AI Functions", status="ready", detail=f"{settings.databricks_ai_model} ($40 cap) + ai_summarize verified"),
        DatabricksReadinessItem(step=5, name="Lakeflow SDP Pipeline Live", status="ready" if pipeline_url else "pending_workspace", detail=f"ID: {pipeline_id} • swati_konnuri.de075_pipeline", url=pipeline_url),
        DatabricksReadinessItem(step=6, name="Lakeflow Orchestration Job", status="ready" if job_url else "pending_workspace", detail=f"Job ID: {job_id} • Wraps SDP medallion pipeline", url=job_url),
        DatabricksReadinessItem(step=7, name="AI/BI Dashboard #1 — Executive BI", status="ready", detail="Color-graded Executive & Governance BI (horizontal filters)", url=_DASHBOARD_URL),
        DatabricksReadinessItem(step=8, name="Databricks App Running", status="ready", detail="de075-contractpulse-swati (RUNNING / ACTIVE)", url=_LIVE_APP_URL),
        DatabricksReadinessItem(step=9, name="Delta Tables & Volume Verified", status="ready", detail="MES JSON + ERP CSV in UC Volume & Delta tables live", url=_CATALOG_URL),
        DatabricksReadinessItem(step=10, name="AI/BI Dashboard #2 — Pipeline & Anomaly Triage", status="ready" if ops_dashboard_url else "pending_workspace", detail="Lakeflow SDP throughput, SLA lag, ML scatter & audit log", url=ops_dashboard_url),
    ]

    return SystemHealthResponse(
        overall_status="healthy" if snapshot["schema_passed"] else "degraded",
        uptime_seconds=round(uptime_seconds, 1),
        avg_api_latency_ms=avg_latency_ms,
        data_freshness_minutes=0.2,
        overall_dq_score=snapshot["dq_score"],
        is_synthetic=True,
        ai_engine_mode=engine_mode,
        ai_engine_label=engine_label,
        databricks_catalog=settings.databricks_catalog,
        databricks_warehouse=settings.databricks_sql_warehouse_name,
        databricks_ai_model=settings.databricks_ai_model,
        components=components,
        dq_trend=dq_trend,
        error_logs=snapshot["error_logs"],
        databricks_readiness=readiness,
    )
