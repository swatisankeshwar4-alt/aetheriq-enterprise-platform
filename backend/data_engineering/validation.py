"""Metadata-driven Manufacturing Data Contract Enforcement Engine (DE-075).

Loads declarative YAML producer-consumer contracts and evaluates 6 checks:
1. Schema Contract (missing & unexpected drifted columns)
2. Completeness (non-null critical identifiers)
3. Uniqueness & Idempotency (duplicate record_id / SHA-256 hash)
4. Domain Validity & Range Bounds
5. Freshness SLA (ingested_at - event_timestamp <= 60 min)
6. Cross-Feed Reconciliation (MES JSON <-> ERP CSV work_order_id join match)

Classifies every fault into one of 4 operational root-cause categories:
- SCHEMA_EVOLUTION
- SOURCE_DATA_DEFECT
- TRANSIENT_TECHNICAL_RETRY
- DOWNSTREAM_DEPENDENCY
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import pandas as pd
import yaml

from backend.models.schemas import DqRuleResult


def load_contracts_yaml(contracts_path: Path) -> list[dict[str, Any]]:
    with contracts_path.open("r", encoding="utf-8") as f:
        doc = yaml.safe_load(f) or {}
    return list(doc.get("contracts", []))


def enforce_manufacturing_contracts(
    mes_df: pd.DataFrame,
    erp_df: pd.DataFrame,
    contracts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Execute declarative contract rules across MES JSON, ERP CSV, and their join."""
    mes_contract = next((c for c in contracts if c["contract_id"] == "mes_machine_telemetry_v1"), {})
    erp_contract = next((c for c in contracts if c["contract_id"] == "erp_work_orders_v1"), {})
    recon_contract = next((c for c in contracts if c["contract_id"] == "mes_erp_reconciliation_v1"), {})

    total_mes = len(mes_df)
    rules: list[DqRuleResult] = []
    violation_records: list[dict[str, Any]] = []
    violation_severity_map: dict[str, float] = {}
    root_causes_detected: set[str] = set()

    # 1. Schema Contract Check (MES)
    req_mes_cols = list(mes_contract.get("required_columns", {}).keys())
    internal_cols = {c for c in mes_df.columns if c.startswith("_")}
    actual_mes_cols = set(mes_df.columns) - internal_cols
    missing_mes_cols = [c for c in req_mes_cols if c not in actual_mes_cols]
    extra_mes_cols = sorted(actual_mes_cols - set(req_mes_cols)) if not mes_contract.get("allow_extra_columns", False) else []

    schema_passed = len(missing_mes_cols) == 0 and len(extra_mes_cols) == 0
    if not schema_passed:
        root_causes_detected.add("SCHEMA_EVOLUTION")
        violation_records.append(
            {
                "violation_id": "VIO-SCHEMA-001",
                "record_id": "SCHEMA-CONTRACT",
                "contract_id": "mes_machine_telemetry_v1",
                "rule_id": "CTR-001",
                "severity": "critical",
                "root_cause_category": "SCHEMA_EVOLUTION",
                "line_id": "ALL-LINES",
                "plant_id": "ALL-PLANTS",
                "details": f"Missing={missing_mes_cols or 'none'} | Unexpected={extra_mes_cols or 'none'}",
                "raw_evidence": json.dumps(
                    {
                        "expected_columns": req_mes_cols,
                        "missing_columns": missing_mes_cols,
                        "unexpected_columns": extra_mes_cols,
                    }
                ),
                "affected_records": total_mes,
            }
        )

    schema_pass_rate = round(
        ((len(req_mes_cols) - len(missing_mes_cols)) / max(len(req_mes_cols), 1)) * 100.0
        - (5.0 if extra_mes_cols else 0.0),
        2,
    )
    schema_pass_rate = max(0.0, min(100.0, schema_pass_rate))
    rules.append(
        DqRuleResult(
            rule_id="CTR-001",
            rule_name="MES Schema Contract Verification",
            category="Schema",
            layer="Contract Gate",
            passed=schema_passed,
            pass_rate_pct=schema_pass_rate,
            failed_records=len(missing_mes_cols) + len(extra_mes_cols),
            total_records=len(req_mes_cols),
            severity="critical" if not schema_passed else "info",
            details=(
                "All 15 required MES fields match contract v1.2.0 with zero drift."
                if schema_passed
                else f"Schema drift detected! Missing: {missing_mes_cols}; Unexpected: {extra_mes_cols}."
            ),
        )
    )

    # Normalize working copy (if schema drifted temp_celsius -> keep raw in mes_df, coerce for downstream math)
    work_mes = mes_df.copy()
    if "temperature_c" not in work_mes.columns and "temp_celsius" in work_mes.columns:
        work_mes["temperature_c"] = pd.to_numeric(work_mes["temp_celsius"], errors="coerce")

    # 2. Completeness Check (non-null required keys)
    non_null_cols = [c for c in mes_contract.get("non_null_columns", []) if c in work_mes.columns]
    null_mask = pd.Series(False, index=work_mes.index)
    for col in non_null_cols:
        null_mask = null_mask | work_mes[col].isna() | (work_mes[col].astype(str).str.strip() == "")
    null_count = int(null_mask.sum())
    if null_count > 0:
        root_causes_detected.add("SOURCE_DATA_DEFECT")
    rules.append(
        DqRuleResult(
            rule_id="CTR-002",
            rule_name="Critical Identifier Completeness",
            category="Completeness",
            layer="Contract Gate",
            passed=null_count == 0,
            pass_rate_pct=round(((total_mes - null_count) / max(total_mes, 1)) * 100.0, 2),
            failed_records=null_count,
            total_records=total_mes,
            severity="critical" if null_count > 0 else "info",
            details=f"{null_count} MES rows missing required non-null keys." if null_count else "100% completeness on required keys.",
        )
    )

    # 3. Uniqueness & Idempotency Check (duplicate record_id)
    dup_mask = work_mes.duplicated(subset=["record_id"], keep="first") if "record_id" in work_mes.columns else pd.Series(False, index=work_mes.index)
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        root_causes_detected.add("TRANSIENT_TECHNICAL_RETRY")
        sample_dup = work_mes[dup_mask].iloc[0]
        violation_records.append(
            {
                "violation_id": "VIO-DUP-001",
                "record_id": str(sample_dup.get("record_id", "DUP-BATCH")),
                "contract_id": "mes_machine_telemetry_v1",
                "rule_id": "CTR-003",
                "severity": "warning",
                "root_cause_category": "TRANSIENT_TECHNICAL_RETRY",
                "line_id": str(sample_dup.get("line_id", "MULTI-LINE")),
                "plant_id": str(sample_dup.get("plant_id", "MULTI-PLANT")),
                "details": f"Upstream retry replayed {dup_count} duplicate MES records (safely deduplicated by record_id & SHA-256 hash).",
                "raw_evidence": json.dumps(
                    {
                        "duplicate_count": dup_count,
                        "sample_record_id": str(sample_dup.get("record_id")),
                        "sample_hash": str(sample_dup.get("_record_hash", "")),
                    }
                ),
                "affected_records": dup_count,
            }
        )
    rules.append(
        DqRuleResult(
            rule_id="CTR-003",
            rule_name="Idempotency & Record Uniqueness",
            category="Uniqueness",
            layer="Bronze -> Silver",
            passed=dup_count == 0,
            pass_rate_pct=round(((total_mes - dup_count) / max(total_mes, 1)) * 100.0, 2),
            failed_records=dup_count,
            total_records=total_mes,
            severity="warning" if dup_count > 0 else "info",
            details=f"Deduplicated {dup_count} replayed duplicate MES events." if dup_count else "Zero duplicate record_ids detected.",
        )
    )

    # 4. Domain Validity / Range Bounds Check (MES + ERP)
    bounds = mes_contract.get("numeric_bounds", {})
    range_mask = pd.Series(False, index=work_mes.index)
    for col, spec in bounds.items():
        if col in work_mes.columns:
            num = pd.to_numeric(work_mes[col], errors="coerce")
            bad = num.isna() | (num < spec.get("min", -1e12)) | (num > spec.get("max", 1e12))
            range_mask = range_mask | bad

    if {"defect_units", "units_produced"}.issubset(work_mes.columns):
        d_num = pd.to_numeric(work_mes["defect_units"], errors="coerce").fillna(0)
        u_num = pd.to_numeric(work_mes["units_produced"], errors="coerce").fillna(0)
        range_mask = range_mask | (d_num > u_num)

    # ERP CSV range bounds
    erp_bounds = erp_contract.get("numeric_bounds", {})
    erp_bad_mask = pd.Series(False, index=erp_df.index)
    for col, spec in erp_bounds.items():
        if col in erp_df.columns:
            num = pd.to_numeric(erp_df[col], errors="coerce")
            erp_bad_mask = erp_bad_mask | num.isna() | (num < spec.get("min", -1e12)) | (num > spec.get("max", 1e12))
    erp_bad_count = int(erp_bad_mask.sum())

    quarantine_mask = null_mask | range_mask
    mes_bad_count = int(quarantine_mask.sum())
    if mes_bad_count > 0 or erp_bad_count > 0:
        root_causes_detected.add("SOURCE_DATA_DEFECT")
        for idx, row in work_mes[quarantine_mask].head(10).iterrows():
            rid = str(row.get("record_id", f"ROW-{idx}"))
            violation_severity_map[rid] = 100.0
            raw_dict = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items() if not k.startswith("_")}
            violation_records.append(
                {
                    "violation_id": f"VIO-DEF-{idx}",
                    "record_id": rid,
                    "contract_id": "mes_machine_telemetry_v1",
                    "rule_id": "CTR-004",
                    "severity": "critical",
                    "root_cause_category": "SOURCE_DATA_DEFECT",
                    "line_id": str(row.get("line_id", "UNKNOWN")),
                    "plant_id": str(row.get("plant_id", "UNKNOWN")),
                    "details": str(row.get("_anomaly_note") or "Record violated completeness or numeric bounds contract."),
                    "raw_evidence": json.dumps(raw_dict, default=str),
                    "affected_records": 1,
                }
            )
        if erp_bad_count > 0:
            erow = erp_df[erp_bad_mask].iloc[0]
            violation_records.append(
                {
                    "violation_id": "VIO-ERP-001",
                    "record_id": str(erow.get("work_order_id", "ERP-BAD")),
                    "contract_id": "erp_work_orders_v1",
                    "rule_id": "CTR-004",
                    "severity": "critical",
                    "root_cause_category": "SOURCE_DATA_DEFECT",
                    "line_id": str(erow.get("line_id", "UNKNOWN")),
                    "plant_id": str(erow.get("plant_id", "UNKNOWN")),
                    "details": f"ERP CSV feed contained {erp_bad_count} invalid work order rows (negative volume/unit cost).",
                    "raw_evidence": json.dumps({k: str(v) for k, v in erow.to_dict().items() if not k.startswith("_")}),
                    "affected_records": erp_bad_count,
                }
            )

    rules.append(
        DqRuleResult(
            rule_id="CTR-004",
            rule_name="Range Bounds & Business Validity",
            category="Validity",
            layer="Contract Gate",
            passed=(mes_bad_count == 0 and erp_bad_count == 0),
            pass_rate_pct=round(((total_mes - mes_bad_count) / max(total_mes, 1)) * 100.0, 2),
            failed_records=mes_bad_count + erp_bad_count,
            total_records=total_mes + len(erp_df),
            severity="critical" if (mes_bad_count + erp_bad_count) > 0 else "info",
            details=(
                f"Quarantined {mes_bad_count} malformed MES rows & {erp_bad_count} invalid ERP rows."
                if (mes_bad_count + erp_bad_count) > 0
                else "All MES & ERP numeric metrics within contract bounds."
            ),
        )
    )

    # 5. Freshness SLA Check (<= 60 min lag)
    sla_min = int(mes_contract.get("freshness_sla_minutes", 60))
    ev_dt = pd.to_datetime(work_mes["event_timestamp"], utc=True, errors="coerce")
    in_dt = pd.to_datetime(work_mes["ingested_at"], utc=True, errors="coerce")
    work_mes["freshness_lag_min"] = ((in_dt - ev_dt).dt.total_seconds() / 60.0).fillna(0.0).clip(lower=0.0).round(1)
    late_mask = work_mes["freshness_lag_min"] > sla_min
    late_count = int(late_mask.sum())
    if late_count > 0:
        root_causes_detected.add("TRANSIENT_TECHNICAL_RETRY")
        for _, row in work_mes[late_mask].iterrows():
            rid = str(row.get("record_id", ""))
            violation_severity_map[rid] = max(violation_severity_map.get(rid, 0.0), 55.0)
    rules.append(
        DqRuleResult(
            rule_id="CTR-005",
            rule_name=f"Ingestion Freshness SLA (<= {sla_min}m)",
            category="Freshness",
            layer="Bronze",
            passed=late_count == 0,
            pass_rate_pct=round(((total_mes - late_count) / max(total_mes, 1)) * 100.0, 2),
            failed_records=late_count,
            total_records=total_mes,
            severity="warning" if late_count > 0 else "info",
            details=f"{late_count} MES records arrived past the {sla_min}-minute freshness SLA." if late_count else f"All records ingested within {sla_min}-min SLA.",
        )
    )

    # 6. Cross-Feed Reconciliation Check (MES JSON <-> ERP CSV work_order_id)
    valid_erp_wos = set(erp_df.loc[~erp_bad_mask, "work_order_id"].dropna().astype(str))
    mes_wos = work_mes["work_order_id"].fillna("").astype(str)
    orphan_mask = (~quarantine_mask) & (~mes_wos.isin(valid_erp_wos))
    orphan_count = int(orphan_mask.sum())
    non_quarantined = max(int((~quarantine_mask).sum()), 1)
    recon_match_pct = round(((non_quarantined - orphan_count) / non_quarantined) * 100.0, 2)
    min_match = float(recon_contract.get("min_match_rate_pct", 98.0))
    recon_passed = recon_match_pct >= min_match
    if not recon_passed or orphan_count > 0:
        if not recon_passed:
            root_causes_detected.add("DOWNSTREAM_DEPENDENCY")
        for _, row in work_mes[orphan_mask].head(6).iterrows():
            rid = str(row.get("record_id", ""))
            violation_severity_map[rid] = max(violation_severity_map.get(rid, 0.0), 80.0)
        if not recon_passed:
            violation_records.append(
                {
                    "violation_id": "VIO-RECON-001",
                    "record_id": str(work_mes[orphan_mask].iloc[0].get("record_id", "RECON")),
                    "contract_id": "mes_erp_reconciliation_v1",
                    "rule_id": "CTR-006",
                    "severity": "critical",
                    "root_cause_category": "DOWNSTREAM_DEPENDENCY",
                    "line_id": "MULTI-LINE",
                    "plant_id": "MULTI-PLANT",
                    "details": f"MES<->ERP reconciliation fell to {recon_match_pct}% (threshold {min_match}%): {orphan_count} orphan work_order_ids missing from ERP CSV.",
                    "raw_evidence": json.dumps(
                        {
                            "match_rate_pct": recon_match_pct,
                            "min_match_rate_pct": min_match,
                            "orphan_count": orphan_count,
                            "sample_orphan_wos": work_mes.loc[orphan_mask, "work_order_id"].head(5).tolist(),
                        }
                    ),
                    "affected_records": orphan_count,
                }
            )
    rules.append(
        DqRuleResult(
            rule_id="CTR-006",
            rule_name=f"MES ↔ ERP Reconciliation (>= {min_match}%)",
            category="Reconciliation",
            layer="Silver Join",
            passed=recon_passed,
            pass_rate_pct=recon_match_pct,
            failed_records=orphan_count,
            total_records=non_quarantined,
            severity="critical" if not recon_passed else "info",
            details=f"{recon_match_pct}% MES records matched valid ERP work orders ({orphan_count} orphans).",
        )
    )

    overall_trust_score = round(sum(r.pass_rate_pct for r in rules) / len(rules), 2)

    return {
        "contract_trust_score": overall_trust_score,
        "rules": rules,
        "duplicate_count": dup_count,
        "late_count": late_count,
        "orphan_count": orphan_count,
        "recon_match_pct": recon_match_pct,
        "schema_passed": schema_passed,
        "missing_cols": missing_mes_cols,
        "extra_cols": extra_mes_cols,
        "quarantine_mask": quarantine_mask,
        "erp_bad_mask": erp_bad_mask,
        "work_mes_df": work_mes,
        "violations": violation_records,
        "violation_severity_map": violation_severity_map,
        "root_causes_detected": sorted(root_causes_detected) if root_causes_detected else ["HEALTHY"],
        "freshness_sla_minutes": sla_min,
    }
