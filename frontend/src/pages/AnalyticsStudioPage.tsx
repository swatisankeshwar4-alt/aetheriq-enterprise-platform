import { useEffect, useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ArrowDownUp, Download, Filter, GitBranch, Search } from 'lucide-react';
import type { AnalyticsRecord, AnalyticsStudioResponse } from '../types/api';
import { apiClient } from '../api/client';
import { GlassCard } from '../components/ui/GlassCard';
import { StatusBadge } from '../components/ui/StatusBadge';
import { SkeletonLoader } from '../components/ui/SkeletonLoader';
import {
  CHART_COLORS,
  LIGHT_AXIS_TICK,
  LIGHT_GRID_STROKE,
  LIGHT_TOOLTIP_STYLE,
  MULTI_SERIES_PALETTE,
} from '../components/ui/ChartTooltip';

type SortKey =
  | 'event_date'
  | 'line_id'
  | 'units_produced'
  | 'defect_rate_pct'
  | 'oee_pct'
  | 'freshness_lag_min'
  | 'risk_score';

export function AnalyticsStudioPage({
  initialData,
  onTraceRecord,
}: {
  initialData: AnalyticsStudioResponse;
  onTraceRecord: (recordId: string) => void;
}) {
  const [data, setData] = useState<AnalyticsStudioResponse>(initialData);
  const [plant, setPlant] = useState('ALL');
  const [line, setLine] = useState('ALL');
  const [status, setStatus] = useState('ALL');
  const [days, setDays] = useState(30);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);

  const [sortKey, setSortKey] = useState<SortKey>('risk_score');
  const [sortAsc, setSortAsc] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      try {
        const res = await apiClient.getAnalytics({ plant, line, status, days, search });
        if (!cancelled) setData(res);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [plant, line, status, days, search]);

  const sortedRecords = useMemo(() => {
    const copy = [...data.records];
    copy.sort((a: AnalyticsRecord, b: AnalyticsRecord) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      if (typeof av === 'number' && typeof bv === 'number') {
        return sortAsc ? av - bv : bv - av;
      }
      return sortAsc ? String(av).localeCompare(String(bv)) : String(bv).localeCompare(String(av));
    });
    return copy;
  }, [data.records, sortKey, sortAsc]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setSortAsc((p) => !p);
    else {
      setSortKey(key);
      setSortAsc(false);
    }
  };

  const params = { plant, line, status, days, search };

  return (
    <div className="space-y-6">
      <GlassCard className="p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-600">
              <Filter className="h-3.5 w-3.5 text-blue-600" />
              <span>Filters</span>
            </div>

            <select value={plant} onChange={(e) => setPlant(e.target.value)} aria-label="Filter by plant" className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-800">
              <option value="ALL">All Plants</option>
              {data.available_plants.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>

            <select value={line} onChange={(e) => setLine(e.target.value)} aria-label="Filter by line" className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-800">
              <option value="ALL">All Lines</option>
              {data.available_lines.map((l) => <option key={l} value={l}>{l}</option>)}
            </select>

            <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status" className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-800">
              <option value="ALL">All Statuses</option>
              <option value="healthy">Healthy</option>
              <option value="warning">Warning</option>
              <option value="critical">Critical</option>
            </select>

            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100/80 p-0.5">
              {[7, 14, 30].map((d) => (
                <button key={d} type="button" onClick={() => setDays(d)} className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${days === d ? 'bg-white text-blue-700 shadow-sm' : 'text-slate-600'}`}>
                  {d}D
                </button>
              ))}
            </div>

            <div className="relative">
              <Search className="h-3.5 w-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search record / WO..." className="rounded-xl border border-slate-200 bg-slate-50 pl-8 pr-3 py-1.5 text-xs text-slate-800" />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <a href={apiClient.getAnalyticsExportUrl('csv', params)} download className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700">
              <Download className="h-3.5 w-3.5" /> Export CSV
            </a>
            <a href={apiClient.getAnalyticsExportUrl('json', params)} download className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 hover:border-blue-300">
              <Download className="h-3.5 w-3.5" /> Export JSON
            </a>
          </div>
        </div>
      </GlassCard>

      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[
          { label: 'Total Units', value: data.summary_stats.total_units.toLocaleString(), b: 'border-t-blue-500' },
          { label: 'Avg OEE', value: `${data.summary_stats.avg_oee}%`, b: 'border-t-emerald-500' },
          { label: 'Defect Rate', value: `${data.summary_stats.avg_defect_pct}%`, b: 'border-t-orange-500' },
          { label: 'Avg ML Risk', value: `${data.summary_stats.avg_risk}/100`, b: 'border-t-violet-500' },
          { label: 'Value at Risk', value: `$${data.summary_stats.value_at_risk.toLocaleString()}`, b: 'border-t-rose-500' },
        ].map((s) => (
          <GlassCard key={s.label} className={`p-4 border-t-4 ${s.b}`}>
            <span className="text-xs font-medium text-slate-500">{s.label}</span>
            <p className="font-display text-xl font-bold text-slate-900 mt-1">{s.value}</p>
          </GlassCard>
        ))}
      </div>

      {loading ? (
        <SkeletonLoader rows={4} />
      ) : (
        <>
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <GlassCard className="xl:col-span-7 p-5">
              <h3 className="font-display text-base font-bold text-slate-900 mb-3">
                Daily OEE (%) vs Defect Rate (%) Trend
              </h3>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.time_series}>
                    <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                    <XAxis dataKey="date" tick={LIGHT_AXIS_TICK} tickFormatter={(v: string) => v.slice(5)} />
                    <YAxis yAxisId="left" domain={[55, 100]} tick={LIGHT_AXIS_TICK} />
                    <YAxis yAxisId="right" orientation="right" tick={LIGHT_AXIS_TICK} />
                    <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Line yAxisId="left" type="monotone" dataKey="oee_pct" name="OEE (%)" stroke={CHART_COLORS.blue} strokeWidth={2.2} dot={false} />
                    <Line yAxisId="right" type="monotone" dataKey="defect_rate_pct" name="Defect Rate (%)" stroke={CHART_COLORS.orange} strokeWidth={2.2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </GlassCard>

            <GlassCard className="xl:col-span-5 p-5">
              <h3 className="font-display text-base font-bold text-slate-900 mb-3">
                Value at Risk by Production Line (USD)
              </h3>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.line_comparison}>
                    <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                    <XAxis dataKey="line_id" tick={LIGHT_AXIS_TICK} tickFormatter={(v: string) => v.split('-')[0]} />
                    <YAxis tick={LIGHT_AXIS_TICK} />
                    <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                    <Bar dataKey="value_at_risk_usd" name="Value at Risk ($)" radius={[8, 8, 0, 0]}>
                      {data.line_comparison.map((_, idx) => (
                        <Cell key={`var-${idx}`} fill={MULTI_SERIES_PALETTE[idx % MULTI_SERIES_PALETTE.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </GlassCard>
          </div>

          <GlassCard className="p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <h3 className="font-display text-base font-bold text-slate-900">
                Manufacturing Events & Risk Table ({sortedRecords.length} of {data.total_matching_rows})
              </h3>
              <span className="text-xs text-slate-500">Click column headers to sort • Click Trace to inspect full lineage</span>
            </div>
            <div className="overflow-x-auto max-h-96">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-600 font-mono uppercase">
                  <tr>
                    <th className="py-2 pr-3">Record ID</th>
                    <th className="py-2 pr-3">
                      <button type="button" onClick={() => toggleSort('event_date')} className="inline-flex items-center gap-1 font-semibold hover:text-blue-700">Date <ArrowDownUp className="h-3 w-3" /></button>
                    </th>
                    <th className="py-2 pr-3">
                      <button type="button" onClick={() => toggleSort('line_id')} className="inline-flex items-center gap-1 font-semibold hover:text-blue-700">Line <ArrowDownUp className="h-3 w-3" /></button>
                    </th>
                    <th className="py-2 pr-3">
                      <button type="button" onClick={() => toggleSort('units_produced')} className="inline-flex items-center gap-1 font-semibold hover:text-blue-700">Units <ArrowDownUp className="h-3 w-3" /></button>
                    </th>
                    <th className="py-2 pr-3">
                      <button type="button" onClick={() => toggleSort('defect_rate_pct')} className="inline-flex items-center gap-1 font-semibold hover:text-blue-700">Defect% <ArrowDownUp className="h-3 w-3" /></button>
                    </th>
                    <th className="py-2 pr-3">
                      <button type="button" onClick={() => toggleSort('oee_pct')} className="inline-flex items-center gap-1 font-semibold hover:text-blue-700">OEE% <ArrowDownUp className="h-3 w-3" /></button>
                    </th>
                    <th className="py-2 pr-3">
                      <button type="button" onClick={() => toggleSort('risk_score')} className="inline-flex items-center gap-1 font-semibold hover:text-blue-700">Risk <ArrowDownUp className="h-3 w-3" /></button>
                    </th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2">Lineage</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono">
                  {sortedRecords.map((r) => (
                    <tr key={r.record_id} className="hover:bg-blue-50/35">
                      <td className="py-2 pr-3 font-semibold text-blue-700">{r.record_id}</td>
                      <td className="py-2 pr-3 text-slate-600">{r.event_date}</td>
                      <td className="py-2 pr-3 font-sans font-medium text-slate-900">{r.line_id}</td>
                      <td className="py-2 pr-3 text-slate-800">{r.units_produced}</td>
                      <td className="py-2 pr-3 text-slate-700">{r.defect_rate_pct}%</td>
                      <td className="py-2 pr-3 text-teal-700 font-semibold">{r.oee_pct}%</td>
                      <td className="py-2 pr-3 font-bold text-slate-900">{r.risk_score}</td>
                      <td className="py-2 pr-3">
                        <StatusBadge tone={r.status === 'healthy' ? 'healthy' : r.status === 'warning' ? 'warning' : 'critical'}>
                          {r.status}
                        </StatusBadge>
                      </td>
                      <td className="py-2">
                        <button
                          type="button"
                          onClick={() => onTraceRecord(r.record_id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-blue-50 px-2 py-1 text-[10px] font-sans font-semibold text-blue-700 hover:bg-blue-100"
                        >
                          <GitBranch className="h-3 w-3" /> Trace
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </GlassCard>
        </>
      )}
    </div>
  );
}
