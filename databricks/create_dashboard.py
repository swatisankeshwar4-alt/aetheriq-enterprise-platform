"""Create views, validate every dataset SQL query, and deploy+publish DE-075 Lakeview Dashboard."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = "de075-swati"
CATALOG = "swati_konnuri"
SCHEMA = "de075_gold"
WAREHOUSE_ID = "89c9182287adc5fb"
PARENT_PATH = "/Workspace/Users/swati.k@diggibyte.com/de075_contractpulse"
DISPLAY_NAME = "DE-075 ContractPulse Manufacturing BI"

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "databricks" / "dashboards" / "de075_contractpulse_dashboard.lvdash.json"


def _exec(w: WorkspaceClient, sql: str, schema: str = SCHEMA) -> list[list]:
    resp = w.statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        catalog=CATALOG,
        schema=schema,
        statement=sql,
        wait_timeout="50s",
    )
    if resp.status and resp.status.state != StatementState.SUCCEEDED:
        err = resp.status.error.message if resp.status.error else str(resp.status.state)
        raise RuntimeError(f"SQL FAILED: {err}\n{sql}")
    return list(resp.result.data_array) if resp.result and resp.result.data_array else []


def build_dashboard_spec() -> dict:
    return {
        "datasets": [
            {
                "name": "ds_events",
                "displayName": "Manufacturing Events (Silver)",
                "queryLines": [
                    "SELECT event_date, plant_id, line_id, units_produced, defect_units, ",
                    "defect_rate_pct / 100.0 AS defect_rate_ratio, ",
                    "oee_pct / 100.0 AS oee_ratio, ",
                    "risk_score, value_at_risk_usd, freshness_lag_min, ",
                    "CASE WHEN erp_matched THEN 1.0 ELSE 0.0 END AS erp_matched_ratio, ",
                    "CASE WHEN is_anomaly THEN 1 ELSE 0 END AS anomaly_flag, status ",
                    "FROM vw_silver_events"
                ],
            },
            {
                "name": "ds_line_kpis",
                "displayName": "Production Line KPIs (Gold)",
                "queryLines": [
                    "SELECT line_id, event_count, total_units, total_defects, ",
                    "avg_defect_rate_pct, avg_oee_pct, avg_risk_score, ",
                    "total_value_at_risk_usd, erp_match_rate_pct, anomaly_count ",
                    "FROM plant_line_kpis_gold ORDER BY avg_risk_score DESC"
                ],
            },
            {
                "name": "ds_violations",
                "displayName": "Contract Violations Quarantine",
                "queryLines": [
                    "SELECT violation_id, record_id, contract_id, rule_id, severity, ",
                    "root_cause_category, line_id, plant_id, affected_records, approval_status, details ",
                    "FROM vw_quarantine_violations ORDER BY detected_at DESC"
                ],
            },
            {
                "name": "ds_recon",
                "displayName": "MES vs ERP Reconciliation",
                "queryLines": [
                    "SELECT work_order_id, plant_id, line_id, mes_units_produced, ",
                    "erp_planned_units, is_reconciled, variance_pct ",
                    "FROM vw_mes_erp_reconciliation ORDER BY ABS(variance_pct) DESC LIMIT 40"
                ],
            },
        ],
        "pages": [
            {
                "name": "executive_overview",
                "displayName": "Executive BI Overview",
                "pageType": "PAGE_TYPE_CANVAS",
                "layout": [
                    {
                        "widget": {
                            "name": "hdr_title",
                            "multilineTextboxSpec": {
                                "lines": ["## DE-075 ContractPulse — Manufacturing Data Contract BI"]
                            },
                        },
                        "position": {"x": 0, "y": 0, "width": 12, "height": 1},
                    },
                    {
                        "widget": {
                            "name": "hdr_subtitle",
                            "multilineTextboxSpec": {
                                "lines": [
                                    "Live Lakehouse KPIs backed by **swati_konnuri** Delta tables (`de075_bronze`, `de075_silver`, `de075_gold`, `de075_governance`) — synthetic MES JSON + ERP CSV data."
                                ]
                            },
                        },
                        "position": {"x": 0, "y": 1, "width": 12, "height": 1},
                    },
                    # 4 KPI counters (version 2)
                    {
                        "widget": {
                            "name": "kpi_units",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [
                                            {"name": "sum(units_produced)", "expression": "SUM(`units_produced`)"},
                                            {"name": "daily(event_date)", "expression": "DATE_TRUNC(\"DAY\", `event_date`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "counter",
                                "encodings": {
                                    "value": {
                                        "fieldName": "sum(units_produced)",
                                        "displayName": "Units Produced",
                                        "format": {"type": "number", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}},
                                    },
                                    "period": {"fieldName": "daily(event_date)"},
                                },
                                "frame": {"showTitle": True, "title": "Total Units Produced"},
                            },
                        },
                        "position": {"x": 0, "y": 2, "width": 3, "height": 3},
                    },
                    {
                        "widget": {
                            "name": "kpi_oee",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [
                                            {"name": "avg(oee_ratio)", "expression": "AVG(`oee_ratio`)"},
                                            {"name": "daily(event_date)", "expression": "DATE_TRUNC(\"DAY\", `event_date`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "counter",
                                "encodings": {
                                    "value": {
                                        "fieldName": "avg(oee_ratio)",
                                        "displayName": "Avg Plant OEE",
                                        "format": {"type": "number-percent", "decimalPlaces": {"type": "exact", "places": 1}},
                                    },
                                    "period": {"fieldName": "daily(event_date)"},
                                },
                                "frame": {"showTitle": True, "title": "Avg Plant OEE"},
                            },
                        },
                        "position": {"x": 3, "y": 2, "width": 3, "height": 3},
                    },
                    {
                        "widget": {
                            "name": "kpi_var",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [
                                            {"name": "sum(value_at_risk_usd)", "expression": "SUM(`value_at_risk_usd`)"},
                                            {"name": "daily(event_date)", "expression": "DATE_TRUNC(\"DAY\", `event_date`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "counter",
                                "encodings": {
                                    "value": {
                                        "fieldName": "sum(value_at_risk_usd)",
                                        "displayName": "Value at Risk",
                                        "format": {"type": "number-currency", "currencyCode": "USD", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}},
                                    },
                                    "period": {"fieldName": "daily(event_date)"},
                                },
                                "frame": {"showTitle": True, "title": "Total Value at Risk"},
                            },
                        },
                        "position": {"x": 6, "y": 2, "width": 3, "height": 3},
                    },
                    {
                        "widget": {
                            "name": "kpi_recon",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [
                                            {"name": "avg(erp_matched_ratio)", "expression": "AVG(`erp_matched_ratio`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "counter",
                                "encodings": {
                                    "value": {
                                        "fieldName": "avg(erp_matched_ratio)",
                                        "displayName": "MES-ERP Match",
                                        "format": {"type": "number-percent", "decimalPlaces": {"type": "exact", "places": 1}},
                                    }
                                },
                                "frame": {"showTitle": True, "title": "MES-ERP Reconciliation"},
                            },
                        },
                        "position": {"x": 9, "y": 2, "width": 3, "height": 3},
                    },
                    # Daily OEE Line Chart (version 3)
                    {
                        "widget": {
                            "name": "chart_daily_oee",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [
                                            {"name": "daily(event_date)", "expression": "DATE_TRUNC(\"DAY\", `event_date`)"},
                                            {"name": "avg(oee_ratio)", "expression": "AVG(`oee_ratio`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "line",
                                "encodings": {
                                    "x": {"fieldName": "daily(event_date)", "scale": {"type": "temporal"}, "displayName": "Date"},
                                    "y": {
                                        "fieldName": "avg(oee_ratio)",
                                        "scale": {"type": "quantitative"},
                                        "displayName": "Avg OEE (%)",
                                        "format": {"type": "number-percent", "decimalPlaces": {"type": "exact", "places": 1}},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Daily Plant OEE Trajectory"},
                            },
                        },
                        "position": {"x": 0, "y": 5, "width": 7, "height": 6},
                    },
                    # Risk Score by Line Bar Chart (version 3)
                    {
                        "widget": {
                            "name": "chart_line_risk",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_line_kpis",
                                        "fields": [
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "avg_risk_score", "expression": "`avg_risk_score`"},
                                        ],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "bar",
                                "encodings": {
                                    "x": {"fieldName": "avg_risk_score", "scale": {"type": "quantitative"}, "displayName": "Avg ML Risk Score"},
                                    "y": {"fieldName": "line_id", "scale": {"type": "categorical"}, "displayName": "Production Line"},
                                },
                                "frame": {"showTitle": True, "title": "Composite ML Risk Score by Line"},
                            },
                        },
                        "position": {"x": 7, "y": 5, "width": 5, "height": 6},
                    },
                    # Line KPIs Table (version 2)
                    {
                        "widget": {
                            "name": "tbl_line_kpis",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_line_kpis",
                                        "fields": [
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "total_units", "expression": "`total_units`"},
                                            {"name": "avg_defect_rate_pct", "expression": "`avg_defect_rate_pct`"},
                                            {"name": "avg_oee_pct", "expression": "`avg_oee_pct`"},
                                            {"name": "avg_risk_score", "expression": "`avg_risk_score`"},
                                            {"name": "total_value_at_risk_usd", "expression": "`total_value_at_risk_usd`"},
                                            {"name": "anomaly_count", "expression": "`anomaly_count`"},
                                        ],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "table",
                                "encodings": {
                                    "columns": [
                                        {"fieldName": "line_id", "displayName": "Production Line"},
                                        {"fieldName": "total_units", "displayName": "Total Units"},
                                        {"fieldName": "avg_defect_rate_pct", "displayName": "Defect (%)"},
                                        {"fieldName": "avg_oee_pct", "displayName": "OEE (%)"},
                                        {"fieldName": "avg_risk_score", "displayName": "ML Risk"},
                                        {"fieldName": "total_value_at_risk_usd", "displayName": "Value at Risk ($)"},
                                        {"fieldName": "anomaly_count", "displayName": "Anomalies"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Gold Production Line Health Scorecard"},
                            },
                        },
                        "position": {"x": 0, "y": 11, "width": 12, "height": 5},
                    },
                ],
            },
            {
                "name": "contract_governance",
                "displayName": "Contracts & Reconciliation",
                "pageType": "PAGE_TYPE_CANVAS",
                "layout": [
                    {
                        "widget": {
                            "name": "gov_title",
                            "multilineTextboxSpec": {
                                "lines": ["## Contract Violations Quarantine & MES ↔ ERP Reconciliation"]
                            },
                        },
                        "position": {"x": 0, "y": 0, "width": 12, "height": 1},
                    },
                    {
                        "widget": {
                            "name": "tbl_violations",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_violations",
                                        "fields": [
                                            {"name": "violation_id", "expression": "`violation_id`"},
                                            {"name": "record_id", "expression": "`record_id`"},
                                            {"name": "rule_id", "expression": "`rule_id`"},
                                            {"name": "severity", "expression": "`severity`"},
                                            {"name": "root_cause_category", "expression": "`root_cause_category`"},
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "approval_status", "expression": "`approval_status`"},
                                            {"name": "details", "expression": "`details`"},
                                        ],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "table",
                                "encodings": {
                                    "columns": [
                                        {"fieldName": "violation_id", "displayName": "Violation ID"},
                                        {"fieldName": "record_id", "displayName": "Record ID"},
                                        {"fieldName": "rule_id", "displayName": "Rule"},
                                        {"fieldName": "severity", "displayName": "Severity"},
                                        {"fieldName": "root_cause_category", "displayName": "Root Cause"},
                                        {"fieldName": "line_id", "displayName": "Line"},
                                        {"fieldName": "approval_status", "displayName": "Approval Status"},
                                        {"fieldName": "details", "displayName": "Details"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Quarantined Contract Violations (Governance Evidence)"},
                            },
                        },
                        "position": {"x": 0, "y": 1, "width": 12, "height": 5},
                    },
                    {
                        "widget": {
                            "name": "tbl_recon",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_recon",
                                        "fields": [
                                            {"name": "work_order_id", "expression": "`work_order_id`"},
                                            {"name": "plant_id", "expression": "`plant_id`"},
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "mes_units_produced", "expression": "`mes_units_produced`"},
                                            {"name": "erp_planned_units", "expression": "`erp_planned_units`"},
                                            {"name": "is_reconciled", "expression": "`is_reconciled`"},
                                            {"name": "variance_pct", "expression": "`variance_pct`"},
                                        ],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "table",
                                "encodings": {
                                    "columns": [
                                        {"fieldName": "work_order_id", "displayName": "Work Order"},
                                        {"fieldName": "plant_id", "displayName": "Plant"},
                                        {"fieldName": "line_id", "displayName": "Line"},
                                        {"fieldName": "mes_units_produced", "displayName": "MES Units"},
                                        {"fieldName": "erp_planned_units", "displayName": "ERP Planned"},
                                        {"fieldName": "is_reconciled", "displayName": "Reconciled"},
                                        {"fieldName": "variance_pct", "displayName": "Variance (%)"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "MES ↔ ERP Cross-Feed Reconciliation"},
                            },
                        },
                        "position": {"x": 0, "y": 6, "width": 12, "height": 6},
                    },
                ],
            },
        ],
        "uiSettings": {
            "theme": {
                "canvasBackgroundColor": {"light": "#F4F7FC", "dark": "#0F172A"},
                "widgetBackgroundColor": {"light": "#FFFFFF", "dark": "#1E293B"},
                "fontColor": {"light": "#0F172A", "dark": "#F8FAFC"},
                "selectionColor": {"light": "#2563EB", "dark": "#60A5FA"},
                "visualizationColors": [
                    "#2563EB", "#0D9488", "#7C3AED", "#F97316", "#10B981", "#E11D48"
                ],
                "widgetHeaderAlignment": "LEFT",
                "widgetCornerRadius": 12,
            }
        },
    }


def main() -> int:
    w = WorkspaceClient(profile=PROFILE)

    print("1. Creating thin views inside swati_konnuri.de075_gold...")
    _exec(
        w,
        "CREATE OR REPLACE VIEW swati_konnuri.de075_gold.vw_silver_events AS "
        "SELECT * FROM swati_konnuri.de075_silver.manufacturing_events_silver",
    )
    _exec(
        w,
        "CREATE OR REPLACE VIEW swati_konnuri.de075_gold.vw_quarantine_violations AS "
        "SELECT * FROM swati_konnuri.de075_governance.contract_violations_quarantine",
    )

    spec = build_dashboard_spec()
    print("2. Validating all 4 dataset SQL queries against swati_konnuri.de075_gold...")
    for ds in spec["datasets"]:
        sql = "".join(ds["queryLines"])
        rows = _exec(w, sql, schema=SCHEMA)
        print(f"   OK: {ds['name']} -> {len(rows)} row(s)")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    print(f"3. Saved dashboard JSON -> {OUT_JSON}")

    serialized = json.dumps(spec)
    print("4. Creating Lakeview dashboard in workspace...")
    proc = subprocess.run(
        [
            "databricks", "lakeview", "create",
            "--display-name", DISPLAY_NAME,
            "--warehouse-id", WAREHOUSE_ID,
            "--dataset-catalog", CATALOG,
            "--dataset-schema", SCHEMA,
            "--serialized-dashboard", serialized,
            "--json", json.dumps({"parent_path": PARENT_PATH}),
            "--output", "json",
            "--profile", PROFILE,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print("CREATE FAILED:", proc.stderr, proc.stdout)
        return 1

    created = json.loads(proc.stdout)
    dash_id = created["dashboard_id"]
    print(f"Created Dashboard ID: {dash_id}")

    print("5. Publishing Lakeview dashboard...")
    pub = subprocess.run(
        [
            "databricks", "lakeview", "publish", dash_id,
            "--warehouse-id", WAREHOUSE_ID,
            "--output", "json",
            "--profile", PROFILE,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if pub.returncode != 0:
        print("PUBLISH FAILED:", pub.stderr, pub.stdout)
        return 1

    url = f"https://diggibyte.databricks.com/sql/dashboardsv3/{dash_id}?o=7474644116043573"
    print(f"PUBLISHED DASHBOARD URL: {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
