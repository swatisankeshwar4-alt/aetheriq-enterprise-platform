"""Update and publish the existing DE-075 Lakeview AI/BI Dashboard with rich color grading & global filters."""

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
DASHBOARD_ID = "01f1fb6ed5331e6088c4ce32392e3b04"
DISPLAY_NAME = "DE-075 ContractPulse Manufacturing BI"
ORG_ID = "7474644116043573"

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "databricks" / "dashboards" / "de075_contractpulse_dashboard.lvdash.json"

PLANT_COLOR_MAPPINGS = [
    {"value": "Plant-01 Detroit", "color": "#2563EB"},
    {"value": "Plant-02 Stuttgart", "color": "#0D9488"},
    {"value": "Plant-03 Pune", "color": "#7C3AED"},
    {"value": "Plant-04 Monterrey", "color": "#F97316"},
]

RISK_STATUS_MAPPINGS = [
    {"value": "Healthy", "color": "#10B981"},
    {"value": "Warning", "color": "#F97316"},
    {"value": "Critical", "color": "#E11D48"},
]

RISK_TIER_MAPPINGS = [
    {"value": "Critical", "color": "#E11D48"},
    {"value": "Elevated", "color": "#F97316"},
    {"value": "Healthy", "color": "#10B981"},
]

SEVERITY_MAPPINGS = [
    {"value": "critical", "color": "#E11D48"},
    {"value": "warning", "color": "#F97316"},
    {"value": "info", "color": "#2563EB"},
]

RECON_STATUS_MAPPINGS = [
    {"value": "Matched", "color": "#10B981"},
    {"value": "Orphan / Mismatch", "color": "#E11D48"},
]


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
                    "CASE WHEN is_anomaly THEN 1 ELSE 0 END AS anomaly_flag, ",
                    "CASE LOWER(status) WHEN 'critical' THEN 'Critical' WHEN 'warning' THEN 'Warning' ELSE 'Healthy' END AS risk_status ",
                    "FROM vw_silver_events"
                ],
            },
            {
                "name": "ds_line_kpis",
                "displayName": "Production Line KPIs (Gold)",
                "queryLines": [
                    "SELECT line_id, event_count, total_units, total_defects, ",
                    "avg_defect_rate_pct, avg_oee_pct, avg_risk_score, ",
                    "avg_oee_pct / 100.0 AS oee_ratio, ",
                    "total_value_at_risk_usd, erp_match_rate_pct, anomaly_count, ",
                    "CASE WHEN avg_risk_score >= 45 THEN 'Critical' WHEN avg_risk_score >= 25 THEN 'Elevated' ELSE 'Healthy' END AS risk_tier ",
                    "FROM plant_line_kpis_gold ORDER BY avg_risk_score DESC"
                ],
            },
            {
                "name": "ds_violations",
                "displayName": "Contract Violations Quarantine",
                "queryLines": [
                    "SELECT violation_id, record_id, contract_id, rule_id, LOWER(severity) AS severity, ",
                    "root_cause_category, line_id, plant_id, affected_records, approval_status, details ",
                    "FROM vw_quarantine_violations ORDER BY detected_at DESC"
                ],
            },
            {
                "name": "ds_recon",
                "displayName": "MES vs ERP Reconciliation",
                "queryLines": [
                    "SELECT work_order_id, plant_id, line_id, mes_units_produced, ",
                    "erp_planned_units, is_reconciled, variance_pct, ",
                    "CASE WHEN is_reconciled THEN 'Matched' ELSE 'Orphan / Mismatch' END AS recon_status ",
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
                                "lines": ["## DE-075 ContractPulse — Manufacturing Data Contract Intelligence"]
                            },
                        },
                        "position": {"x": 0, "y": 0, "width": 12, "height": 1},
                    },
                    # Horizontal inline filter bar (Plant | Production Line | Event Date)
                    {
                        "widget": {
                            "name": "filter_plant",
                            "queries": [
                                {
                                    "name": "q_events_plant",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [{"name": "plant_id", "expression": "`plant_id`"}],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "filter-multi-select",
                                "encodings": {
                                    "fields": [
                                        {"fieldName": "plant_id", "displayName": "Plant", "queryName": "q_events_plant"}
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Plant"},
                            },
                        },
                        "position": {"x": 0, "y": 1, "width": 4, "height": 1},
                    },
                    {
                        "widget": {
                            "name": "filter_line",
                            "queries": [
                                {
                                    "name": "q_events_line",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [{"name": "line_id", "expression": "`line_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                                {
                                    "name": "q_kpi_line",
                                    "query": {
                                        "datasetName": "ds_line_kpis",
                                        "fields": [{"name": "line_id", "expression": "`line_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "filter-multi-select",
                                "encodings": {
                                    "fields": [
                                        {"fieldName": "line_id", "displayName": "Line (Events)", "queryName": "q_events_line"},
                                        {"fieldName": "line_id", "displayName": "Line (KPIs)", "queryName": "q_kpi_line"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Production Line"},
                            },
                        },
                        "position": {"x": 4, "y": 1, "width": 4, "height": 1},
                    },
                    {
                        "widget": {
                            "name": "filter_date",
                            "queries": [
                                {
                                    "name": "q_events_date",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [{"name": "event_date", "expression": "`event_date`"}],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "filter-date-range-picker",
                                "encodings": {
                                    "fields": [
                                        {"fieldName": "event_date", "queryName": "q_events_date"}
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Event Date"},
                            },
                        },
                        "position": {"x": 8, "y": 1, "width": 4, "height": 1},
                    },
                    # 4 Color-graded KPI Counters with Daily Trend Sparklines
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
                    # Multi-Plant Daily OEE Area Chart (v3)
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
                                            {"name": "plant_id", "expression": "`plant_id`"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "area",
                                "encodings": {
                                    "x": {"fieldName": "daily(event_date)", "scale": {"type": "temporal"}, "displayName": "Date"},
                                    "y": {
                                        "fieldName": "avg(oee_ratio)",
                                        "scale": {"type": "quantitative"},
                                        "displayName": "Avg OEE (%)",
                                        "format": {"type": "number-percent", "decimalPlaces": {"type": "exact", "places": 1}},
                                    },
                                    "color": {
                                        "fieldName": "plant_id",
                                        "displayName": "Plant",
                                        "scale": {"type": "categorical", "mappings": PLANT_COLOR_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Daily Plant OEE Trajectory by Site"},
                            },
                        },
                        "position": {"x": 0, "y": 5, "width": 7, "height": 6},
                    },
                    # Events by Risk Status Pie/Donut Chart (v3)
                    {
                        "widget": {
                            "name": "chart_risk_status_pie",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [
                                            {"name": "risk_status", "expression": "`risk_status`"},
                                            {"name": "count(*)", "expression": "COUNT(`*`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "pie",
                                "encodings": {
                                    "angle": {"fieldName": "count(*)", "scale": {"type": "quantitative"}, "displayName": "Events"},
                                    "color": {
                                        "fieldName": "risk_status",
                                        "displayName": "Risk Status",
                                        "scale": {"type": "categorical", "mappings": RISK_STATUS_MAPPINGS},
                                    },
                                    "label": {"show": True},
                                },
                                "frame": {"showTitle": True, "title": "Telemetry Events by Risk Status"},
                            },
                        },
                        "position": {"x": 7, "y": 5, "width": 5, "height": 6},
                    },
                    # Composite ML Risk Score by Line Horizontal Bar Chart colored by Risk Tier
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
                                            {"name": "risk_tier", "expression": "`risk_tier`"},
                                        ],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "bar",
                                "encodings": {
                                    "x": {"fieldName": "avg_risk_score", "scale": {"type": "quantitative"}, "displayName": "Avg ML Risk Score (0-100)"},
                                    "y": {"fieldName": "line_id", "scale": {"type": "categorical"}, "displayName": "Production Line"},
                                    "color": {
                                        "fieldName": "risk_tier",
                                        "displayName": "Risk Tier",
                                        "scale": {"type": "categorical", "mappings": RISK_TIER_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Composite ML Risk Score by Line"},
                            },
                        },
                        "position": {"x": 0, "y": 11, "width": 6, "height": 6},
                    },
                    # Value at Risk ($) by Production Line & Plant Bar Chart
                    {
                        "widget": {
                            "name": "chart_var_by_line",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_events",
                                        "fields": [
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "plant_id", "expression": "`plant_id`"},
                                            {"name": "sum(value_at_risk_usd)", "expression": "SUM(`value_at_risk_usd`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "bar",
                                "encodings": {
                                    "x": {"fieldName": "line_id", "scale": {"type": "categorical"}, "displayName": "Production Line"},
                                    "y": {
                                        "fieldName": "sum(value_at_risk_usd)",
                                        "scale": {"type": "quantitative"},
                                        "displayName": "Value at Risk ($)",
                                        "format": {"type": "number-currency", "currencyCode": "USD", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}},
                                    },
                                    "color": {
                                        "fieldName": "plant_id",
                                        "displayName": "Plant",
                                        "scale": {"type": "categorical", "mappings": PLANT_COLOR_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Financial Exposure ($) by Line & Plant"},
                            },
                        },
                        "position": {"x": 6, "y": 11, "width": 6, "height": 6},
                    },
                    # Color-Graded Gold Production Line Health Scorecard Table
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
                                            {"name": "risk_tier", "expression": "`risk_tier`"},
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
                                        {
                                            "fieldName": "risk_tier",
                                            "displayName": "Risk Tier",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "Critical"}, "operator": "="}, "backgroundColor": {"hex": "#FFE4E6"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "Elevated"}, "operator": "="}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "Healthy"}, "operator": "="}, "backgroundColor": {"hex": "#D1FAE5"}},
                                                ],
                                            },
                                        },
                                        {"fieldName": "total_units", "displayName": "Total Units"},
                                        {
                                            "fieldName": "avg_defect_rate_pct",
                                            "displayName": "Defect (%)",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "6"}, "operator": ">="}, "backgroundColor": {"hex": "#FFE4E6"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "3"}, "operator": ">="}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                ],
                                            },
                                        },
                                        {
                                            "fieldName": "avg_oee_pct",
                                            "displayName": "OEE (%)",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "80"}, "operator": ">="}, "backgroundColor": {"hex": "#D1FAE5"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "70"}, "operator": "<"}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                ],
                                            },
                                        },
                                        {
                                            "fieldName": "avg_risk_score",
                                            "displayName": "ML Risk",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "45"}, "operator": ">="}, "backgroundColor": {"hex": "#FECDD3"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "25"}, "operator": ">="}, "backgroundColor": {"hex": "#FED7AA"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "25"}, "operator": "<"}, "backgroundColor": {"hex": "#D1FAE5"}},
                                                ],
                                            },
                                        },
                                        {
                                            "fieldName": "total_value_at_risk_usd",
                                            "displayName": "Value at Risk ($)",
                                            "format": {"type": "number-currency", "currencyCode": "USD", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}},
                                        },
                                        {"fieldName": "anomaly_count", "displayName": "Anomalies"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Gold Production Line Health Scorecard (Color-Graded)"},
                            },
                        },
                        "position": {"x": 0, "y": 17, "width": 12, "height": 5},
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
                    # Horizontal inline filter bar (Plant | Production Line)
                    {
                        "widget": {
                            "name": "gov_filter_plant",
                            "queries": [
                                {
                                    "name": "q_gov_vio_plant",
                                    "query": {
                                        "datasetName": "ds_violations",
                                        "fields": [{"name": "plant_id", "expression": "`plant_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                                {
                                    "name": "q_gov_recon_plant",
                                    "query": {
                                        "datasetName": "ds_recon",
                                        "fields": [{"name": "plant_id", "expression": "`plant_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "filter-multi-select",
                                "encodings": {
                                    "fields": [
                                        {"fieldName": "plant_id", "displayName": "Plant (Violations)", "queryName": "q_gov_vio_plant"},
                                        {"fieldName": "plant_id", "displayName": "Plant (Reconciliation)", "queryName": "q_gov_recon_plant"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Plant"},
                            },
                        },
                        "position": {"x": 0, "y": 1, "width": 6, "height": 1},
                    },
                    {
                        "widget": {
                            "name": "gov_filter_line",
                            "queries": [
                                {
                                    "name": "q_gov_vio_line",
                                    "query": {
                                        "datasetName": "ds_violations",
                                        "fields": [{"name": "line_id", "expression": "`line_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                                {
                                    "name": "q_gov_recon_line",
                                    "query": {
                                        "datasetName": "ds_recon",
                                        "fields": [{"name": "line_id", "expression": "`line_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "filter-multi-select",
                                "encodings": {
                                    "fields": [
                                        {"fieldName": "line_id", "displayName": "Line (Violations)", "queryName": "q_gov_vio_line"},
                                        {"fieldName": "line_id", "displayName": "Line (Reconciliation)", "queryName": "q_gov_recon_line"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Production Line"},
                            },
                        },
                        "position": {"x": 6, "y": 1, "width": 6, "height": 1},
                    },
                    # Bar chart: Violations by Root-Cause Category & Severity
                    {
                        "widget": {
                            "name": "chart_vio_root_cause",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_violations",
                                        "fields": [
                                            {"name": "root_cause_category", "expression": "`root_cause_category`"},
                                            {"name": "severity", "expression": "`severity`"},
                                            {"name": "sum(affected_records)", "expression": "SUM(`affected_records`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "bar",
                                "encodings": {
                                    "x": {"fieldName": "root_cause_category", "scale": {"type": "categorical"}, "displayName": "Root-Cause Category"},
                                    "y": {"fieldName": "sum(affected_records)", "scale": {"type": "quantitative"}, "displayName": "Affected Records"},
                                    "color": {
                                        "fieldName": "severity",
                                        "displayName": "Severity",
                                        "scale": {"type": "categorical", "mappings": SEVERITY_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Affected Records by Root-Cause & Severity"},
                            },
                        },
                        "position": {"x": 0, "y": 2, "width": 6, "height": 5},
                    },
                    # Bar chart: Reconciliation Variance by Line & Status
                    {
                        "widget": {
                            "name": "chart_recon_variance",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_recon",
                                        "fields": [
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "recon_status", "expression": "`recon_status`"},
                                            {"name": "avg(variance_pct)", "expression": "AVG(`variance_pct`)"},
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "bar",
                                "encodings": {
                                    "x": {"fieldName": "line_id", "scale": {"type": "categorical"}, "displayName": "Production Line"},
                                    "y": {"fieldName": "avg(variance_pct)", "scale": {"type": "quantitative"}, "displayName": "Avg Variance (%)"},
                                    "color": {
                                        "fieldName": "recon_status",
                                        "displayName": "Status",
                                        "scale": {"type": "categorical", "mappings": RECON_STATUS_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Avg MES ↔ ERP Variance (%) by Line"},
                            },
                        },
                        "position": {"x": 6, "y": 2, "width": 6, "height": 5},
                    },
                    # Color-Graded Quarantined Violations Table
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
                                        {
                                            "fieldName": "severity",
                                            "displayName": "Severity",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "critical"}, "operator": "="}, "backgroundColor": {"hex": "#FFE4E6"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "warning"}, "operator": "="}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                ],
                                            },
                                        },
                                        {"fieldName": "root_cause_category", "displayName": "Root Cause"},
                                        {"fieldName": "line_id", "displayName": "Line"},
                                        {
                                            "fieldName": "approval_status",
                                            "displayName": "Approval Status",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "pending_approval"}, "operator": "="}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "approved"}, "operator": "="}, "backgroundColor": {"hex": "#D1FAE5"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "dry_run_validated"}, "operator": "="}, "backgroundColor": {"hex": "#DBEAFE"}},
                                                ],
                                            },
                                        },
                                        {"fieldName": "details", "displayName": "Details"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Quarantined Contract Violations (Governance Evidence)"},
                            },
                        },
                        "position": {"x": 0, "y": 7, "width": 12, "height": 5},
                    },
                    # Color-Graded MES <-> ERP Reconciliation Table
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
                                            {"name": "recon_status", "expression": "`recon_status`"},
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
                                        {
                                            "fieldName": "recon_status",
                                            "displayName": "Status",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "Matched"}, "operator": "="}, "backgroundColor": {"hex": "#D1FAE5"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "Orphan / Mismatch"}, "operator": "="}, "backgroundColor": {"hex": "#FFE4E6"}},
                                                ],
                                            },
                                        },
                                        {
                                            "fieldName": "variance_pct",
                                            "displayName": "Variance (%)",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "5"}, "operator": ">="}, "backgroundColor": {"hex": "#FFE4E6"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "2"}, "operator": ">="}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                ],
                                            },
                                        },
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "MES ↔ ERP Cross-Feed Reconciliation"},
                            },
                        },
                        "position": {"x": 0, "y": 12, "width": 12, "height": 6},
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
                    "#2563EB",
                    "#0D9488",
                    "#7C3AED",
                    "#F97316",
                    "#10B981",
                    "#E11D48",
                    "#0284C7",
                    "#D97706",
                ],
                "widgetHeaderAlignment": "LEFT",
                "widgetCornerRadius": 12,
            }
        },
    }


def main() -> int:
    w = WorkspaceClient(profile=PROFILE)

    spec = build_dashboard_spec()
    print("1. Validating all 4 dataset SQL queries against swati_konnuri.de075_gold...")
    for ds in spec["datasets"]:
        sql = "".join(ds["queryLines"])
        rows = _exec(w, sql, schema=SCHEMA)
        print(f"   OK: {ds['name']} -> {len(rows)} row(s)")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    print(f"2. Saved dashboard JSON -> {OUT_JSON}")

    serialized = json.dumps(spec)
    print(f"3. Updating existing Lakeview dashboard {DASHBOARD_ID}...")
    upd = subprocess.run(
        [
            "databricks", "lakeview", "update", DASHBOARD_ID,
            "--display-name", DISPLAY_NAME,
            "--warehouse-id", WAREHOUSE_ID,
            "--dataset-catalog", CATALOG,
            "--dataset-schema", SCHEMA,
            "--serialized-dashboard", serialized,
            "--output", "json",
            "--profile", PROFILE,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if upd.returncode != 0:
        print("UPDATE FAILED:", upd.stderr, upd.stdout)
        return 1

    print("4. Re-publishing Lakeview dashboard...")
    pub = subprocess.run(
        [
            "databricks", "lakeview", "publish", DASHBOARD_ID,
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

    url = f"https://diggibyte.databricks.com/sql/dashboardsv3/{DASHBOARD_ID}?o={ORG_ID}"
    print(f"UPDATED & PUBLISHED DASHBOARD URL: {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
