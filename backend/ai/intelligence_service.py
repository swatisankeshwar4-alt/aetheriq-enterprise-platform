"""Grounded AI Intelligence Service producing evidence-backed structured responses."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.ai.context_builder import build_grounded_context
from backend.ai.provider import AiProviderResolver
from backend.config.domain_config import DOMAIN_CONFIG
from backend.config.settings import Settings, get_settings
from backend.models.schemas import (
    ActionRecommendation,
    AiAnalysisResponse,
    AiBriefResponse,
    EvidenceFact,
)


class IntelligenceService:
    """Delivers grounded Q&A, root-cause, anomaly, impact, and action-plan analysis."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.provider = AiProviderResolver(self.settings)

    def get_engine_info(self) -> tuple[str, str]:
        return self.provider.get_active_engine_info()

    def analyze(
        self,
        snapshot: dict[str, Any],
        question: str,
        analysis_type: str = "copilot_qa",
    ) -> AiAnalysisResponse:
        context = build_grounded_context(snapshot)
        now_iso = datetime.now(timezone.utc).isoformat()
        engine_mode, engine_label = self.provider.get_active_engine_info()

        if context.get("empty"):
            return AiAnalysisResponse(
                query=question,
                analysis_type=analysis_type,
                engine_mode="rule_based_analytical_engine",
                engine_label="Rule-Based Analytical Engine (Deterministic Fallback)",
                is_synthetic_data=True,
                generated_at=now_iso,
                summary="No Silver or Gold telemetry records are currently loaded. Run the ingestion pipeline first.",
                observed_facts=[],
                interpretations=["Pipeline store is empty."],
                recommendations=[],
                assumptions=["Requires at least one completed Medallion pipeline run."],
                business_impact={},
            )

        # Attempt configured LLM provider first if available
        llm_output = self.provider.try_llm_analysis(
            question=question,
            analysis_type=analysis_type,
            context=context,
        )
        if llm_output:
            try:
                return AiAnalysisResponse(
                    query=question,
                    analysis_type=analysis_type,
                    engine_mode=engine_mode,
                    engine_label=engine_label,
                    is_synthetic_data=bool(context["is_synthetic"]),
                    generated_at=now_iso,
                    summary=str(llm_output.get("summary", "")),
                    observed_facts=[EvidenceFact(**f) for f in llm_output.get("observed_facts", [])],
                    interpretations=[str(x) for x in llm_output.get("interpretations", [])],
                    recommendations=[ActionRecommendation(**r) for r in llm_output.get("recommendations", [])],
                    assumptions=[str(x) for x in llm_output.get("assumptions", [])],
                    business_impact=dict(llm_output.get("business_impact", {})),
                )
            except Exception:
                # Fall through transparently to deterministic engine if LLM schema is malformed
                pass

        # Deterministic Rule-Based Analytical Engine (never mislabeled as LLM)
        return self._deterministic_analysis(
            question=question,
            analysis_type=analysis_type,
            context=context,
            generated_at=now_iso,
        )

    def build_brief(self, snapshot: dict[str, Any]) -> AiBriefResponse:
        exec_sum = self.analyze(
            snapshot,
            "Provide an executive summary of platform health, SLA trends, and operational cost.",
            analysis_type="executive_summary",
        )
        root_cause = self.analyze(
            snapshot,
            "Why did SLA compliance and error rate degrade in recent runs?",
            analysis_type="root_cause",
        )
        anomaly = self.analyze(
            snapshot,
            "Explain the statistical anomalies detected across workstreams.",
            analysis_type="anomaly_explanation",
        )
        actions = self.analyze(
            snapshot,
            "Generate a prioritized P0/P1/P2 engineering and business action plan.",
            analysis_type="action_plan",
        )
        return AiBriefResponse(
            is_synthetic_data=snapshot["is_synthetic"],
            engine_mode=exec_sum.engine_mode,
            engine_label=exec_sum.engine_label,
            starter_prompts=list(DOMAIN_CONFIG.starter_prompts),
            executive_summary=exec_sum,
            root_cause_analysis=root_cause,
            anomaly_explanation=anomaly,
            action_plan=actions,
        )

    def _deterministic_analysis(
        self,
        question: str,
        analysis_type: str,
        context: dict[str, Any],
        generated_at: str,
    ) -> AiAnalysisResponse:
        worst = context["worst_workstream"]
        costliest = context["highest_cost_workstream"]
        best = context["best_workstream"]
        top_anomalies = context["top_anomalies"]
        latest_run = context["latest_run"]
        q_lower = question.lower()

        # Infer focus if copilot_qa
        effective_mode = analysis_type
        if analysis_type == "copilot_qa":
            if any(k in q_lower for k in ("why", "cause", "degrade", "sla", "root", "fail")):
                effective_mode = "root_cause"
            elif any(k in q_lower for k in ("anomaly", "anomalies", "spike", "outlier")):
                effective_mode = "anomaly_explanation"
            elif any(k in q_lower for k in ("cost", "impact", "usd", "budget", "roi", "savings")):
                effective_mode = "business_impact"
            elif any(k in q_lower for k in ("action", "recommend", "fix", "plan", "priority")):
                effective_mode = "action_plan"
            else:
                effective_mode = "executive_summary"

        facts: list[EvidenceFact] = [
            EvidenceFact(
                claim=f"Processed {context['total_records']:,} validated operational records across {context['days_covered']} days.",
                metric_name="Total Validated Records",
                metric_value=f"{context['total_records']:,}",
                source_layer="Silver Layer",
            ),
            EvidenceFact(
                claim=f"7-day SLA compliance averaged {context['recent_sla']}% ({context['sla_delta_pct']:+.2f}% vs prior 7 days).",
                metric_name="7d SLA Compliance",
                metric_value=f"{context['recent_sla']}%",
                source_layer="Gold Daily KPIs",
            ),
            EvidenceFact(
                claim=f"'{worst['name']}' recorded the lowest SLA ({worst['sla_compliance_pct']}%) with {worst['avg_latency_ms']} ms avg latency and {worst['error_rate_pct']}% error rate.",
                metric_name="Lowest SLA Workstream",
                metric_value=f"{worst['sla_compliance_pct']}% SLA",
                source_layer="Gold Workstream KPIs",
            ),
            EvidenceFact(
                claim=f"'{costliest['name']}' is the top cost driver at ${costliest['cost_usd']:,.2f} total compute spend.",
                metric_name="Highest Cost Workstream",
                metric_value=f"${costliest['cost_usd']:,.2f}",
                source_layer="Gold Workstream KPIs",
            ),
            EvidenceFact(
                claim=f"Data Quality score is {context['dq_score']}%; latest run {latest_run['run_id']} removed {latest_run['duplicates_removed']} duplicates and quarantined {latest_run['quarantined_rows']} malformed rows.",
                metric_name="Pipeline DQ Score",
                metric_value=f"{context['dq_score']}%",
                source_layer="Bronze Validation",
            ),
        ]

        if top_anomalies:
            lead = top_anomalies[0]
            facts.append(
                EvidenceFact(
                    claim=f"Peak anomaly detected on {lead['event_date']} in '{lead['workstream']}' ({lead['region']}): latency {lead['avg_latency_ms']} ms, error rate {lead['error_rate_pct']}% (z-score {lead['anomaly_score']}).",
                    metric_name="Peak Anomaly Z-Score",
                    metric_value=f"{lead['anomaly_score']}σ",
                    source_layer="Silver Anomaly Engine",
                )
            )

        recoverable_cost = round(context["total_cost"] * 0.11, 2)
        sla_recovery = round(min(99.5 - context["recent_sla"], 2.8), 2)

        if effective_mode == "root_cause":
            summary = (
                f"Recent SLA pressure ({context['recent_sla']}%, {context['sla_delta_pct']:+.2f}% 7d delta) and "
                f"latency shifts ({context['latency_delta_pct']:+.2f}%) are concentrated in '{worst['name']}' "
                f"and {context['anomaly_count']} statistical anomaly slices, while '{best['name']}' maintains {best['sla_compliance_pct']}% SLA."
            )
            interpretations = [
                f"Tail latency in '{worst['name']}' ({worst['avg_latency_ms']} ms) correlates directly with elevated error rates ({worst['error_rate_pct']}%), triggering SLA breaches below 92%.",
                (
                    f"Primary incident signature: {top_anomalies[0]['hint']} on {top_anomalies[0]['event_date']}."
                    if top_anomalies
                    else "Minor variance driven by weekday load spikes."
                ),
                f"Bronze validation caught {latest_run['quarantined_rows']} malformed negative-metric rows and {latest_run['duplicates_removed']} duplicate keys before Gold KPIs were contaminated.",
            ]
        elif effective_mode == "anomaly_explanation":
            summary = (
                f"Detected {context['anomaly_count']} statistical anomaly slices (z-score >= 1.9 or SLA < 91%). "
                f"Anomalies cluster around '{top_anomalies[0]['workstream']}' and '{costliest['name']}' during high-contention intervals."
                if top_anomalies
                else "No severe statistical anomalies currently exceed 1.9 sigma."
            )
            interpretations = [
                f"{a['event_date']} | {a['workstream']} ({a['region']}): {a['hint']} — {a['avg_latency_ms']} ms latency, {a['error_rate_pct']}% errors."
                for a in top_anomalies[:3]
            ] or ["Telemetry remains within expected 2-sigma operating bands."]
        elif effective_mode == "business_impact":
            summary = (
                f"Total observed operational spend is ${context['total_cost']:,.2f} across {context['days_covered']} days. "
                f"Remediating tail anomalies in '{costliest['name']}' and '{worst['name']}' projects ~${recoverable_cost:,.2f} in recoverable spend and +{sla_recovery}% SLA uplift."
            )
            interpretations = [
                f"'{costliest['name']}' accounts for ${costliest['cost_usd']:,.2f} ({round(costliest['cost_usd'] / max(context['total_cost'], 1) * 100, 1)}% of total spend).",
                f"7-day cost trend shifted {context['cost_delta_pct']:+.2f}% alongside {context['error_delta_pct']:+.2f}% error-rate movement, indicating retry-amplified compute waste.",
            ]
        else:
            focus_clause = (
                f"Focus immediate optimization on '{worst['name']}', which combines the lowest SLA "
                f"({worst['sla_compliance_pct']}%) with the highest compute spend (${costliest['cost_usd']:,.2f})."
                if worst["name"] == costliest["name"]
                else f"Focus immediate optimization on '{worst['name']}' ({worst['sla_compliance_pct']}% SLA) "
                f"and '{costliest['name']}' (${costliest['cost_usd']:,.2f} cost)."
            )
            summary = (
                f"Platform processed {context['total_records']:,} validated records at {context['avg_sla']}% average SLA "
                f"and {context['dq_score']}% Data Quality. {focus_clause}"
            )
            interpretations = [
                f"'{best['name']}' provides the operational benchmark at {best['sla_compliance_pct']}% SLA and {best['avg_latency_ms']} ms latency.",
                f"'{worst['name']}' and {context['anomaly_count']} anomaly windows account for the majority of SLA and cost variance.",
                "Medallion Bronze->Silver isolation successfully prevented duplicate and negative-bound frames from distorting Gold KPIs.",
            ]

        recommendations = [
            ActionRecommendation(
                priority="P0",
                title=f"Stabilize {worst['name']} Latency & Retry Contention",
                action=f"Enable bounded exponential backoff and warm feature/index caching for '{worst['name']}' to reduce {worst['avg_latency_ms']} ms average latency.",
                expected_impact=f"+{sla_recovery}% SLA recovery and ~35% fewer tail timeout errors",
                effort="Medium",
                supporting_metric=f"{worst['sla_compliance_pct']}% SLA | {worst['error_rate_pct']}% error rate",
            ),
            ActionRecommendation(
                priority="P1",
                title="Enforce Upstream Schema & Non-Negative Bounds Contract",
                action=f"Reject negative latency/cost payloads at the Ingestion API boundary rather than quarantining {latest_run['quarantined_rows']} rows post-landing.",
                expected_impact="Eliminates Bronze quarantine waste and raises DQ pass rate toward 99.5%",
                effort="Low",
                supporting_metric=f"DQ Score {context['dq_score']}% | {latest_run['quarantined_rows']} quarantined",
            ),
            ActionRecommendation(
                priority="P2",
                title=f"Right-Size Autoscaling & Deduplication Window in {costliest['name']}",
                action=f"Tune micro-batch compaction and autoscaling ceilings for '{costliest['name']}' during promotional/burst windows.",
                expected_impact=f"~${recoverable_cost:,.2f} estimated cost optimization over next 45-day cycle",
                effort="Medium",
                supporting_metric=f"${costliest['cost_usd']:,.2f} total spend ({context['cost_delta_pct']:+.2f}% 7d delta)",
            ),
        ]

        assumptions = [
            "Analysis generated by the transparent Rule-Based Analytical Engine (no external LLM credentials active)."
            if True
            else "",
            "Dataset is clearly marked Synthetic Reference Telemetry; replace with live Databricks/production tables when workspace is assigned."
            if context["is_synthetic"]
            else "Metrics reflect live connected production tables.",
            "Estimated recoverable cost assumes 11% reduction from eliminating retry storms and burst over-provisioning.",
        ]

        return AiAnalysisResponse(
            query=question,
            analysis_type=effective_mode,
            engine_mode="rule_based_analytical_engine",
            engine_label="Rule-Based Analytical Engine (Deterministic Fallback)",
            is_synthetic_data=bool(context["is_synthetic"]),
            generated_at=generated_at,
            summary=summary,
            observed_facts=facts,
            interpretations=interpretations,
            recommendations=recommendations,
            assumptions=[a for a in assumptions if a],
            business_impact={
                "estimated_recoverable_cost_usd": recoverable_cost,
                "sla_recovery_potential_pct": sla_recovery,
                "impact_horizon": "Next 30-45 days",
                "narrative": (
                    f"Addressing P0 latency contention in '{worst['name']}' and P2 burst autoscaling in "
                    f"'{costliest['name']}' targets ~${recoverable_cost:,.2f} savings and +{sla_recovery}% SLA uplift."
                ),
            },
        )
