"""REST API v1 endpoints for DE-075 Manufacturing Data Contract Enforcement Platform."""

from __future__ import annotations

import io
import json
import time
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from backend.ai.intelligence_service import IntelligenceService
from backend.config.domain_config import DOMAIN_CONFIG
from backend.config.settings import get_settings
from backend.data_engineering.store import get_data_store
from backend.models.schemas import (
    AiAnalysisResponse,
    AiBriefResponse,
    AiQueryRequest,
    AnalyticsStudioResponse,
    ApprovalActionRequest,
    ArchitectureResponse,
    DataIntelligenceResponse,
    EngineeringWorkspaceResponse,
    ExecutiveOverviewResponse,
    PipelineRunRecord,
    PlatformMeta,
    RecordTraceResponse,
    RunPipelineRequest,
    SystemHealthResponse,
)
from backend.services.analytics_service import (
    build_analytics_studio,
    build_data_intelligence,
    build_engineering_workspace,
    build_system_health,
    filter_analytics_dataframe,
)
from backend.services.architecture_service import build_architecture_response
from backend.services.overview_service import build_executive_overview

router = APIRouter(prefix="/api/v1", tags=["DE-075 ContractPulse API"])


@router.get("/meta", response_model=PlatformMeta)
def get_meta() -> PlatformMeta:
    settings = get_settings()
    store = get_data_store()
    ai_service = IntelligenceService(settings)
    engine_mode, engine_label = ai_service.get_engine_info()
    snapshot = store.get_snapshot()
    latest = snapshot["runs"][0]
    return PlatformMeta(
        brand_name=DOMAIN_CONFIG.brand_name,
        brand_subtitle=DOMAIN_CONFIG.brand_subtitle,
        hero_eyebrow=DOMAIN_CONFIG.hero_eyebrow,
        hero_headline=DOMAIN_CONFIG.hero_headline,
        hero_description=DOMAIN_CONFIG.hero_description,
        is_synthetic=True,
        data_mode="synthetic",
        dataset_label=snapshot["dataset_label"],
        ai_engine_mode=engine_mode,
        ai_engine_label=engine_label,
        databricks_configured=settings.has_databricks_workspace,
        databricks_catalog=settings.databricks_catalog,
        databricks_warehouse=settings.databricks_sql_warehouse_name,
        databricks_ai_model=settings.databricks_ai_model,
        last_pipeline_run_at=latest.finished_at,
        last_scenario=latest.scenario,
        starter_prompts=list(DOMAIN_CONFIG.starter_prompts),
        plants=list(DOMAIN_CONFIG.plants),
        lines=list(DOMAIN_CONFIG.lines),
    )


@router.get("/overview", response_model=ExecutiveOverviewResponse)
def get_overview() -> ExecutiveOverviewResponse:
    settings = get_settings()
    store = get_data_store()
    return build_executive_overview(store.get_snapshot(), IntelligenceService(settings))


@router.get("/architecture", response_model=ArchitectureResponse)
def get_architecture() -> ArchitectureResponse:
    return build_architecture_response(get_data_store().get_snapshot())


@router.get("/data-intelligence", response_model=DataIntelligenceResponse)
def get_data_intelligence() -> DataIntelligenceResponse:
    return build_data_intelligence(get_data_store().get_snapshot())


@router.get("/trace/{record_id}", response_model=RecordTraceResponse)
def trace_sample_record(record_id: str) -> RecordTraceResponse:
    return get_data_store().trace_record(record_id)


@router.get("/engineering", response_model=EngineeringWorkspaceResponse)
def get_engineering() -> EngineeringWorkspaceResponse:
    return build_engineering_workspace(get_data_store().get_snapshot())


@router.post("/engineering/run", response_model=PipelineRunRecord)
def run_pipeline(payload: RunPipelineRequest) -> PipelineRunRecord:
    return get_data_store().trigger_pipeline_run(scenario=payload.scenario, trigger_type="manual_ui")


@router.post("/approvals/{violation_id}/action")
def apply_approval(violation_id: str, payload: ApprovalActionRequest) -> dict[str, object]:
    item, audit = get_data_store().apply_approval_action(
        violation_id=violation_id,
        action=payload.action,
        reviewer=payload.reviewer,
        note=payload.note,
    )
    if not item:
        raise HTTPException(status_code=404, detail=f"Violation {violation_id} not found")
    return {"approval": item, "audit_event": audit}


@router.get("/ai/brief", response_model=AiBriefResponse)
def get_ai_brief() -> AiBriefResponse:
    settings = get_settings()
    return IntelligenceService(settings).build_brief(get_data_store().get_snapshot())


@router.post("/ai/query", response_model=AiAnalysisResponse)
def query_ai_copilot(payload: AiQueryRequest) -> AiAnalysisResponse:
    settings = get_settings()
    return IntelligenceService(settings).analyze(
        snapshot=get_data_store().get_snapshot(),
        question=payload.question,
        analysis_type=payload.analysis_type,
    )


@router.get("/analytics", response_model=AnalyticsStudioResponse)
def get_analytics(
    plant: str | None = Query(default=None),
    line: str | None = Query(default=None),
    status: str | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=90),
    search: str | None = Query(default=None),
) -> AnalyticsStudioResponse:
    return build_analytics_studio(
        snapshot=get_data_store().get_snapshot(),
        plant=plant,
        line=line,
        status=status,
        days=days,
        search=search,
    )


@router.get("/analytics/export")
def export_analytics(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    plant: str | None = Query(default=None),
    line: str | None = Query(default=None),
    status: str | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=90),
    search: str | None = Query(default=None),
) -> StreamingResponse:
    filtered = filter_analytics_dataframe(
        get_data_store().get_snapshot()["silver_df"],
        plant=plant,
        line=line,
        status=status,
        days=days,
        search=search,
    )
    export_cols = [
        "record_id",
        "event_date",
        "plant_id",
        "line_id",
        "work_order_id",
        "units_produced",
        "defect_units",
        "defect_rate_pct",
        "temperature_c",
        "vibration_mm_s",
        "oee_pct",
        "freshness_lag_min",
        "risk_score",
        "order_value_usd",
        "is_anomaly",
        "status",
    ]
    export_df = filtered[export_cols] if not filtered.empty else filtered

    if format == "json":
        payload = json.dumps(export_df.to_dict(orient="records"), indent=2)
        return StreamingResponse(
            io.BytesIO(payload.encode("utf-8")),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="de075_manufacturing_export.json"'},
        )

    buf = io.StringIO()
    export_df.to_csv(buf, index=False)
    return StreamingResponse(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="de075_manufacturing_export.csv"'},
    )


@router.get("/evidence/export")
def export_evidence_bundle() -> StreamingResponse:
    settings = get_settings()
    store = get_data_store()
    snapshot = store.get_snapshot()
    latest = snapshot["runs"][0]
    q_df = snapshot["quarantined_df"]

    quarantined_samples = []
    if not q_df.empty:
        for _, row in q_df.head(20).iterrows():
            quarantined_samples.append(
                {
                    k: (None if v != v else (str(v) if not isinstance(v, (int, float, bool, str)) else v))
                    for k, v in row.to_dict().items()
                }
            )

    bundle = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "problem_id": "DE-075",
        "title": "ContractPulse — Manufacturing Data Contract Enforcement Evidence Bundle",
        "data_mode": "synthetic",
        "dataset_label": snapshot["dataset_label"],
        "databricks_catalog": settings.databricks_catalog,
        "databricks_warehouse": settings.databricks_sql_warehouse_name,
        "active_scenario": latest.scenario,
        "latest_run": latest.model_dump(),
        "contract_rules": [r.model_dump() for r in snapshot["dq_rules"]],
        "ml_validation": snapshot["ml_validation"],
        "approvals": [a.model_dump() for a in snapshot["approvals"]],
        "audit_trail": [ev.model_dump() for ev in snapshot["audit_trail"][:50]],
        "quarantined_sample_records": quarantined_samples,
    }
    payload = json.dumps(bundle, indent=2, default=str)
    return StreamingResponse(
        io.BytesIO(payload.encode("utf-8")),
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="de075_contractpulse_evidence.json"'
        },
    )


@router.get("/health", response_model=SystemHealthResponse)
def get_system_health() -> SystemHealthResponse:
    settings = get_settings()
    store = get_data_store()
    uptime = time.monotonic() - store.started_monotonic
    return build_system_health(
        snapshot=store.get_snapshot(),
        settings=settings,
        ai_service=IntelligenceService(settings),
        uptime_seconds=uptime,
        avg_latency_ms=store.get_avg_latency_ms(),
    )
