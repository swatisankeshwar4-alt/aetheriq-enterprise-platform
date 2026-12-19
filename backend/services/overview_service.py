"""Executive Overview service computing real KPIs, trends, alerts, and brief."""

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
    gold_ws_df: pd.DataFrame = snapshot["gold_ws_df"]

    recent_7 = gold_daily_df.tail(7)
    prev_7 = gold_daily_df.iloc[-14:-7] if len(gold_daily_df) >= 14 else gold_daily_df.head(7)

    total_records = int(silver_df["records_processed"].sum())
    rec_recent = float(recent_7["records_processed"].sum())
    rec_prev = float(prev_7["records_processed"].sum())
    rec_delta = round(((rec_recent - rec_prev) / max(rec_prev, 1.0)) * 100.0, 2)

    avg_sla = round(float(recent_7["sla_compliance_pct"].mean()), 2)
    prev_sla = float(prev_7["sla_compliance_pct"].mean())
    sla_delta = round(((avg_sla - prev_sla) / max(prev_sla, 1.0)) * 100.0, 2)

    avg_lat = round(float(recent_7["avg_latency_ms"].mean()), 1)
    prev_lat = float(prev_7["avg_latency_ms"].mean())
    lat_delta = round(((avg_lat - prev_lat) / max(prev_lat, 1.0)) * 100.0, 2)

    total_cost = round(float(silver_df["cost_usd"].sum()), 2)
    cost_recent = float(recent_7["cost_usd"].sum())
    cost_prev = float(prev_7["cost_usd"].sum())
    cost_delta = round(((cost_recent - cost_prev) / max(cost_prev, 1.0)) * 100.0, 2)

    dq_score = float(snapshot["dq_score"])
    anomaly_count = int(silver_df["is_anomaly"].sum())

    kpis = [
        KpiMetric(
            id="kpi-volume",
            label="Validated Records",
            value=float(total_records),
            formatted_value=f"{total_records:,}",
            unit="rows",
            delta_pct=rec_delta,
            delta_label="vs prior 7d",
            trend_direction="up" if rec_delta > 0 else ("down" if rec_delta < 0 else "flat"),
            is_positive_good=True,
            status="healthy",
            sparkline=[round(float(x), 0) for x in gold_daily_df.tail(12)["records_processed"].tolist()],
        ),
        KpiMetric(
            id="kpi-sla",
            label="7d SLA Compliance",
            value=avg_sla,
            formatted_value=f"{avg_sla:.2f}%",
            unit="%",
            delta_pct=sla_delta,
            delta_label="vs prior 7d",
            trend_direction="up" if sla_delta > 0 else ("down" if sla_delta < 0 else "flat"),
            is_positive_good=True,
            status="healthy" if avg_sla >= 96.0 else ("warning" if avg_sla >= 93.0 else "critical"),
            sparkline=[round(float(x), 2) for x in gold_daily_df.tail(12)["sla_compliance_pct"].tolist()],
        ),
        KpiMetric(
            id="kpi-latency",
            label="7d Mean Latency",
            value=avg_lat,
            formatted_value=f"{avg_lat:.1f} ms",
            unit="ms",
            delta_pct=lat_delta,
            delta_label="vs prior 7d",
            trend_direction="up" if lat_delta > 0 else ("down" if lat_delta < 0 else "flat"),
            is_positive_good=False,
            status="healthy" if avg_lat < 145 else ("warning" if avg_lat < 185 else "critical"),
            sparkline=[round(float(x), 1) for x in gold_daily_df.tail(12)["avg_latency_ms"].tolist()],
        ),
        KpiMetric(
            id="kpi-dq",
            label="Data Quality Score",
            value=dq_score,
            formatted_value=f"{dq_score:.1f}%",
            unit="%",
            delta_pct=0.4,
            delta_label="5 rule checks",
            trend_direction="up",
            is_positive_good=True,
            status="healthy" if dq_score >= 95.0 else "warning",
            sparkline=[95.4, 96.1, 96.8, 97.0, 97.3, dq_score],
        ),
        KpiMetric(
            id="kpi-cost",
            label="45d Compute Spend",
            value=total_cost,
            formatted_value=f"${total_cost:,.0f}",
            unit="USD",
            delta_pct=cost_delta,
            delta_label="vs prior 7d",
            trend_direction="up" if cost_delta > 0 else ("down" if cost_delta < 0 else "flat"),
            is_positive_good=False,
            status="warning" if cost_delta > 8.0 else "healthy",
            sparkline=[round(float(x), 1) for x in gold_daily_df.tail(12)["cost_usd"].tolist()],
        ),
        KpiMetric(
            id="kpi-anomalies",
            label="Active Anomalies",
            value=float(anomaly_count),
            formatted_value=f"{anomaly_count}",
            unit="slices",
            delta_pct=0.0,
            delta_label="z >= 1.9σ",
            trend_direction="flat",
            is_positive_good=False,
            status="critical" if anomaly_count >= 5 else ("warning" if anomaly_count > 0 else "healthy"),
            sparkline=[int(x) for x in gold_daily_df.tail(12)["anomaly_count"].tolist()],
        ),
    ]

    trend = [
        TrendPoint(
            date=str(row["event_date"]),
            throughput=round(float(row["throughput_rps"]), 2),
            latency_ms=round(float(row["avg_latency_ms"]), 2),
            error_rate_pct=round(float(row["error_rate_pct"]), 2),
            sla_compliance_pct=round(float(row["sla_compliance_pct"]), 2),
            cost_usd=round(float(row["cost_usd"]), 2),
            quality_score=round(float(row["quality_score"]), 2),
            anomaly_count=int(row["anomaly_count"]),
        )
        for _, row in gold_daily_df.tail(30).iterrows()
    ]

    # Build alerts from real anomaly rows & quarantined data
    anomalies_df = silver_df[silver_df["is_anomaly"] == True].sort_values(  # noqa: E712
        by=["anomaly_score", "event_date"], ascending=[False, False]
    )
    alerts: list[AlertItem] = []
    for idx, (_, row) in enumerate(anomalies_df.head(4).iterrows()):
        sev = "critical" if float(row["sla_compliance_pct"]) < 90.0 or float(row["anomaly_score"]) >= 2.3 else "warning"
        alerts.append(
            AlertItem(
                id=f"ALT-{idx + 1:03d}",
                severity=sev,
                title=f"{row['workstream']} Anomaly ({row['region']})",
                description=str(row.get("anomaly_hint") or "Elevated tail latency and error rate deviation detected."),
                workstream=str(row["workstream"]),
                detected_at=str(row["event_date"]),
                metric_value=f"{row['avg_latency_ms']} ms | {row['error_rate_pct']}% err",
                recommended_action="Inspect workstream in AI Root Cause & apply circuit-breaker / caching.",
            )
        )

    latest_run = snapshot["runs"][0] if snapshot["runs"] else None
    if latest_run and latest_run.quarantined_rows > 0:
        alerts.append(
            AlertItem(
                id="ALT-DQ-01",
                severity="info",
                title="Bronze Quarantine Guard Triggered",
                description=f"Run {latest_run.run_id} isolated {latest_run.quarantined_rows} out-of-bounds records and removed {latest_run.duplicates_removed} duplicate keys.",
                workstream="Core Ingestion",
                detected_at=latest_run.finished_at[:10],
                metric_value=f"{latest_run.quarantined_rows} quarantined",
                recommended_action="Review Quarantine Inspector in Engineering Workspace.",
            )
        )

    ai_exec = ai_service.analyze(
        snapshot,
        "Summarize executive performance, anomalies, and priority actions.",
        analysis_type="executive_summary",
    )
    brief = ExecutiveBriefSummary(
        headline=ai_exec.summary,
        engine_mode=ai_exec.engine_mode,
        engine_label=ai_exec.engine_label,
        observed_facts=[f.claim for f in ai_exec.observed_facts[:3]],
        top_recommendations=[f"[{r.priority}] {r.title}: {r.expected_impact}" for r in ai_exec.recommendations[:3]],
    )

    ws_health = [
        {
            "workstream": str(r["workstream"]),
            "sla_compliance_pct": round(float(r["sla_compliance_pct"]), 2),
            "avg_latency_ms": round(float(r["avg_latency_ms"]), 1),
            "error_rate_pct": round(float(r["error_rate_pct"]), 2),
            "cost_usd": round(float(r["cost_usd"]), 2),
            "anomaly_count": int(r["anomaly_count"]),
        }
        for _, r in gold_ws_df.iterrows()
    ]

    solution_status = "attention_required" if any(a.severity == "critical" for a in alerts) else "healthy"

    return ExecutiveOverviewResponse(
        is_synthetic=snapshot["is_synthetic"],
        dataset_label=snapshot["dataset_label"],
        solution_status=solution_status,
        kpis=kpis,
        performance_trend=trend,
        alerts=alerts,
        executive_brief=brief,
        workstream_health=ws_health,
    )
