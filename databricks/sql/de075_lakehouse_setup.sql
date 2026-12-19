-- DE-075: Data Contract Enforcement — Manufacturing Edition 75
-- Target Catalog: swati_konnuri | SQL Warehouse: swati_konnuri (Serverless, 2X-Small)
-- Safe to run repeatedly (idempotent CREATE IF NOT EXISTS).

CREATE SCHEMA IF NOT EXISTS swati_konnuri.de075_bronze
  COMMENT 'Immutable raw landing zone preserving 100% source evidence with SHA-256 hashes.';

CREATE SCHEMA IF NOT EXISTS swati_konnuri.de075_silver
  COMMENT 'Contract-validated, deduplicated, ERP-joined manufacturing events with ML risk scores.';

CREATE SCHEMA IF NOT EXISTS swati_konnuri.de075_gold
  COMMENT 'Curated plant & line KPIs for BI dashboards and AI grounding.';

CREATE SCHEMA IF NOT EXISTS swati_konnuri.de075_governance
  COMMENT 'Contract registry, quarantine evidence, and immutable safe-action approval audit log.';

CREATE TABLE IF NOT EXISTS swati_konnuri.de075_bronze.mes_telemetry_raw (
  record_id STRING,
  batch_id STRING,
  event_timestamp TIMESTAMP,
  ingested_at TIMESTAMP,
  plant_id STRING,
  line_id STRING,
  work_order_id STRING,
  sku_code STRING,
  units_produced INT,
  defect_units INT,
  cycle_time_sec DOUBLE,
  temperature_c DOUBLE,
  vibration_mm_s DOUBLE,
  oee_pct DOUBLE,
  producer_system STRING,
  _source_file STRING,
  _ingest_run_id STRING,
  _record_hash STRING
) USING DELTA
COMMENT 'Immutable raw MES JSON telemetry feed (no rows deleted).';

CREATE TABLE IF NOT EXISTS swati_konnuri.de075_bronze.erp_work_orders_raw (
  work_order_id STRING,
  plant_id STRING,
  line_id STRING,
  sku_code STRING,
  planned_units INT,
  unit_cost_usd DOUBLE,
  due_date DATE,
  customer_tier STRING,
  contract_sla_hours INT,
  order_status STRING,
  _source_file STRING,
  _ingest_run_id STRING,
  _record_hash STRING
) USING DELTA
COMMENT 'Immutable raw SAP ERP CSV work orders.';

CREATE TABLE IF NOT EXISTS swati_konnuri.de075_governance.contract_violations_quarantine (
  violation_id STRING,
  record_id STRING,
  contract_id STRING,
  rule_id STRING,
  severity STRING,
  root_cause_category STRING,
  line_id STRING,
  plant_id STRING,
  details STRING,
  raw_evidence STRING,
  affected_records INT,
  approval_status STRING,
  detected_at TIMESTAMP
) USING DELTA;

CREATE TABLE IF NOT EXISTS swati_konnuri.de075_governance.contract_audit_log (
  audit_id STRING,
  event_ts TIMESTAMP,
  actor STRING,
  action_type STRING,
  target_id STRING,
  outcome STRING,
  details STRING
) USING DELTA;

CREATE TABLE IF NOT EXISTS swati_konnuri.de075_silver.manufacturing_events_silver (
  record_id STRING,
  event_date DATE,
  plant_id STRING,
  line_id STRING,
  work_order_id STRING,
  sku_code STRING,
  units_produced INT,
  defect_units INT,
  defect_rate_pct DOUBLE,
  cycle_time_sec DOUBLE,
  temperature_c DOUBLE,
  vibration_mm_s DOUBLE,
  oee_pct DOUBLE,
  freshness_lag_min DOUBLE,
  erp_matched BOOLEAN,
  order_value_usd DOUBLE,
  anomaly_score DOUBLE,
  risk_score DOUBLE,
  value_at_risk_usd DOUBLE,
  is_anomaly BOOLEAN,
  status STRING,
  _record_hash STRING
) USING DELTA;

CREATE OR REPLACE VIEW swati_konnuri.de075_gold.vw_mes_erp_reconciliation AS
SELECT
  m.work_order_id,
  m.plant_id,
  m.line_id,
  SUM(m.units_produced) AS mes_units_produced,
  e.planned_units AS erp_planned_units,
  CASE WHEN e.work_order_id IS NOT NULL THEN TRUE ELSE FALSE END AS is_reconciled,
  ROUND((SUM(m.units_produced) - COALESCE(e.planned_units, 0)) / NULLIF(e.planned_units, 0) * 100.0, 2) AS variance_pct
FROM swati_konnuri.de075_silver.manufacturing_events_silver m
LEFT JOIN swati_konnuri.de075_bronze.erp_work_orders_raw e
  ON m.work_order_id = e.work_order_id
GROUP BY m.work_order_id, m.plant_id, m.line_id, e.planned_units, e.work_order_id;

-- Budget-friendly Databricks SQL AI Function example (uses system.ai.claude-haiku-5-5 / built-in ai_summarize)
-- SELECT
--   violation_id,
--   root_cause_category,
--   ai_summarize(CONCAT(rule_id, ': ', details, ' | Evidence: ', raw_evidence), 45) AS ai_incident_brief
-- FROM swati_konnuri.de075_governance.contract_violations_quarantine
-- LIMIT 5;
