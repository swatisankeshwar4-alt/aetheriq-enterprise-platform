"""Deploy DE-075 ContractPulse Lakehouse artifacts & synthetic data into Databricks catalog `swati_konnuri`.

Supports OAuth2 CLI profile authentication (recommended, zero PAT required):
    python3.14.exe databricks/deploy_to_databricks.py --profile de075-swati

Only creates/populates objects inside catalog `swati_konnuri`:
- Schemas: de075_bronze, de075_silver, de075_gold, de075_governance
- Volume : swati_konnuri.de075_bronze.raw_sources (uploads MES JSON + ERP CSV)
- Tables : mes_telemetry_raw, erp_work_orders_raw, manufacturing_events_silver,
           contract_violations_quarantine, contract_audit_log, plant_line_kpis_gold
- View   : swati_konnuri.de075_gold.vw_mes_erp_reconciliation
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.catalog import VolumeType
from databricks.sdk.service.sql import StatementState

from backend.config.settings import get_settings
from backend.data_engineering.ingestion import MultiFormatManufacturingIngestor
from backend.data_engineering.medallion import MedallionExecutor
from backend.data_engineering.validation import load_contracts_yaml


def _exec_sql(w: WorkspaceClient, warehouse_id: str, catalog: str, sql: str) -> list[list]:
    resp = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id,
        catalog=catalog,
        statement=sql,
        wait_timeout="50s",
    )
    if resp.status and resp.status.state != StatementState.SUCCEEDED:
        err = resp.status.error.message if resp.status.error else str(resp.status.state)
        raise RuntimeError(f"SQL failed ({resp.status.state}): {err}\nQuery:\n{sql[:400]}")
    if resp.result and resp.result.data_array:
        return list(resp.result.data_array)
    return []


def _sql_str(val: object) -> str:
    if val is None:
        return "NULL"
    s = str(val).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{s}'"


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy DE-075 ContractPulse into swati_konnuri.")
    parser.add_argument("--profile", default="de075-swati", help="Databricks OAuth CLI profile name.")
    args = parser.parse_args()

    settings = get_settings()
    catalog = settings.databricks_catalog or "swati_konnuri"
    warehouse_name = settings.databricks_sql_warehouse_name or "swati_konnuri"

    w = WorkspaceClient(profile=args.profile)
    me = w.current_user.me()
    print(f"Authenticated as: {me.user_name} | Host: {w.config.host}")

    # 1. Resolve SQL warehouse
    warehouses = list(w.warehouses.list())
    wh = next((x for x in warehouses if x.name == warehouse_name), None)
    if wh is None:
        wh = warehouses[0] if warehouses else None
    if wh is None or not wh.id:
        raise RuntimeError(f"No accessible SQL warehouse found (expected '{warehouse_name}').")
    warehouse_id = wh.id
    print(f"Using SQL Warehouse: {wh.name} (id={warehouse_id}, state={wh.state})")

    # 2. Execute DDL script to create schemas, Delta tables & reconciliation view
    sql_path = ROOT / "databricks" / "sql" / "de075_lakehouse_setup.sql"
    raw_sql = sql_path.read_text(encoding="utf-8")
    statements = [
        stmt.strip()
        for stmt in raw_sql.split(";")
        if stmt.strip() and not all(line.strip().startswith("--") for line in stmt.strip().splitlines())
    ]
    for idx, stmt in enumerate(statements, 1):
        print(f"  [DDL {idx}/{len(statements)}] executing...")
        _exec_sql(w, warehouse_id, catalog, stmt)

    # 3. Ensure Managed Volume exists for raw source files
    volume_full = f"{catalog}.de075_bronze.raw_sources"
    try:
        w.volumes.read(volume_full)
        print(f"Volume already exists: {volume_full}")
    except Exception:
        w.volumes.create(
            catalog_name=catalog,
            schema_name="de075_bronze",
            name="raw_sources",
            volume_type=VolumeType.MANAGED,
            comment="Synthetic MES JSON & ERP CSV source files for DE-075 ContractPulse.",
        )
        print(f"Created managed volume: {volume_full}")

    # 4. Generate representative synthetic DE-075 datasets (malformed_values scenario
    #    so reviewers see both clean records AND real quarantined contract violations!)
    contracts = load_contracts_yaml(settings.contracts_path)
    run_id = f"DBX-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    sources_dir = ROOT / "data" / "sources_dbx"
    ingestor = MultiFormatManufacturingIngestor(sources_dir)
    raw_payload = ingestor.ingest(run_id=run_id, days=30, seed=75, scenario="malformed_values")

    executor = MedallionExecutor(ROOT / "data" / "dbx_stage")
    exec_res = executor.execute(
        run_id=run_id,
        raw_payload=raw_payload,
        contracts=contracts,
        trigger_type="databricks_deploy",
        scenario="malformed_values",
    )

    # 5. Upload MES JSON and ERP CSV to Unity Catalog Volume
    for local_file, remote_name in [
        (Path(raw_payload["mes_json_path"]), "mes_machine_telemetry.json"),
        (Path(raw_payload["erp_csv_path"]), "erp_work_orders.csv"),
    ]:
        remote_path = f"/Volumes/{catalog}/de075_bronze/raw_sources/{remote_name}"
        with local_file.open("rb") as fh:
            w.files.upload(remote_path, fh, overwrite=True)
        print(f"Uploaded source file -> {remote_path}")

    # 6. Populate Bronze tables via read_files from UC Volume (clean idempotent overwrite)
    print("Loading Bronze Delta tables from UC Volume...")
    _exec_sql(w, warehouse_id, catalog, f"TRUNCATE TABLE {catalog}.de075_bronze.mes_telemetry_raw")
    _exec_sql(
        w,
        warehouse_id,
        catalog,
        f"""
        INSERT INTO {catalog}.de075_bronze.mes_telemetry_raw
        SELECT
          record_id,
          batch_id,
          CAST(event_timestamp AS TIMESTAMP),
          CAST(ingested_at AS TIMESTAMP),
          plant_id,
          line_id,
          work_order_id,
          sku_code,
          CAST(units_produced AS INT),
          CAST(defect_units AS INT),
          CAST(cycle_time_sec AS DOUBLE),
          CAST(temperature_c AS DOUBLE),
          CAST(vibration_mm_s AS DOUBLE),
          CAST(oee_pct AS DOUBLE),
          producer_system,
          'mes_machine_telemetry.json' AS _source_file,
          '{run_id}' AS _ingest_run_id,
          SHA2(TO_JSON(STRUCT(record_id, batch_id, work_order_id, units_produced, temperature_c)), 256) AS _record_hash
        FROM read_files('/Volumes/{catalog}/de075_bronze/raw_sources/mes_machine_telemetry.json', format => 'json', multiLine => true)
        """,
    )

    _exec_sql(w, warehouse_id, catalog, f"TRUNCATE TABLE {catalog}.de075_bronze.erp_work_orders_raw")
    _exec_sql(
        w,
        warehouse_id,
        catalog,
        f"""
        INSERT INTO {catalog}.de075_bronze.erp_work_orders_raw
        SELECT
          work_order_id,
          plant_id,
          line_id,
          sku_code,
          CAST(planned_units AS INT),
          CAST(unit_cost_usd AS DOUBLE),
          CAST(due_date AS DATE),
          customer_tier,
          CAST(contract_sla_hours AS INT),
          order_status,
          'erp_work_orders.csv' AS _source_file,
          '{run_id}' AS _ingest_run_id,
          SHA2(TO_JSON(STRUCT(work_order_id, planned_units, unit_cost_usd)), 256) AS _record_hash
        FROM read_files('/Volumes/{catalog}/de075_bronze/raw_sources/erp_work_orders.csv', format => 'csv', header => true)
        """,
    )

    # 7. Populate Silver Delta table from validated & ML-scored Silver DataFrame
    print("Loading Silver Delta table...")
    silver_df = exec_res["silver_df"]
    _exec_sql(w, warehouse_id, catalog, f"TRUNCATE TABLE {catalog}.de075_silver.manufacturing_events_silver")
    batch_size = 50
    for start in range(0, len(silver_df), batch_size):
        chunk = silver_df.iloc[start : start + batch_size]
        values_sql = []
        for _, r in chunk.iterrows():
            values_sql.append(
                "("
                f"{_sql_str(r['record_id'])}, CAST({_sql_str(r['event_date'])} AS DATE), "
                f"{_sql_str(r['plant_id'])}, {_sql_str(r['line_id'])}, {_sql_str(r['work_order_id'])}, "
                f"{_sql_str(r['sku_code'])}, {int(r['units_produced'])}, {int(r['defect_units'])}, "
                f"{float(r['defect_rate_pct'])}, {float(r['cycle_time_sec'])}, {float(r['temperature_c'])}, "
                f"{float(r['vibration_mm_s'])}, {float(r['oee_pct'])}, {float(r['freshness_lag_min'])}, "
                f"{'TRUE' if bool(r['erp_matched']) else 'FALSE'}, {float(r['order_value_usd'])}, "
                f"{float(r['anomaly_score'])}, {float(r['risk_score'])}, {float(r['value_at_risk_usd'])}, "
                f"{'TRUE' if bool(r['is_anomaly']) else 'FALSE'}, {_sql_str(r['status'])}, {_sql_str(r['_record_hash'])}"
                ")"
            )
        _exec_sql(
            w,
            warehouse_id,
            catalog,
            f"INSERT INTO {catalog}.de075_silver.manufacturing_events_silver VALUES " + ",\n".join(values_sql),
        )

    # 8. Populate Governance Quarantine & Audit Log
    print("Loading Governance quarantine & audit log tables...")
    _exec_sql(w, warehouse_id, catalog, f"TRUNCATE TABLE {catalog}.de075_governance.contract_violations_quarantine")
    approvals = exec_res["approvals"]
    if approvals:
        v_sql = []
        for a in approvals:
            v_sql.append(
                "("
                f"{_sql_str(a.violation_id)}, {_sql_str(a.record_id)}, {_sql_str(a.contract_id)}, "
                f"{_sql_str(a.rule_id)}, {_sql_str(a.severity)}, {_sql_str(a.root_cause_category)}, "
                f"{_sql_str(a.line_id)}, {_sql_str(a.plant_id)}, {_sql_str(a.details)}, "
                f"{_sql_str(a.raw_evidence)}, {int(a.affected_records)}, {_sql_str(a.status)}, CURRENT_TIMESTAMP()"
                ")"
            )
        _exec_sql(
            w,
            warehouse_id,
            catalog,
            f"INSERT INTO {catalog}.de075_governance.contract_violations_quarantine VALUES " + ",\n".join(v_sql),
        )

    run_rec = exec_res["run_record"]
    _exec_sql(
        w,
        warehouse_id,
        catalog,
        f"""
        INSERT INTO {catalog}.de075_governance.contract_audit_log VALUES (
          'AUD-{uuid.uuid4().hex[:6].upper()}',
          CURRENT_TIMESTAMP(),
          {_sql_str(me.user_name)},
          'DATABRICKS_DEPLOY',
          '{run_id}',
          {_sql_str(run_rec.status)},
          {_sql_str(f"Deployed DE-075 run: Trust={run_rec.dq_score}%, Quarantined={run_rec.quarantined_rows}, Recon={run_rec.recon_match_pct}%")}
        )
        """,
    )

    # 9. Materialize Gold Plant/Line KPI Delta table
    print("Materializing Gold KPI table...")
    _exec_sql(
        w,
        warehouse_id,
        catalog,
        f"""
        CREATE OR REPLACE TABLE {catalog}.de075_gold.plant_line_kpis_gold AS
        SELECT
          line_id,
          COUNT(*) AS event_count,
          SUM(units_produced) AS total_units,
          SUM(defect_units) AS total_defects,
          ROUND(AVG(defect_rate_pct), 2) AS avg_defect_rate_pct,
          ROUND(AVG(oee_pct), 2) AS avg_oee_pct,
          ROUND(AVG(risk_score), 1) AS avg_risk_score,
          ROUND(SUM(value_at_risk_usd), 2) AS total_value_at_risk_usd,
          ROUND(SUM(CASE WHEN erp_matched THEN 1 ELSE 0 END) / COUNT(*) * 100.0, 2) AS erp_match_rate_pct,
          SUM(CASE WHEN is_anomaly THEN 1 ELSE 0 END) AS anomaly_count
        FROM {catalog}.de075_silver.manufacturing_events_silver
        GROUP BY line_id
        ORDER BY avg_risk_score DESC
        """,
    )

    # 10. Save verification summary JSON for inspection
    summary = {
        "host": w.config.host,
        "user": me.user_name,
        "catalog": catalog,
        "warehouse_id": warehouse_id,
        "warehouse_name": wh.name,
        "run_id": run_id,
        "counts": {},
    }
    for tbl in [
        f"{catalog}.de075_bronze.mes_telemetry_raw",
        f"{catalog}.de075_bronze.erp_work_orders_raw",
        f"{catalog}.de075_silver.manufacturing_events_silver",
        f"{catalog}.de075_governance.contract_violations_quarantine",
        f"{catalog}.de075_governance.contract_audit_log",
        f"{catalog}.de075_gold.plant_line_kpis_gold",
    ]:
        rows = _exec_sql(w, warehouse_id, catalog, f"SELECT COUNT(*) FROM {tbl}")
        summary["counts"][tbl] = int(rows[0][0]) if rows else 0

    print("\n=== DEPLOYMENT SUMMARY ===")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
