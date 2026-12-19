"""Grounded AI Incident Explanation Service for DE-075 Manufacturing Data Contracts."""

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
    FeatureAttribution,
    MlValidationSummary,
)


class IntelligenceService:
    """Delivers grounded incident explanations, ML validation summaries, and safe remediation plans."""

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
                summary="No manufacturing lakehouse records loaded yet. Trigger a pipeline run first.",
                observed_facts=[],
                interpretations=["Data store is empty."],
                recommendations=[],
                assumptions=["Requires a completed Bronze -> Silver -> Gold run."],
                business_impact={},
            )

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
                pass

        return self._deterministic_analysis(question, analysis_type, context, now_iso)

    def build_brief(self, snapshot: dict[str, Any]) -> AiBriefResponse:
        exec_sum = self.analyze(
            snapshot,
            "Summarize overall manufacturing contract trust, reconciliation, and production impact.",
            analysis_type="executive_summary",
        )
        root_cause = self.analyze(
            snapshot,
            "What contract violation or fault occurred in the latest run and why?",
            analysis_type="root_cause",
        )
        anomaly = self.analyze(
            snapshot,
            "Explain the ML anomaly model precision, recall, F1, and highest-risk line.",
            analysis_type="anomaly_explanation",
        )
        actions = self.analyze(
            snapshot,
            "Recommend prioritized safe, approval-gated remediation actions.",
            analysis_type="action_plan",
        )
        ml_raw = snapshot.get("ml_validation", {})
        attrs_raw = snapshot.get("top_feature_attributions", [])
        return AiBriefResponse(
            is_synthetic_data=snapshot["is_synthetic"],
            engine_mode=exec_sum.engine_mode,
            engine_label=exec_sum.engine_label,
            starter_prompts=list(DOMAIN_CONFIG.starter_prompts),
            ml_validation=MlValidationSummary(**ml_raw),
            top_feature_attributions=[FeatureAttribution(**a) for a in attrs_raw],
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
        risk_line = context["highest_risk_line"]
        best_line = context["best_line"]
        ml = context["ml_validation"]
        causes = ", ".join(context["root_causes_detected"])
        top_anoms = context["top_anomalies"]
        q = question.lower()

        mode = analysis_type
        if analysis_type == "copilot_qa":
            if any(k in q for k in ("fault", "why", "violation", "drift", "cause", "contract")):
                mode = "root_cause"
            elif any(k in q for k in ("ml", "f1", "precision", "recall", "anomaly", "score", "model")):
                mode = "anomaly_explanation"
            elif any(k in q for k in ("action", "approve", "fix", "recommend", "plan")):
                mode = "action_plan"
            elif any(k in q for k in ("reconcil", "erp", "mes", "value", "impact", "cost")):
                mode = "business_impact"
            else:
                mode = "executive_summary"

        facts = [
            EvidenceFact(
                claim=f"Run {context['run_id']} ({context['scenario']}) achieved {context['contract_trust_score']}% Contract Trust across 6 declarative rules.",
                metric_name="Contract Trust Score",
                metric_value=f"{context['contract_trust_score']}%",
                source_layer="Contract Gate",
            ),
            EvidenceFact(
                claim=f"Ingested {context['bronze_rows']} MES JSON + {context['erp_rows']} ERP CSV rows; quarantined {context['quarantined_rows']} malformed, deduplicated {context['duplicates_removed']} retries, matched {context['recon_match_pct']}% ERP work orders.",
                metric_name="MES ↔ ERP Reconciliation",
                metric_value=f"{context['recon_match_pct']}%",
                source_layer="Bronze -> Silver",
            ),
            EvidenceFact(
                claim=f"Line '{risk_line['line_id']}' carries the highest average ML risk ({risk_line['avg_risk_score']}/100) with {risk_line['oee_pct']}% OEE and ${risk_line['value_at_risk_usd']:,.2f} exposure.",
                metric_name="Highest-Risk Line",
                metric_value=f"{risk_line['avg_risk_score']}/100",
                source_layer="Gold Line KPIs",
            ),
            EvidenceFact(
                claim=f"Modified Z-Score (MAD) model validated against ground truth: Precision={ml.get('precision', 0)}, Recall={ml.get('recall', 0)}, F1={ml.get('f1_score', 0)}, Accuracy={ml.get('accuracy', 0)}.",
                metric_name="ML Anomaly F1-Score",
                metric_value=f"{ml.get('f1_score', 0)}",
                source_layer="Silver ML Scoring",
            ),
            EvidenceFact(
                claim=f"Detected {context['pending_approvals']} pending approval exception(s); raw Bronze evidence preserved with zero silent deletes.",
                metric_name="Value at Risk",
                metric_value=f"${context['value_at_risk_usd']:,.2f}",
                source_layer="Approval Queue",
            ),
        ]

        recoverable = round(context["value_at_risk_usd"] * 0.42, 2)
        if mode == "root_cause":
            summary = (
                f"Run '{context['scenario']}' triggered root-cause classification [{causes}]. "
                f"{context['fault_summary']} {context['quarantined_rows']} malformed row(s) were isolated, "
                f"{context['duplicates_removed']} duplicates deduplicated, and {context['orphan_rows']} orphan order(s) flagged."
            )
        elif mode == "anomaly_explanation":
            summary = (
                f"Robust Modified Z-Score (Median + MAD, threshold={ml.get('z_threshold', 3.5)}σ) flagged "
                f"{context['anomaly_count']} equipment anomalies with Precision={ml.get('precision', 0)}, "
                f"Recall={ml.get('recall', 0)}, and F1={ml.get('f1_score', 0)}. Top-risk line: '{risk_line['line_id']}'."
            )
        elif mode == "business_impact":
            summary = (
                f"MES↔ERP reconciliation stands at {context['recon_match_pct']}% across {context['total_units']:,} units "
                f"(FPY {context['fpy_pct']}%, OEE {context['avg_oee']}%). Total risk-weighted exposure is "
                f"${context['value_at_risk_usd']:,.2f}, with ~${recoverable:,.2f} recoverable via targeted intervention."
            )
        else:
            summary = (
                f"Manufacturing lakehouse run '{context['run_id']}' scored {context['contract_trust_score']}% Contract Trust "
                f"and {context['avg_oee']}% OEE. Classified status: [{causes}]. Focus review on '{risk_line['line_id']}' "
                f"(risk {risk_line['avg_risk_score']}/100) while '{best_line['line_id']}' leads at {best_line['oee_pct']}% OEE."
            )

        interpretations = [
            f"Root-cause separation distinguishes technical retries (duplicates={context['duplicates_removed']}) from source defects (quarantined={context['quarantined_rows']}) and upstream ERP dependency lags (orphans={context['orphan_rows']}).",
            (
                f"Lead ML exception {top_anoms[0]['record_id']} on {top_anoms[0]['line_id']} ({top_anoms[0]['risk_score']}/100): {top_anoms[0]['note']}."
                if top_anoms
                else "All equipment telemetry currently tracks within normal MAD Z-Score bounds."
            ),
            "Preserving raw Bronze JSON/CSV payloads with SHA-256 _record_hash guarantees auditability and safe idempotent replay.",
        ]

        recommendations = [
            ActionRecommendation(
                priority="P0",
                title="Approve Controlled Quarantine or Safe Replay",
                action=f"Use Engineering Workspace Approval Queue to validate dry-run tests on the {context['pending_approvals']} pending violation(s) before notifying MES-Edge-Gateway or SAP-ERP.",
                expected_impact="Blocks defective records from corrupting plant OEE & finance BI with zero data loss",
                effort="Low",
                supporting_metric=f"{context['quarantined_rows']} quarantined | {context['orphan_rows']} orphans",
            ),
            ActionRecommendation(
                priority="P1",
                title=f"Inspect Equipment Drift on {risk_line['line_id']}",
                action=f"Dispatch maintenance check for '{risk_line['line_id']}' focusing on top ML attribution feature '{ml.get('top_risk_feature', 'vibration_mm_s')}'.",
                expected_impact=f"Mitigates up to ${recoverable:,.2f} risk-weighted scrap & SLA exposure",
                effort="Medium",
                supporting_metric=f"Risk {risk_line['avg_risk_score']}/100 | F1={ml.get('f1_score', 0)}",
            ),
            ActionRecommendation(
                priority="P2",
                title="Promote Contract Schema Gate to Producer CI",
                action="Version manufacturing_contracts.yaml in Git so producers validate required column names before publishing JSON/CSV drops.",
                expected_impact="Eliminates unplanned SCHEMA_EVOLUTION breaks before Bronze ingestion",
                effort="Medium",
                supporting_metric=f"Contract Trust {context['contract_trust_score']}%",
            ),
        ]

        assumptions = [
            "Generated by the transparent Rule-Based Analytical Engine (set DATABRICKS_TOKEN in .env to enable live Databricks AI Gateway using system.ai.claude-haiku-5-5).",
            "Synthetic Manufacturing Telemetry (MES JSON + ERP CSV) is used — no confidential customer, employee, or production records exposed.",
            "ML Precision/Recall/F1 are evaluated against deterministic injected ground-truth anomaly labels inside the synthetic dataset.",
            "Recoverable value assumes 42% reduction in scrap/SLA penalty exposure from early intervention.",
        ]

        return AiAnalysisResponse(
            query=question,
            analysis_type=mode,
            engine_mode="rule_based_analytical_engine",
            engine_label="Rule-Based Analytical Engine (Deterministic Fallback)",
            is_synthetic_data=True,
            generated_at=generated_at,
            summary=summary,
            observed_facts=facts,
            interpretations=interpretations,
            recommendations=recommendations,
            assumptions=assumptions,
            business_impact={
                "estimated_recoverable_cost_usd": recoverable,
                "sla_recovery_potential_pct": round(min(100.0 - context["contract_trust_score"] + 1.5, 12.0), 2),
                "impact_horizon": "Next 30-day production cycle",
                "narrative": f"Resolving [{causes}] and inspecting '{risk_line['line_id']}' protects ~${recoverable:,.2f} of risk-weighted order value.",
            },
        )
