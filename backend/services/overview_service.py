"""DE-075 Manufacturing Executive Overview service."""

from __future__ import annotations

from typing import Any
import pandas as pd

from backend.ai.intelligence_service import IntelligenceService
from backend.models.schemas import (
    AlertItem,
    ExecutiveBriefSummary,
    ExecutiveOverviewResponse,
    KpiMetric,
    TrendPoint,
)


def build_executive_overview(
    snapshot: dict[str, Any],
    ai_service: IntelligenceService,
) -> ExecutiveOverviewResponse:
    silver_df: pd.DataFrame = snapshot["silver_df"]
    gold_daily_df: pd.DataFrame = snapshot["gold_daily_df"]
    gold_line_df: pd.DataFrame = snapshot["gold_line_df"]
    latest = snapshot["runs"][0]
    ml_val = snapshot.get("ml_validation", {})

    total_units = int(silver_df["units_produced"].sum())
    total_defects = int(silver_df["defect_units"].sum())
    fpy_pct = round(((total_units - total_defects) / max(total_units, 1)) * 100.0, 2)
    avg_oee = round(float(silver_df["oee_pct"].mean()), 2)
    value_at_risk = round(float(silver_df["value_at_risk_usd"].sum()), 2)
    dq_score = float(snapshot["dq_score"])
    recon_pct = float(snapshot["recon_match_pct"])

    recent_7 = gold_daily_df.tail(7)
    prev_7 = gold_daily_df.iloc[-14:-7] if len(gold_daily_df) >= 14 else gold_daily_df.head(7)
    oee_delta = round(float(recent_7["oee_pct"].mean()) - float(prev_7["oee_pct"].mean()), 2)
    var_delta = round(
        ((float(recent_7["value_at_risk_usd"].sum()) - float(prev_7["value_at_risk_usd"].sum())) / max(float(prev_7["value_at_risk_usd"].sum()), 1.0)) * 100.0,
        1,
    )

    kpis = [
        KpiMetric(
            id="kpi-trust",
            label="Contract Trust Score",
            value=dq_score,
            formatted_value=f"{dq_score:.1f}%",
            unit="%",
            delta_pct=round(dq_score - 95.0, 1),
            delta_label="6 contract checks",
            trend_direction="up" if dq_score >= 95.0 else "down",
            is_positive_good=True,
            status="healthy" if dq_score >= 96.0 else ("warning" if dq_score >= 88.0 else "critical"),
            sparkline=[round(float(x), 1) for x in gold_daily_df.tail(10)["contract_pass_pct"].tolist()],
        ),
        KpiMetric(
            id="kpi-records",
            label="Validated MES Rows",
            value=float(latest.silver_rows),
            formatted_value=f"{latest.silver_rows:,}",
            unit="rows",
            delta_pct=round(((latest.silver_rows) / max(latest.bronze_rows, 1)) * 100.0, 1),
            delta_label="pass-through %",
            trend_direction="up",
            is_positive_good=True,
            status="healthy",
            sparkline=[int(x) for x in gold_daily_df.tail(10)["units_produced"].tolist()],
        ),
        KpiMetric(
            id="kpi-quarantine",
            label="Quarantined / Dedup",
            value=float(latest.quarantined_rows + latest.duplicates_removed),
            formatted_value=f"{latest.quarantined_rows} / {latest.duplicates_removed}",
            unit="rows",
            delta_pct=float(latest.orphan_rows),
            delta_label="orphan orders",
            trend_direction="flat" if (latest.quarantined_rows + latest.duplicates_removed) == 0 else "up",
            is_positive_good=False,
            status="critical" if latest.quarantined_rows > 0 else ("warning" if latest.duplicates_removed > 0 else "healthy"),
            sparkline=[int(x) for x in gold_daily_df.tail(10)["anomaly_count"].tolist()],
        ),
        KpiMetric(
            id="kpi-oee",
            label="Avg Plant OEE",
            value=avg_oee,
            formatted_value=f"{avg_oee:.1f}%",
            unit="%",
            delta_pct=oee_delta,
            delta_label="vs prior 7d",
            trend_direction="up" if oee_delta >= 0 else "down",
            is_positive_good=True,
            status="healthy" if avg_oee >= 85.0 else "warning",
            sparkline=[round(float(x), 1) for x in gold_daily_df.tail(10)["oee_pct"].tolist()],
        ),
        KpiMetric(
            id="kpi-fpy",
            label="First-Pass Yield",
            value=fpy_pct,
            formatted_value=f"{fpy_pct:.2f}%",
            unit="%",
            delta_pct=round(float(ml_val.get("f1_score", 0)) * 100.0, 1),
            delta_label="ML F1 %",
            trend_direction="up",
            is_positive_good=True,
            status="healthy" if fpy_pct >= 96.5 else "warning",
            sparkline=[round(100.0 - float(x), 2) for x in gold_daily_df.tail(10)["defect_rate_pct"].tolist()],
        ),
        KpiMetric(
            id="kpi-var",
            label="Value at Risk",
            value=value_at_risk,
            formatted_value=f"${value_at_risk:,.0f}",
            unit="USD",
            delta_pct=var_delta,
            delta_label="vs prior 7d",
            trend_direction="up" if var_delta > 0 else "down",
            is_positive_good=False,
            status="warning" if value_at_risk > 100000 else "healthy",
            sparkline=[round(float(x), 0) for x in gold_daily_df.tail(10)["value_at_risk_usd"].tolist()],
        ),
    ]

    trend = [
        TrendPoint(
            date=str(r["event_date"]),
            units_produced=int(r["units_produced"]),
            defect_rate_pct=round(float(r["defect_rate_pct"]), 2),
            oee_pct=round(float(r["oee_pct"]), 2),
            avg_risk_score=round(float(r["avg_risk_score"]), 1),
            freshness_lag_min=round(float(r["freshness_lag_min"]), 1),
            contract_pass_pct=round(float(r["contract_pass_pct"]), 2),
            value_at_risk_usd=round(float(r["value_at_risk_usd"]), 2),
            anomaly_count=int(r["anomaly_count"]),
        )
        for _, r in gold_daily_df.iterrows()
    ]

    alerts: list[AlertItem] = []
    for idx, app_item in enumerate(snapshot.get("approvals", [])[:4]):
        alerts.append(
            AlertItem(
                id=app_item.violation_id,
                severity=app_item.severity,
                title=f"{app_item.rule_id} • {app_item.root_cause_category.replace('_', ' ')}",
                description=app_item.details,
                line_id=app_item.line_id,
                root_cause_category=app_item.root_cause_category,
                detected_at=app_item.updated_at[:10],
                metric_value=f"{app_item.affected_records} row(s)",
                recommended_action="Open Engineering Workspace Approval Queue to run dry-run or approve safe quarantine.",
            )
        )

    anoms_df = silver_df[silver_df["is_anomaly"] == True].sort_values("risk_score", ascending=False)  # noqa: E712
    for idx, (_, r) in enumerate(anoms_df.head(3).iterrows()):
        alerts.append(
            AlertItem(
                id=f"ML-{idx + 1:03d}",
                severity="critical" if float(r["risk_score"]) >= 60.0 else "warning",
                title=f"{r['line_id']} Equipment Anomaly ({r['record_id']})",
                description=str(r.get("_anomaly_note") or f"MAD Z-Score {r['anomaly_score']}σ on {r['top_anomaly_feature']}."),
                line_id=str(r["line_id"]),
                root_cause_category="EQUIPMENT_ANOMALY",
                detected_at=str(r["event_date"]),
                metric_value=f"Risk {float(r['risk_score']):.0f}/100",
                recommended_action="Review feature attributions in AI & ML Risk Center.",
            )
        )

    ai_exec = ai_service.analyze(
        snapshot,
        "Summarize contract enforcement, anomalies, and prioritized safe next action.",
        analysis_type="executive_summary",
    )
    brief = ExecutiveBriefSummary(
        headline=ai_exec.summary,
        engine_mode=ai_exec.engine_mode,
        engine_label=ai_exec.engine_label,
        root_causes_detected=snapshot["root_causes_detected"],
        observed_facts=[f.claim for f in ai_exec.observed_facts[:3]],
        top_recommendations=[f"[{r.priority}] {r.title}: {r.expected_impact}" for r in ai_exec.recommendations[:3]],
    )

    line_health = [
        {
            "line_id": str(r["line_id"]),
            "oee_pct": round(float(r["oee_pct"]), 2),
            "avg_risk_score": round(float(r["avg_risk_score"]), 1),
            "defect_rate_pct": round(float(r["defect_rate_pct"]), 2),
            "value_at_risk_usd": round(float(r["value_at_risk_usd"]), 2),
            "anomaly_count": int(r["anomaly_count"]),
        }
        for _, r in gold_line_df.iterrows()
    ]

    status = (
        "degraded"
        if not snapshot["schema_passed"] or recon_pct < 98.0
        else ("attention_required" if any(a.severity == "critical" for a in alerts) else "healthy")
    )

    return ExecutiveOverviewResponse(
        is_synthetic=True,
        dataset_label=snapshot["dataset_label"],
        solution_status=status,
        last_scenario=latest.scenario,
        kpis=kpis,
        performance_trend=trend,
        alerts=alerts,
        executive_brief=brief,
        line_health=line_health,
        ml_f1_score=float(ml_val.get("f1_score", 0.0)),
        recon_match_pct=recon_pct,
    )
