import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Brain,
  CheckCircle2,
  Database,
  FileCheck2,
  Layers,
  Play,
  Server,
  Workflow,
} from 'lucide-react';
import type { ArchitectureResponse, ArchitectureStage } from '../../types/api';
import { StatusBadge } from '../ui/StatusBadge';

const STAGE_ICONS: Record<string, typeof Database> = {
  source_systems: Server,
  ingestion_layer: Workflow,
  bronze_validation: Database,
  contract_quarantine: FileCheck2,
  silver_transform: Layers,
  gold_serving: Brain,
};

const STAGE_COLORS: Record<string, { bar: string; icon: string }> = {
  source_systems: { bar: 'from-slate-500 to-blue-500', icon: 'bg-slate-100 text-slate-700 border-slate-200' },
  ingestion_layer: { bar: 'from-blue-500 to-cyan-500', icon: 'bg-blue-50 text-blue-600 border-blue-200' },
  bronze_validation: { bar: 'from-amber-500 to-orange-500', icon: 'bg-amber-50 text-amber-700 border-amber-200' },
  contract_quarantine: { bar: 'from-rose-500 to-orange-500', icon: 'bg-rose-50 text-rose-700 border-rose-200' },
  silver_transform: { bar: 'from-cyan-500 to-teal-500', icon: 'bg-teal-50 text-teal-700 border-teal-200' },
  gold_serving: { bar: 'from-violet-500 to-indigo-500', icon: 'bg-violet-50 text-violet-700 border-violet-200' },
};

interface InteractiveArchitectureFlowProps {
  data: ArchitectureResponse;
  compact?: boolean;
  onRunPipeline?: () => Promise<void>;
  isRunning?: boolean;
}

export function InteractiveArchitectureFlow({
  data,
  compact = false,
  onRunPipeline,
  isRunning = false,
}: InteractiveArchitectureFlowProps) {
  const [selectedId, setSelectedId] = useState<string>(data.stages[2]?.id ?? data.stages[0]?.id ?? '');
  const [activeStagePulse, setActiveStagePulse] = useState<number>(-1);

  const selectedStage: ArchitectureStage | undefined =
    data.stages.find((s) => s.id === selectedId) ?? data.stages[0];

  useEffect(() => {
    if (!isRunning) {
      setActiveStagePulse(-1);
      return;
    }
    let idx = 0;
    setActiveStagePulse(0);
    const timer = setInterval(() => {
      idx = (idx + 1) % data.stages.length;
      setActiveStagePulse(idx);
    }, 320);
    return () => clearInterval(timer);
  }, [isRunning, data.stages.length]);

  const statusTone = (status: string) => {
    if (status === 'healthy') return 'healthy';
    if (status === 'degraded') return 'warning';
    return 'critical';
  };

  return (
    <div className="space-y-5">
      {/* Header strip */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-flex h-2.5 w-2.5 rounded-full bg-blue-600 animate-pulse" />
            <h3 className="font-display text-lg font-bold text-slate-900">
              End-to-End Intelligence Pipeline Flow
            </h3>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Run <span className="font-mono font-medium text-slate-700">{data.last_run_id}</span> • Click any stage below to inspect live schemas, input/output payloads, metrics, and errors.
          </p>
        </div>

        {onRunPipeline && (
          <button
            type="button"
            onClick={onRunPipeline}
            disabled={isRunning}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white shadow-glowBlue hover:brightness-110 disabled:opacity-60 transition-all"
          >
            <Play className={`h-3.5 w-3.5 ${isRunning ? 'animate-spin' : ''}`} />
            {isRunning ? 'Executing Medallion Flow...' : 'Run Live Pipeline'}
          </button>
        )}
      </div>

      {/* Light Architectural Dot-Grid Canvas: Animated Flow Ribbon + 3x2 Stage Grid */}
      <div className="rounded-2xl border border-slate-200/90 bg-white/95 dot-grid-bg p-4 lg:p-6 shadow-card space-y-5">
        {/* Animated Flow Sequence Ribbon */}
        <div className="flex flex-wrap items-center justify-between gap-y-3 gap-x-1 rounded-xl border border-slate-200 bg-white/95 px-4 py-3 shadow-sm">
          {data.stages.map((stage, idx) => {
            const isSelected = selectedStage?.id === stage.id;
            const isPulsing = isRunning && activeStagePulse === idx;
            const edge = data.edges[idx];

            return (
              <div key={stage.id} className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setSelectedId(stage.id)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-all ${
                    isSelected
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-sm'
                      : isPulsing
                      ? 'bg-cyan-50 text-cyan-800 border border-cyan-300'
                      : 'bg-slate-50 text-slate-700 border border-slate-200 hover:border-blue-300 hover:bg-blue-50/40'
                  }`}
                >
                  <span className="font-mono text-[10px] opacity-80">0{stage.order}</span>
                  <span>{stage.name}</span>
                </button>

                {edge && (
                  <div className="hidden sm:flex items-center gap-1 px-1">
                    <div className="flex flex-col items-center">
                      <span className="text-[9px] font-mono font-medium text-slate-500 leading-none mb-0.5">
                        {edge.throughput_label}
                      </span>
                      <div className="flex items-center">
                        <svg className="w-8 h-3 overflow-visible" viewBox="0 0 32 12">
                          <line
                            x1="0"
                            y1="6"
                            x2="28"
                            y2="6"
                            stroke="#CBD5E1"
                            strokeWidth="2"
                          />
                          <line
                            x1="0"
                            y1="6"
                            x2="28"
                            y2="6"
                            stroke="#2563EB"
                            strokeWidth="2"
                            className="animate-flow-dash"
                          />
                        </svg>
                        <ArrowRight className="h-3 w-3 text-blue-600 -ml-1" />
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Spacious Responsive 3x2 Stage Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {data.stages.map((stage, idx) => {
            const Icon = STAGE_ICONS[stage.id] ?? Activity;
            const palette = STAGE_COLORS[stage.id] ?? STAGE_COLORS.ingestion_layer;
            const isSelected = selectedStage?.id === stage.id;
            const isPulsing = isRunning && activeStagePulse === idx;

            return (
              <motion.button
                key={stage.id}
                type="button"
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.99 }}
                onClick={() => setSelectedId(stage.id)}
                className={`relative overflow-hidden text-left rounded-xl border p-4 transition-all flex flex-col justify-between bg-white ${
                  isSelected
                    ? 'border-blue-500 shadow-cardHover ring-2 ring-blue-500/20'
                    : isPulsing
                    ? 'border-cyan-400 shadow-cardHover'
                    : 'border-slate-200/90 shadow-sm hover:border-blue-300 hover:shadow-card'
                }`}
              >
                <div className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${palette.bar}`} />

                <div className="pt-0.5">
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <div className="flex items-center gap-2">
                      <span
                        className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border ${palette.icon}`}
                      >
                        <Icon className="h-4 w-4" />
                      </span>
                      <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-slate-500">
                        Stage 0{stage.order}
                      </span>
                    </div>
                    <StatusBadge tone={statusTone(stage.status)} pulse={isPulsing}>
                      {stage.status}
                    </StatusBadge>
                  </div>

                  <p className="font-display text-base font-bold text-slate-900">
                    {stage.name}
                  </p>
                  <p className="text-xs text-slate-500 mt-0.5">{stage.subtitle}</p>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs font-mono">
                  <span className="text-slate-600">
                    {stage.records_in.toLocaleString()} in → {stage.records_out.toLocaleString()} out
                  </span>
                  <span className="text-blue-600 font-semibold">{stage.latency_ms} ms</span>
                </div>
              </motion.button>
            );
          })}
        </div>
      </div>

      {/* Light Interactive Stage Inspector */}
      {selectedStage && (
        <AnimatePresence mode="wait">
          <motion.div
            key={selectedStage.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.22 }}
            className="saas-card p-5 lg:p-6"
          >
            <div className="flex flex-wrap items-start justify-between gap-4 pb-4 border-b border-slate-100">
              <div>
                <div className="flex items-center gap-2.5 flex-wrap">
                  <span className="text-xs font-mono font-semibold px-2.5 py-0.5 rounded-md bg-blue-50 text-blue-700 border border-blue-200">
                    STAGE 0{selectedStage.order}
                  </span>
                  <h4 className="font-display text-lg font-bold text-slate-900">
                    {selectedStage.name}
                  </h4>
                  <StatusBadge tone={statusTone(selectedStage.status)}>
                    {selectedStage.status}
                  </StatusBadge>
                </div>
                <p className="text-sm text-slate-600 mt-1.5 max-w-3xl">
                  {selectedStage.description}
                </p>
              </div>

              <div className="flex items-center gap-2.5 text-xs font-mono">
                <div className="rounded-xl border border-slate-200 px-3 py-2 bg-slate-50">
                  <span className="text-slate-500 block text-[10px]">RECORDS IN</span>
                  <span className="text-slate-900 font-bold">
                    {selectedStage.records_in.toLocaleString()}
                  </span>
                </div>
                <div className="rounded-xl border border-emerald-200 px-3 py-2 bg-emerald-50/60">
                  <span className="text-emerald-700 block text-[10px]">RECORDS OUT</span>
                  <span className="text-emerald-700 font-bold">
                    {selectedStage.records_out.toLocaleString()}
                  </span>
                </div>
                <div className="rounded-xl border border-blue-200 px-3 py-2 bg-blue-50/60">
                  <span className="text-blue-700 block text-[10px]">LATENCY</span>
                  <span className="text-blue-700 font-bold">{selectedStage.latency_ms} ms</span>
                </div>
              </div>
            </div>

            <div
              className={`grid grid-cols-1 ${compact ? 'lg:grid-cols-2' : 'lg:grid-cols-3'} gap-4 mt-4`}
            >
              {/* Input Contract */}
              <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-1">
                  Input Payload & Schema
                </p>
                <p className="text-xs text-slate-700 mb-3">{selectedStage.input_summary}</p>
                <div className="flex flex-wrap gap-1.5 mb-3">
                  {selectedStage.input_schema.map((col) => (
                    <span
                      key={col}
                      className="font-mono text-[10px] px-2 py-0.5 rounded-md bg-white border border-slate-200 text-slate-700"
                    >
                      {col}
                    </span>
                  ))}
                </div>
                {!compact && (
                  <pre className="text-[11px] font-mono bg-white border border-slate-200 text-slate-800 p-3 rounded-lg overflow-x-auto max-h-36">
                    {JSON.stringify(selectedStage.sample_input, null, 2)}
                  </pre>
                )}
              </div>

              {/* Output Contract */}
              <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
                <p className="text-xs font-bold uppercase tracking-wider text-blue-700 mb-1">
                  Output Payload & Schema
                </p>
                <p className="text-xs text-slate-700 mb-3">{selectedStage.output_summary}</p>
                <div className="flex flex-wrap gap-1.5 mb-3">
                  {selectedStage.output_schema.map((col) => (
                    <span
                      key={col}
                      className="font-mono text-[10px] px-2 py-0.5 rounded-md bg-white border border-blue-200 text-blue-700"
                    >
                      {col}
                    </span>
                  ))}
                </div>
                {!compact && (
                  <pre className="text-[11px] font-mono bg-white border border-blue-100 text-slate-800 p-3 rounded-lg overflow-x-auto max-h-36">
                    {JSON.stringify(selectedStage.sample_output, null, 2)}
                  </pre>
                )}
              </div>

              {/* Metrics & Errors */}
              {!compact && (
                <div className="rounded-xl border border-slate-200 bg-white p-4 flex flex-col justify-between gap-3">
                  <div>
                    <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
                      Stage Telemetry & Errors
                    </p>
                    <div className="space-y-2">
                      {Object.entries(selectedStage.metrics).map(([k, v]) => (
                        <div key={k} className="flex items-center justify-between text-xs">
                          <span className="text-slate-500 font-mono">{k}</span>
                          <span className="font-mono font-semibold text-slate-900">
                            {String(v)}
                          </span>
                        </div>
                      ))}
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-slate-500 font-mono">dropped_or_quarantined</span>
                        <span className="font-mono font-semibold text-amber-700">
                          {selectedStage.dropped_or_quarantined}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="pt-2 border-t border-slate-100">
                    {selectedStage.errors.length > 0 ? (
                      <div className="space-y-1.5">
                        {selectedStage.errors.map((err, i) => (
                          <div
                            key={i}
                            className="flex items-start gap-2 rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-xs text-amber-900"
                          >
                            <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5 text-amber-600" />
                            <span>{err}</span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="flex items-center gap-2 rounded-lg bg-emerald-50 border border-emerald-200 p-2.5 text-xs text-emerald-800">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                        <span>Zero stage errors recorded in active run.</span>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        </AnimatePresence>
      )}
    </div>
  );
}
