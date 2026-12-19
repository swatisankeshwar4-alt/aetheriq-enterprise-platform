export type Severity = 'info' | 'warning' | 'critical' | 'healthy';
export type StageStatus = 'healthy' | 'degraded' | 'failed' | 'running';
export type ScenarioType =
  | 'happy_path'
  | 'schema_drift'
  | 'duplicate_batch'
  | 'malformed_values'
  | 'late_arrival_and_orphan';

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
  databricks_catalog: string;
  databricks_warehouse: string;
  databricks_ai_model: string;
  last_pipeline_run_at: string;
  last_scenario: string;
  starter_prompts: string[];
  plants: string[];
  lines: string[];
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
  line_id: string;
  root_cause_category: string;
  detected_at: string;
  metric_value: string;
  recommended_action: string;
}

export interface TrendPoint {
  date: string;
  units_produced: number;
  defect_rate_pct: number;
  oee_pct: number;
  avg_risk_score: number;
  freshness_lag_min: number;
  contract_pass_pct: number;
  value_at_risk_usd: number;
  anomaly_count: number;
}

export interface ExecutiveBriefSummary {
  headline: string;
  engine_mode: string;
  engine_label: string;
  root_causes_detected: string[];
  observed_facts: string[];
  top_recommendations: string[];
}

export interface LineHealthItem {
  line_id: string;
  oee_pct: number;
  avg_risk_score: number;
  defect_rate_pct: number;
  value_at_risk_usd: number;
  anomaly_count: number;
}

export interface ExecutiveOverviewResponse {
  is_synthetic: boolean;
  dataset_label: string;
  solution_status: 'healthy' | 'attention_required' | 'degraded';
  last_scenario: string;
  kpis: KpiMetric[];
  performance_trend: TrendPoint[];
  alerts: AlertItem[];
  executive_brief: ExecutiveBriefSummary;
  line_health: LineHealthItem[];
  ml_f1_score: number;
  recon_match_pct: number;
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
  last_scenario: string;
  stages: ArchitectureStage[];
  edges: ArchitectureEdge[];
}

export interface DataContractSpec {
  contract_id: string;
  name: string;
  version: string;
  format: string;
  producer: string;
  consumers: string[];
  freshness_sla_minutes: number;
  unique_key: string;
  violation_policy: string;
  status: 'passing' | 'violated' | 'warning';
  required_column_count: number;
  summary_detail: string;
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
  layer: 'bronze' | 'silver' | 'gold' | 'quarantine';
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

export interface RecordTraceStep {
  stage: string;
  status: 'passed' | 'quarantined' | 'deduplicated' | 'enriched' | 'info';
  summary: string;
  payload: Record<string, unknown>;
}

export interface RecordTraceResponse {
  record_id: string;
  found: boolean;
  final_disposition: string;
  source_file: string;
  record_hash: string;
  ingest_run_id: string;
  root_cause_category: string | null;
  steps: RecordTraceStep[];
}

export interface SchemaDiffSummary {
  contract_id: string;
  status: 'matched' | 'drifted';
  expected_columns: string[];
  observed_columns: string[];
  missing_columns: string[];
  unexpected_columns: string[];
  matched_count: number;
}

export interface DataIntelligenceResponse {
  is_synthetic: boolean;
  dataset_label: string;
  overall_dq_score: number;
  recon_match_pct: number;
  contracts: DataContractSpec[];
  schema_diff: SchemaDiffSummary;
  sources: DataSourceInfo[];
  schemas: TableSchemaInfo[];
  dq_rules: DqRuleResult[];
  lineage_nodes: LineageNode[];
  lineage_edges: LineageEdge[];
  sample_record_ids: string[];
  processing_history: Array<{
    run_id: string;
    scenario: string;
    finished_at: string;
    bronze_rows: number;
    silver_rows: number;
    quarantined_rows: number;
    duplicates_removed: number;
    recon_match_pct: number;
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
  fault_summary: string;
  status: 'succeeded' | 'succeeded_with_warnings' | 'failed';
  duration_ms: number;
  bronze_rows: number;
  erp_rows: number;
  silver_rows: number;
  gold_rows: number;
  quarantined_rows: number;
  duplicates_removed: number;
  late_rows: number;
  orphan_rows: number;
  recon_match_pct: number;
  dq_score: number;
  root_causes_detected: string[];
  stages: PipelineStageExecution[];
  transformations_applied: string[];
  errors: string[];
}

export interface ApprovalQueueItem {
  violation_id: string;
  record_id: string;
  contract_id: string;
  rule_id: string;
  severity: 'critical' | 'warning' | 'info';
  root_cause_category: string;
  line_id: string;
  plant_id: string;
  details: string;
  raw_evidence: string;
  affected_records: number;
  status: 'pending_approval' | 'dry_run_validated' | 'approved_quarantine' | 'approved_replay' | 'deferred';
  last_action_by: string | null;
  last_action_note: string | null;
  updated_at: string;
}

export interface AuditEvent {
  audit_id: string;
  timestamp: string;
  actor: string;
  action_type: string;
  target_id: string;
  outcome: string;
  details: string;
}

export interface EngineeringWorkspaceResponse {
  is_synthetic: boolean;
  dataset_label: string;
  active_pipeline_name: string;
  last_scenario: string;
  total_runs: number;
  success_rate_pct: number;
  avg_duration_ms: number;
  total_records_processed: number;
  runs: PipelineRunRecord[];
  approvals: ApprovalQueueItem[];
  audit_trail: AuditEvent[];
  quarantined_samples: Array<{
    record_id: string;
    line_id: string;
    work_order_id: string;
    temperature_c: string;
    units_produced: string;
    reason: string;
  }>;
  volume_trend: Array<{
    run_id: string;
    bronze_rows: number;
    silver_rows: number;
    quarantined_rows: number;
    duplicates_removed: number;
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

export interface MlValidationSummary {
  model_name: string;
  z_threshold: number;
  weights: Record<string, number>;
  precision: number;
  recall: number;
  f1_score: number;
  accuracy: number;
  tp: number;
  fp: number;
  tn: number;
  fn: number;
  total_evaluated: number;
  top_risk_record_id: string;
  top_risk_line_id: string;
  top_risk_score: number;
  top_risk_feature: string;
}

export interface FeatureAttribution {
  component: string;
  contribution_pts: number;
  max_pts: number;
  detail: string;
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
  ml_validation: MlValidationSummary;
  top_feature_attributions: FeatureAttribution[];
  executive_summary: AiAnalysisResponse;
  root_cause_analysis: AiAnalysisResponse;
  anomaly_explanation: AiAnalysisResponse;
  action_plan: AiAnalysisResponse;
}

export interface AnalyticsRecord {
  record_id: string;
  event_date: string;
  plant_id: string;
  line_id: string;
  work_order_id: string;
  units_produced: number;
  defect_units: number;
  defect_rate_pct: number;
  temperature_c: number;
  vibration_mm_s: number;
  oee_pct: number;
  freshness_lag_min: number;
  risk_score: number;
  order_value_usd: number;
  is_anomaly: boolean;
  status: string;
}

export interface AnalyticsStudioResponse {
  is_synthetic: boolean;
  dataset_label: string;
  available_plants: string[];
  available_lines: string[];
  total_matching_rows: number;
  summary_stats: {
    total_units: number;
    avg_oee: number;
    avg_defect_pct: number;
    avg_risk: number;
    value_at_risk: number;
  };
  time_series: TrendPoint[];
  line_comparison: Array<{
    line_id: string;
    units_produced: number;
    oee_pct: number;
    defect_rate_pct: number;
    avg_risk_score: number;
    value_at_risk_usd: number;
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
  databricks_catalog: string;
  databricks_warehouse: string;
  databricks_ai_model: string;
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
    url?: string | null;
  }>;
}
