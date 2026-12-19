"""Create/update and publish Dashboard #2: DE-075 Pipeline Health, Data Quality & Anomaly Triage."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = "de075-swati"
CATALOG = "swati_konnuri"
SCHEMA = "de075_gold"
WAREHOUSE_ID = "89c9182287adc5fb"
PARENT_PATH = "/Workspace/Users/swati.k@diggibyte.com/de075_contractpulse"
DISPLAY_NAME = "DE-075 Pipeline Health, Data Quality & Anomaly Triage"
ORG_ID = "7474644116043573"

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "databricks" / "dashboards" / "de075_pipeline_dq_triage_dashboard.lvdash.json"
ASSETS_JSON = ROOT / "databricks" / "pipeline_assets.json"

LAYER_COLOR_MAPPINGS = [
    {"value": "Bronze", "color": "#2563EB"},
    {"value": "Quarantine", "color": "#E11D48"},
    {"value": "Silver", "color": "#0D9488"},
    {"value": "Gold", "color": "#10B981"},
]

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


def create_views(w: WorkspaceClient) -> None:
    _exec(
        w,
        """
        CREATE OR REPLACE VIEW swati_konnuri.de075_gold.vw_sdp_pipeline_health AS
        SELECT 1 AS stage_order, '1. Bronze MES (JSON)' AS layer_name, 'Bronze' AS layer_tier, COUNT(*) AS row_count
        FROM swati_konnuri.de075_pipeline.bronze_mes_telemetry
        UNION ALL
        SELECT 2, '2. Bronze ERP (CSV)', 'Bronze', COUNT(*)
        FROM swati_konnuri.de075_pipeline.bronze_erp_work_orders
        UNION ALL
        SELECT 3, '3. Quarantine Defects', 'Quarantine', COUNT(*)
        FROM swati_konnuri.de075_pipeline.quarantine_mes_contract_violations
        UNION ALL
        SELECT 4, '4. Silver Validated', 'Silver', COUNT(*)
        FROM swati_konnuri.de075_pipeline.silver_manufacturing_events
        UNION ALL
        SELECT 5, '5. Gold Plant-Line KPIs', 'Gold', COUNT(*)
        FROM swati_konnuri.de075_pipeline.gold_plant_line_kpis
        """,
    )
    _exec(
        w,
        """
        CREATE OR REPLACE VIEW swati_konnuri.de075_gold.vw_sdp_quarantine AS
        SELECT record_id, work_order_id, plant_id, line_id, units_produced, defect_units, temperature_c, violation_reason
        FROM swati_konnuri.de075_pipeline.quarantine_mes_contract_violations
        """,
    )
    _exec(
        w,
        """
        CREATE OR REPLACE VIEW swati_konnuri.de075_gold.vw_governance_audit_log AS
        SELECT * FROM swati_konnuri.de075_governance.contract_audit_log
        """,
    )


def build_dashboard_spec() -> dict:
    return {
        "datasets": [
            {
                "name": "ds_sdp_health",
                "displayName": "Lakeflow SDP Medallion Throughput",
                "queryLines": [
                    "SELECT stage_order, layer_name, layer_tier, row_count ",
                    "FROM vw_sdp_pipeline_health ORDER BY stage_order ASC"
                ],
            },
            {
                "name": "ds_triage_events",
                "displayName": "Silver Events & Anomaly Triage",
                "queryLines": [
                    "SELECT record_id, event_date, plant_id, line_id, work_order_id, ",
                    "units_produced, defect_units, defect_rate_pct, oee_pct, ",
                    "freshness_lag_min, risk_score, value_at_risk_usd, ",
                    "CASE WHEN is_anomaly THEN 1 ELSE 0 END AS anomaly_flag, ",
                    "CASE LOWER(status) WHEN 'critical' THEN 'Critical' WHEN 'warning' THEN 'Warning' ELSE 'Healthy' END AS risk_status ",
                    "FROM vw_silver_events"
                ],
            },
            {
                "name": "ds_sdp_quarantine",
                "displayName": "Lakeflow SDP Quarantined Defects",
                "queryLines": [
                    "SELECT record_id, work_order_id, plant_id, line_id, ",
                    "units_produced, defect_units, temperature_c, violation_reason ",
                    "FROM vw_sdp_quarantine"
                ],
            },
            {
                "name": "ds_audit_log",
                "displayName": "Immutable Governance Audit Log",
                "queryLines": [
                    "SELECT * FROM vw_governance_audit_log LIMIT 50"
                ],
            },
        ],
        "pages": [
            {
                "name": "pipeline_dq_triage",
                "displayName": "Pipeline Health & Anomaly Triage",
                "pageType": "PAGE_TYPE_CANVAS",
                "layout": [
                    {
                        "widget": {
                            "name": "ops_hdr_title",
                            "multilineTextboxSpec": {
                                "lines": ["## DE-075 Pipeline Health, Data Quality & Anomaly Triage"]
                            },
                        },
                        "position": {"x": 0, "y": 0, "width": 12, "height": 1},
                    },
                    # Horizontal Inline Filter Bar (Plant | Production Line | Risk Status)
                    {
                        "widget": {
                            "name": "ops_filter_plant",
                            "queries": [
                                {
                                    "name": "q_triage_plant",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [{"name": "plant_id", "expression": "`plant_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                                {
                                    "name": "q_q_plant",
                                    "query": {
                                        "datasetName": "ds_sdp_quarantine",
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
                                        {"fieldName": "plant_id", "displayName": "Plant (Events)", "queryName": "q_triage_plant"},
                                        {"fieldName": "plant_id", "displayName": "Plant (Quarantine)", "queryName": "q_q_plant"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Plant"},
                            },
                        },
                        "position": {"x": 0, "y": 1, "width": 4, "height": 1},
                    },
                    {
                        "widget": {
                            "name": "ops_filter_line",
                            "queries": [
                                {
                                    "name": "q_triage_line",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [{"name": "line_id", "expression": "`line_id`"}],
                                        "disaggregated": False,
                                    },
                                },
                                {
                                    "name": "q_q_line",
                                    "query": {
                                        "datasetName": "ds_sdp_quarantine",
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
                                        {"fieldName": "line_id", "displayName": "Line (Events)", "queryName": "q_triage_line"},
                                        {"fieldName": "line_id", "displayName": "Line (Quarantine)", "queryName": "q_q_line"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Production Line"},
                            },
                        },
                        "position": {"x": 4, "y": 1, "width": 4, "height": 1},
                    },
                    {
                        "widget": {
                            "name": "ops_filter_status",
                            "queries": [
                                {
                                    "name": "q_triage_status",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [{"name": "risk_status", "expression": "`risk_status`"}],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "filter-multi-select",
                                "encodings": {
                                    "fields": [
                                        {"fieldName": "risk_status", "displayName": "Risk Status", "queryName": "q_triage_status"}
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Risk Status"},
                            },
                        },
                        "position": {"x": 8, "y": 1, "width": 4, "height": 1},
                    },
                    # 4 KPI Counters (y=2, height=3)
                    {
                        "widget": {
                            "name": "ops_kpi_anomalies",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [
                                            {"name": "sum(anomaly_flag)", "expression": "SUM(`anomaly_flag`)"},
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
                                    "value": {"fieldName": "sum(anomaly_flag)", "displayName": "Anomalies Flagged"},
                                    "period": {"fieldName": "daily(event_date)"},
                                },
                                "frame": {"showTitle": True, "title": "Total ML Anomalies Flagged"},
                            },
                        },
                        "position": {"x": 0, "y": 2, "width": 3, "height": 3},
                    },
                    {
                        "widget": {
                            "name": "ops_kpi_lag",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [
                                            {"name": "avg(freshness_lag_min)", "expression": "AVG(`freshness_lag_min`)"},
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
                                        "fieldName": "avg(freshness_lag_min)",
                                        "displayName": "Avg Lag (min)",
                                        "format": {"type": "number", "decimalPlaces": {"type": "exact", "places": 1}},
                                    },
                                    "period": {"fieldName": "daily(event_date)"},
                                },
                                "frame": {"showTitle": True, "title": "Avg Freshness Lag (min)"},
                            },
                        },
                        "position": {"x": 3, "y": 2, "width": 3, "height": 3},
                    },
                    {
                        "widget": {
                            "name": "ops_kpi_quarantine",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_sdp_quarantine",
                                        "fields": [
                                            {"name": "count(*)", "expression": "COUNT(`*`)"}
                                        ],
                                        "disaggregated": False,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "counter",
                                "encodings": {
                                    "value": {"fieldName": "count(*)", "displayName": "Quarantined Rows"}
                                },
                                "frame": {"showTitle": True, "title": "SDP Quarantined Defects"},
                            },
                        },
                        "position": {"x": 6, "y": 2, "width": 3, "height": 3},
                    },
                    {
                        "widget": {
                            "name": "ops_kpi_peak_risk",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [
                                            {"name": "max(risk_score)", "expression": "MAX(`risk_score`)"}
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
                                        "fieldName": "max(risk_score)",
                                        "displayName": "Peak Risk (0-100)",
                                        "format": {"type": "number", "decimalPlaces": {"type": "exact", "places": 1}},
                                    }
                                },
                                "frame": {"showTitle": True, "title": "Peak ML Risk Score"},
                            },
                        },
                        "position": {"x": 9, "y": 2, "width": 3, "height": 3},
                    },
                    # Row 2 Charts (y=5, height=6)
                    {
                        "widget": {
                            "name": "ops_chart_throughput",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_sdp_health",
                                        "fields": [
                                            {"name": "layer_name", "expression": "`layer_name`"},
                                            {"name": "layer_tier", "expression": "`layer_tier`"},
                                            {"name": "row_count", "expression": "`row_count`"},
                                        ],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "bar",
                                "encodings": {
                                    "x": {"fieldName": "layer_name", "scale": {"type": "categorical"}, "displayName": "Pipeline Layer"},
                                    "y": {"fieldName": "row_count", "scale": {"type": "quantitative"}, "displayName": "Row Count"},
                                    "color": {
                                        "fieldName": "layer_tier",
                                        "displayName": "Tier",
                                        "scale": {"type": "categorical", "mappings": LAYER_COLOR_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Lakeflow SDP Medallion Row Throughput"},
                            },
                        },
                        "position": {"x": 0, "y": 5, "width": 6, "height": 6},
                    },
                    {
                        "widget": {
                            "name": "ops_chart_freshness",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [
                                            {"name": "daily(event_date)", "expression": "DATE_TRUNC(\"DAY\", `event_date`)"},
                                            {"name": "avg(freshness_lag_min)", "expression": "AVG(`freshness_lag_min`)"},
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
                                    "y": {"fieldName": "avg(freshness_lag_min)", "scale": {"type": "quantitative"}, "displayName": "Avg Freshness Lag (min)"},
                                    "color": {
                                        "fieldName": "plant_id",
                                        "displayName": "Plant",
                                        "scale": {"type": "categorical", "mappings": PLANT_COLOR_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Daily Freshness SLA Lag (min) by Plant"},
                            },
                        },
                        "position": {"x": 6, "y": 5, "width": 6, "height": 6},
                    },
                    # Row 3 Charts (y=11, height=6)
                    {
                        "widget": {
                            "name": "ops_chart_scatter",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [
                                            {"name": "defect_rate_pct", "expression": "`defect_rate_pct`"},
                                            {"name": "risk_score", "expression": "`risk_score`"},
                                            {"name": "risk_status", "expression": "`risk_status`"},
                                        ],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 3,
                                "widgetType": "scatter",
                                "encodings": {
                                    "x": {"fieldName": "defect_rate_pct", "scale": {"type": "quantitative"}, "displayName": "Defect Rate (%)"},
                                    "y": {"fieldName": "risk_score", "scale": {"type": "quantitative"}, "displayName": "Composite Risk Score"},
                                    "color": {
                                        "fieldName": "risk_status",
                                        "displayName": "Risk Status",
                                        "scale": {"type": "categorical", "mappings": RISK_STATUS_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "ML Anomaly Triage — Defect Rate vs Risk Score"},
                            },
                        },
                        "position": {"x": 0, "y": 11, "width": 6, "height": 6},
                    },
                    {
                        "widget": {
                            "name": "ops_chart_anom_line",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "plant_id", "expression": "`plant_id`"},
                                            {"name": "sum(anomaly_flag)", "expression": "SUM(`anomaly_flag`)"},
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
                                    "y": {"fieldName": "sum(anomaly_flag)", "scale": {"type": "quantitative"}, "displayName": "Flagged Anomalies"},
                                    "color": {
                                        "fieldName": "plant_id",
                                        "displayName": "Plant",
                                        "scale": {"type": "categorical", "mappings": PLANT_COLOR_MAPPINGS},
                                    },
                                },
                                "frame": {"showTitle": True, "title": "Anomaly Count by Production Line & Plant"},
                            },
                        },
                        "position": {"x": 6, "y": 11, "width": 6, "height": 6},
                    },
                    # Row 4 Color-Graded Anomaly Triage Table (y=17, height=5)
                    {
                        "widget": {
                            "name": "ops_tbl_triage",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_triage_events",
                                        "fields": [
                                            {"name": "record_id", "expression": "`record_id`"},
                                            {"name": "plant_id", "expression": "`plant_id`"},
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "risk_status", "expression": "`risk_status`"},
                                            {"name": "risk_score", "expression": "`risk_score`"},
                                            {"name": "defect_rate_pct", "expression": "`defect_rate_pct`"},
                                            {"name": "freshness_lag_min", "expression": "`freshness_lag_min`"},
                                            {"name": "value_at_risk_usd", "expression": "`value_at_risk_usd`"},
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
                                        {"fieldName": "record_id", "displayName": "Record ID"},
                                        {"fieldName": "plant_id", "displayName": "Plant"},
                                        {"fieldName": "line_id", "displayName": "Line"},
                                        {
                                            "fieldName": "risk_status",
                                            "displayName": "Status",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "Critical"}, "operator": "="}, "backgroundColor": {"hex": "#FFE4E6"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "Warning"}, "operator": "="}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "Healthy"}, "operator": "="}, "backgroundColor": {"hex": "#D1FAE5"}},
                                                ],
                                            },
                                        },
                                        {
                                            "fieldName": "risk_score",
                                            "displayName": "Risk Score",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "50"}, "operator": ">="}, "backgroundColor": {"hex": "#FECDD3"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "25"}, "operator": ">="}, "backgroundColor": {"hex": "#FED7AA"}},
                                                ],
                                            },
                                        },
                                        {"fieldName": "defect_rate_pct", "displayName": "Defect (%)"},
                                        {
                                            "fieldName": "freshness_lag_min",
                                            "displayName": "Lag (min)",
                                            "style": {
                                                "type": "basic",
                                                "rules": [
                                                    {"condition": {"operand": {"type": "data-value", "value": "60"}, "operator": ">"}, "backgroundColor": {"hex": "#FFE4E6"}},
                                                    {"condition": {"operand": {"type": "data-value", "value": "30"}, "operator": ">="}, "backgroundColor": {"hex": "#FFEDD5"}},
                                                ],
                                            },
                                        },
                                        {
                                            "fieldName": "value_at_risk_usd",
                                            "displayName": "Value at Risk ($)",
                                            "format": {"type": "number-currency", "currencyCode": "USD", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}},
                                        },
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Anomaly Triage Queue (Color-Graded by Risk & SLA)"},
                            },
                        },
                        "position": {"x": 0, "y": 17, "width": 12, "height": 5},
                    },
                    # Row 5: SDP Quarantine Table + Audit Log (y=22, height=5)
                    {
                        "widget": {
                            "name": "ops_tbl_sdp_q",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_sdp_quarantine",
                                        "fields": [
                                            {"name": "record_id", "expression": "`record_id`"},
                                            {"name": "plant_id", "expression": "`plant_id`"},
                                            {"name": "line_id", "expression": "`line_id`"},
                                            {"name": "temperature_c", "expression": "`temperature_c`"},
                                            {"name": "violation_reason", "expression": "`violation_reason`"},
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
                                        {"fieldName": "record_id", "displayName": "Record ID"},
                                        {"fieldName": "plant_id", "displayName": "Plant"},
                                        {"fieldName": "line_id", "displayName": "Line"},
                                        {"fieldName": "temperature_c", "displayName": "Temp (°C)"},
                                        {"fieldName": "violation_reason", "displayName": "Violation Reason"},
                                    ]
                                },
                                "frame": {"showTitle": True, "title": "Lakeflow SDP Quarantined Defects"},
                            },
                        },
                        "position": {"x": 0, "y": 22, "width": 7, "height": 5},
                    },
                    {
                        "widget": {
                            "name": "ops_tbl_audit",
                            "queries": [
                                {
                                    "name": "main_query",
                                    "query": {
                                        "datasetName": "ds_audit_log",
                                        "fields": [],
                                        "disaggregated": True,
                                    },
                                }
                            ],
                            "spec": {
                                "version": 2,
                                "widgetType": "table",
                                "encodings": {"columns": []},
                                "frame": {"showTitle": True, "title": "Immutable Governance Audit Log"},
                            },
                        },
                        "position": {"x": 7, "y": 22, "width": 5, "height": 5},
                    },
                ],
            }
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

    print("1. Creating thin views for Dashboard #2 inside swati_konnuri.de075_gold...")
    create_views(w)

    spec = build_dashboard_spec()

    # Fetch exact columns for audit log table widget so it renders cleanly
    audit_cols_resp = _exec(w, "DESCRIBE TABLE swati_konnuri.de075_gold.vw_governance_audit_log")
    audit_cols = [r[0] for r in audit_cols_resp if r and r[0] and not r[0].startswith("#")][:5]
    for item in spec["pages"][0]["layout"]:
        if item["widget"]["name"] == "ops_tbl_audit":
            item["widget"]["queries"][0]["query"]["fields"] = [
                {"name": c, "expression": f"`{c}`"} for c in audit_cols
            ]
            item["widget"]["spec"]["encodings"]["columns"] = [
                {"fieldName": c, "displayName": c.replace("_", " ").title()} for c in audit_cols
            ]

    print("2. Validating all 4 dataset SQL queries live...")
    for ds in spec["datasets"]:
        sql = "".join(ds["queryLines"])
        rows = _exec(w, sql, schema=SCHEMA)
        print(f"   OK: {ds['name']} -> {len(rows)} row(s)")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    print(f"3. Saved dashboard JSON -> {OUT_JSON}")

    assets = json.loads(ASSETS_JSON.read_text(encoding="utf-8")) if ASSETS_JSON.exists() else {}
    dash_id = assets.get("ops_dashboard_id")
    serialized = json.dumps(spec)

    if dash_id:
        print(f"4. Updating existing Dashboard #2: {dash_id}...")
        proc = subprocess.run(
            [
                "databricks", "lakeview", "update", dash_id,
                "--display-name", DISPLAY_NAME,
                "--warehouse-id", WAREHOUSE_ID,
                "--dataset-catalog", CATALOG,
                "--dataset-schema", SCHEMA,
                "--serialized-dashboard", serialized,
                "--output", "json",
                "--profile", PROFILE,
            ],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            print("UPDATE FAILED:", proc.stderr, proc.stdout)
            return 1
    else:
        print("4. Creating Dashboard #2 in workspace...")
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
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            print("CREATE FAILED:", proc.stderr, proc.stdout)
            return 1
        dash_id = json.loads(proc.stdout)["dashboard_id"]

    print(f"5. Publishing Dashboard #2 ({dash_id})...")
    pub = subprocess.run(
        [
            "databricks", "lakeview", "publish", dash_id,
            "--warehouse-id", WAREHOUSE_ID,
            "--output", "json",
            "--profile", PROFILE,
        ],
        capture_output=True, text=True, check=False,
    )
    if pub.returncode != 0:
        print("PUBLISH FAILED:", pub.stderr, pub.stdout)
        return 1

    url = f"https://diggibyte.databricks.com/sql/dashboardsv3/{dash_id}?o={ORG_ID}"
    assets["ops_dashboard_id"] = dash_id
    assets["ops_dashboard_name"] = DISPLAY_NAME
    assets["ops_dashboard_url"] = url
    ASSETS_JSON.write_text(json.dumps(assets, indent=2), encoding="utf-8")
    print(f"UPDATED & PUBLISHED DASHBOARD #2 URL: {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
