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
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  Compass,
  FlaskConical,
  Lightbulb,
  Send,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import type { AiAnalysisResponse, AiBriefResponse } from '../types/api';
import { apiClient } from '../api/client';
import { GlassCard } from '../components/ui/GlassCard';
import { StatusBadge } from '../components/ui/StatusBadge';
import { AiThinkingIndicator } from '../components/ui/AiThinkingIndicator';
import {
  LIGHT_AXIS_TICK,
  LIGHT_GRID_STROKE,
  LIGHT_TOOLTIP_STYLE,
  MULTI_SERIES_PALETTE,
} from '../components/ui/ChartTooltip';

type WorkflowTab =
  | 'copilot'
  | 'root_cause'
  | 'anomaly_explanation'
  | 'action_plan'
  | 'executive_summary';

export function AiIntelligencePage({ brief }: { brief: AiBriefResponse }) {
  const [activeTab, setActiveTab] = useState<WorkflowTab>('copilot');
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copilotResult, setCopilotResult] = useState<AiAnalysisResponse>(brief.executive_summary);

  const displayedAnalysis: AiAnalysisResponse =
    activeTab === 'copilot'
      ? copilotResult
      : activeTab === 'root_cause'
      ? brief.root_cause_analysis
      : activeTab === 'anomaly_explanation'
      ? brief.anomaly_explanation
      : activeTab === 'action_plan'
      ? brief.action_plan
      : brief.executive_summary;

  const handleSubmit = async (promptText?: string) => {
    const q = (promptText ?? question).trim();
    if (!q) return;
    setLoading(true);
    setError(null);
    setActiveTab('copilot');
    try {
      const res = await apiClient.queryAi(q, 'copilot_qa');
      setCopilotResult(res);
      if (!promptText) setQuestion('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to execute AI query');
    } finally {
      setLoading(false);
    }
  };

  const ml = brief.ml_validation;

  return (
    <div className="space-y-6">
      {/* Data Science ML Validation & Feature Attribution Panel (15% Effort Focus) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <GlassCard className="xl:col-span-6 p-5 space-y-4">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-50 border border-violet-200 text-violet-600">
                <FlaskConical className="h-4.5 w-4.5" />
              </span>
              <div>
                <h3 className="font-display text-base font-bold text-slate-900">
                  ML Anomaly Model Validation
                </h3>
                <p className="text-xs text-slate-500">
                  {ml.model_name} (threshold = {ml.z_threshold}σ, n = {ml.total_evaluated})
                </p>
              </div>
            </div>
            <StatusBadge tone="info">Explainable MAD Z-Score</StatusBadge>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              { label: 'Precision', val: `${(ml.precision * 100).toFixed(1)}%`, cls: 'border-t-blue-500' },
              { label: 'Recall', val: `${(ml.recall * 100).toFixed(1)}%`, cls: 'border-t-teal-500' },
              { label: 'F1-Score', val: `${(ml.f1_score * 100).toFixed(1)}%`, cls: 'border-t-violet-500' },
              { label: 'Accuracy', val: `${(ml.accuracy * 100).toFixed(1)}%`, cls: 'border-t-emerald-500' },
            ].map((m) => (
              <div key={m.label} className={`rounded-xl border border-slate-200 border-t-4 ${m.cls} bg-slate-50/50 p-3`}>
                <span className="text-[11px] font-medium text-slate-500 block">{m.label}</span>
                <span className="font-display text-xl font-bold text-slate-900">{m.val}</span>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-3 flex flex-wrap items-center justify-between gap-2 text-xs font-mono">
            <span className="text-slate-600 font-semibold">Confusion Matrix:</span>
            <div className="flex flex-wrap gap-2">
              <span className="rounded-md bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-emerald-700 font-bold">TP: {ml.tp}</span>
              <span className="rounded-md bg-blue-50 border border-blue-200 px-2 py-0.5 text-blue-700 font-bold">TN: {ml.tn}</span>
              <span className="rounded-md bg-amber-50 border border-amber-200 px-2 py-0.5 text-amber-800 font-bold">FP: {ml.fp}</span>
              <span className="rounded-md bg-rose-50 border border-rose-200 px-2 py-0.5 text-rose-700 font-bold">FN: {ml.fn}</span>
            </div>
          </div>
        </GlassCard>

        <GlassCard className="xl:col-span-6 p-5">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="font-display text-base font-bold text-slate-900">
                Composite Risk Attribution (Top Exception)
              </h3>
              <p className="text-xs text-slate-500">
                Record <span className="font-mono font-semibold text-blue-700">{ml.top_risk_record_id}</span> ({ml.top_risk_line_id}) • Score <strong>{ml.top_risk_score}/100</strong> • Peak feature: <span className="font-mono">{ml.top_risk_feature}</span>
              </p>
            </div>
          </div>
          <div className="h-44 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={brief.top_feature_attributions} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={LIGHT_GRID_STROKE} />
                <XAxis type="number" domain={[0, 35]} tick={LIGHT_AXIS_TICK} />
                <YAxis type="category" dataKey="component" width={190} tick={{ fontSize: 10, fill: '#475569' }} />
                <Tooltip contentStyle={LIGHT_TOOLTIP_STYLE} />
                <Bar dataKey="contribution_pts" name="Risk Points" radius={[0, 6, 6, 0]}>
                  {brief.top_feature_attributions.map((_, idx) => (
                    <Cell key={`attr-${idx}`} fill={MULTI_SERIES_PALETTE[idx % MULTI_SERIES_PALETTE.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Signature Light AI Copilot Studio Header */}
      <GlassCard variant="ai" className="p-5 lg:p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-blue-600 text-white shadow-glowBlue">
              <BrainCircuit className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-display text-base sm:text-lg font-bold text-slate-900">
                Grounded AI Incident Copilot
              </h2>
              <p className="text-xs text-slate-600">
                Databricks AI Gateway ready (`system.ai.claude-haiku-5-5`) with transparent deterministic fallback.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <StatusBadge tone={displayedAnalysis.engine_mode === 'rule_based_analytical_engine' ? 'fallback' : 'llm'}>
              {displayedAnalysis.engine_label}
            </StatusBadge>
            <StatusBadge tone="synthetic">Synthetic MES + ERP</StatusBadge>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void handleSubmit();
          }}
          className="flex flex-col sm:flex-row gap-2.5"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about contract violations, schema drift, ERP reconciliation, or ML risk scores..."
            className="flex-1 rounded-xl border border-indigo-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 shadow-sm focus:outline-none focus:border-blue-500"
          />
          <button
            type="submit"
            disabled={loading || question.trim().length < 2}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-5 py-3 text-sm font-semibold text-white shadow-glowBlue hover:brightness-110 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Analyze
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-mono font-semibold uppercase text-slate-500">Quick Prompts:</span>
          {brief.starter_prompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => void handleSubmit(prompt)}
              className="rounded-lg border border-indigo-200/80 bg-white/90 px-3 py-1.5 text-xs font-medium text-slate-700 hover:border-blue-400 hover:text-blue-700"
            >
              {prompt}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap gap-2 pt-3 border-t border-indigo-100">
          {(
            [
              { id: 'copilot', label: 'Interactive Q&A Result' },
              { id: 'root_cause', label: 'Incident Root Cause' },
              { id: 'anomaly_explanation', label: 'ML Anomaly Deep-Dive' },
              { id: 'action_plan', label: 'Safe Action Plan' },
              { id: 'executive_summary', label: 'Executive Summary' },
            ] as const
          ).map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition-all ${
                activeTab === tab.id
                  ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-sm'
                  : 'bg-white border border-slate-200 text-slate-600 hover:text-slate-900'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </GlassCard>

      {loading && <AiThinkingIndicator />}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      )}

      {!loading && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <GlassCard className="xl:col-span-8 p-5 flex flex-col justify-center">
              <span className="text-xs font-mono font-semibold uppercase tracking-wider text-blue-700 mb-1.5">
                Query: {displayedAnalysis.query}
              </span>
              <p className="text-base font-medium text-slate-900 leading-relaxed">
                {displayedAnalysis.summary}
              </p>
            </GlassCard>

            <div className="xl:col-span-4 rounded-2xl bg-gradient-to-br from-blue-600 via-indigo-600 to-violet-600 p-5 text-white shadow-glowBlue">
              <p className="text-xs font-mono uppercase tracking-wider text-blue-100">
                Projected Business Impact
              </p>
              <div className="mt-3 grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-white/15 p-2.5">
                  <span className="text-[11px] text-blue-100 block">Recoverable Exposure</span>
                  <span className="font-display text-xl font-bold">
                    ${(displayedAnalysis.business_impact.estimated_recoverable_cost_usd ?? 0).toLocaleString()}
                  </span>
                </div>
                <div className="rounded-xl bg-white/15 p-2.5">
                  <span className="text-[11px] text-blue-100 block">Trust Uplift</span>
                  <span className="font-display text-xl font-bold text-emerald-200">
                    +{displayedAnalysis.business_impact.sla_recovery_potential_pct ?? 0}%
                  </span>
                </div>
              </div>
              <p className="text-xs text-blue-50 mt-3 leading-relaxed">
                {displayedAnalysis.business_impact.narrative}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <GlassCard className="xl:col-span-7 p-5 space-y-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-4.5 w-4.5 text-teal-600" />
                <h3 className="font-display text-base font-bold text-slate-900">Observed Facts (Verified Evidence)</h3>
              </div>
              <div className="space-y-2.5">
                {displayedAnalysis.observed_facts.map((fact, idx) => (
                  <div key={idx} className="rounded-xl border border-teal-200/80 border-l-4 border-l-teal-500 bg-teal-50/35 p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                      <span className="text-xs font-mono font-bold text-teal-800">{fact.metric_name}: {fact.metric_value}</span>
                      <span className="rounded-md bg-white border border-teal-200 px-2 py-0.5 text-[10px] font-mono font-semibold text-teal-700">{fact.source_layer}</span>
                    </div>
                    <p className="text-xs text-slate-700">{fact.claim}</p>
                  </div>
                ))}
              </div>
            </GlassCard>

            <div className="xl:col-span-5 space-y-5">
              <GlassCard className="p-5 space-y-3">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4.5 w-4.5 text-blue-600" />
                  <h3 className="font-display text-base font-bold text-slate-900">Analytical Interpretations</h3>
                </div>
                <ul className="space-y-2 text-xs text-slate-700">
                  {displayedAnalysis.interpretations.map((item, i) => (
                    <li key={i} className="rounded-xl border border-blue-100 bg-blue-50/40 p-3 flex items-start gap-2">
                      <Compass className="h-4 w-4 text-blue-600 shrink-0 mt-0.5" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </GlassCard>
              <GlassCard className="p-5 space-y-2 bg-amber-50/35 border-amber-200/80">
                <div className="flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 text-amber-600" />
                  <h3 className="font-display text-sm font-bold text-slate-900">Explicit Assumptions</h3>
                </div>
                <ul className="space-y-1.5 text-xs text-slate-700">
                  {displayedAnalysis.assumptions.map((a, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-amber-500 shrink-0" />
                      <span>{a}</span>
                    </li>
                  ))}
                </ul>
              </GlassCard>
            </div>
          </div>

          <GlassCard className="p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Lightbulb className="h-4.5 w-4.5 text-violet-600" />
              <h3 className="font-display text-base font-bold text-slate-900">Prioritized Safe Action Plan</h3>
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              {displayedAnalysis.recommendations.map((rec, i) => (
                <div key={i} className={`rounded-xl border border-slate-200 border-t-4 ${rec.priority === 'P0' ? 'border-t-rose-500' : rec.priority === 'P1' ? 'border-t-amber-500' : 'border-t-blue-600'} bg-white p-4 shadow-sm flex flex-col justify-between gap-3`}>
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <StatusBadge tone={rec.priority === 'P0' ? 'critical' : rec.priority === 'P1' ? 'warning' : 'info'}>{rec.priority} Priority</StatusBadge>
                      <span className="text-[11px] font-mono text-slate-500">Effort: {rec.effort}</span>
                    </div>
                    <h4 className="font-display text-sm font-bold text-slate-900">{rec.title}</h4>
                    <p className="text-xs text-slate-600 mt-1.5">{rec.action}</p>
                  </div>
                  <div className="pt-2 border-t border-slate-100 text-xs">
                    <div className="flex items-center gap-1.5 text-emerald-700 font-semibold">
                      <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                      <span>{rec.expected_impact}</span>
                    </div>
                    <p className="font-mono text-[11px] text-slate-500 mt-1">Evidence: {rec.supporting_metric}</p>
                  </div>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      )}
    </div>
  );
}
