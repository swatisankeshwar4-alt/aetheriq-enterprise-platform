-- Reusable Databricks SQL Transformation & Anomaly Detection Template
-- Replace ${catalog}.${schema} with verified Unity Catalog coordinates tomorrow.

CREATE OR REPLACE TABLE ${catalog}.${schema}.gold_workstream_summary AS
WITH stats AS (
  SELECT
    workstream,
    AVG(avg_latency_ms) AS mean_latency,
    STDDEV_POP(avg_latency_ms) AS std_latency,
    AVG(error_rate_pct) AS mean_error,
    AVG(sla_compliance_pct) AS mean_sla,
    SUM(cost_usd) AS total_cost_usd,
    SUM(records_processed) AS total_records
  FROM ${catalog}.${schema}.telemetry_silver
  GROUP BY workstream
)
SELECT
  workstream,
  ROUND(mean_latency, 2) AS avg_latency_ms,
  ROUND(mean_error, 2) AS avg_error_rate_pct,
  ROUND(mean_sla, 2) AS avg_sla_compliance_pct,
  ROUND(total_cost_usd, 2) AS total_cost_usd,
  total_records
FROM stats
ORDER BY avg_sla_compliance_pct ASC;
