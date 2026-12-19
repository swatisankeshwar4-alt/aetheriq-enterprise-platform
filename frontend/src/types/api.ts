export type Severity = 'info' | 'warning' | 'critical' | 'healthy';
export type StageStatus = 'healthy' | 'degraded' | 'failed' | 'running';

export interface PlatformMeta {
  brand_name: string;
  brand_subtitle: string;
  hero_eyebrow: string;
  hero_headline: string;
  hero_description: string;
  is_synthetic: boolean;
  data_mode: string;
  dataset_label: string;
  ai_engine_mode: string;
  ai_engine_label: string;
  databricks_configured: boolean;
  databricks_serving_configured: boolean;
  last_pipeline_run_at: string;
  starter_prompts: string[];
  workstreams: string[];
  regions: string[];
}

export interface KpiMetric {
  id: string;
  label: string;
  value: number;
  formatted_value: string;
  unit: string;
  delta_pct: number;
  delta_label: string;
  trend_direction: 'up' | 'down' | 'flat';
  is_positive_good: boolean;
  status: Severity;
  sparkline: number[];
}

export interface AlertItem {
  id: string;
  severity: 'critical' | 'warning' | 'info';
  title: string;
  description: string;
  workstream: string;
  detected_at: string;
  metric_value: string;
  recommended_action: string;
}

export interface TrendPoint {
  date: string;
  throughput: number;
  latency_ms: number;
  error_rate_pct: number;
  sla_compliance_pct: number;
  cost_usd: number;
  quality_score: number;
  anomaly_count: number;
}

export interface ExecutiveBriefSummary {
  headline: string;
  engine_mode: string;
  engine_label: string;
  observed_facts: string[];
  top_recommendations: string[];
}

export interface WorkstreamHealthItem {
  workstream: string;
  sla_compliance_pct: number;
  avg_latency_ms: number;
  error_rate_pct: number;
  cost_usd: number;
  anomaly_count: number;
}

export interface ExecutiveOverviewResponse {
  is_synthetic: boolean;
  dataset_label: string;
  solution_status: 'healthy' | 'attention_required' | 'degraded';
  kpis: KpiMetric[];
  performance_trend: TrendPoint[];
  alerts: AlertItem[];
  executive_brief: ExecutiveBriefSummary;
  workstream_health: WorkstreamHealthItem[];
}

export interface ArchitectureStage {
  id: string;
  order: number;
  name: string;
  subtitle: string;
  description: string;
  status: StageStatus;
  latency_ms: number;
  records_in: number;
  records_out: number;
  dropped_or_quarantined: number;
  input_summary: string;
  output_summary: string;
  input_schema: string[];
  output_schema: string[];
  sample_input: Record<string, unknown>;
  sample_output: Record<string, unknown>;
  metrics: Record<string, string | number | boolean>;
  errors: string[];
}

export interface ArchitectureEdge {
  id: string;
  source: string;
  target: string;
  label: string;
  throughput_label: string;
  active: boolean;
}

export interface ArchitectureResponse {
  is_synthetic: boolean;
  dataset_label: string;
  last_run_id: string;
  last_run_at: string;
  stages: ArchitectureStage[];
  edges: ArchitectureEdge[];
}

export interface DataSourceInfo {
  id: string;
  name: string;
  source_type: string;
  is_synthetic: boolean;
  status: 'active' | 'degraded' | 'offline';
  records_ingested: number;
  last_sync_at: string;
  cadence: string;
  schema_version: string;
}

export interface SchemaColumn {
  name: string;
  dtype: string;
  nullable: boolean;
  null_count: number;
  null_pct: number;
  distinct_count: number;
  sample_value: string;
}

export interface TableSchemaInfo {
  layer: 'bronze' | 'silver' | 'gold';
  table_name: string;
  row_count: number;
  column_count: number;
  columns: SchemaColumn[];
}

export interface DqRuleResult {
  rule_id: string;
  rule_name: string;
  category: string;
  layer: string;
  passed: boolean;
  pass_rate_pct: number;
  failed_records: number;
  total_records: number;
  severity: 'critical' | 'warning' | 'info';
  details: string;
}

export interface LineageNode {
  id: string;
  label: string;
  layer: string;
  row_count: number;
}

export interface LineageEdge {
  source: string;
  target: string;
  transformation: string;
}

export interface DataIntelligenceResponse {
  is_synthetic: boolean;
  dataset_label: string;
  overall_dq_score: number;
  sources: DataSourceInfo[];
  schemas: TableSchemaInfo[];
  dq_rules: DqRuleResult[];
  lineage_nodes: LineageNode[];
  lineage_edges: LineageEdge[];
  processing_history: Array<{
    run_id: string;
    finished_at: string;
    trigger: string;
    bronze_rows: number;
    silver_rows: number;
    quarantined_rows: number;
    dq_score: number;
    duration_ms: number;
  }>;
}

export interface PipelineStageExecution {
  stage_id: string;
  stage_name: string;
  status: StageStatus;
  duration_ms: number;
  records_in: number;
  records_out: number;
  notes: string;
}

export interface PipelineRunRecord {
  run_id: string;
  started_at: string;
  finished_at: string;
  trigger_type: string;
  scenario: string;
  status: 'succeeded' | 'succeeded_with_warnings' | 'failed';
  duration_ms: number;
  bronze_rows: number;
  silver_rows: number;
  gold_rows: number;
  quarantined_rows: number;
  duplicates_removed: number;
  dq_score: number;
  stages: PipelineStageExecution[];
  transformations_applied: string[];
  errors: string[];
}

export interface EngineeringWorkspaceResponse {
  is_synthetic: boolean;
  dataset_label: string;
  active_pipeline_name: string;
  total_runs: number;
  success_rate_pct: number;
  avg_duration_ms: number;
  total_records_processed: number;
  runs: PipelineRunRecord[];
  quarantined_samples: Array<{
    event_id: string;
    workstream: string;
    records_processed: number;
    avg_latency_ms: number;
    cost_usd: number;
    reason: string;
  }>;
  volume_trend: Array<{
    run_id: string;
    bronze_rows: number;
    silver_rows: number;
    duration_ms: number;
    dq_score: number;
  }>;
}

export interface EvidenceFact {
  claim: string;
  metric_name: string;
  metric_value: string;
  source_layer: string;
}

export interface ActionRecommendation {
  priority: 'P0' | 'P1' | 'P2';
  title: string;
  action: string;
  expected_impact: string;
  effort: 'Low' | 'Medium' | 'High';
  supporting_metric: string;
}

export interface AiAnalysisResponse {
  query: string;
  analysis_type: string;
  engine_mode: string;
  engine_label: string;
  is_synthetic_data: boolean;
  generated_at: string;
  summary: string;
  observed_facts: EvidenceFact[];
  interpretations: string[];
  recommendations: ActionRecommendation[];
  assumptions: string[];
  business_impact: {
    estimated_recoverable_cost_usd?: number;
    sla_recovery_potential_pct?: number;
    impact_horizon?: string;
    narrative?: string;
  };
}

export interface AiBriefResponse {
  is_synthetic_data: boolean;
  engine_mode: string;
  engine_label: string;
  starter_prompts: string[];
  executive_summary: AiAnalysisResponse;
  root_cause_analysis: AiAnalysisResponse;
  anomaly_explanation: AiAnalysisResponse;
  action_plan: AiAnalysisResponse;
}

export interface AnalyticsRecord {
  event_date: string;
  workstream: string;
  region: string;
  records_processed: number;
  throughput_rps: number;
  avg_latency_ms: number;
  error_rate_pct: number;
  sla_compliance_pct: number;
  cost_usd: number;
  quality_score: number;
  is_anomaly: boolean;
  status: string;
}

export interface AnalyticsStudioResponse {
  is_synthetic: boolean;
  dataset_label: string;
  available_workstreams: string[];
  available_regions: string[];
  total_matching_rows: number;
  summary_stats: {
    total_records: number;
    avg_sla: number;
    avg_latency: number;
    total_cost: number;
    anomalies: number;
  };
  time_series: TrendPoint[];
  workstream_comparison: Array<{
    workstream: string;
    records_processed: number;
    avg_latency_ms: number;
    error_rate_pct: number;
    sla_compliance_pct: number;
    cost_usd: number;
    anomalies: number;
  }>;
  records: AnalyticsRecord[];
}

export interface SystemHealthResponse {
  overall_status: 'healthy' | 'degraded';
  uptime_seconds: number;
  avg_api_latency_ms: number;
  data_freshness_minutes: number;
  overall_dq_score: number;
  is_synthetic: boolean;
  ai_engine_mode: string;
  ai_engine_label: string;
  components: Array<{
    name: string;
    status: 'healthy' | 'degraded' | 'unconfigured';
    latency_ms: number;
    detail: string;
  }>;
  dq_trend: Array<{
    run: string;
    dq_score: number;
    duration_ms: number;
    quarantined: number;
  }>;
  error_logs: Array<{
    id: string;
    timestamp: string;
    layer: string;
    severity: 'error' | 'warning' | 'info';
    message: string;
    resolution_hint: string;
  }>;
  databricks_readiness: Array<{
    step: number;
    name: string;
    status: 'ready' | 'pending_workspace' | 'not_configured';
    detail: string;
  }>;
}
