import { motion } from 'framer-motion';
import {
  Activity,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Database,
  GitBranch,
  Layers,
  ShieldCheck,
  Sparkles,
  Zap,
} from 'lucide-react';
import type { ArchitectureResponse, ExecutiveOverviewResponse, PlatformMeta } from '../types/api';
import { AnimatedCounter } from '../components/ui/AnimatedCounter';
import { GlassCard } from '../components/ui/GlassCard';
import { StatusBadge } from '../components/ui/StatusBadge';
import { InteractiveArchitectureFlow } from '../components/architecture/InteractiveArchitectureFlow';
import type { NavSectionId } from '../components/layout/Sidebar';

interface LandingPageProps {
  meta: PlatformMeta | null;
  overview: ExecutiveOverviewResponse | null;
  architecture: ArchitectureResponse | null;
  onEnterWorkspace: (section?: NavSectionId) => void;
}

const CAPABILITY_PILLARS = [
  {
    icon: Layers,
    title: 'Medallion Engineering',
    desc: 'Real Bronze validation, Silver deduplication & z-score anomaly enrichment, and Gold Parquet KPI rollups.',
    accent: 'bg-blue-50 text-blue-600 border-blue-200',
    topBar: 'from-blue-500 to-cyan-500',
  },
  {
    icon: BrainCircuit,
    title: 'Grounded AI Copilot',
    desc: 'Separates Observed Facts, Interpretations, Prioritized Actions, and Assumptions with transparent fallback.',
    accent: 'bg-violet-50 text-violet-600 border-violet-200',
    topBar: 'from-violet-500 to-indigo-500',
  },
  {
    icon: Database,
    title: 'Databricks Ready',
    desc: 'Pluggable SQL Warehouse, Model Serving, Lakeflow DABs, and read-only preflight discovery scripts.',
    accent: 'bg-teal-50 text-teal-600 border-teal-200',
    topBar: 'from-teal-500 to-emerald-500',
  },
  {
    icon: ShieldCheck,
    title: 'Enterprise Reliability',
    desc: 'Full offline synthetic mode, request latency telemetry, quarantine guards, and CSV/JSON exports.',
    accent: 'bg-orange-50 text-orange-600 border-orange-200',
    topBar: 'from-orange-500 to-amber-500',
  },
];

export function LandingPage({
  meta,
  overview,
  architecture,
  onEnterWorkspace,
}: LandingPageProps) {
  const kpiVolume = overview?.kpis[0]?.value ?? 0;
  const kpiSla = overview?.kpis[1]?.value ?? 0;
  const kpiDq = overview?.kpis[3]?.value ?? 0;

  return (
    <div className="min-h-screen light-canvas-bg relative overflow-hidden">
      {/* Subtle architectural dot backdrop */}
      <div className="absolute inset-0 dot-grid-bg opacity-65 pointer-events-none" />

      {/* Top Navigation */}
      <header className="relative z-10 border-b border-slate-200/70 bg-white/80 backdrop-blur-xl">
        <div className="mx-auto max-w-7xl px-6 py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-indigo-600 to-cyan-500 text-white shadow-glowBlue">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <span className="font-display text-lg font-bold tracking-tight text-slate-900 block leading-none">
                {meta?.brand_name ?? 'AetherIQ'}
              </span>
              <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-blue-600">
                {meta?.brand_subtitle ?? 'Enterprise AI & Data Intelligence'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            {meta && (
              <StatusBadge tone={meta.is_synthetic ? 'synthetic' : 'healthy'} pulse>
                {meta.is_synthetic ? 'SYNTHETIC REFERENCE PACK' : 'LIVE DATA'}
              </StatusBadge>
            )}
            <button
              type="button"
              onClick={() => onEnterWorkspace('overview')}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-glowBlue hover:brightness-110 transition-all"
            >
              Launch Command Center
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="relative z-10 mx-auto max-w-7xl px-6 pt-10 pb-20 space-y-14">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="lg:col-span-7 space-y-6"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-white/90 px-3.5 py-1.5 text-xs font-mono font-semibold uppercase tracking-wider text-blue-700 shadow-sm">
              <Zap className="h-3.5 w-3.5 text-blue-600" />
              {meta?.hero_eyebrow ?? 'MODULAR ENTERPRISE INTELLIGENCE FOUNDATION'}
            </div>

            <h1 className="font-display text-4xl sm:text-5xl lg:text-[54px] font-bold tracking-tight text-slate-900 leading-[1.08]">
              Turn Raw Enterprise Data Into{' '}
              <span className="bg-gradient-to-r from-blue-600 via-violet-600 to-teal-600 bg-clip-text text-transparent">
                Explainable Decisions
              </span>
            </h1>

            <p className="text-base sm:text-lg text-slate-600 max-w-2xl leading-relaxed">
              {meta?.hero_description ??
                'A production-grade Medallion Data Engineering & Grounded AI Copilot foundation built for rapid adaptation to any enterprise problem statement.'}
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <button
                type="button"
                onClick={() => onEnterWorkspace('overview')}
                className="inline-flex items-center gap-2.5 rounded-xl bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600 px-6 py-3.5 text-sm font-semibold text-white shadow-glowBlue hover:brightness-110 transition-all"
              >
                Enter Command Center
                <ArrowRight className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => onEnterWorkspace('ai-center')}
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3.5 text-sm font-semibold text-slate-800 shadow-sm hover:border-violet-300 hover:bg-violet-50/40 transition-all"
              >
                <BrainCircuit className="h-4 w-4 text-violet-600" />
                Open AI Intelligence Center
              </button>
              <button
                type="button"
                onClick={() => onEnterWorkspace('architecture')}
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3.5 text-sm font-semibold text-slate-800 shadow-sm hover:border-teal-300 hover:bg-teal-50/40 transition-all"
              >
                <GitBranch className="h-4 w-4 text-teal-600" />
                Explore Pipeline Flow
              </button>
            </div>
          </motion.div>

          {/* Right: Bento Telemetry Showcase */}
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.45, delay: 0.08 }}
            className="lg:col-span-5 grid grid-cols-2 gap-4"
          >
            {/* Featured Royal Blue -> Violet Bento Card */}
            <div className="rounded-2xl bg-gradient-to-br from-blue-600 via-indigo-600 to-violet-600 p-5 text-white shadow-glowBlue">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono uppercase tracking-wider text-blue-100">
                  Validated Rows
                </span>
                <Activity className="h-4 w-4 text-cyan-200" />
              </div>
              <p className="font-display text-2xl sm:text-3xl font-bold mt-2.5">
                <AnimatedCounter value={kpiVolume} />
              </p>
              <p className="text-xs text-blue-100 mt-1.5">Silver Parquet Layer</p>
            </div>

            <GlassCard hover className="p-5 border-t-4 border-t-teal-500">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono uppercase text-slate-500">
                  7d SLA Compliance
                </span>
                <CheckCircle2 className="h-4 w-4 text-teal-600" />
              </div>
              <p className="font-display text-2xl sm:text-3xl font-bold text-slate-900 mt-2.5">
                <AnimatedCounter value={kpiSla} formatter={(v) => `${v.toFixed(1)}%`} />
              </p>
              <p className="text-xs font-medium text-teal-600 mt-1.5">Gold KPI Aggregation</p>
            </GlassCard>

            <GlassCard hover className="p-5 border-t-4 border-t-emerald-500">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono uppercase text-slate-500">
                  Data Quality Score
                </span>
                <ShieldCheck className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="font-display text-2xl sm:text-3xl font-bold text-slate-900 mt-2.5">
                <AnimatedCounter value={kpiDq} formatter={(v) => `${v.toFixed(1)}%`} />
              </p>
              <p className="text-xs font-medium text-emerald-600 mt-1.5">5 Active DQ Rules</p>
            </GlassCard>

            <GlassCard hover className="p-5 border-t-4 border-t-violet-500">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono uppercase text-slate-500">
                  AI Engine Mode
                </span>
                <BrainCircuit className="h-4 w-4 text-violet-600" />
              </div>
              <p className="font-display text-base font-bold text-slate-900 mt-2.5 leading-snug">
                {meta?.ai_engine_mode === 'rule_based_analytical_engine'
                  ? 'Deterministic Fallback'
                  : 'LLM Serving'}
              </p>
              <p className="text-xs font-medium text-violet-600 mt-1.5">
                Zero-Hallucination Contract
              </p>
            </GlassCard>
          </motion.div>
        </div>

        {/* 4 Color-Accented Capability Pillars */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {CAPABILITY_PILLARS.map((pillar, idx) => {
            const Icon = pillar.icon;
            return (
              <GlassCard
                key={pillar.title}
                hover
                delay={idx * 0.05}
                className="relative overflow-hidden p-5"
              >
                <div className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${pillar.topBar}`} />
                <div
                  className={`flex h-10 w-10 items-center justify-center rounded-xl border mb-3.5 ${pillar.accent}`}
                >
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-display text-base font-semibold text-slate-900">
                  {pillar.title}
                </h3>
                <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{pillar.desc}</p>
              </GlassCard>
            );
          })}
        </div>

        {/* Interactive End-to-End Architecture Preview */}
        {architecture && (
          <div className="pt-2">
            <InteractiveArchitectureFlow data={architecture} compact />
          </div>
        )}
      </main>
    </div>
  );
}
