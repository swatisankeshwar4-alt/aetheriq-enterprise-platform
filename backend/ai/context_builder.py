"""Grounded context builder extracting exact calculated metrics from Silver & Gold layers."""

from __future__ import annotations

from typing import Any
import pandas as pd


def build_grounded_context(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Compute factual metrics, anomalies, workstream drivers, and DQ facts from live store."""
    silver_df: pd.DataFrame = snapshot["silver_df"]
    gold_daily_df: pd.DataFrame = snapshot["gold_daily_df"]
    gold_ws_df: pd.DataFrame = snapshot["gold_ws_df"]
    runs = snapshot["runs"]
    dq_rules = snapshot["dq_rules"]
    dq_score = snapshot["dq_score"]

    if silver_df.empty or gold_daily_df.empty:
        return {"empty": True}

    total_records = int(silver_df["records_processed"].sum())
    avg_sla = round(float(silver_df["sla_compliance_pct"].mean()), 2)
    avg_latency = round(float(silver_df["avg_latency_ms"].mean()), 2)
    avg_error = round(float(silver_df["error_rate_pct"].mean()), 2)
    total_cost = round(float(silver_df["cost_usd"].sum()), 2)

    # Recent 7 days vs previous 7 days delta
    recent_7 = gold_daily_df.tail(7)
    prev_7 = gold_daily_df.iloc[-14:-7] if len(gold_daily_df) >= 14 else gold_daily_df.head(7)

    recent_sla = float(recent_7["sla_compliance_pct"].mean())
    prev_sla = float(prev_7["sla_compliance_pct"].mean())
    sla_delta_pct = round(((recent_sla - prev_sla) / max(prev_sla, 1e-6)) * 100.0, 2)

    recent_lat = float(recent_7["avg_latency_ms"].mean())
    prev_lat = float(prev_7["avg_latency_ms"].mean())
    latency_delta_pct = round(((recent_lat - prev_lat) / max(prev_lat, 1e-6)) * 100.0, 2)

    recent_err = float(recent_7["error_rate_pct"].mean())
    prev_err = float(prev_7["error_rate_pct"].mean())
    error_delta_pct = round(((recent_err - prev_err) / max(prev_err, 1e-6)) * 100.0, 2)

    recent_cost = float(recent_7["cost_usd"].sum())
    prev_cost = float(prev_7["cost_usd"].sum())
    cost_delta_pct = round(((recent_cost - prev_cost) / max(prev_cost, 1e-6)) * 100.0, 2)

    # Anomaly slices
    anomalies_df = silver_df[silver_df["is_anomaly"] == True].sort_values(  # noqa: E712
        by=["anomaly_score", "error_rate_pct"], ascending=False
    )
    top_anomalies = []
    for _, row in anomalies_df.head(5).iterrows():
        top_anomalies.append(
            {
                "event_date": str(row["event_date"]),
                "workstream": str(row["workstream"]),
                "region": str(row["region"]),
                "avg_latency_ms": round(float(row["avg_latency_ms"]), 2),
                "error_rate_pct": round(float(row["error_rate_pct"]), 2),
                "sla_compliance_pct": round(float(row["sla_compliance_pct"]), 2),
                "cost_usd": round(float(row["cost_usd"]), 2),
                "anomaly_score": round(float(row["anomaly_score"]), 2),
                "hint": str(row.get("anomaly_hint") or "Statistical tail deviation"),
            }
        )

    # Worst & best workstreams
    worst_ws = gold_ws_df.sort_values("sla_compliance_pct", ascending=True).iloc[0]
    highest_cost_ws = gold_ws_df.sort_values("cost_usd", ascending=False).iloc[0]
    best_ws = gold_ws_df.sort_values("sla_compliance_pct", ascending=False).iloc[0]

    latest_run = runs[0] if runs else None
    failed_dq_rules = [r for r in dq_rules if not r.passed]

    return {
        "empty": False,
        "is_synthetic": snapshot["is_synthetic"],
        "dataset_label": snapshot["dataset_label"],
        "days_covered": int(gold_daily_df["event_date"].nunique()),
        "total_records": total_records,
        "avg_sla": avg_sla,
        "avg_latency": avg_latency,
        "avg_error": avg_error,
        "total_cost": total_cost,
        "recent_sla": round(recent_sla, 2),
        "sla_delta_pct": sla_delta_pct,
        "recent_latency": round(recent_lat, 2),
        "latency_delta_pct": latency_delta_pct,
        "recent_error": round(recent_err, 2),
        "error_delta_pct": error_delta_pct,
        "recent_cost": round(recent_cost, 2),
        "cost_delta_pct": cost_delta_pct,
        "anomaly_count": int(len(anomalies_df)),
        "top_anomalies": top_anomalies,
        "worst_workstream": {
            "name": str(worst_ws["workstream"]),
            "sla_compliance_pct": round(float(worst_ws["sla_compliance_pct"]), 2),
            "avg_latency_ms": round(float(worst_ws["avg_latency_ms"]), 2),
            "error_rate_pct": round(float(worst_ws["error_rate_pct"]), 2),
            "cost_usd": round(float(worst_ws["cost_usd"]), 2),
        },
        "highest_cost_workstream": {
            "name": str(highest_cost_ws["workstream"]),
            "cost_usd": round(float(highest_cost_ws["cost_usd"]), 2),
            "sla_compliance_pct": round(float(highest_cost_ws["sla_compliance_pct"]), 2),
        },
        "best_workstream": {
            "name": str(best_ws["workstream"]),
            "sla_compliance_pct": round(float(best_ws["sla_compliance_pct"]), 2),
            "avg_latency_ms": round(float(best_ws["avg_latency_ms"]), 2),
        },
        "dq_score": dq_score,
        "failed_dq_rules": [
            {"rule_id": r.rule_id, "name": r.rule_name, "failed": r.failed_records, "details": r.details}
            for r in failed_dq_rules
        ],
        "latest_run": {
            "run_id": latest_run.run_id if latest_run else "N/A",
            "duplicates_removed": latest_run.duplicates_removed if latest_run else 0,
            "quarantined_rows": latest_run.quarantined_rows if latest_run else 0,
            "duration_ms": latest_run.duration_ms if latest_run else 0.0,
        },
    }
