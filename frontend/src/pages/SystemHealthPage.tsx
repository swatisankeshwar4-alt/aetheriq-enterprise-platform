import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CheckCircle2, Clock, CloudCog, Gauge, HeartPulse, ServerCrash, Timer } from 'lucide-react';
import type { SystemHealthResponse } from '../types/api';
import { GlassCard } from '../components/ui/GlassCard';
import { StatusBadge } from '../components/ui/StatusBadge';
import {
  CHART_COLORS,
  LIGHT_AXIS_TICK,
  LIGHT_GRID_STROKE,
  LIGHT_TOOLTIP_STYLE,
} from '../components/ui/ChartTooltip';

export function SystemHealthPage({ data }: { data: SystemHealthResponse }) {
  const readyCount = data.databricks_readiness.filter((i) => i.status === 'ready').length;
  const totalChecks = data.databricks_readiness.length;

  return (
    <div className="space-y-6">
      {/* 4 Color-Accented Health Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <GlassCard className="p-4 border-t-4 border-t-emerald-500">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Overall Platform Health</span>
            <HeartPulse className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="font-display text-xl font-bold text-slate-900 uppercase mt-2">
            {data.overall_status}
          </p>
        </GlassCard>

        <GlassCard className="p-4 border-t-4 border-t-blue-500">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Mean API Latency</span>
            <Gauge className="h-4 w-4 text-blue-600" />
          </div>
          <p className="font-display text-2xl font-bold text-slate-900 mt-2">
            {data.avg_api_latency_ms} ms
          </p>
        </GlassCard>

        <GlassCard className="p-4 border-t-4 border-t-teal-500">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Data Freshness</span>
            <Timer className="h-4 w-4 text-teal-600" />
          </div>
          <p className="font-display text-2xl font-bold text-teal-700 mt-2">
            {data.data_freshness_minutes} min
          </p>
        </GlassCard>

        <GlassCard className="p-4 border-t-4 border-t-violet-500">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Pipeline Uptime</span>
            <Clock className="h-4 w-4 text-violet-600" />
          </div>
          <p className="font-display text-2xl font-bold text-slate-900 mt-2">
            {Math.round(data.uptime_seconds)}s
          </p>
        </GlassCard>
      </div>

      {/* Component Health + DQ Trend */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-6 p-5 space-y-3">
          <h3 className="font-display text-base font-bold text-slate-900">
            Subsystem Health Matrix
          </h3>
          <div className="space-y-2.5">
            {data.components.map((c) => (
              <div
                key={c.name}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span
                    className={`h-2.5 w-2.5 rounded-full shrink-0 ${
                      c.status === 'healthy'
                        ? 'bg-emerald-500'
                        : c.status === 'degraded'
                        ? 'bg-amber-500'
                        : 'bg-slate-400'
                    }`}
                  />
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-900">{c.name}</p>
                    <p className="text-xs text-slate-500 truncate">{c.detail}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <span className="font-mono text-xs text-slate-600">{c.latency_ms} ms</span>
                  <StatusBadge
                    tone={
                      c.status === 'healthy'
                        ? 'healthy'
                        : c.status === 'degraded'
                        ? 'warning'
                        : 'info'
                    }
                  >
                    {c.status}
                  </StatusBadge>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="xl:col-span-6 p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-1">
            Data Quality Score Across Runs
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Monitors validation stability over successive pipeline executions
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.dq_trend}>
                <defs>
                  <linearGradient id="dqLightGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={CHART_COLORS.emerald} stopOpacity={0.28} />
                    <stop offset="95%" stopColor={CHART_COLORS.emerald} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                <XAxis dataKey="run" tick={LIGHT_AXIS_TICK} />
                <YAxis domain={[90, 100]} tick={LIGHT_AXIS_TICK} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Area
                  type="monotone"
                  dataKey="dq_score"
                  name="DQ Score (%)"
                  stroke={CHART_COLORS.emerald}
                  fill="url(#dqLightGrad)"
                  strokeWidth={2.2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Databricks Workspace Readiness + Error Log */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-6 p-5 space-y-3">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <div className="flex items-center gap-2">
              <CloudCog className="h-4.5 w-4.5 text-blue-600" />
              <h3 className="font-display text-base font-bold text-slate-900">
                Databricks Workspace Readiness (9-Step Preflight)
              </h3>
            </div>
            <StatusBadge tone="info">
              {readyCount}/{totalChecks} Configured
            </StatusBadge>
          </div>

          <div className="h-1.5 w-full rounded-full bg-slate-100 overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-blue-600 to-teal-500"
              style={{ width: `${Math.max(8, (readyCount / Math.max(totalChecks, 1)) * 100)}%` }}
            />
          </div>

          <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
            {data.databricks_readiness.map((item) => (
              <div
                key={item.step}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-200/80 bg-white px-3.5 py-2.5 text-xs"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  {item.status === 'ready' ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                  ) : (
                    <Clock className="h-4 w-4 text-slate-400 shrink-0" />
                  )}
                  <div className="min-w-0">
                    <p className="font-semibold text-slate-900">
                      {item.step}. {item.name}
                    </p>
                    <p className="text-slate-500 truncate">{item.detail}</p>
                  </div>
                </div>
                <StatusBadge tone={item.status === 'ready' ? 'healthy' : 'info'}>
                  {item.status.replace('_', ' ')}
                </StatusBadge>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="xl:col-span-6 p-5 space-y-3">
          <div className="flex items-center gap-2">
            <ServerCrash className="h-4.5 w-4.5 text-amber-600" />
            <h3 className="font-display text-base font-bold text-slate-900">
              Pipeline Event & Error Tracker
            </h3>
          </div>
          <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {data.error_logs.map((log) => {
              const stripe =
                log.severity === 'error'
                  ? 'border-l-rose-500 bg-rose-50/40'
                  : log.severity === 'warning'
                  ? 'border-l-amber-500 bg-amber-50/40'
                  : 'border-l-blue-500 bg-blue-50/35';
              return (
                <div
                  key={log.id}
                  className={`rounded-xl border border-slate-200/80 border-l-4 p-3 text-xs ${stripe}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-bold text-slate-800">{log.layer}</span>
                    <StatusBadge
                      tone={
                        log.severity === 'error'
                          ? 'critical'
                          : log.severity === 'warning'
                          ? 'warning'
                          : 'info'
                      }
                    >
                      {log.severity}
                    </StatusBadge>
                  </div>
                  <p className="text-slate-700 mt-1">{log.message}</p>
                  <p className="text-[11px] font-medium text-blue-700 mt-1">
                    Hint: {log.resolution_hint}
                  </p>
                </div>
              );
            })}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
