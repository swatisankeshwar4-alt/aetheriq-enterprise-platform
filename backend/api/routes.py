"""REST API v1 endpoints for AetherIQ platform."""

from __future__ import annotations

import io
import json
import time
from fastapi import APIRouter, Query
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
    ArchitectureResponse,
    DataIntelligenceResponse,
    EngineeringWorkspaceResponse,
    ExecutiveOverviewResponse,
    PipelineRunRecord,
    PlatformMeta,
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

router = APIRouter(prefix="/api/v1", tags=["AetherIQ API"])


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
        is_synthetic=snapshot["is_synthetic"],
        data_mode="synthetic" if snapshot["is_synthetic"] else "live",
        dataset_label=snapshot["dataset_label"],
        ai_engine_mode=engine_mode,
        ai_engine_label=engine_label,
        databricks_configured=settings.has_databricks_workspace,
        databricks_serving_configured=settings.has_databricks_serving,
        last_pipeline_run_at=latest.finished_at,
        starter_prompts=list(DOMAIN_CONFIG.starter_prompts),
        workstreams=list(DOMAIN_CONFIG.workstreams),
        regions=list(DOMAIN_CONFIG.regions),
    )


@router.get("/overview", response_model=ExecutiveOverviewResponse)
def get_overview() -> ExecutiveOverviewResponse:
    settings = get_settings()
    store = get_data_store()
    ai_service = IntelligenceService(settings)
    return build_executive_overview(store.get_snapshot(), ai_service)


@router.get("/architecture", response_model=ArchitectureResponse)
def get_architecture() -> ArchitectureResponse:
    store = get_data_store()
    return build_architecture_response(store.get_snapshot())


@router.get("/data-intelligence", response_model=DataIntelligenceResponse)
def get_data_intelligence() -> DataIntelligenceResponse:
    store = get_data_store()
    return build_data_intelligence(store.get_snapshot())


@router.get("/engineering", response_model=EngineeringWorkspaceResponse)
def get_engineering() -> EngineeringWorkspaceResponse:
    store = get_data_store()
    return build_engineering_workspace(store.get_snapshot())


@router.post("/engineering/run", response_model=PipelineRunRecord)
def run_pipeline(payload: RunPipelineRequest) -> PipelineRunRecord:
    store = get_data_store()
    return store.trigger_pipeline_run(scenario=payload.scenario, trigger_type="manual_ui")


@router.get("/ai/brief", response_model=AiBriefResponse)
def get_ai_brief() -> AiBriefResponse:
    settings = get_settings()
    store = get_data_store()
    ai_service = IntelligenceService(settings)
    return ai_service.build_brief(store.get_snapshot())


@router.post("/ai/query", response_model=AiAnalysisResponse)
def query_ai_copilot(payload: AiQueryRequest) -> AiAnalysisResponse:
    settings = get_settings()
    store = get_data_store()
    ai_service = IntelligenceService(settings)
    return ai_service.analyze(
        snapshot=store.get_snapshot(),
        question=payload.question,
        analysis_type=payload.analysis_type,
    )


@router.get("/analytics", response_model=AnalyticsStudioResponse)
def get_analytics(
    workstream: str | None = Query(default=None),
    region: str | None = Query(default=None),
    status: str | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=90),
    search: str | None = Query(default=None),
) -> AnalyticsStudioResponse:
    store = get_data_store()
    return build_analytics_studio(
        snapshot=store.get_snapshot(),
        workstream=workstream,
        region=region,
        status=status,
        days=days,
        search=search,
    )


@router.get("/analytics/export")
def export_analytics(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    workstream: str | None = Query(default=None),
    region: str | None = Query(default=None),
    status: str | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=90),
    search: str | None = Query(default=None),
) -> StreamingResponse:
    store = get_data_store()
    snapshot = store.get_snapshot()
    filtered = filter_analytics_dataframe(
        silver_df=snapshot["silver_df"],
        workstream=workstream,
        region=region,
        status=status,
        days=days,
        search=search,
    )
    export_cols = [
        "event_date",
        "workstream",
        "region",
        "records_processed",
        "throughput_rps",
        "avg_latency_ms",
        "error_rate_pct",
        "sla_compliance_pct",
        "cost_usd",
        "quality_score",
        "is_anomaly",
        "status",
    ]
    export_df = filtered[export_cols] if not filtered.empty else filtered

    if format == "json":
        payload = json.dumps(export_df.to_dict(orient="records"), indent=2)
        return StreamingResponse(
            io.BytesIO(payload.encode("utf-8")),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="aetheriq_analytics_export.json"'},
        )

    csv_buf = io.StringIO()
    export_df.to_csv(csv_buf, index=False)
    return StreamingResponse(
        io.BytesIO(csv_buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="aetheriq_analytics_export.csv"'},
    )


@router.get("/health", response_model=SystemHealthResponse)
def get_system_health() -> SystemHealthResponse:
    settings = get_settings()
    store = get_data_store()
    ai_service = IntelligenceService(settings)
    uptime = time.monotonic() - store.started_monotonic
    return build_system_health(
        snapshot=store.get_snapshot(),
        settings=settings,
        ai_service=ai_service,
        uptime_seconds=uptime,
        avg_latency_ms=store.get_avg_latency_ms(),
    )
