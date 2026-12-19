"""Strict Pydantic v2 schemas for DE-075 Manufacturing Data Contract Enforcement Platform."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


Severity = Literal["info", "warning", "critical", "healthy"]
StageStatus = Literal["healthy", "degraded", "failed", "running"]
ScenarioType = Literal[
    "happy_path",
    "schema_drift",
    "duplicate_batch",
    "malformed_values",
    "late_arrival_and_orphan",
]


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
    databricks_catalog: str
    databricks_warehouse: str
    databricks_ai_model: str
    last_pipeline_run_at: str
    last_scenario: str
    starter_prompts: list[str]
    plants: list[str]
    lines: list[str]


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
    line_id: str
    root_cause_category: str
    detected_at: str
    metric_value: str
    recommended_action: str


class TrendPoint(BaseModel):
    date: str
    units_produced: int
    defect_rate_pct: float
    oee_pct: float
    avg_risk_score: float
    freshness_lag_min: float
    contract_pass_pct: float
    value_at_risk_usd: float
    anomaly_count: int = 0


class ExecutiveBriefSummary(BaseModel):
    headline: str
    engine_mode: str
    engine_label: str
    root_causes_detected: list[str]
    observed_facts: list[str]
    top_recommendations: list[str]


class ExecutiveOverviewResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    solution_status: Literal["healthy", "attention_required", "degraded"]
    last_scenario: str
    kpis: list[KpiMetric]
    performance_trend: list[TrendPoint]
    alerts: list[AlertItem]
    executive_brief: ExecutiveBriefSummary
    line_health: list[dict[str, Any]]
    ml_f1_score: float
    recon_match_pct: float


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
    last_scenario: str
    stages: list[ArchitectureStage]
    edges: list[ArchitectureEdge]


class DataContractSpec(BaseModel):
    contract_id: str
    name: str
    version: str
    format: str
    producer: str
    consumers: list[str]
    freshness_sla_minutes: int
    unique_key: str
    violation_policy: str
    status: Literal["passing", "violated", "warning"]
    required_column_count: int
    summary_detail: str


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
    layer: Literal["bronze", "silver", "gold", "quarantine"]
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


class RecordTraceStep(BaseModel):
    stage: str
    status: Literal["passed", "quarantined", "deduplicated", "enriched", "info"]
    summary: str
    payload: dict[str, Any] = Field(default_factory=dict)


class RecordTraceResponse(BaseModel):
    record_id: str
    found: bool
    final_disposition: str
    source_file: str
    record_hash: str
    ingest_run_id: str
    root_cause_category: str | None = None
    steps: list[RecordTraceStep]


class SchemaDiffSummary(BaseModel):
    contract_id: str
    status: Literal["matched", "drifted"]
    expected_columns: list[str]
    observed_columns: list[str]
    missing_columns: list[str]
    unexpected_columns: list[str]
    matched_count: int


class DataIntelligenceResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    overall_dq_score: float
    recon_match_pct: float
    contracts: list[DataContractSpec]
    schema_diff: SchemaDiffSummary
    sources: list[DataSourceInfo]
    schemas: list[TableSchemaInfo]
    dq_rules: list[DqRuleResult]
    lineage_nodes: list[LineageNode]
    lineage_edges: list[LineageEdge]
    sample_record_ids: list[str]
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
    fault_summary: str
    status: Literal["succeeded", "succeeded_with_warnings", "failed"]
    duration_ms: float
    bronze_rows: int
    erp_rows: int
    silver_rows: int
    gold_rows: int
    quarantined_rows: int
    duplicates_removed: int
    late_rows: int
    orphan_rows: int
    recon_match_pct: float
    dq_score: float
    root_causes_detected: list[str]
    stages: list[PipelineStageExecution]
    transformations_applied: list[str]
    errors: list[str] = Field(default_factory=list)


class ApprovalQueueItem(BaseModel):
    violation_id: str
    record_id: str
    contract_id: str
    rule_id: str
    severity: Literal["critical", "warning", "info"]
    root_cause_category: str
    line_id: str
    plant_id: str
    details: str
    raw_evidence: str
    affected_records: int
    status: Literal["pending_approval", "dry_run_validated", "approved_quarantine", "approved_replay", "deferred"]
    last_action_by: str | None = None
    last_action_note: str | None = None
    updated_at: str


class ApprovalActionRequest(BaseModel):
    action: Literal["dry_run_test", "approve_quarantine_notify", "approve_safe_replay", "defer_investigation"]
    reviewer: str = Field(default="Swati Konnuri (Data Lead)", min_length=2, max_length=120)
    note: str = Field(default="", max_length=500)


class AuditEvent(BaseModel):
    audit_id: str
    timestamp: str
    actor: str
    action_type: str
    target_id: str
    outcome: str
    details: str


class EngineeringWorkspaceResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    active_pipeline_name: str
    last_scenario: str
    total_runs: int
    success_rate_pct: float
    avg_duration_ms: float
    total_records_processed: int
    runs: list[PipelineRunRecord]
    approvals: list[ApprovalQueueItem]
    audit_trail: list[AuditEvent]
    quarantined_samples: list[dict[str, Any]]
    volume_trend: list[dict[str, Any]]


class RunPipelineRequest(BaseModel):
    scenario: ScenarioType = "happy_path"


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


class MlValidationSummary(BaseModel):
    model_name: str
    z_threshold: float
    weights: dict[str, float]
    precision: float
    recall: float
    f1_score: float
    accuracy: float
    tp: int
    fp: int
    tn: int
    fn: int
    total_evaluated: int
    top_risk_record_id: str = ""
    top_risk_line_id: str = ""
    top_risk_score: float = 0.0
    top_risk_feature: str = ""


class FeatureAttribution(BaseModel):
    component: str
    contribution_pts: float
    max_pts: float
    detail: str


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
    ml_validation: MlValidationSummary
    top_feature_attributions: list[FeatureAttribution]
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
    record_id: str
    event_date: str
    plant_id: str
    line_id: str
    work_order_id: str
    units_produced: int
    defect_units: int
    defect_rate_pct: float
    temperature_c: float
    vibration_mm_s: float
    oee_pct: float
    freshness_lag_min: float
    risk_score: float
    order_value_usd: float
    is_anomaly: bool
    status: str


class AnalyticsStudioResponse(BaseModel):
    is_synthetic: bool
    dataset_label: str
    available_plants: list[str]
    available_lines: list[str]
    total_matching_rows: int
    summary_stats: dict[str, Any]
    time_series: list[TrendPoint]
    line_comparison: list[dict[str, Any]]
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
    url: str | None = None


class SystemHealthResponse(BaseModel):
    overall_status: Literal["healthy", "degraded"]
    uptime_seconds: float
    avg_api_latency_ms: float
    data_freshness_minutes: float
    overall_dq_score: float
    is_synthetic: bool
    ai_engine_mode: str
    ai_engine_label: str
    databricks_catalog: str
    databricks_warehouse: str
    databricks_ai_model: str
    components: list[HealthComponent]
    dq_trend: list[dict[str, Any]]
    error_logs: list[ErrorLogEntry]
    databricks_readiness: list[DatabricksReadinessItem]
