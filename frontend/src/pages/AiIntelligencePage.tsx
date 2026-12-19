import { useState } from 'react';
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  Compass,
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

  return (
    <div className="space-y-6">
      {/* Signature Light AI Copilot Studio Header */}
      <GlassCard variant="ai" className="p-5 lg:p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-blue-600 text-white shadow-glowBlue">
              <BrainCircuit className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-display text-base sm:text-lg font-bold text-slate-900">
                Grounded AI Intelligence Copilot
              </h2>
              <p className="text-xs text-slate-600">
                Every claim is anchored to Silver/Gold metrics and explicitly separates Facts, Interpretations, Actions, and Assumptions.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <StatusBadge
              tone={
                displayedAnalysis.engine_mode === 'rule_based_analytical_engine'
                  ? 'fallback'
                  : 'llm'
              }
            >
              {displayedAnalysis.engine_label}
            </StatusBadge>
            {displayedAnalysis.is_synthetic_data && (
              <StatusBadge tone="synthetic">Synthetic Telemetry Context</StatusBadge>
            )}
          </div>
        </div>

        {/* Natural Language Question Form */}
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
            placeholder="Ask anything about SLA drops, latency spikes, data quality, cost drivers, or action plans..."
            className="flex-1 rounded-xl border border-indigo-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 shadow-sm focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15"
          />
          <button
            type="submit"
            disabled={loading || question.trim().length < 2}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-5 py-3 text-sm font-semibold text-white shadow-glowBlue hover:brightness-110 disabled:opacity-50 transition-all"
          >
            <Send className="h-4 w-4" />
            Analyze
          </button>
        </form>

        {/* Starter Prompt Chips */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-mono font-semibold uppercase text-slate-500">
            Quick Prompts:
          </span>
          {brief.starter_prompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => void handleSubmit(prompt)}
              className="rounded-lg border border-indigo-200/80 bg-white/90 px-3 py-1.5 text-xs font-medium text-slate-700 hover:border-blue-400 hover:text-blue-700 hover:bg-blue-50/50 transition-colors"
            >
              {prompt}
            </button>
          ))}
        </div>

        {/* Mode Tabs */}
        <div className="flex flex-wrap gap-2 pt-3 border-t border-indigo-100">
          {(
            [
              { id: 'copilot', label: 'Interactive Q&A Result' },
              { id: 'root_cause', label: 'Root Cause Analysis' },
              { id: 'anomaly_explanation', label: 'Anomaly Explanations' },
              { id: 'action_plan', label: 'Prioritized Action Plan' },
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
                  : 'bg-white border border-slate-200 text-slate-600 hover:text-slate-900 hover:border-blue-300'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </GlassCard>

      {loading && <AiThinkingIndicator />}

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Structured 4-Part Evidence-Backed Analysis */}
      {!loading && (
        <div className="space-y-5">
          {/* Executive Summary + Vibrant Projected Business Impact */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <GlassCard className="xl:col-span-8 p-5 flex flex-col justify-center">
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-mono font-semibold uppercase tracking-wider text-blue-700">
                  Query: {displayedAnalysis.query}
                </span>
                <span className="text-[11px] font-mono text-slate-500 bg-slate-100 px-2 py-0.5 rounded-md">
                  Mode: {displayedAnalysis.analysis_type}
                </span>
              </div>
              <p className="text-base font-medium text-slate-900 leading-relaxed">
                {displayedAnalysis.summary}
              </p>
            </GlassCard>

            <div className="xl:col-span-4 rounded-2xl bg-gradient-to-br from-blue-600 via-indigo-600 to-violet-600 p-5 text-white shadow-glowBlue">
              <p className="text-xs font-mono uppercase tracking-wider text-blue-100">
                Projected Business Impact
              </p>
              <div className="mt-3 grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-white/15 p-2.5 backdrop-blur-sm">
                  <span className="text-[11px] text-blue-100 block">Recoverable Spend</span>
                  <span className="font-display text-xl font-bold text-white">
                    $
                    {(
                      displayedAnalysis.business_impact.estimated_recoverable_cost_usd ?? 0
                    ).toLocaleString()}
                  </span>
                </div>
                <div className="rounded-xl bg-white/15 p-2.5 backdrop-blur-sm">
                  <span className="text-[11px] text-blue-100 block">SLA Uplift Potential</span>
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

          {/* Observed Facts & Interpretations */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <GlassCard className="xl:col-span-7 p-5 space-y-3">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-50 border border-teal-200 text-teal-700">
                  <ShieldCheck className="h-4 w-4" />
                </span>
                <h3 className="font-display text-base font-bold text-slate-900">
                  Observed Facts (Verified Data)
                </h3>
              </div>
              <div className="space-y-2.5">
                {displayedAnalysis.observed_facts.map((fact, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-teal-200/80 border-l-4 border-l-teal-500 bg-teal-50/35 p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                      <span className="text-xs font-mono font-bold text-teal-800">
                        {fact.metric_name}: {fact.metric_value}
                      </span>
                      <span className="rounded-md bg-white border border-teal-200 px-2 py-0.5 text-[10px] font-mono font-semibold text-teal-700">
                        {fact.source_layer}
                      </span>
                    </div>
                    <p className="text-xs text-slate-700">{fact.claim}</p>
                  </div>
                ))}
              </div>
            </GlassCard>

            <div className="xl:col-span-5 space-y-5">
              <GlassCard className="p-5 space-y-3">
                <div className="flex items-center gap-2">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-50 border border-blue-200 text-blue-600">
                    <Sparkles className="h-4 w-4" />
                  </span>
                  <h3 className="font-display text-base font-bold text-slate-900">
                    Analytical Interpretations
                  </h3>
                </div>
                <ul className="space-y-2.5 text-xs text-slate-700 leading-relaxed">
                  {displayedAnalysis.interpretations.map((item, i) => (
                    <li
                      key={i}
                      className="rounded-xl border border-blue-100 bg-blue-50/40 p-3 flex items-start gap-2.5"
                    >
                      <Compass className="h-4 w-4 text-blue-600 shrink-0 mt-0.5" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </GlassCard>

              <GlassCard className="p-5 space-y-2.5 bg-amber-50/35 border-amber-200/80">
                <div className="flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 text-amber-600" />
                  <h3 className="font-display text-sm font-bold text-slate-900">
                    Explicit Assumptions & Provenance
                  </h3>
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

          {/* Prioritized Action Plan */}
          <GlassCard className="p-5 space-y-4">
            <div className="flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-violet-50 border border-violet-200 text-violet-600">
                <Lightbulb className="h-4 w-4" />
              </span>
              <h3 className="font-display text-base font-bold text-slate-900">
                Prioritized Action Plan
              </h3>
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              {displayedAnalysis.recommendations.map((rec, i) => {
                const topAccent =
                  rec.priority === 'P0'
                    ? 'border-t-rose-500'
                    : rec.priority === 'P1'
                    ? 'border-t-amber-500'
                    : 'border-t-blue-600';
                return (
                  <div
                    key={i}
                    className={`rounded-xl border border-slate-200 border-t-4 ${topAccent} bg-white p-4 shadow-sm flex flex-col justify-between gap-3`}
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2 mb-2">
                        <StatusBadge
                          tone={
                            rec.priority === 'P0'
                              ? 'critical'
                              : rec.priority === 'P1'
                              ? 'warning'
                              : 'info'
                          }
                        >
                          {rec.priority} Priority
                        </StatusBadge>
                        <span className="text-[11px] font-mono text-slate-500">
                          Effort: {rec.effort}
                        </span>
                      </div>
                      <h4 className="font-display text-sm font-bold text-slate-900">{rec.title}</h4>
                      <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{rec.action}</p>
                    </div>

                    <div className="pt-3 border-t border-slate-100 space-y-1 text-xs">
                      <div className="flex items-center gap-1.5 text-emerald-700 font-semibold">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                        <span>{rec.expected_impact}</span>
                      </div>
                      <p className="font-mono text-[11px] text-slate-500">
                        Evidence: {rec.supporting_metric}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          </GlassCard>
        </div>
      )}
    </div>
  );
}
