"""Strict Pydantic v2 schemas for all API endpoints and data/AI contracts."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


Severity = Literal["info", "warning", "critical", "healthy"]
StageStatus = Literal["healthy", "degraded", "failed", "running"]


class PlatformMeta(BaseModel):
    brand_name: str
    brand_subtitle: str
    hero_eyebrow: str
    hero_headline: str
    hero_description: str
    is_synthetic: bool
    data_mode: str
    dataset_label: str
    ai_engine_mode: str
    ai_engine_label: str
    databricks_configured: bool
    databricks_serving_configured: bool
    last_pipeline_run_at: str
    starter_prompts: list[str]
    workstreams: list[str]
    regions: list[str]


class KpiMetric(BaseModel):
    id: str
    label: str
    value: float
    formatted_value: str
    unit: str = ""
    delta_pct: float
    delta_label: str
    trend_direction: Literal["up", "down", "flat"]
    is_positive_good: bool = True
    status: Severity = "healthy"
    sparkline: list[float] = Field(default_factory=list)


class AlertItem(BaseModel):
    id: str
    severity: Literal["critical", "warning", "info"]
    title: str
    description: str
    workstream: str
    detected_at: str
    metric_value: str
    recommended_action: str


class TrendPoint(BaseModel):
    date: str
    throughput: float
    latency_ms: float
    error_rate_pct: float
    sla_compliance_pct: float
    cost_usd: float
    quality_score: float
    anomaly_count: int = 0


class ExecutiveBriefSummary(BaseModel):
    headline: str
    engine_mode: str
    engine_label: str
    observed_facts: list[str]
    top_recommendations: list[str]


class ExecutiveOverviewResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    solution_status: Literal["healthy", "attention_required", "degraded"]
    kpis: list[KpiMetric]
    performance_trend: list[TrendPoint]
    alerts: list[AlertItem]
    executive_brief: ExecutiveBriefSummary
    workstream_health: list[dict[str, Any]]


class ArchitectureStage(BaseModel):
    id: str
    order: int
    name: str
    subtitle: str
    description: str
    status: StageStatus
    latency_ms: float
    records_in: int
    records_out: int
    dropped_or_quarantined: int
    input_summary: str
    output_summary: str
    input_schema: list[str]
    output_schema: list[str]
    sample_input: dict[str, Any]
    sample_output: dict[str, Any]
    metrics: dict[str, Any]
    errors: list[str] = Field(default_factory=list)


class ArchitectureEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str
    throughput_label: str
    active: bool = True


class ArchitectureResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    last_run_id: str
    last_run_at: str
    stages: list[ArchitectureStage]
    edges: list[ArchitectureEdge]


class DataSourceInfo(BaseModel):
    id: str
    name: str
    source_type: str
    is_synthetic: bool
    status: Literal["active", "degraded", "offline"]
    records_ingested: int
    last_sync_at: str
    cadence: str
    schema_version: str


class SchemaColumn(BaseModel):
    name: str
    dtype: str
    nullable: bool
    null_count: int
    null_pct: float
    distinct_count: int
    sample_value: str


class TableSchemaInfo(BaseModel):
    layer: Literal["bronze", "silver", "gold"]
    table_name: str
    row_count: int
    column_count: int
    columns: list[SchemaColumn]


class DqRuleResult(BaseModel):
    rule_id: str
    rule_name: str
    category: str
    layer: str
    passed: bool
    pass_rate_pct: float
    failed_records: int
    total_records: int
    severity: Literal["critical", "warning", "info"]
    details: str


class LineageNode(BaseModel):
    id: str
    label: str
    layer: str
    row_count: int


class LineageEdge(BaseModel):
    source: str
    target: str
    transformation: str


class DataIntelligenceResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    overall_dq_score: float
    sources: list[DataSourceInfo]
    schemas: list[TableSchemaInfo]
    dq_rules: list[DqRuleResult]
    lineage_nodes: list[LineageNode]
    lineage_edges: list[LineageEdge]
    processing_history: list[dict[str, Any]]


class PipelineStageExecution(BaseModel):
    stage_id: str
    stage_name: str
    status: StageStatus
    duration_ms: float
    records_in: int
    records_out: int
    notes: str


class PipelineRunRecord(BaseModel):
    run_id: str
    started_at: str
    finished_at: str
    trigger_type: str
    scenario: str
    status: Literal["succeeded", "succeeded_with_warnings", "failed"]
    duration_ms: float
    bronze_rows: int
    silver_rows: int
    gold_rows: int
    quarantined_rows: int
    duplicates_removed: int
    dq_score: float
    stages: list[PipelineStageExecution]
    transformations_applied: list[str]
    errors: list[str] = Field(default_factory=list)


class EngineeringWorkspaceResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    active_pipeline_name: str
    total_runs: int
    success_rate_pct: float
    avg_duration_ms: float
    total_records_processed: int
    runs: list[PipelineRunRecord]
    quarantined_samples: list[dict[str, Any]]
    volume_trend: list[dict[str, Any]]


class RunPipelineRequest(BaseModel):
    scenario: Literal["standard", "high_volume", "inject_anomaly"] = "standard"


class EvidenceFact(BaseModel):
    claim: str
    metric_name: str
    metric_value: str
    source_layer: str


class ActionRecommendation(BaseModel):
    priority: Literal["P0", "P1", "P2"]
    title: str
    action: str
    expected_impact: str
    effort: Literal["Low", "Medium", "High"]
    supporting_metric: str


class AiAnalysisResponse(BaseModel):
    query: str
    analysis_type: str
    engine_mode: str
    engine_label: str
    is_synthetic_data: bool
    generated_at: str
    summary: str
    observed_facts: list[EvidenceFact]
    interpretations: list[str]
    recommendations: list[ActionRecommendation]
    assumptions: list[str]
    business_impact: dict[str, Any]


class AiBriefResponse(BaseModel):
    is_synthetic_data: bool
    engine_mode: str
    engine_label: str
    starter_prompts: list[str]
    executive_summary: AiAnalysisResponse
    root_cause_analysis: AiAnalysisResponse
    anomaly_explanation: AiAnalysisResponse
    action_plan: AiAnalysisResponse


class AiQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    analysis_type: Literal[
        "copilot_qa",
        "executive_summary",
        "root_cause",
        "anomaly_explanation",
        "action_plan",
        "business_impact",
    ] = "copilot_qa"


class AnalyticsRecord(BaseModel):
    event_date: str
    workstream: str
    region: str
    records_processed: int
    throughput_rps: float
    avg_latency_ms: float
    error_rate_pct: float
    sla_compliance_pct: float
    cost_usd: float
    quality_score: float
    is_anomaly: bool
    status: str


class AnalyticsStudioResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    available_workstreams: list[str]
    available_regions: list[str]
    total_matching_rows: int
    summary_stats: dict[str, Any]
    time_series: list[TrendPoint]
    workstream_comparison: list[dict[str, Any]]
    records: list[AnalyticsRecord]


class HealthComponent(BaseModel):
    name: str
    status: Literal["healthy", "degraded", "unconfigured"]
    latency_ms: float
    detail: str


class ErrorLogEntry(BaseModel):
    id: str
    timestamp: str
    layer: str
    severity: Literal["error", "warning", "info"]
    message: str
    resolution_hint: str


class DatabricksReadinessItem(BaseModel):
    step: int
    name: str
    status: Literal["ready", "pending_workspace", "not_configured"]
    detail: str


class SystemHealthResponse(BaseModel):
    overall_status: Literal["healthy", "degraded"]
    uptime_seconds: float
    avg_api_latency_ms: float
    data_freshness_minutes: float
    overall_dq_score: float
    is_synthetic: bool
    ai_engine_mode: str
    ai_engine_label: str
    components: list[HealthComponent]
    dq_trend: list[dict[str, Any]]
    error_logs: list[ErrorLogEntry]
    databricks_readiness: list[DatabricksReadinessItem]
