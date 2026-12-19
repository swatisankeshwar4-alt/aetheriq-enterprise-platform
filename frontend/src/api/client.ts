import type {
  AiAnalysisResponse,
  AiBriefResponse,
  AnalyticsStudioResponse,
  ArchitectureResponse,
  DataIntelligenceResponse,
  EngineeringWorkspaceResponse,
  ExecutiveOverviewResponse,
  PipelineRunRecord,
  PlatformMeta,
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
  getEngineering: () => request<EngineeringWorkspaceResponse>('/engineering'),
  runPipeline: (scenario: 'standard' | 'high_volume' | 'inject_anomaly' = 'standard') =>
    request<PipelineRunRecord>('/engineering/run', {
      method: 'POST',
      body: JSON.stringify({ scenario }),
    }),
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
    workstream?: string;
    region?: string;
    status?: string;
    days?: number;
    search?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params.workstream && params.workstream !== 'ALL') qs.set('workstream', params.workstream);
    if (params.region && params.region !== 'ALL') qs.set('region', params.region);
    if (params.status && params.status !== 'ALL') qs.set('status', params.status);
    if (params.days) qs.set('days', String(params.days));
    if (params.search?.trim()) qs.set('search', params.search.trim());
    return request<AnalyticsStudioResponse>(`/analytics?${qs.toString()}`);
  },
  getAnalyticsExportUrl: (
    format: 'csv' | 'json',
    params: {
      workstream?: string;
      region?: string;
      status?: string;
      days?: number;
      search?: string;
    }
  ) => {
    const qs = new URLSearchParams({ format });
    if (params.workstream && params.workstream !== 'ALL') qs.set('workstream', params.workstream);
    if (params.region && params.region !== 'ALL') qs.set('region', params.region);
    if (params.status && params.status !== 'ALL') qs.set('status', params.status);
    if (params.days) qs.set('days', String(params.days));
    if (params.search?.trim()) qs.set('search', params.search.trim());
    return `${BASE}/analytics/export?${qs.toString()}`;
  },
  getSystemHealth: () => request<SystemHealthResponse>('/health'),
};
