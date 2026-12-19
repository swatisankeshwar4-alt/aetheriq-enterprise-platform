import { useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BrainCircuit,
  CheckCircle2,
  Coins,
  Gauge,
  Info,
  Layers,
  Minus,
  ShieldCheck,
} from 'lucide-react';
import type { ExecutiveOverviewResponse } from '../types/api';
import { AnimatedCounter } from '../components/ui/AnimatedCounter';
import { GlassCard } from '../components/ui/GlassCard';
import { StatusBadge } from '../components/ui/StatusBadge';
import {
  CHART_COLORS,
  LIGHT_AXIS_TICK,
  LIGHT_GRID_STROKE,
  LIGHT_TOOLTIP_STYLE,
} from '../components/ui/ChartTooltip';
import type { NavSectionId } from '../components/layout/Sidebar';

interface ExecutiveOverviewPageProps {
  data: ExecutiveOverviewResponse;
  onNavigate: (section: NavSectionId) => void;
}

const KPI_ACCENTS = [
  {
    icon: Layers,
    iconBox: 'bg-blue-50 text-blue-600 border-blue-200',
    stroke: CHART_COLORS.blue,
    fill: 'rgba(37, 99, 235, 0.16)',
    topAccent: 'from-blue-500 to-cyan-500',
  },
  {
    icon: CheckCircle2,
    iconBox: 'bg-emerald-50 text-emerald-600 border-emerald-200',
    stroke: CHART_COLORS.emerald,
    fill: 'rgba(16, 185, 129, 0.16)',
    topAccent: 'from-emerald-500 to-teal-500',
  },
  {
    icon: Gauge,
    iconBox: 'bg-cyan-50 text-cyan-700 border-cyan-200',
    stroke: CHART_COLORS.cyan,
    fill: 'rgba(8, 145, 178, 0.16)',
    topAccent: 'from-cyan-500 to-blue-500',
  },
  {
    icon: ShieldCheck,
    iconBox: 'bg-violet-50 text-violet-600 border-violet-200',
    stroke: CHART_COLORS.violet,
    fill: 'rgba(124, 58, 237, 0.16)',
    topAccent: 'from-violet-500 to-indigo-500',
  },
  {
    icon: Coins,
    iconBox: 'bg-orange-50 text-orange-600 border-orange-200',
    stroke: CHART_COLORS.orange,
    fill: 'rgba(249, 115, 22, 0.16)',
    topAccent: 'from-orange-500 to-amber-500',
  },
  {
    icon: Activity,
    iconBox: 'bg-rose-50 text-rose-600 border-rose-200',
    stroke: CHART_COLORS.rose,
    fill: 'rgba(225, 29, 72, 0.16)',
    topAccent: 'from-rose-500 to-orange-500',
  },
];

export function ExecutiveOverviewPage({ data, onNavigate }: ExecutiveOverviewPageProps) {
  const [alertFilter, setAlertFilter] = useState<'all' | 'critical' | 'warning' | 'info'>('all');

  const filteredAlerts =
    alertFilter === 'all'
      ? data.alerts
      : data.alerts.filter((a) => a.severity === alertFilter);

  return (
    <div className="space-y-6">
      {/* Luminous Solution Status Hero Banner */}
      <div className="rounded-2xl border border-blue-200/80 bg-gradient-to-r from-white via-blue-50/70 to-indigo-50/70 p-4 lg:p-5 shadow-card flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div
            className={`flex h-11 w-11 items-center justify-center rounded-xl border shadow-sm ${
              data.solution_status === 'healthy'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-600'
                : 'bg-amber-50 border-amber-200 text-amber-600'
            }`}
          >
            {data.solution_status === 'healthy' ? (
              <CheckCircle2 className="h-5 w-5" />
            ) : (
              <AlertTriangle className="h-5 w-5" />
            )}
          </div>
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h2 className="font-display text-sm sm:text-base font-bold text-slate-900">
                Operational Solution Status:{' '}
                <span className="uppercase">{data.solution_status.replace('_', ' ')}</span>
              </h2>
              <StatusBadge tone={data.solution_status === 'healthy' ? 'healthy' : 'warning'}>
                {data.alerts.length} Active Signals
              </StatusBadge>
            </div>
            <p className="text-xs text-slate-600 mt-0.5">
              Aggregated from validated Silver & Gold Parquet layers • {data.dataset_label}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onNavigate('ai-center')}
            className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:brightness-110 transition-all"
          >
            <BrainCircuit className="h-3.5 w-3.5" />
            Ask AI Root Cause
          </button>
          <button
            type="button"
            onClick={() => onNavigate('architecture')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:border-blue-300 hover:text-blue-700 transition-colors"
          >
            Inspect Pipeline
          </button>
        </div>
      </div>

      {/* 6 Gradient-Accented KPI Cards with Live Sparklines */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6 gap-4">
        {data.kpis.map((kpi, idx) => {
          const accent = KPI_ACCENTS[idx % KPI_ACCENTS.length];
          const Icon = accent.icon;
          const isGoodDelta =
            kpi.trend_direction === 'flat'
              ? true
              : kpi.is_positive_good
              ? kpi.delta_pct >= 0
              : kpi.delta_pct <= 0;
          const sparkData = (kpi.sparkline.length ? kpi.sparkline : [kpi.value]).map((val, i) => ({
            i,
            val,
          }));

          return (
            <GlassCard
              key={kpi.id}
              hover
              delay={idx * 0.04}
              className="relative overflow-hidden p-4 flex flex-col justify-between"
            >
              <div className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${accent.topAccent}`} />

              <div className="flex items-start justify-between gap-2 pt-0.5">
                <div className="flex items-center gap-2 min-w-0">
                  <span
                    className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border ${accent.iconBox}`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                  </span>
                  <span className="text-xs font-semibold text-slate-600 truncate">
                    {kpi.label}
                  </span>
                </div>
                <StatusBadge tone={kpi.status}>{kpi.status}</StatusBadge>
              </div>

              <div className="mt-3 flex items-end justify-between gap-2">
                <p className="font-display text-2xl font-bold text-slate-900 tracking-tight">
                  <AnimatedCounter
                    value={kpi.value}
                    formatter={(v) => {
                      if (kpi.unit === '%') return `${v.toFixed(2)}%`;
                      if (kpi.unit === 'ms') return `${v.toFixed(1)} ms`;
                      if (kpi.unit === 'USD') return `$${Math.round(v).toLocaleString()}`;
                      return Math.round(v).toLocaleString();
                    }}
                  />
                </p>

                <div className="h-10 w-16 shrink-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={sparkData}>
                      <Area
                        type="monotone"
                        dataKey="val"
                        stroke={accent.stroke}
                        strokeWidth={1.8}
                        fill={accent.fill}
                        isAnimationActive={false}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between text-xs">
                <span
                  className={`inline-flex items-center gap-0.5 font-mono font-semibold ${
                    isGoodDelta ? 'text-emerald-600' : 'text-rose-600'
                  }`}
                >
                  {kpi.trend_direction === 'up' && <ArrowUpRight className="h-3.5 w-3.5" />}
                  {kpi.trend_direction === 'down' && <ArrowDownRight className="h-3.5 w-3.5" />}
                  {kpi.trend_direction === 'flat' && <Minus className="h-3.5 w-3.5" />}
                  {kpi.delta_pct > 0 ? '+' : ''}
                  {kpi.delta_pct}%
                </span>
                <span className="text-slate-400">{kpi.delta_label}</span>
              </div>
            </GlassCard>
          );
        })}
      </div>

      {/* Bento Analytics Row */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* 30-Day SLA & Latency Trajectory */}
        <GlassCard className="xl:col-span-8 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div>
              <h3 className="font-display text-base font-bold text-slate-900">
                30-Day SLA Compliance & Latency Trajectory
              </h3>
              <p className="text-xs text-slate-500">
                Daily Gold rollup comparing SLA (%) against mean latency (ms)
              </p>
            </div>
            <StatusBadge tone="info">Gold Daily KPIs</StatusBadge>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.performance_trend}>
                <defs>
                  <linearGradient id="slaLightGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={CHART_COLORS.blue} stopOpacity={0.22} />
                    <stop offset="95%" stopColor={CHART_COLORS.blue} stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="latLightGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={CHART_COLORS.teal} stopOpacity={0.2} />
                    <stop offset="95%" stopColor={CHART_COLORS.teal} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                <XAxis
                  dataKey="date"
                  tick={LIGHT_AXIS_TICK}
                  tickFormatter={(v: string) => v.slice(5)}
                />
                <YAxis yAxisId="left" domain={[80, 100]} tick={LIGHT_AXIS_TICK} />
                <YAxis yAxisId="right" orientation="right" tick={LIGHT_AXIS_TICK} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '8px' }} />
                <Area
                  yAxisId="left"
                  type="monotone"
                  dataKey="sla_compliance_pct"
                  name="SLA Compliance (%)"
                  stroke={CHART_COLORS.blue}
                  strokeWidth={2.2}
                  fill="url(#slaLightGrad)"
                />
                <Area
                  yAxisId="right"
                  type="monotone"
                  dataKey="latency_ms"
                  name="Mean Latency (ms)"
                  stroke={CHART_COLORS.teal}
                  strokeWidth={2.2}
                  fill="url(#latLightGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        {/* Ranked Workstream Health Leaderboard */}
        <GlassCard className="xl:col-span-4 p-5 flex flex-col justify-between">
          <div className="mb-3">
            <h3 className="font-display text-base font-bold text-slate-900">
              Workstream SLA Leaderboard
            </h3>
            <p className="text-xs text-slate-500">
              Ranked from lowest to highest SLA compliance
            </p>
          </div>

          <div className="space-y-3 flex-1 flex flex-col justify-center">
            {data.workstream_health.map((ws) => {
              const barColor =
                ws.sla_compliance_pct < 96
                  ? 'bg-gradient-to-r from-rose-500 to-orange-500'
                  : ws.sla_compliance_pct < 98.2
                  ? 'bg-gradient-to-r from-blue-500 to-indigo-500'
                  : 'bg-gradient-to-r from-teal-500 to-emerald-500';

              return (
                <div
                  key={ws.workstream}
                  className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5"
                >
                  <div className="flex items-center justify-between gap-2 text-xs mb-1.5">
                    <span className="font-semibold text-slate-800 truncate">{ws.workstream}</span>
                    <div className="flex items-center gap-2 shrink-0 font-mono">
                      <span className="text-slate-500">{ws.avg_latency_ms}ms</span>
                      <span className="font-bold text-slate-900">{ws.sla_compliance_pct}%</span>
                    </div>
                  </div>
                  <div className="h-2 w-full rounded-full bg-slate-200/80 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${barColor}`}
                      style={{ width: `${Math.min(100, ws.sla_compliance_pct)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </GlassCard>
      </div>

      {/* Executive Decision Row: Distinct AI Brief + Colored-Accent Alerts */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard variant="ai" className="xl:col-span-6 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-violet-600 to-blue-600 text-white shadow-sm">
                <BrainCircuit className="h-4 w-4" />
              </div>
              <h3 className="font-display text-base font-bold text-slate-900">
                AI Executive Brief
              </h3>
            </div>
            <StatusBadge
              tone={
                data.executive_brief.engine_mode === 'rule_based_analytical_engine'
                  ? 'fallback'
                  : 'llm'
              }
            >
              {data.executive_brief.engine_label}
            </StatusBadge>
          </div>

          <p className="text-sm text-slate-800 leading-relaxed rounded-xl bg-white/90 p-3.5 border border-indigo-100 shadow-sm">
            {data.executive_brief.headline}
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="rounded-xl bg-white/85 border border-teal-100 p-3.5">
              <p className="text-xs font-bold uppercase tracking-wider text-teal-700 mb-2">
                Observed Facts
              </p>
              <ul className="space-y-2 text-xs text-slate-700">
                {data.executive_brief.observed_facts.map((f, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-teal-500 shrink-0" />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl bg-white/85 border border-violet-100 p-3.5">
              <p className="text-xs font-bold uppercase tracking-wider text-violet-700 mb-2">
                Top Recommendations
              </p>
              <ul className="space-y-2 text-xs text-slate-700">
                {data.executive_brief.top_recommendations.map((r, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-violet-500 shrink-0" />
                    <span>{r}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </GlassCard>

        {/* Critical Alerts Panel */}
        <GlassCard className="xl:col-span-6 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-display text-base font-bold text-slate-900">
              Critical Alerts & Signals
            </h3>
            <div className="flex items-center gap-1 rounded-xl bg-slate-100 p-1">
              {(['all', 'critical', 'warning', 'info'] as const).map((sev) => (
                <button
                  key={sev}
                  type="button"
                  onClick={() => setAlertFilter(sev)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold capitalize transition-all ${
                    alertFilter === sev
                      ? 'bg-white text-blue-700 shadow-sm'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {sev}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
            {filteredAlerts.map((alert) => {
              const Icon =
                alert.severity === 'critical'
                  ? AlertOctagon
                  : alert.severity === 'warning'
                  ? AlertTriangle
                  : Info;
              const borderClass =
                alert.severity === 'critical'
                  ? 'border-l-rose-500 bg-rose-50/40'
                  : alert.severity === 'warning'
                  ? 'border-l-amber-500 bg-amber-50/40'
                  : 'border-l-blue-500 bg-blue-50/40';
              return (
                <div
                  key={alert.id}
                  className={`rounded-xl border border-slate-200/80 border-l-4 p-3.5 ${borderClass}`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Icon
                        className={`h-4 w-4 shrink-0 ${
                          alert.severity === 'critical'
                            ? 'text-rose-600'
                            : alert.severity === 'warning'
                            ? 'text-amber-600'
                            : 'text-blue-600'
                        }`}
                      />
                      <span className="text-sm font-semibold text-slate-900">{alert.title}</span>
                    </div>
                    <span className="font-mono text-xs font-semibold text-slate-600 bg-white px-2 py-0.5 rounded-md border border-slate-200">
                      {alert.metric_value}
                    </span>
                  </div>
                  <p className="text-xs text-slate-700 mt-1.5">{alert.description}</p>
                  <p className="text-[11px] font-medium text-blue-700 mt-1.5">
                    Action: {alert.recommended_action}
                  </p>
                </div>
              );
            })}
            {filteredAlerts.length === 0 && (
              <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50/70 py-8 text-center">
                <p className="text-xs font-medium text-slate-500">
                  No alerts matching the selected severity filter.
                </p>
              </div>
            )}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
