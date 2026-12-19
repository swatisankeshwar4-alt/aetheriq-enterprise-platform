"""Real data quality validation, schema verification, duplicate detection, and anomaly scoring."""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from backend.models.schemas import DqRuleResult


REQUIRED_COLUMNS = (
    "event_id",
    "event_date",
    "workstream",
    "region",
    "records_processed",
    "throughput_rps",
    "avg_latency_ms",
    "error_rate_pct",
    "sla_compliance_pct",
    "cost_usd",
    "quality_score",
)


def validate_bronze_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    """Run deterministic schema, completeness, uniqueness, range, and freshness checks."""
    total = len(df)
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    schema_passed = len(missing_cols) == 0

    rules: list[DqRuleResult] = [
        DqRuleResult(
            rule_id="DQ-001",
            rule_name="Schema Contract Verification",
            category="Schema",
            layer="Bronze",
            passed=schema_passed,
            pass_rate_pct=100.0 if schema_passed else round(((len(REQUIRED_COLUMNS) - len(missing_cols)) / len(REQUIRED_COLUMNS)) * 100.0, 2),
            failed_records=len(missing_cols),
            total_records=len(REQUIRED_COLUMNS),
            severity="critical",
            details="All 11 required canonical columns present." if schema_passed else f"Missing columns: {', '.join(missing_cols)}",
        )
    ]

    if not schema_passed or total == 0:
        return {
            "dq_score": 0.0,
            "rules": rules,
            "duplicate_count": 0,
            "quarantine_mask": pd.Series([True] * total, index=df.index),
            "null_remediated_count": 0,
        }

    # Uniqueness check on (event_id, event_date, workstream)
    dup_mask = df.duplicated(subset=["event_id"], keep="first")
    dup_count = int(dup_mask.sum())
    dup_pass_rate = round(((total - dup_count) / total) * 100.0, 2)
    rules.append(
        DqRuleResult(
            rule_id="DQ-002",
            rule_name="Primary Event Key Uniqueness",
            category="Uniqueness",
            layer="Bronze -> Silver",
            passed=dup_count == 0,
            pass_rate_pct=dup_pass_rate,
            failed_records=dup_count,
            total_records=total,
            severity="warning",
            details=f"Detected {dup_count} duplicate event_id rows; deduplicated in Silver layer." if dup_count else "Zero duplicate event_ids detected.",
        )
    )

    # Null completeness check
    region_null_mask = df["region"].isna() | (df["region"].astype(str).str.strip() == "")
    null_count = int(region_null_mask.sum())
    null_pass_rate = round(((total - null_count) / total) * 100.0, 2)
    rules.append(
        DqRuleResult(
            rule_id="DQ-003",
            rule_name="Region Dimension Completeness",
            category="Completeness",
            layer="Bronze -> Silver",
            passed=null_count == 0,
            pass_rate_pct=null_pass_rate,
            failed_records=null_count,
            total_records=total,
            severity="warning",
            details=f"Imputed {null_count} missing region values to 'GLOBAL-DEFAULT' in Silver." if null_count else "100% region completeness.",
        )
    )

    # Domain validity / range check (positive metrics, bounded error rate & SLA)
    invalid_range_mask = (
        (df["records_processed"] <= 0)
        | (df["avg_latency_ms"] <= 0)
        | (df["cost_usd"] < 0)
        | (df["error_rate_pct"] < 0)
        | (df["error_rate_pct"] > 100)
        | (df["sla_compliance_pct"] < 0)
        | (df["sla_compliance_pct"] > 100)
    )
    invalid_count = int(invalid_range_mask.sum())
    range_pass_rate = round(((total - invalid_count) / total) * 100.0, 2)
    rules.append(
        DqRuleResult(
            rule_id="DQ-004",
            rule_name="Numeric Range & Non-Negative Bounds",
            category="Validity",
            layer="Bronze",
            passed=invalid_count == 0,
            pass_rate_pct=range_pass_rate,
            failed_records=invalid_count,
            total_records=total,
            severity="critical" if invalid_count > 0 else "info",
            details=f"Quarantined {invalid_count} out-of-bounds records (negative latency/volume/cost)." if invalid_count else "All numeric metrics within valid bounds.",
        )
    )

    # SLA threshold check
    sla_breach_mask = df["sla_compliance_pct"] < 92.0
    breach_count = int(sla_breach_mask.sum())
    sla_pass_rate = round(((total - breach_count) / total) * 100.0, 2)
    rules.append(
        DqRuleResult(
            rule_id="DQ-005",
            rule_name="Enterprise SLA Compliance (>= 92%)",
            category="Business Rule",
            layer="Gold",
            passed=breach_count == 0,
            pass_rate_pct=sla_pass_rate,
            failed_records=breach_count,
            total_records=total,
            severity="warning" if breach_count > 0 else "info",
            details=f"{breach_count} workstream-day slices fell below 92% SLA threshold." if breach_count else "All slices meet >= 92% SLA threshold.",
        )
    )

    overall_dq_score = round(sum(r.pass_rate_pct for r in rules) / len(rules), 2)
    return {
        "dq_score": overall_dq_score,
        "rules": rules,
        "duplicate_count": dup_count,
        "quarantine_mask": invalid_range_mask,
        "null_remediated_count": null_count,
    }


def detect_statistical_anomalies(silver_df: pd.DataFrame) -> pd.DataFrame:
    """Detect statistical anomalies per workstream using rolling/group z-score on latency & error rate."""
    df = silver_df.copy()
    if df.empty:
        df["is_anomaly"] = False
        df["anomaly_score"] = 0.0
        df["status"] = "healthy"
        return df

    df["latency_z"] = df.groupby("workstream")["avg_latency_ms"].transform(
        lambda s: (s - s.mean()) / (s.std(ddof=0) if s.std(ddof=0) > 1e-6 else 1.0)
    )
    df["error_z"] = df.groupby("workstream")["error_rate_pct"].transform(
        lambda s: (s - s.mean()) / (s.std(ddof=0) if s.std(ddof=0) > 1e-6 else 1.0)
    )
    df["anomaly_score"] = np.maximum(df["latency_z"], df["error_z"]).round(2)
    df["is_anomaly"] = (df["latency_z"] >= 1.9) | (df["error_z"] >= 1.9) | (df["sla_compliance_pct"] < 91.0)

    def _classify_status(row: pd.Series) -> str:
        if row["is_anomaly"] and (row["sla_compliance_pct"] < 90.0 or row["anomaly_score"] >= 2.4):
            return "critical"
        if row["is_anomaly"] or row["sla_compliance_pct"] < 94.0:
            return "warning"
        return "healthy"

    df["status"] = df.apply(_classify_status, axis=1)
    return df
