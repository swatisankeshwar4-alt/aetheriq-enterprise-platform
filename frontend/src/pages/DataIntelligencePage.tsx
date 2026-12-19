import { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ArrowRight, CheckCircle2, Database, Layers, Search, ShieldAlert } from 'lucide-react';
import type { DataIntelligenceResponse } from '../types/api';
import { GlassCard } from '../components/ui/GlassCard';
import { StatusBadge } from '../components/ui/StatusBadge';
import {
  LIGHT_AXIS_TICK,
  LIGHT_GRID_STROKE,
  LIGHT_TOOLTIP_STYLE,
  MULTI_SERIES_PALETTE,
} from '../components/ui/ChartTooltip';

const LAYER_STYLES: Record<string, string> = {
  Source: 'border-slate-200 bg-slate-50 text-slate-700',
  Bronze: 'border-amber-200 bg-amber-50 text-amber-800',
  Silver: 'border-cyan-200 bg-cyan-50 text-cyan-800',
  Gold: 'border-emerald-200 bg-emerald-50 text-emerald-800',
};

export function DataIntelligencePage({ data }: { data: DataIntelligenceResponse }) {
  const [selectedTableIdx, setSelectedTableIdx] = useState(0);
  const [columnSearch, setColumnSearch] = useState('');
  const activeTable = data.schemas[selectedTableIdx] ?? data.schemas[0];

  const filteredColumns = activeTable
    ? activeTable.columns.filter(
        (c) =>
          c.name.toLowerCase().includes(columnSearch.toLowerCase()) ||
          c.dtype.toLowerCase().includes(columnSearch.toLowerCase())
      )
    : [];

  const gaugePct = Math.max(0, Math.min(100, data.overall_dq_score));
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (gaugePct / 100) * circumference;

  return (
    <div className="space-y-6">
      {/* Top Radial DQ Gauge + Sources */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-4 p-5 flex flex-col justify-between bg-gradient-to-br from-white via-white to-blue-50/40">
          <div className="flex items-center gap-4">
            {/* Custom SVG Circular Gauge */}
            <div className="relative h-24 w-24 shrink-0 flex items-center justify-center">
              <svg className="h-24 w-24 -rotate-90" viewBox="0 0 100 100">
                <circle
                  cx="50"
                  cy="50"
                  r={radius}
                  stroke="#E2E8F0"
                  strokeWidth="9"
                  fill="none"
                />
                <circle
                  cx="50"
                  cy="50"
                  r={radius}
                  stroke="#2563EB"
                  strokeWidth="9"
                  strokeLinecap="round"
                  fill="none"
                  strokeDasharray={circumference}
                  strokeDashoffset={dashOffset}
                />
              </svg>
              <span className="absolute font-display text-lg font-bold text-slate-900">
                {data.overall_dq_score.toFixed(1)}%
              </span>
            </div>

            <div>
              <p className="text-xs font-mono uppercase tracking-wider text-slate-500">
                Weighted DQ Score
              </p>
              <div className="mt-1.5">
                <StatusBadge tone={data.overall_dq_score >= 95 ? 'healthy' : 'warning'}>
                  {data.dq_rules.filter((r) => r.passed).length}/{data.dq_rules.length} rules passed
                </StatusBadge>
              </div>
              <p className="text-xs text-slate-600 mt-2">
                Evaluated across Schema, Uniqueness, Completeness, Range, and SLA contracts.
              </p>
            </div>
          </div>

          <div className="mt-5 pt-4 border-t border-slate-100">
            <p className="text-xs font-bold text-slate-700 mb-2">Medallion Lineage Chain</p>
            <div className="flex flex-wrap items-center gap-1.5 text-xs">
              {data.lineage_nodes.map((node, i) => (
                <div key={node.id} className="flex items-center gap-1.5">
                  <span
                    className={`rounded-lg border px-2 py-1 font-mono text-[11px] font-semibold ${
                      LAYER_STYLES[node.layer] ?? LAYER_STYLES.Source
                    }`}
                  >
                    {node.label} ({node.row_count})
                  </span>
                  {i < data.lineage_nodes.length - 1 && (
                    <ArrowRight className="h-3 w-3 text-slate-400" />
                  )}
                </div>
              ))}
            </div>
          </div>
        </GlassCard>

        {/* Data Sources */}
        <GlassCard className="xl:col-span-8 p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-display text-base font-bold text-slate-900">
                Configured Data Sources & Ingestion Connectors
              </h3>
              <p className="text-xs text-slate-500">
                Active synthetic telemetry pack plus pluggable file & Databricks SQL connectors
              </p>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 font-mono uppercase">
                  <th className="py-2.5 pr-4">Source</th>
                  <th className="py-2.5 pr-4">Type</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Rows</th>
                  <th className="py-2.5">Cadence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.sources.map((src) => (
                  <tr key={src.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 pr-4">
                      <div className="font-semibold text-slate-900 flex items-center gap-2">
                        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-blue-50 text-blue-600 border border-blue-100">
                          <Database className="h-3.5 w-3.5" />
                        </span>
                        <span>{src.name}</span>
                        {src.is_synthetic && <StatusBadge tone="synthetic">Synthetic</StatusBadge>}
                      </div>
                    </td>
                    <td className="py-3 pr-4 text-slate-600">{src.source_type}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge
                        tone={
                          src.status === 'active'
                            ? 'healthy'
                            : src.status === 'degraded'
                            ? 'warning'
                            : 'info'
                        }
                      >
                        {src.status}
                      </StatusBadge>
                    </td>
                    <td className="py-3 pr-4 font-mono font-semibold text-slate-800">
                      {src.records_ingested.toLocaleString()}
                    </td>
                    <td className="py-3 text-slate-500">{src.cadence}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>
      </div>

      {/* Data Quality Rules & Multi-color Chart */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-7 p-5 space-y-3">
          <h3 className="font-display text-base font-bold text-slate-900">
            Automated Data Quality Scorecard
          </h3>
          <div className="space-y-2.5">
            {data.dq_rules.map((rule) => (
              <div
                key={rule.rule_id}
                className="rounded-xl border border-slate-200/80 bg-slate-50/50 p-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {rule.passed ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    ) : (
                      <ShieldAlert className="h-4 w-4 text-amber-600" />
                    )}
                    <span className="font-mono text-xs text-slate-500">{rule.rule_id}</span>
                    <span className="text-sm font-semibold text-slate-900">{rule.rule_name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-slate-900">
                      {rule.pass_rate_pct}%
                    </span>
                    <StatusBadge tone={rule.passed ? 'healthy' : 'warning'}>
                      {rule.layer}
                    </StatusBadge>
                  </div>
                </div>
                <div className="mt-2 h-2 w-full rounded-full bg-slate-200 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      rule.pass_rate_pct >= 98
                        ? 'bg-emerald-500'
                        : rule.pass_rate_pct >= 93
                        ? 'bg-blue-600'
                        : 'bg-amber-500'
                    }`}
                    style={{ width: `${Math.min(100, rule.pass_rate_pct)}%` }}
                  />
                </div>
                <p className="text-xs text-slate-600 mt-1.5">{rule.details}</p>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="xl:col-span-5 p-5">
          <h3 className="font-display text-base font-bold text-slate-900 mb-1">
            DQ Pass Rate by Rule (%)
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Real validation metrics computed during latest Bronze → Silver execution
          </p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.dq_rules}>
                <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                <XAxis dataKey="rule_id" tick={LIGHT_AXIS_TICK} />
                <YAxis domain={[80, 100]} tick={LIGHT_AXIS_TICK} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Bar dataKey="pass_rate_pct" name="Pass Rate (%)" radius={[8, 8, 0, 0]}>
                  {data.dq_rules.map((_, index) => (
                    <Cell
                      key={`dq-cell-${index}`}
                      fill={MULTI_SERIES_PALETTE[index % MULTI_SERIES_PALETTE.length]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Interactive Schema Explorer with Column Search */}
      <GlassCard className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-50 text-blue-600 border border-blue-200">
              <Layers className="h-4 w-4" />
            </span>
            <h3 className="font-display text-base font-bold text-slate-900">
              Medallion Schema Explorer
            </h3>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="h-3.5 w-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={columnSearch}
                onChange={(e) => setColumnSearch(e.target.value)}
                placeholder="Filter columns..."
                className="rounded-xl border border-slate-200 bg-slate-50 pl-8 pr-3 py-1.5 text-xs text-slate-800 placeholder:text-slate-400 focus:bg-white focus:border-blue-400 focus:outline-none"
              />
            </div>

            {data.schemas.map((tbl, idx) => (
              <button
                key={tbl.table_name}
                type="button"
                onClick={() => setSelectedTableIdx(idx)}
                className={`rounded-xl px-3 py-1.5 text-xs font-mono font-semibold transition-all ${
                  selectedTableIdx === idx
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'border border-slate-200 bg-white text-slate-700 hover:border-blue-300'
                }`}
              >
                {tbl.table_name} ({tbl.row_count})
              </button>
            ))}
          </div>
        </div>

        {activeTable && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 font-mono uppercase">
                  <th className="py-2 pr-4">Column</th>
                  <th className="py-2 pr-4">Type</th>
                  <th className="py-2 pr-4">Nulls</th>
                  <th className="py-2 pr-4">Distinct</th>
                  <th className="py-2">Sample Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {filteredColumns.map((col) => (
                  <tr key={col.name} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-4 font-semibold text-slate-900">{col.name}</td>
                    <td className="py-2.5 pr-4 text-blue-700">{col.dtype}</td>
                    <td className="py-2.5 pr-4 text-slate-600">
                      {col.null_count} ({col.null_pct}%)
                    </td>
                    <td className="py-2.5 pr-4 text-slate-600">{col.distinct_count}</td>
                    <td className="py-2.5 text-slate-500 truncate max-w-xs">{col.sample_value}</td>
                  </tr>
                ))}
                {filteredColumns.length === 0 && (
                  <tr>
                    <td colSpan={5} className="py-6 text-center text-slate-500 font-sans">
                      No columns match "{columnSearch}".
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </GlassCard>
    </div>
  );
}
