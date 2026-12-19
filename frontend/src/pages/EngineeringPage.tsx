import { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  CheckCircle2,
  ClipboardCheck,
  Download,
  Play,
  ShieldAlert,
  ShieldCheck,
  Workflow,
} from 'lucide-react';
import type { EngineeringWorkspaceResponse, ScenarioType } from '../types/api';
import { apiClient } from '../api/client';
import { GlassCard } from '../components/ui/GlassCard';
import { StatusBadge } from '../components/ui/StatusBadge';
import { ExpandablePanel } from '../components/ui/ExpandablePanel';
import {
  CHART_COLORS,
  LIGHT_AXIS_TICK,
  LIGHT_GRID_STROKE,
  LIGHT_TOOLTIP_STYLE,
} from '../components/ui/ChartTooltip';

interface EngineeringPageProps {
  data: EngineeringWorkspaceResponse;
  onTriggerRun: (scenario: ScenarioType) => Promise<void>;
  onApprovalUpdated: () => void;
  isRunning: boolean;
}

const SCENARIOS: Array<{ id: ScenarioType; label: string; desc: string }> = [
  { id: 'happy_path', label: 'Happy Path', desc: 'Clean baseline MES + ERP' },
  { id: 'schema_drift', label: 'Schema Drift', desc: 'Renamed temp_celsius + extra col' },
  { id: 'duplicate_batch', label: 'Duplicate Batch', desc: '36 replayed retry rows' },
  { id: 'malformed_values', label: 'Malformed Values', desc: 'Negative units / 999.9°C / null WO' },
  { id: 'late_arrival_and_orphan', label: 'Late & Orphan', desc: '>95m lag + missing ERP orders' },
];

export function EngineeringPage({
  data,
  onTriggerRun,
  onApprovalUpdated,
  isRunning,
}: EngineeringPageProps) {
  const [scenario, setScenario] = useState<ScenarioType>('schema_drift');
  const [busyViolation, setBusyViolation] = useState<string | null>(null);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  const handleAction = async (
    violationId: string,
    action:
      | 'dry_run_test'
      | 'approve_quarantine_notify'
      | 'approve_safe_replay'
      | 'defer_investigation'
  ) => {
    setBusyViolation(violationId);
    setToastMsg(null);
    try {
      const res = await apiClient.submitApprovalAction(violationId, action);
      setToastMsg(`Audit ${res.audit_event.audit_id}: ${res.approval.status.replace(/_/g, ' ')}`);
      onApprovalUpdated();
    } finally {
      setBusyViolation(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* 5-Scenario Controlled Fault Injection Lab */}
      <GlassCard className="p-5 space-y-4 bg-gradient-to-r from-white via-blue-50/35 to-orange-50/30">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 border border-blue-200 text-blue-600">
              <Workflow className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-display text-base font-bold text-slate-900">
                Controlled Fault Injection Lab:{' '}
                <span className="font-mono text-blue-700">{data.active_pipeline_name}</span>
              </h2>
              <p className="text-xs text-slate-600">
                {data.total_runs} runs • {data.success_rate_pct}% success • {data.avg_duration_ms} ms avg • Active: <span className="font-mono font-semibold">{data.last_scenario}</span>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              href={apiClient.evidenceExportUrl()}
              download="de075_contractpulse_evidence.json"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-semibold text-slate-700 hover:border-blue-300 hover:text-blue-700 transition-colors"
            >
              <Download className="h-3.5 w-3.5" />
              Export Evidence JSON
            </a>
            <button
              type="button"
              onClick={() => onTriggerRun(scenario)}
              disabled={isRunning}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-5 py-2.5 text-xs font-semibold text-white shadow-glowBlue hover:brightness-110 disabled:opacity-60 transition-all"
            >
              <Play className={`h-3.5 w-3.5 ${isRunning ? 'animate-spin' : ''}`} />
              {isRunning ? 'Executing Pipeline...' : `Run "${scenario}"`}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
          {SCENARIOS.map((sc) => {
            const active = scenario === sc.id;
            return (
              <button
                key={sc.id}
                type="button"
                onClick={() => setScenario(sc.id)}
                className={`text-left rounded-xl border p-3 transition-all ${
                  active
                    ? 'border-blue-500 bg-blue-50/70 shadow-sm ring-1 ring-blue-400/40'
                    : 'border-slate-200 bg-white hover:border-blue-300'
                }`}
              >
                <p className={`text-xs font-bold ${active ? 'text-blue-800' : 'text-slate-900'}`}>
                  {sc.label}
                </p>
                <p className="text-[11px] text-slate-500 mt-0.5">{sc.desc}</p>
              </button>
            );
          })}
        </div>
      </GlassCard>

      {toastMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          <span>{toastMsg}</span>
        </div>
      )}

      {/* Controlled Safe-Action Approval Queue */}
      <GlassCard className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-orange-50 border border-orange-200 text-orange-600">
              <ClipboardCheck className="h-4 w-4" />
            </span>
            <div>
              <h3 className="font-display text-base font-bold text-slate-900">
                Controlled Safe-Action Approval Queue
              </h3>
              <p className="text-xs text-slate-500">
                Automated destructive changes are prohibited — approve dry-run test, quarantine alert, or safe replay with full audit trail.
              </p>
            </div>
          </div>
          <StatusBadge tone={data.approvals.length > 0 ? 'warning' : 'healthy'}>
            {data.approvals.filter((a) => a.status === 'pending_approval').length} pending / {data.approvals.length} total
          </StatusBadge>
        </div>

        {data.approvals.length === 0 ? (
          <div className="rounded-xl border border-dashed border-emerald-200 bg-emerald-50/40 p-6 text-center text-xs text-emerald-800">
            Zero contract violations require approval on the current clean run. Trigger a fault scenario above (e.g. <strong>Schema Drift</strong> or <strong>Malformed Values</strong>) to test the approval workflow.
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {data.approvals.map((item) => (
              <div
                key={item.violation_id}
                className={`rounded-xl border border-l-4 p-4 bg-white shadow-sm space-y-3 ${
                  item.severity === 'critical'
                    ? 'border-slate-200 border-l-rose-500'
                    : 'border-slate-200 border-l-amber-500'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-xs font-bold text-slate-900">
                      {item.violation_id}
                    </span>
                    <StatusBadge tone={item.severity === 'critical' ? 'critical' : 'warning'}>
                      {item.root_cause_category}
                    </StatusBadge>
                    <StatusBadge tone="info">{item.status.replace(/_/g, ' ')}</StatusBadge>
                  </div>
                  <span className="font-mono text-[11px] text-slate-500">
                    {item.affected_records} row(s)
                  </span>
                </div>

                <p className="text-xs text-slate-700 leading-relaxed">{item.details}</p>

                <pre className="text-[10px] font-mono bg-slate-50 border border-slate-200 text-slate-700 p-2 rounded-lg overflow-x-auto max-h-20">
                  {item.raw_evidence}
                </pre>

                {item.last_action_by && (
                  <p className="text-[11px] text-emerald-700 font-medium flex items-center gap-1.5">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Last action by {item.last_action_by}: {item.last_action_note}
                  </p>
                )}

                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    type="button"
                    disabled={busyViolation === item.violation_id}
                    onClick={() => void handleAction(item.violation_id, 'dry_run_test')}
                    className="rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-[11px] font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                  >
                    Dry-Run Test Mode
                  </button>
                  <button
                    type="button"
                    disabled={busyViolation === item.violation_id}
                    onClick={() => void handleAction(item.violation_id, 'approve_quarantine_notify')}
                    className="rounded-lg bg-emerald-600 px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                  >
                    Approve Quarantine & Alert
                  </button>
                  <button
                    type="button"
                    disabled={busyViolation === item.violation_id}
                    onClick={() => void handleAction(item.violation_id, 'approve_safe_replay')}
                    className="rounded-lg border border-violet-200 bg-violet-50 px-2.5 py-1.5 text-[11px] font-semibold text-violet-700 hover:bg-violet-100 disabled:opacity-50"
                  >
                    Safe Replay (Idempotent)
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </GlassCard>

      {/* Throughput Chart + Immutable Audit Trail */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-7 p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-1">
            Bronze vs Silver Row Throughput & Quarantine Deltas
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Proves idempotency and zero silent data loss across runs
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.volume_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                <XAxis dataKey="run_id" tick={LIGHT_AXIS_TICK} />
                <YAxis tick={LIGHT_AXIS_TICK} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="bronze_rows" name="Bronze In" fill={CHART_COLORS.blue} radius={[6, 6, 0, 0]} />
                <Bar dataKey="silver_rows" name="Silver Valid" fill={CHART_COLORS.teal} radius={[6, 6, 0, 0]} />
                <Bar dataKey="duplicates_removed" name="Dup Removed" fill={CHART_COLORS.orange} radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard className="xl:col-span-5 p-5 space-y-3">
          <h3 className="font-display text-base font-bold text-slate-900">
            Immutable Governance Audit Log
          </h3>
          <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
            {data.audit_trail.slice(0, 12).map((ev) => (
              <div
                key={ev.audit_id}
                className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-2.5 text-xs"
              >
                <div className="flex items-center justify-between font-mono text-[10px]">
                  <span className="font-bold text-blue-700">{ev.action_type}</span>
                  <span className="text-slate-500">{ev.actor}</span>
                </div>
                <p className="text-slate-700 mt-1">{ev.details}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Vertical Timeline Run History */}
      <GlassCard className="p-5 space-y-4">
        <h3 className="font-display text-base font-bold text-slate-900">
          Pipeline Execution Timeline
        </h3>
        <div className="relative space-y-3 pl-5 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-200">
          {data.runs.map((run, idx) => (
            <div key={run.run_id} className="relative">
              <span
                className={`absolute -left-[17px] top-4 h-3 w-3 rounded-full border-2 border-white shadow-sm ${
                  run.status === 'succeeded' ? 'bg-emerald-500' : 'bg-amber-500'
                }`}
              />
              <ExpandablePanel
                defaultOpen={idx === 0}
                title={<span className="font-mono text-xs sm:text-sm">{run.run_id}</span>}
                subtitle={`${run.scenario} • ${run.duration_ms} ms • JSON ${run.bronze_rows} + CSV ${run.erp_rows} → Silver ${run.silver_rows} • Dedup -${run.duplicates_removed} • Quarantined ${run.quarantined_rows} • Recon ${run.recon_match_pct}%`}
                badge={
                  <div className="flex items-center gap-1.5">
                    <StatusBadge tone={run.status === 'succeeded' ? 'healthy' : 'warning'}>
                      {run.status}
                    </StatusBadge>
                    <StatusBadge tone="info">Trust {run.dq_score}%</StatusBadge>
                  </div>
                }
              >
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    {run.stages.map((st) => (
                      <div key={st.stage_id} className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs">
                        <div className="flex items-center gap-2">
                          {st.status === 'healthy' ? (
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                          ) : (
                            <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                          )}
                          <span className="font-semibold text-slate-800">{st.stage_name}</span>
                        </div>
                        <span className="font-mono text-slate-600">{st.records_in} → {st.records_out} ({st.duration_ms}ms)</span>
                      </div>
                    ))}
                  </div>
                  <div className="space-y-2 text-xs text-slate-700">
                    <p className="font-semibold text-slate-900">{run.fault_summary}</p>
                    <ul className="space-y-1">
                      {run.transformations_applied.map((t, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-blue-600 shrink-0" />
                          <span>{t}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </ExpandablePanel>
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
