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
import { ArrowDownUp, Download, Filter, Search } from 'lucide-react';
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
  | 'workstream'
  | 'records_processed'
  | 'avg_latency_ms'
  | 'error_rate_pct'
  | 'sla_compliance_pct'
  | 'cost_usd';

export function AnalyticsStudioPage({ initialData }: { initialData: AnalyticsStudioResponse }) {
  const [data, setData] = useState<AnalyticsStudioResponse>(initialData);
  const [workstream, setWorkstream] = useState<string>('ALL');
  const [region, setRegion] = useState<string>('ALL');
  const [status, setStatus] = useState<string>('ALL');
  const [days, setDays] = useState<number>(30);
  const [search, setSearch] = useState<string>('');
  const [loading, setLoading] = useState(false);

  const [sortKey, setSortKey] = useState<SortKey>('event_date');
  const [sortAsc, setSortAsc] = useState<boolean>(false);

  useEffect(() => {
    let cancelled = false;
    const fetchFiltered = async () => {
      setLoading(true);
      try {
        const res = await apiClient.getAnalytics({ workstream, region, status, days, search });
        if (!cancelled) setData(res);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void fetchFiltered();
    return () => {
      cancelled = true;
    };
  }, [workstream, region, status, days, search]);

  const sortedRecords = useMemo(() => {
    const copy = [...data.records];
    copy.sort((a: AnalyticsRecord, b: AnalyticsRecord) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      if (typeof av === 'number' && typeof bv === 'number') {
        return sortAsc ? av - bv : bv - av;
      }
      return sortAsc
        ? String(av).localeCompare(String(bv))
        : String(bv).localeCompare(String(av));
    });
    return copy;
  }, [data.records, sortKey, sortAsc]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortAsc((prev) => !prev);
    } else {
      setSortKey(key);
      setSortAsc(false);
    }
  };

  const filterParams = { workstream, region, status, days, search };

  return (
    <div className="space-y-6">
      {/* Floating White Filter & Export Bar */}
      <GlassCard className="p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-600 mr-1">
              <Filter className="h-3.5 w-3.5 text-blue-600" />
              <span>Filters</span>
            </div>

            <select
              value={workstream}
              onChange={(e) => setWorkstream(e.target.value)}
              aria-label="Filter by workstream"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-800 focus:bg-white focus:border-blue-400 focus:outline-none"
            >
              <option value="ALL">All Workstreams</option>
              {data.available_workstreams.map((ws) => (
                <option key={ws} value={ws}>
                  {ws}
                </option>
              ))}
            </select>

            <select
              value={region}
              onChange={(e) => setRegion(e.target.value)}
              aria-label="Filter by region"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-800 focus:bg-white focus:border-blue-400 focus:outline-none"
            >
              <option value="ALL">All Regions</option>
              {data.available_regions.map((reg) => (
                <option key={reg} value={reg}>
                  {reg}
                </option>
              ))}
            </select>

            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              aria-label="Filter by status"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-800 focus:bg-white focus:border-blue-400 focus:outline-none"
            >
              <option value="ALL">All Statuses</option>
              <option value="healthy">Healthy</option>
              <option value="warning">Warning</option>
              <option value="critical">Critical</option>
            </select>

            {/* Timeframe Pill Selector */}
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100/80 p-0.5">
              {[7, 14, 30, 45].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDays(d)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition-all ${
                    days === d ? 'bg-white text-blue-700 shadow-sm' : 'text-slate-600'
                  }`}
                >
                  {d}D
                </button>
              ))}
            </div>

            <div className="relative">
              <Search className="h-3.5 w-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search slices..."
                className="rounded-xl border border-slate-200 bg-slate-50 pl-8 pr-3 py-1.5 text-xs text-slate-800 placeholder:text-slate-400 focus:bg-white focus:border-blue-400 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <a
              href={apiClient.getAnalyticsExportUrl('csv', filterParams)}
              download
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-blue-700 transition-colors"
            >
              <Download className="h-3.5 w-3.5" />
              Export CSV
            </a>
            <a
              href={apiClient.getAnalyticsExportUrl('json', filterParams)}
              download
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 hover:border-blue-300 hover:text-blue-700 transition-colors"
            >
              <Download className="h-3.5 w-3.5" />
              Export JSON
            </a>
          </div>
        </div>
      </GlassCard>

      {/* 5 Color-Accented Summary Tiles */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[
          { label: 'Matching Slices', value: data.total_matching_rows.toLocaleString(), border: 'border-t-blue-500' },
          { label: 'Filtered Volume', value: data.summary_stats.total_records.toLocaleString(), border: 'border-t-indigo-500' },
          { label: 'Mean SLA', value: `${data.summary_stats.avg_sla}%`, border: 'border-t-emerald-500' },
          { label: 'Mean Latency', value: `${data.summary_stats.avg_latency} ms`, border: 'border-t-teal-500' },
          { label: 'Filtered Spend', value: `$${data.summary_stats.total_cost.toLocaleString()}`, border: 'border-t-orange-500' },
        ].map((stat) => (
          <GlassCard key={stat.label} className={`p-4 border-t-4 ${stat.border}`}>
            <span className="text-xs font-medium text-slate-500">{stat.label}</span>
            <p className="font-display text-xl font-bold text-slate-900 mt-1">{stat.value}</p>
          </GlassCard>
        ))}
      </div>

      {loading ? (
        <SkeletonLoader rows={4} />
      ) : (
        <>
          {/* Multi-Color Charts */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <GlassCard className="xl:col-span-7 p-5">
              <h3 className="font-display text-base font-bold text-slate-900 mb-1">
                Filtered Cost & Error Rate Trend
              </h3>
              <p className="text-xs text-slate-500 mb-4">
                Daily compute cost (USD) vs mean error rate (%)
              </p>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.time_series}>
                    <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                    <XAxis
                      dataKey="date"
                      tick={LIGHT_AXIS_TICK}
                      tickFormatter={(v: string) => v.slice(5)}
                    />
                    <YAxis yAxisId="left" tick={LIGHT_AXIS_TICK} />
                    <YAxis yAxisId="right" orientation="right" tick={LIGHT_AXIS_TICK} />
                    <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Line
                      yAxisId="left"
                      type="monotone"
                      dataKey="cost_usd"
                      name="Cost ($)"
                      stroke={CHART_COLORS.violet}
                      strokeWidth={2.2}
                      dot={false}
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="error_rate_pct"
                      name="Error Rate (%)"
                      stroke={CHART_COLORS.orange}
                      strokeWidth={2.2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </GlassCard>

            <GlassCard className="xl:col-span-5 p-5">
              <h3 className="font-display text-base font-bold text-slate-900 mb-1">
                Cost by Workstream (USD)
              </h3>
              <p className="text-xs text-slate-500 mb-4">
                Drill-down comparison across active filter selection
              </p>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.workstream_comparison}>
                    <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                    <XAxis
                      dataKey="workstream"
                      tick={LIGHT_AXIS_TICK}
                      tickFormatter={(v: string) => v.split(' ')[0]}
                    />
                    <YAxis tick={LIGHT_AXIS_TICK} />
                    <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                    <Bar dataKey="cost_usd" name="Spend ($)" radius={[8, 8, 0, 0]}>
                      {data.workstream_comparison.map((_, index) => (
                        <Cell
                          key={`ws-cost-${index}`}
                          fill={MULTI_SERIES_PALETTE[index % MULTI_SERIES_PALETTE.length]}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </GlassCard>
          </div>

          {/* Sortable Interactive Drill-Down Table */}
          <GlassCard className="p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <h3 className="font-display text-base font-bold text-slate-900">
                Silver Telemetry Records ({sortedRecords.length} shown of {data.total_matching_rows})
              </h3>
              <span className="text-xs text-slate-500">Click column headers to sort</span>
            </div>
            <div className="overflow-x-auto max-h-96">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-600 font-mono uppercase">
                  <tr>
                    {(
                      [
                        { key: 'event_date', label: 'Date' },
                        { key: 'workstream', label: 'Workstream' },
                        { key: null, label: 'Region' },
                        { key: 'records_processed', label: 'Records' },
                        { key: 'avg_latency_ms', label: 'Latency' },
                        { key: 'error_rate_pct', label: 'Error %' },
                        { key: 'sla_compliance_pct', label: 'SLA %' },
                        { key: 'cost_usd', label: 'Cost' },
                        { key: null, label: 'Status' },
                      ] as const
                    ).map((col) => (
                      <th key={col.label} className="py-2.5 pr-4">
                        {col.key ? (
                          <button
                            type="button"
                            onClick={() => toggleSort(col.key)}
                            className="inline-flex items-center gap-1 hover:text-blue-700 font-semibold"
                          >
                            <span>{col.label}</span>
                            <ArrowDownUp className="h-3 w-3 opacity-60" />
                          </button>
                        ) : (
                          <span>{col.label}</span>
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono">
                  {sortedRecords.map((r, i) => (
                    <tr
                      key={`${r.event_date}-${r.workstream}-${i}`}
                      className="hover:bg-blue-50/35 transition-colors"
                    >
                      <td className="py-2.5 pr-4 text-slate-700">{r.event_date}</td>
                      <td className="py-2.5 pr-4 font-sans font-semibold text-slate-900">
                        {r.workstream}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-500">{r.region}</td>
                      <td className="py-2.5 pr-4 text-slate-800">
                        {r.records_processed.toLocaleString()}
                      </td>
                      <td className="py-2.5 pr-4 text-teal-700 font-semibold">
                        {r.avg_latency_ms}ms
                      </td>
                      <td className="py-2.5 pr-4 text-slate-700">{r.error_rate_pct}%</td>
                      <td className="py-2.5 pr-4 text-slate-800 font-semibold">
                        {r.sla_compliance_pct}%
                      </td>
                      <td className="py-2.5 pr-4 text-slate-800">${r.cost_usd}</td>
                      <td className="py-2.5">
                        <StatusBadge
                          tone={
                            r.status === 'healthy'
                              ? 'healthy'
                              : r.status === 'warning'
                              ? 'warning'
                              : 'critical'
                          }
                        >
                          {r.status}
                        </StatusBadge>
                      </td>
                    </tr>
                  ))}
                  {sortedRecords.length === 0 && (
                    <tr>
                      <td colSpan={9} className="py-10 text-center text-slate-500 font-sans">
                        No telemetry slices match your current filter selection.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </GlassCard>
        </>
      )}
    </div>
  );
}
