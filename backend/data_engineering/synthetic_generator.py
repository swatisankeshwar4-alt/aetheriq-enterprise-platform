"""Deterministic synthetic operational telemetry generator.

Generates realistic multi-workstream operational data with intentional duplicates,
missing values, and injected anomaly bursts so Data Quality rules, Medallion transforms,
and AI Root Cause Analysis operate on genuine signals rather than trivial flat data.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
import numpy as np
import pandas as pd

from backend.config.domain_config import DOMAIN_CONFIG


WORKSTREAM_PROFILES: dict[str, dict[str, float]] = {
    "Core Ingestion": {
        "base_records": 42000,
        "base_throughput": 185.0,
        "base_latency": 95.0,
        "base_error": 0.65,
        "base_cost": 410.0,
    },
    "Customer Orders": {
        "base_records": 31500,
        "base_throughput": 142.0,
        "base_latency": 128.0,
        "base_error": 0.90,
        "base_cost": 520.0,
    },
    "Risk & Fraud Scoring": {
        "base_records": 24800,
        "base_throughput": 116.0,
        "base_latency": 215.0,
        "base_error": 1.35,
        "base_cost": 690.0,
    },
    "Inventory Sync": {
        "base_records": 19400,
        "base_throughput": 94.0,
        "base_latency": 110.0,
        "base_error": 0.75,
        "base_cost": 295.0,
    },
    "Supply Chain Events": {
        "base_records": 27600,
        "base_throughput": 125.0,
        "base_latency": 162.0,
        "base_error": 1.15,
        "base_cost": 480.0,
    },
    "Billing & Ledger": {
        "base_records": 16200,
        "base_throughput": 78.0,
        "base_latency": 104.0,
        "base_error": 0.45,
        "base_cost": 360.0,
    },
}


def generate_synthetic_telemetry(
    days: int = 45,
    seed: int = 42,
    scenario: str = "standard",
) -> dict[str, Any]:
    """Generate deterministic operational telemetry DataFrame with synthetic metadata."""
    rng = np.random.default_rng(seed)
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=days - 1)

    rows: list[dict[str, Any]] = []
    workstreams = DOMAIN_CONFIG.workstreams
    regions = DOMAIN_CONFIG.regions

    volume_multiplier = 1.35 if scenario == "high_volume" else 1.0

    for day_idx in range(days):
        current_date = start_date + timedelta(days=day_idx)
        weekday_factor = 0.84 if current_date.weekday() >= 5 else 1.04
        growth_trend = 1.0 + (day_idx / max(days, 1)) * 0.12

        for ws_idx, ws in enumerate(workstreams):
            profile = WORKSTREAM_PROFILES.get(
                ws,
                {
                    "base_records": 20000,
                    "base_throughput": 100.0,
                    "base_latency": 120.0,
                    "base_error": 0.8,
                    "base_cost": 350.0,
                },
            )
            region = regions[(day_idx + ws_idx) % len(regions)]

            noise_vol = float(rng.normal(1.0, 0.06))
            noise_lat = float(rng.normal(1.0, 0.08))
            noise_err = float(rng.normal(1.0, 0.14))

            records_processed = int(
                max(
                    1500,
                    profile["base_records"]
                    * weekday_factor
                    * growth_trend
                    * volume_multiplier
                    * noise_vol,
                )
            )
            throughput_rps = round(
                max(12.0, profile["base_throughput"] * weekday_factor * volume_multiplier * noise_vol),
                2,
            )
            avg_latency_ms = round(max(28.0, profile["base_latency"] * noise_lat), 2)
            error_rate_pct = round(max(0.12, profile["base_error"] * noise_err), 2)
            cost_usd = round(
                max(45.0, profile["base_cost"] * weekday_factor * growth_trend * volume_multiplier * float(rng.normal(1.0, 0.05))),
                2,
            )

            # Inject deterministic operational anomalies for realistic root-cause analysis
            injected_anomaly = False
            anomaly_reason = ""
            if ws == "Risk & Fraud Scoring" and day_idx in (days - 4, days - 3):
                avg_latency_ms = round(avg_latency_ms * 2.15, 2)
                error_rate_pct = round(error_rate_pct * 3.1, 2)
                cost_usd = round(cost_usd * 1.48, 2)
                injected_anomaly = True
                anomaly_reason = "Feature store lookup contention caused scoring tail-latency spike"
            elif ws == "Supply Chain Events" and day_idx == days - 7:
                error_rate_pct = round(error_rate_pct * 2.9, 2)
                avg_latency_ms = round(avg_latency_ms * 1.75, 2)
                injected_anomaly = True
                anomaly_reason = "Upstream partner webhook retry storm increased malformed payloads"
            elif ws == "Customer Orders" and day_idx == days - 2:
                records_processed = int(records_processed * 1.55)
                throughput_rps = round(throughput_rps * 1.45, 2)
                avg_latency_ms = round(avg_latency_ms * 1.68, 2)
                cost_usd = round(cost_usd * 1.38, 2)
                injected_anomaly = True
                anomaly_reason = "Flash promotional traffic surge increased compute autoscaling cost"
            elif scenario == "inject_anomaly" and ws == "Core Ingestion" and day_idx == days - 1:
                avg_latency_ms = round(avg_latency_ms * 2.4, 2)
                error_rate_pct = round(error_rate_pct * 3.5, 2)
                injected_anomaly = True
                anomaly_reason = "Simulated ingestion backpressure spike in live pipeline run"

            sla_compliance_pct = round(
                float(np.clip(100.0 - (error_rate_pct * 1.75) - max(0.0, (avg_latency_ms - 180.0) * 0.045), 76.0, 99.95)),
                2,
            )
            quality_score = round(
                float(np.clip(99.2 - (error_rate_pct * 2.1) - (0.8 if injected_anomaly else 0.0), 74.0, 99.8)),
                2,
            )

            event_id = f"EVT-{current_date.strftime('%Y%m%d')}-{ws_idx + 1:02d}"
            rows.append(
                {
                    "event_id": event_id,
                    "event_date": current_date.isoformat(),
                    "workstream": ws,
                    "region": region,
                    "records_processed": records_processed,
                    "throughput_rps": throughput_rps,
                    "avg_latency_ms": avg_latency_ms,
                    "error_rate_pct": error_rate_pct,
                    "sla_compliance_pct": sla_compliance_pct,
                    "cost_usd": cost_usd,
                    "quality_score": quality_score,
                    "anomaly_hint": anomaly_reason,
                    "is_synthetic": True,
                    "ingested_at": datetime.now(timezone.utc).isoformat(),
                }
            )

    df = pd.DataFrame(rows)

    # Inject ~3% intentional duplicates & ~2% missing region/latency values + 2 invalid rows
    # so Bronze -> Silver DQ checks and deduplication do real measurable work.
    dup_indices = rng.choice(df.index, size=max(4, int(len(df) * 0.03)), replace=False)
    dup_df = df.loc[dup_indices].copy()
    df = pd.concat([df, dup_df], ignore_index=True)

    null_indices = rng.choice(df.index, size=max(3, int(len(df) * 0.02)), replace=False)
    df.loc[null_indices, "region"] = None

    # Add 2 malformed records with negative latency/cost to exercise quarantine rules
    bad_rows = pd.DataFrame(
        [
            {
                "event_id": f"EVT-BAD-{seed}-1",
                "event_date": end_date.isoformat(),
                "workstream": "Customer Orders",
                "region": "NA-East",
                "records_processed": 120,
                "throughput_rps": 14.0,
                "avg_latency_ms": -42.0,
                "error_rate_pct": 1.2,
                "sla_compliance_pct": 95.0,
                "cost_usd": 18.0,
                "quality_score": 88.0,
                "anomaly_hint": "Corrupted negative latency sensor frame",
                "is_synthetic": True,
                "ingested_at": datetime.now(timezone.utc).isoformat(),
            },
            {
                "event_id": f"EVT-BAD-{seed}-2",
                "event_date": end_date.isoformat(),
                "workstream": "Billing & Ledger",
                "region": "EU-West",
                "records_processed": -15,
                "throughput_rps": 5.0,
                "avg_latency_ms": 105.0,
                "error_rate_pct": 0.8,
                "sla_compliance_pct": 97.5,
                "cost_usd": -12.5,
                "quality_score": 90.0,
                "anomaly_hint": "Negative volume/cost rollback artifact",
                "is_synthetic": True,
                "ingested_at": datetime.now(timezone.utc).isoformat(),
            },
        ]
    )
    df = pd.concat([df, bad_rows], ignore_index=True)

    return {
        "dataframe": df,
        "is_synthetic": True,
        "dataset_label": DOMAIN_CONFIG.dataset_label,
        "source_name": "Synthetic Telemetry Generator",
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
