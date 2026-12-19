import { useEffect, useState } from 'react';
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
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Database,
  FileCheck2,
  GitBranch,
  Layers,
  Search,
  ShieldAlert,
} from 'lucide-react';
import type { DataIntelligenceResponse, RecordTraceResponse } from '../types/api';
import { apiClient } from '../api/client';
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
  Quarantine: 'border-rose-200 bg-rose-50 text-rose-800',
  Silver: 'border-cyan-200 bg-cyan-50 text-cyan-800',
  Gold: 'border-emerald-200 bg-emerald-50 text-emerald-800',
};

export function DataIntelligencePage({
  data,
  initialTraceId = '',
}: {
  data: DataIntelligenceResponse;
  initialTraceId?: string;
}) {
  const [selectedTableIdx, setSelectedTableIdx] = useState(0);
  const [columnSearch, setColumnSearch] = useState('');
  const [traceInput, setTraceInput] = useState(
    initialTraceId || data.sample_record_ids[0] || ''
  );
  const [traceResult, setTraceResult] = useState<RecordTraceResponse | null>(null);
  const [tracing, setTracing] = useState(false);
  const hasSchemaDrift =
    data.schema_diff.missing_columns.length > 0 ||
    data.schema_diff.unexpected_columns.length > 0;
  const [showSchemaDiff, setShowSchemaDiff] = useState<boolean>(hasSchemaDrift);

  useEffect(() => {
    if (hasSchemaDrift) {
      setShowSchemaDiff(true);
    }
  }, [hasSchemaDrift]);

  const runTrace = async (rid: string) => {
    const clean = rid.trim();
    if (!clean) return;
    setTracing(true);
    try {
      const res = await apiClient.traceRecord(clean);
      setTraceResult(res);
    } finally {
      setTracing(false);
    }
  };

  useEffect(() => {
    const target = initialTraceId || data.sample_record_ids[0] || '';
    if (target) {
      setTraceInput(target);
      void runTrace(target);
    }
  }, [initialTraceId, data.sample_record_ids]);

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
      {/* Radial Contract Trust Gauge + Sources */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-4 p-5 flex flex-col justify-between bg-gradient-to-br from-white via-white to-blue-50/40">
          <div className="flex items-center gap-4">
            <div className="relative h-24 w-24 shrink-0 flex items-center justify-center">
              <svg className="h-24 w-24 -rotate-90" viewBox="0 0 100 100">
                <circle cx="50" cy="50" r={radius} stroke="#E2E8F0" strokeWidth="9" fill="none" />
                <circle
                  cx="50"
                  cy="50"
                  r={radius}
                  stroke={gaugePct >= 95 ? '#10B981' : gaugePct >= 88 ? '#2563EB' : '#F97316'}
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
                Contract Trust Score
              </p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                <StatusBadge tone={data.overall_dq_score >= 95 ? 'healthy' : 'warning'}>
                  {data.dq_rules.filter((r) => r.passed).length}/{data.dq_rules.length} passed
                </StatusBadge>
                <StatusBadge tone={data.recon_match_pct >= 98 ? 'healthy' : 'critical'}>
                  Recon {data.recon_match_pct}%
                </StatusBadge>
              </div>
              <p className="text-xs text-slate-600 mt-2">
                Schema, Completeness, Uniqueness, Range Bounds, Freshness & Reconciliation.
              </p>
            </div>
          </div>

          <div className="mt-5 pt-4 border-t border-slate-100">
            <p className="text-xs font-bold text-slate-700 mb-2">Medallion Lineage Chain</p>
            <div className="flex flex-wrap items-center gap-1.5 text-xs">
              {data.lineage_nodes.map((node, i) => (
                <div key={node.id} className="flex items-center gap-1">
                  <span
                    className={`rounded-lg border px-2 py-1 font-mono text-[10px] font-semibold ${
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

        {/* Declarative Data Contracts Registry */}
        <GlassCard className="xl:col-span-8 p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FileCheck2 className="h-4.5 w-4.5 text-blue-600" />
              <h3 className="font-display text-base font-bold text-slate-900">
                Producer ↔ Consumer Data Contract Registry (manufacturing_contracts.yaml)
              </h3>
            </div>
            <button
              type="button"
              onClick={() => setShowSchemaDiff((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors ${
                hasSchemaDrift
                  ? 'border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100'
                  : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-blue-300 hover:text-blue-700'
              }`}
            >
              <span>{hasSchemaDrift ? 'Schema Drift Detected' : 'Inspect Schema Diff'}</span>
              {showSchemaDiff ? (
                <ChevronUp className="h-3.5 w-3.5" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5" />
              )}
            </button>
          </div>
          {showSchemaDiff && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-semibold text-slate-800">
                  Contract <span className="font-mono text-blue-700">{data.schema_diff.contract_id}</span> — Expected vs Observed Columns
                </p>
                <div className="flex items-center gap-1.5">
                  <StatusBadge tone="healthy">{data.schema_diff.matched_count} matched</StatusBadge>
                  {data.schema_diff.missing_columns.length > 0 && (
                    <StatusBadge tone="critical">{data.schema_diff.missing_columns.length} missing</StatusBadge>
                  )}
                  {data.schema_diff.unexpected_columns.length > 0 && (
                    <StatusBadge tone="warning">{data.schema_diff.unexpected_columns.length} unexpected</StatusBadge>
                  )}
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {data.schema_diff.expected_columns.map((col) => {
                  const missing = data.schema_diff.missing_columns.includes(col);
                  return (
                    <span
                      key={`exp-${col}`}
                      className={`rounded-lg border px-2 py-0.5 font-mono text-[11px] font-medium ${
                        missing
                          ? 'border-rose-300 bg-rose-50 text-rose-800 line-through'
                          : 'border-emerald-200 bg-emerald-50 text-emerald-800'
                      }`}
                    >
                      {missing ? `− ${col}` : `✓ ${col}`}
                    </span>
                  );
                })}
                {data.schema_diff.unexpected_columns.map((col) => (
                  <span
                    key={`extra-${col}`}
                    className="rounded-lg border border-amber-300 bg-amber-50 px-2 py-0.5 font-mono text-[11px] font-medium text-amber-800"
                  >
                    + {col} (drifted)
                  </span>
                ))}
              </div>
            </div>
          )}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
            {data.contracts.map((c) => (
              <div
                key={c.contract_id}
                className={`rounded-xl border border-t-4 p-3.5 bg-white shadow-sm ${
                  c.status === 'passing'
                    ? 'border-slate-200 border-t-emerald-500'
                    : c.status === 'warning'
                    ? 'border-slate-200 border-t-amber-500'
                    : 'border-rose-200 border-t-rose-500'
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <span className="font-mono text-[10px] text-slate-500">v{c.version}</span>
                  <StatusBadge
                    tone={
                      c.status === 'passing'
                        ? 'healthy'
                        : c.status === 'warning'
                        ? 'warning'
                        : 'critical'
                    }
                  >
                    {c.status}
                  </StatusBadge>
                </div>
                <p className="font-display text-sm font-bold text-slate-900">{c.name}</p>
                <p className="text-[11px] text-slate-500 mt-1">
                  {c.producer} → {c.consumers.join(', ')}
                </p>
                <p className="text-[11px] font-mono text-blue-700 mt-2 bg-blue-50/70 rounded-lg px-2 py-1">
                  {c.format} • SLA {c.freshness_sla_minutes}m
                </p>
                <p className="text-[11px] text-slate-600 mt-2">{c.summary_detail}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Interactive Sample Record End-to-End Lineage Tracer */}
      <GlassCard variant="ai" className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-teal-500 to-blue-600 text-white shadow-sm">
              <GitBranch className="h-4.5 w-4.5" />
            </span>
            <div>
              <h3 className="font-display text-base font-bold text-slate-900">
                Sample Record End-to-End Lineage Tracer
              </h3>
              <p className="text-xs text-slate-600">
                Trace any healthy, deduplicated, or quarantined MES record from Source JSON → Bronze SHA-256 → Contract Gate → Silver → Gold
              </p>
            </div>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void runTrace(traceInput);
            }}
            className="flex items-center gap-2"
          >
            <input
              type="text"
              value={traceInput}
              onChange={(e) => setTraceInput(e.target.value)}
              placeholder="e.g. MES-20261219-01"
              className="rounded-xl border border-blue-200 bg-white px-3 py-1.5 text-xs font-mono text-slate-900 focus:outline-none focus:border-blue-500"
            />
            <button
              type="submit"
              disabled={tracing}
              className="rounded-xl bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
            >
              {tracing ? 'Tracing...' : 'Trace Record'}
            </button>
          </form>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[10px] font-mono uppercase font-semibold text-slate-500 mr-1">
            Quick IDs:
          </span>
          {data.sample_record_ids.map((id) => (
            <button
              key={id}
              type="button"
              onClick={() => {
                setTraceInput(id);
                void runTrace(id);
              }}
              className={`rounded-lg border px-2 py-1 text-[11px] font-mono transition-colors ${
                traceInput === id
                  ? 'border-blue-500 bg-blue-600 text-white'
                  : 'border-slate-200 bg-white text-slate-700 hover:border-blue-300'
              }`}
            >
              {id}
            </button>
          ))}
        </div>

        {traceResult && (
          <div className="rounded-xl border border-indigo-100 bg-white p-4 space-y-3">
            {traceResult.found ? (
              <>
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-sm font-bold text-slate-900">
                      {traceResult.record_id}
                    </span>
                    <StatusBadge
                      tone={
                        traceResult.final_disposition === 'PUBLISHED_TO_GOLD'
                          ? 'healthy'
                          : 'critical'
                      }
                    >
                      {traceResult.final_disposition}
                    </StatusBadge>
                    {traceResult.root_cause_category && (
                      <StatusBadge tone="warning">{traceResult.root_cause_category}</StatusBadge>
                    )}
                  </div>
                  <div className="font-mono text-[11px] text-slate-500">
                    SHA-256: <span className="text-blue-700 font-semibold">{traceResult.record_hash}</span> • {traceResult.source_file}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
                  {traceResult.steps.map((step) => (
                    <div
                      key={step.stage}
                      className={`rounded-xl border p-3 ${
                        step.status === 'quarantined'
                          ? 'border-rose-200 bg-rose-50/50'
                          : step.status === 'deduplicated'
                          ? 'border-amber-200 bg-amber-50/50'
                          : step.status === 'enriched'
                          ? 'border-teal-200 bg-teal-50/40'
                          : 'border-slate-200 bg-slate-50/50'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1 mb-1">
                        <span className="text-xs font-bold text-slate-900">{step.stage}</span>
                        <StatusBadge
                          tone={
                            step.status === 'quarantined'
                              ? 'critical'
                              : step.status === 'deduplicated'
                              ? 'warning'
                              : 'healthy'
                          }
                        >
                          {step.status}
                        </StatusBadge>
                      </div>
                      <p className="text-[11px] text-slate-700 leading-relaxed">{step.summary}</p>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-600">
                Record ID "{traceResult.record_id}" was not found in the active Bronze snapshot.
              </p>
            )}
          </div>
        )}
      </GlassCard>

      {/* DQ Scorecard + Multi-Color Chart */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-7 p-5 space-y-3">
          <h3 className="font-display text-base font-bold text-slate-900">
            6-Dimension Contract Enforcement Scorecard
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
                      <ShieldAlert className="h-4 w-4 text-rose-600" />
                    )}
                    <span className="font-mono text-xs text-slate-500">{rule.rule_id}</span>
                    <span className="text-sm font-semibold text-slate-900">{rule.rule_name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-slate-900">
                      {rule.pass_rate_pct}%
                    </span>
                    <StatusBadge tone={rule.passed ? 'healthy' : 'warning'}>
                      {rule.category}
                    </StatusBadge>
                  </div>
                </div>
                <div className="mt-2 h-2 w-full rounded-full bg-slate-200 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      rule.pass_rate_pct >= 98
                        ? 'bg-emerald-500'
                        : rule.pass_rate_pct >= 90
                        ? 'bg-blue-600'
                        : 'bg-rose-500'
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
            Contract Check Pass Rate (%)
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Live pass rates across the 6 YAML-driven enforcement gates
          </p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.dq_rules}>
                <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                <XAxis dataKey="rule_id" tick={LIGHT_AXIS_TICK} />
                <YAxis domain={[0, 100]} tick={LIGHT_AXIS_TICK} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Bar dataKey="pass_rate_pct" name="Pass Rate (%)" radius={[8, 8, 0, 0]}>
                  {data.dq_rules.map((_, index) => (
                    <Cell
                      key={`ctr-cell-${index}`}
                      fill={MULTI_SERIES_PALETTE[index % MULTI_SERIES_PALETTE.length]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Sources Table */}
      <GlassCard className="p-5">
        <h3 className="font-display text-base font-bold text-slate-900 mb-3">
          Representative Multi-Format Sources
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 font-mono uppercase">
                <th className="py-2 pr-4">Source</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Rows</th>
                <th className="py-2">Cadence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.sources.map((src) => (
                <tr key={src.id} className="hover:bg-slate-50/80">
                  <td className="py-2.5 pr-4 font-semibold text-slate-900 flex items-center gap-2">
                    <Database className="h-3.5 w-3.5 text-blue-600" />
                    <span>{src.name}</span>
                    {src.is_synthetic && <StatusBadge tone="synthetic">Synthetic</StatusBadge>}
                  </td>
                  <td className="py-2.5 pr-4 text-slate-600">{src.source_type}</td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge tone={src.status === 'active' ? 'healthy' : src.status === 'degraded' ? 'warning' : 'info'}>
                      {src.status}
                    </StatusBadge>
                  </td>
                  <td className="py-2.5 pr-4 font-mono font-semibold text-slate-800">{src.records_ingested.toLocaleString()}</td>
                  <td className="py-2.5 text-slate-500">{src.cadence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>

      {/* Schema Explorer */}
      <GlassCard className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <Layers className="h-4.5 w-4.5 text-blue-600" />
            <h3 className="font-display text-base font-bold text-slate-900">
              Lakehouse Schema Explorer (Bronze / Quarantine / Silver / Gold)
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
                className="rounded-xl border border-slate-200 bg-slate-50 pl-8 pr-3 py-1.5 text-xs text-slate-800 focus:bg-white focus:border-blue-400 focus:outline-none"
              />
            </div>
            {data.schemas.map((tbl, idx) => (
              <button
                key={tbl.table_name}
                type="button"
                onClick={() => setSelectedTableIdx(idx)}
                className={`rounded-xl px-2.5 py-1.5 text-[11px] font-mono font-semibold transition-all ${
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
          <div className="overflow-x-auto max-h-80">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-500 font-mono uppercase">
                <tr>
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
                    <td className="py-2 pr-4 font-semibold text-slate-900">{col.name}</td>
                    <td className="py-2 pr-4 text-blue-700">{col.dtype}</td>
                    <td className="py-2 pr-4 text-slate-600">{col.null_count} ({col.null_pct}%)</td>
                    <td className="py-2 pr-4 text-slate-600">{col.distinct_count}</td>
                    <td className="py-2 text-slate-500 truncate max-w-xs">{col.sample_value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </GlassCard>
    </div>
  );
}
