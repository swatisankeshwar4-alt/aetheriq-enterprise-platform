"""Deterministic multi-format synthetic Manufacturing data generator (DE-075).

Produces TWO real representative source files under data/sources/:
1. mes_machine_telemetry.json  (MES edge telemetry JSON feed)
2. erp_work_orders.csv         (SAP ERP production work orders CSV feed)

Supports 5 controlled scenarios (happy path + 4 realistic contract faults):
- happy_path              : Normal production + mild natural variance + 2 realistic late arrivals
- schema_drift            : Renames temperature_c -> temp_celsius & adds unexpected firmware_patch_v2
- duplicate_batch         : Upstream retry replays 36 duplicate MES records (tests idempotency)
- malformed_values        : Sensor calibration fault (negative units, 999.9°C, 148% OEE, null WO)
- late_arrival_and_orphan : Delayed feeds (>60m lag) + orphan work_order_ids failing reconciliation
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd

from backend.config.domain_config import DOMAIN_CONFIG


LINE_PROFILES: dict[str, dict[str, float]] = {
    "CNC-Machining-A1": {"units": 420, "defect_pct": 1.6, "cycle": 24.5, "temp": 64.0, "vib": 2.4, "oee": 89.2, "cost": 48.0},
    "Stamping-Press-B2": {"units": 680, "defect_pct": 2.1, "cycle": 12.2, "temp": 58.0, "vib": 3.8, "oee": 86.5, "cost": 29.0},
    "Robotic-Weld-C3": {"units": 510, "defect_pct": 2.8, "cycle": 19.8, "temp": 84.0, "vib": 3.1, "oee": 82.4, "cost": 64.0},
    "Paint-Shop-D4": {"units": 390, "defect_pct": 1.9, "cycle": 31.0, "temp": 49.0, "vib": 1.6, "oee": 87.8, "cost": 42.0},
    "Final-Assembly-E5": {"units": 460, "defect_pct": 1.4, "cycle": 28.4, "temp": 34.0, "vib": 1.2, "oee": 91.4, "cost": 78.0},
    "QA-Testing-F6": {"units": 445, "defect_pct": 0.9, "cycle": 15.6, "temp": 26.0, "vib": 0.8, "oee": 93.6, "cost": 22.0},
}

SKU_BY_LINE: dict[str, str] = {
    "CNC-Machining-A1": "SKU-TRQ-401",
    "Stamping-Press-B2": "SKU-CHS-212",
    "Robotic-Weld-C3": "SKU-FRM-889",
    "Paint-Shop-D4": "SKU-PNT-110",
    "Final-Assembly-E5": "SKU-DRV-770",
    "QA-Testing-F6": "SKU-CTL-305",
}


def generate_manufacturing_sources(
    sources_dir: Path,
    days: int = 30,
    seed: int = 75,
    scenario: str = "happy_path",
) -> dict[str, Any]:
    """Write representative MES JSON + ERP CSV source files and return source metadata."""
    sources_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    now_utc = datetime.now(timezone.utc)
    start_date = (now_utc - timedelta(days=days - 1)).date()

    plants = DOMAIN_CONFIG.plants
    lines = DOMAIN_CONFIG.lines

    mes_records: list[dict[str, Any]] = []
    erp_records: list[dict[str, Any]] = []

    for day_idx in range(days):
        cur_date = start_date + timedelta(days=day_idx)
        weekday_mult = 0.88 if cur_date.weekday() >= 5 else 1.03

        for line_idx, line_id in enumerate(lines):
            profile = LINE_PROFILES[line_id]
            plant_id = plants[(day_idx + line_idx) % len(plants)]
            sku_code = SKU_BY_LINE[line_id]
            wo_id = f"WO-{cur_date.strftime('%Y%m%d')}-{line_idx + 1:02d}"
            batch_id = f"BATCH-{cur_date.strftime('%Y%m%d')}-{(line_idx % 3) + 1:02d}"

            event_dt = datetime(cur_date.year, cur_date.month, cur_date.day, 14, 0, tzinfo=timezone.utc) + timedelta(minutes=int(line_idx * 7))
            lag_min = float(rng.uniform(4.0, 26.0))

            units = int(max(120, profile["units"] * weekday_mult * float(rng.normal(1.0, 0.045))))
            planned = int(units * float(rng.uniform(0.98, 1.04)))
            defect_rate = max(0.3, profile["defect_pct"] * float(rng.normal(1.0, 0.14)))
            defect_units = int(round(units * defect_rate / 100.0))
            cycle_sec = round(max(4.0, profile["cycle"] * float(rng.normal(1.0, 0.05))), 2)
            temp_c = round(max(16.0, profile["temp"] * float(rng.normal(1.0, 0.04))), 2)
            vib_mm = round(max(0.2, profile["vib"] * float(rng.normal(1.0, 0.09))), 2)
            oee = round(float(np.clip(profile["oee"] * float(rng.normal(1.0, 0.025)), 55.0, 99.4)), 2)

            gt_anomaly = False
            anomaly_note = ""

            # Representative realistic operational anomalies (labeled for ML validation!)
            if line_id == "Robotic-Weld-C3" and day_idx in (days - 4, days - 3, days - 2):
                temp_c = round(temp_c * 1.38, 2)
                vib_mm = round(vib_mm * 2.25, 2)
                defect_units = int(round(units * 0.095))
                oee = round(max(52.0, oee - 16.5), 2)
                gt_anomaly = True
                anomaly_note = "Weld torch thermal drift increased spatter defects and dropped OEE"
            elif line_id == "Stamping-Press-B2" and day_idx in (days - 6, days - 5):
                vib_mm = round(vib_mm * 2.1, 2)
                cycle_sec = round(cycle_sec * 1.42, 2)
                defect_units = int(round(units * 0.078))
                oee = round(max(56.0, oee - 12.8), 2)
                gt_anomaly = True
                anomaly_note = "Die bearing vibration spike forced press deceleration"
            elif line_id == "CNC-Machining-A1" and day_idx == days - 1:
                temp_c = round(temp_c * 1.45, 2)
                defect_units = int(round(units * 0.082))
                oee = round(max(58.0, oee - 14.0), 2)
                gt_anomaly = True
                anomaly_note = "Spindle coolant pressure drop triggered micro-fracture scrap"

            # Mild realistic late arrivals even on happy_path
            if scenario == "happy_path" and day_idx == days - 1 and line_idx in (2, 4):
                lag_min = 78.5 if line_idx == 2 else 66.0

            if scenario == "late_arrival_and_orphan" and day_idx >= days - 3 and line_idx in (0, 2, 4):
                lag_min = round(float(rng.uniform(95.0, 210.0)), 1)

            ingested_dt = event_dt + timedelta(minutes=lag_min)

            mes_records.append(
                {
                    "record_id": f"MES-{cur_date.strftime('%Y%m%d')}-{line_idx + 1:02d}",
                    "batch_id": batch_id,
                    "event_timestamp": event_dt.isoformat(),
                    "ingested_at": ingested_dt.isoformat(),
                    "plant_id": plant_id,
                    "line_id": line_id,
                    "work_order_id": wo_id,
                    "sku_code": sku_code,
                    "units_produced": units,
                    "defect_units": defect_units,
                    "cycle_time_sec": cycle_sec,
                    "temperature_c": temp_c,
                    "vibration_mm_s": vib_mm,
                    "oee_pct": oee,
                    "producer_system": "MES-Edge-Gateway",
                    "_ground_truth_anomaly": gt_anomaly,
                    "_anomaly_note": anomaly_note,
                }
            )

            erp_records.append(
                {
                    "work_order_id": wo_id,
                    "plant_id": plant_id,
                    "line_id": line_id,
                    "sku_code": sku_code,
                    "planned_units": planned,
                    "unit_cost_usd": round(profile["cost"] * float(rng.normal(1.0, 0.03)), 2),
                    "due_date": (cur_date + timedelta(days=2)).isoformat(),
                    "customer_tier": "Tier-1" if line_idx in (0, 2, 4) else "Tier-2",
                    "contract_sla_hours": 24 if line_idx in (0, 2, 4) else 48,
                    "order_status": "RELEASED" if day_idx >= days - 2 else "CLOSED",
                }
            )

    # Apply controlled fault injections
    fault_summary = "Baseline multi-format run with 2 minor late arrivals and 6 labeled equipment anomalies."

    if scenario == "schema_drift":
        for rec in mes_records:
            rec["temp_celsius"] = rec.pop("temperature_c")
            rec["firmware_patch_v2"] = "edge-fw-4.2.1"
        fault_summary = "Injected SCHEMA EVOLUTION: MES producer renamed 'temperature_c' -> 'temp_celsius' and added unexpected 'firmware_patch_v2'."

    elif scenario == "duplicate_batch":
        replay = [dict(r) for r in mes_records[-36:]]
        mes_records.extend(replay)
        fault_summary = "Injected DUPLICATE BATCH: Upstream retry replayed 36 duplicate MES records sharing identical record_id & SHA-256 hash."

    elif scenario == "malformed_values":
        base_ts = now_utc.isoformat()
        bad_payloads = [
            {
                "record_id": f"MES-BAD-{seed}-01",
                "batch_id": "BATCH-FAULT-01",
                "event_timestamp": base_ts,
                "ingested_at": (now_utc + timedelta(minutes=8)).isoformat(),
                "plant_id": "Plant-02 Stuttgart",
                "line_id": "Robotic-Weld-C3",
                "work_order_id": erp_records[-1]["work_order_id"],
                "sku_code": "SKU-FRM-889",
                "units_produced": -140,
                "defect_units": 22,
                "cycle_time_sec": 19.4,
                "temperature_c": 999.9,
                "vibration_mm_s": 3.4,
                "oee_pct": 148.0,
                "producer_system": "MES-Edge-Gateway",
                "_ground_truth_anomaly": True,
                "_anomaly_note": "Corrupted thermocouple reading (999.9C), negative units, and OEE > 100%",
            },
            {
                "record_id": f"MES-BAD-{seed}-02",
                "batch_id": "BATCH-FAULT-01",
                "event_timestamp": base_ts,
                "ingested_at": (now_utc + timedelta(minutes=11)).isoformat(),
                "plant_id": "Plant-01 Detroit",
                "line_id": "CNC-Machining-A1",
                "work_order_id": None,
                "sku_code": "SKU-TRQ-401",
                "units_produced": 310,
                "defect_units": 450,
                "cycle_time_sec": -4.0,
                "temperature_c": 66.2,
                "vibration_mm_s": 2.1,
                "oee_pct": 85.0,
                "producer_system": "MES-Edge-Gateway",
                "_ground_truth_anomaly": True,
                "_anomaly_note": "Null work_order_id, defect_units > units_produced, and negative cycle time",
            },
            {
                "record_id": f"MES-BAD-{seed}-03",
                "batch_id": "BATCH-FAULT-01",
                "event_timestamp": base_ts,
                "ingested_at": (now_utc + timedelta(minutes=14)).isoformat(),
                "plant_id": "Plant-03 Pune",
                "line_id": "Stamping-Press-B2",
                "work_order_id": erp_records[-2]["work_order_id"],
                "sku_code": "SKU-CHS-212",
                "units_produced": 540,
                "defect_units": 12,
                "cycle_time_sec": 0.0,
                "temperature_c": -18.5,
                "vibration_mm_s": 42.0,
                "oee_pct": -5.0,
                "producer_system": "MES-Edge-Gateway",
                "_ground_truth_anomaly": True,
                "_anomaly_note": "Sensor calibration drop: negative temp/OEE, zero cycle time, vibration > 25mm/s",
            },
        ]
        mes_records.extend(bad_payloads)
        # Also inject 1 bad ERP CSV record with negative cost
        erp_records.append(
            {
                "work_order_id": f"WO-BAD-{seed}-01",
                "plant_id": "Plant-04 Monterrey",
                "line_id": "Paint-Shop-D4",
                "sku_code": "SKU-PNT-110",
                "planned_units": -50,
                "unit_cost_usd": -12.0,
                "due_date": now_utc.date().isoformat(),
                "customer_tier": "Tier-1",
                "contract_sla_hours": 24,
                "order_status": "ERROR",
            }
        )
        fault_summary = "Injected MALFORMED VALUES: 3 corrupted MES JSON records & 1 negative-cost ERP CSV record."

    elif scenario == "late_arrival_and_orphan":
        # Remove 12 ERP rows to create orphan MES work_order_ids failing reconciliation
        erp_records = erp_records[:-12]
        fault_summary = "Injected LATE ARRIVALS & ORPHAN WORK ORDERS: Delayed MES batches (>95m lag) and 12 missing ERP work orders failing cross-feed reconciliation."

    mes_path = sources_dir / "mes_machine_telemetry.json"
    erp_path = sources_dir / "erp_work_orders.csv"

    with mes_path.open("w", encoding="utf-8") as f:
        json.dump(mes_records, f, indent=2)

    pd.DataFrame(erp_records).to_csv(erp_path, index=False)

    return {
        "mes_json_path": str(mes_path),
        "erp_csv_path": str(erp_path),
        "mes_raw_count": len(mes_records),
        "erp_raw_count": len(erp_records),
        "scenario": scenario,
        "fault_summary": fault_summary,
        "generated_at": now_utc.isoformat(),
    }
