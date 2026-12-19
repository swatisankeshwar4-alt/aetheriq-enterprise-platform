import type {
  AiAnalysisResponse,
  AiBriefResponse,
  AnalyticsStudioResponse,
  ApprovalQueueItem,
  ArchitectureResponse,
  AuditEvent,
  DataIntelligenceResponse,
  EngineeringWorkspaceResponse,
  ExecutiveOverviewResponse,
  PipelineRunRecord,
  PlatformMeta,
  RecordTraceResponse,
  ScenarioType,
  SystemHealthResponse,
} from '../types/api';

const BASE = '/api/v1';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export const apiClient = {
  getMeta: () => request<PlatformMeta>('/meta'),
  getOverview: () => request<ExecutiveOverviewResponse>('/overview'),
  getArchitecture: () => request<ArchitectureResponse>('/architecture'),
  getDataIntelligence: () => request<DataIntelligenceResponse>('/data-intelligence'),
  traceRecord: (recordId: string) =>
    request<RecordTraceResponse>(`/trace/${encodeURIComponent(recordId)}`),
  getEngineering: () => request<EngineeringWorkspaceResponse>('/engineering'),
  runPipeline: (scenario: ScenarioType = 'happy_path') =>
    request<PipelineRunRecord>('/engineering/run', {
      method: 'POST',
      body: JSON.stringify({ scenario }),
    }),
  submitApprovalAction: (
    violationId: string,
    action:
      | 'dry_run_test'
      | 'approve_quarantine_notify'
      | 'approve_safe_replay'
      | 'defer_investigation',
    reviewer = 'Swati Konnuri (Data Lead)',
    note = ''
  ) =>
    request<{ approval: ApprovalQueueItem; audit_event: AuditEvent }>(
      `/approvals/${encodeURIComponent(violationId)}/action`,
      {
        method: 'POST',
        body: JSON.stringify({ action, reviewer, note }),
      }
    ),
  getAiBrief: () => request<AiBriefResponse>('/ai/brief'),
  queryAi: (
    question: string,
    analysis_type:
      | 'copilot_qa'
      | 'executive_summary'
      | 'root_cause'
      | 'anomaly_explanation'
      | 'action_plan'
      | 'business_impact' = 'copilot_qa'
  ) =>
    request<AiAnalysisResponse>('/ai/query', {
      method: 'POST',
      body: JSON.stringify({ question, analysis_type }),
    }),
  getAnalytics: (params: {
    plant?: string;
    line?: string;
    status?: string;
    days?: number;
    search?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params.plant && params.plant !== 'ALL') qs.set('plant', params.plant);
    if (params.line && params.line !== 'ALL') qs.set('line', params.line);
    if (params.status && params.status !== 'ALL') qs.set('status', params.status);
    if (params.days) qs.set('days', String(params.days));
    if (params.search?.trim()) qs.set('search', params.search.trim());
    return request<AnalyticsStudioResponse>(`/analytics?${qs.toString()}`);
  },
  getAnalyticsExportUrl: (
    format: 'csv' | 'json',
    params: {
      plant?: string;
      line?: string;
      status?: string;
      days?: number;
      search?: string;
    }
  ) => {
    const qs = new URLSearchParams({ format });
    if (params.plant && params.plant !== 'ALL') qs.set('plant', params.plant);
    if (params.line && params.line !== 'ALL') qs.set('line', params.line);
    if (params.status && params.status !== 'ALL') qs.set('status', params.status);
    if (params.days) qs.set('days', String(params.days));
    if (params.search?.trim()) qs.set('search', params.search.trim());
    return `${BASE}/analytics/export?${qs.toString()}`;
  },
  evidenceExportUrl: () => `${BASE}/evidence/export`,
  getSystemHealth: () => request<SystemHealthResponse>('/health'),
};
