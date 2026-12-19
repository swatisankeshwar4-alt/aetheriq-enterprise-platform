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
import { CheckCircle2, Play, ShieldAlert, Workflow } from 'lucide-react';
import type { EngineeringWorkspaceResponse } from '../types/api';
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
  onTriggerRun: (scenario: 'standard' | 'high_volume' | 'inject_anomaly') => Promise<void>;
  isRunning: boolean;
}

export function EngineeringPage({
  data,
  onTriggerRun,
  isRunning,
}: EngineeringPageProps) {
  const [scenario, setScenario] = useState<'standard' | 'high_volume' | 'inject_anomaly'>('standard');

  return (
    <div className="space-y-6">
      {/* Control Header */}
      <GlassCard className="p-5 flex flex-wrap items-center justify-between gap-4 bg-gradient-to-r from-white via-blue-50/40 to-indigo-50/40">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 border border-blue-200 text-blue-600">
            <Workflow className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-display text-base font-bold text-slate-900">
              Pipeline: <span className="font-mono text-blue-700">{data.active_pipeline_name}</span>
            </h2>
            <p className="text-xs text-slate-600">
              {data.total_runs} runs executed • {data.success_rate_pct}% success • {data.avg_duration_ms} ms avg duration
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {/* Scenario Segmented Pills */}
          <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100/80 p-1">
            {(
              [
                { id: 'standard', label: 'Standard' },
                { id: 'high_volume', label: 'High Volume +35%' },
                { id: 'inject_anomaly', label: 'Inject Anomaly' },
              ] as const
            ).map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setScenario(opt.id)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
                  scenario === opt.id
                    ? 'bg-white text-blue-700 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={() => onTriggerRun(scenario)}
            disabled={isRunning}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white shadow-glowBlue hover:brightness-110 disabled:opacity-60 transition-all"
          >
            <Play className={`h-3.5 w-3.5 ${isRunning ? 'animate-spin' : ''}`} />
            {isRunning ? 'Executing Medallion Run...' : 'Trigger Pipeline Run'}
          </button>
        </div>
      </GlassCard>

      {/* Pipeline Volume Chart + Quarantine Inspector */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-7 p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-1">
            Bronze vs Silver Row Throughput Across Runs
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Shows real deduplication & quarantine deltas per pipeline execution
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.volume_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                <XAxis dataKey="run_id" tick={LIGHT_AXIS_TICK} />
                <YAxis tick={LIGHT_AXIS_TICK} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar
                  dataKey="bronze_rows"
                  name="Bronze In"
                  fill={CHART_COLORS.blue}
                  radius={[6, 6, 0, 0]}
                />
                <Bar
                  dataKey="silver_rows"
                  name="Silver Cleansed"
                  fill={CHART_COLORS.teal}
                  radius={[6, 6, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard className="xl:col-span-5 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-base font-bold text-slate-900">
              Bronze Quarantine Inspector
            </h3>
            <StatusBadge tone="warning">{data.quarantined_samples.length} isolated</StatusBadge>
          </div>
          <p className="text-xs text-slate-500">
            Malformed rows blocked from polluting Silver & Gold KPI tables
          </p>
          <div className="space-y-2.5 max-h-56 overflow-y-auto pr-1">
            {data.quarantined_samples.map((q) => (
              <div
                key={q.event_id}
                className="rounded-xl border border-amber-200 border-l-4 border-l-amber-500 bg-amber-50/60 p-3 text-xs"
              >
                <div className="flex items-center justify-between font-mono">
                  <span className="font-bold text-amber-900">{q.event_id}</span>
                  <span className="text-slate-600">{q.workstream}</span>
                </div>
                <p className="text-slate-800 mt-1 font-medium">{q.reason}</p>
                <p className="font-mono text-[11px] text-slate-500 mt-1">
                  vol={q.records_processed} | lat={q.avg_latency_ms}ms | cost=${q.cost_usd}
                </p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Vertical Timeline Run History */}
      <GlassCard className="p-5 space-y-4">
        <h3 className="font-display text-base font-bold text-slate-900">
          Pipeline Execution Timeline (Click Run to Inspect Transformations)
        </h3>
        <div className="relative space-y-3 pl-5 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-200">
          {data.runs.map((run, idx) => (
            <div key={run.run_id} className="relative">
              <span
                className={`absolute -left-[17px] top-4 h-3 w-3 rounded-full border-2 border-white shadow-sm ${
                  run.status === 'succeeded'
                    ? 'bg-emerald-500'
                    : run.status === 'succeeded_with_warnings'
                    ? 'bg-amber-500'
                    : 'bg-rose-500'
                }`}
              />
              <ExpandablePanel
                defaultOpen={idx === 0}
                title={<span className="font-mono text-xs sm:text-sm">{run.run_id}</span>}
                subtitle={`Trigger: ${run.trigger_type} • Scenario: ${run.scenario} • Duration: ${run.duration_ms} ms • Bronze ${run.bronze_rows} -> Silver ${run.silver_rows} -> Gold ${run.gold_rows}`}
                badge={
                  <div className="flex items-center gap-1.5">
                    <StatusBadge
                      tone={
                        run.status === 'succeeded'
                          ? 'healthy'
                          : run.status === 'succeeded_with_warnings'
                          ? 'warning'
                          : 'critical'
                      }
                    >
                      {run.status}
                    </StatusBadge>
                    <StatusBadge tone="info">DQ {run.dq_score}%</StatusBadge>
                  </div>
                }
              >
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <div>
                    <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                      Stage-by-Stage Execution
                    </p>
                    <div className="space-y-1.5">
                      {run.stages.map((st) => (
                        <div
                          key={st.stage_id}
                          className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs"
                        >
                          <div className="flex items-center gap-2">
                            {st.status === 'healthy' ? (
                              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                            ) : (
                              <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                            )}
                            <span className="font-semibold text-slate-800">{st.stage_name}</span>
                          </div>
                          <span className="font-mono text-slate-600">
                            {st.records_in} → {st.records_out} ({st.duration_ms} ms)
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                      Applied Transformations & Quarantine Summary
                    </p>
                    <ul className="space-y-1.5 text-xs text-slate-700">
                      {run.transformations_applied.map((t, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-blue-600 shrink-0" />
                          <span>{t}</span>
                        </li>
                      ))}
                    </ul>
                    {run.errors.length > 0 && (
                      <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900">
                        {run.errors.join(' ')}
                      </div>
                    )}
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
