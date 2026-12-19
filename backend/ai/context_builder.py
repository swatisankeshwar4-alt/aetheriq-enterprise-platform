"""Grounded Manufacturing DE-075 context builder extracting verified run, contract, and ML metrics."""

from __future__ import annotations

from typing import Any
import pandas as pd


def build_grounded_context(snapshot: dict[str, Any]) -> dict[str, Any]:
    silver_df: pd.DataFrame = snapshot["silver_df"]
    gold_daily_df: pd.DataFrame = snapshot["gold_daily_df"]
    gold_line_df: pd.DataFrame = snapshot["gold_line_df"]
    runs = snapshot["runs"]
    dq_rules = snapshot["dq_rules"]
    ml_val = snapshot.get("ml_validation", {})

    if silver_df.empty or gold_daily_df.empty:
        return {"empty": True}

    latest_run = runs[0]
    total_units = int(silver_df["units_produced"].sum())
    total_defects = int(silver_df["defect_units"].sum())
    fpy_pct = round(((total_units - total_defects) / max(total_units, 1)) * 100.0, 2)
    avg_oee = round(float(silver_df["oee_pct"].mean()), 2)
    value_at_risk = round(float(silver_df["value_at_risk_usd"].sum()), 2)
    anomaly_count = int(silver_df["is_anomaly"].sum())

    highest_risk_line = gold_line_df.sort_values("avg_risk_score", ascending=False).iloc[0]
    best_line = gold_line_df.sort_values("oee_pct", ascending=False).iloc[0]

    anomalies_df = silver_df[silver_df["is_anomaly"] == True].sort_values("risk_score", ascending=False)  # noqa: E712
    top_anomalies = [
        {
            "record_id": str(r["record_id"]),
            "event_date": str(r["event_date"]),
            "line_id": str(r["line_id"]),
            "plant_id": str(r["plant_id"]),
            "risk_score": round(float(r["risk_score"]), 1),
            "anomaly_score": round(float(r["anomaly_score"]), 2),
            "top_feature": str(r["top_anomaly_feature"]),
            "defect_rate_pct": round(float(r["defect_rate_pct"]), 2),
            "value_at_risk_usd": round(float(r["value_at_risk_usd"]), 2),
            "note": str(r.get("_anomaly_note") or "Statistical deviation on manufacturing telemetry"),
        }
        for _, r in anomalies_df.head(5).iterrows()
    ]

    failed_rules = [
        {"rule_id": r.rule_id, "name": r.rule_name, "failed": r.failed_records, "details": r.details}
        for r in dq_rules
        if not r.passed
    ]

    return {
        "empty": False,
        "is_synthetic": snapshot["is_synthetic"],
        "run_id": latest_run.run_id,
        "scenario": latest_run.scenario,
        "fault_summary": latest_run.fault_summary,
        "root_causes_detected": latest_run.root_causes_detected,
        "contract_trust_score": latest_run.dq_score,
        "recon_match_pct": latest_run.recon_match_pct,
        "bronze_rows": latest_run.bronze_rows,
        "erp_rows": latest_run.erp_rows,
        "silver_rows": latest_run.silver_rows,
        "quarantined_rows": latest_run.quarantined_rows,
        "duplicates_removed": latest_run.duplicates_removed,
        "late_rows": latest_run.late_rows,
        "orphan_rows": latest_run.orphan_rows,
        "total_units": total_units,
        "fpy_pct": fpy_pct,
        "avg_oee": avg_oee,
        "value_at_risk_usd": value_at_risk,
        "anomaly_count": anomaly_count,
        "highest_risk_line": {
            "line_id": str(highest_risk_line["line_id"]),
            "avg_risk_score": round(float(highest_risk_line["avg_risk_score"]), 1),
            "oee_pct": round(float(highest_risk_line["oee_pct"]), 2),
            "value_at_risk_usd": round(float(highest_risk_line["value_at_risk_usd"]), 2),
            "anomaly_count": int(highest_risk_line["anomaly_count"]),
        },
        "best_line": {
            "line_id": str(best_line["line_id"]),
            "oee_pct": round(float(best_line["oee_pct"]), 2),
            "avg_risk_score": round(float(best_line["avg_risk_score"]), 1),
        },
        "top_anomalies": top_anomalies,
        "failed_rules": failed_rules,
        "ml_validation": ml_val,
        "pending_approvals": sum(1 for a in snapshot.get("approvals", []) if a.status == "pending_approval"),
    }
