-- DE-075: ContractPulse Manufacturing Data Contract Enforcement
-- Modern Databricks Lakeflow Spark Declarative Pipeline (SDP) SQL
-- Catalog: swati_konnuri | Schema: de075_pipeline
-- Source data: Synthetic MES JSON + ERP CSV in UC Managed Volume

-- ---------------------------------------------------------------------------
-- 1. BRONZE LAYER: Raw Streaming Ingestion with Source Traceability & Hashing
-- ---------------------------------------------------------------------------
CREATE OR REFRESH STREAMING TABLE bronze_mes_telemetry
COMMENT 'Raw MES machine telemetry JSON stream with SHA-256 fingerprint and source traceability'
AS
SELECT
  *,
  current_timestamp() AS _ingest_ts,
  _metadata.file_path AS _source_file,
  sha2(to_json(struct(*)), 256) AS _record_hash
FROM STREAM read_files(
  '/Volumes/swati_konnuri/de075_bronze/raw_sources',
  format => 'json',
  multiLine => true,
  inferColumnTypes => true,
  pathGlobFilter => '*.json'
);

CREATE OR REFRESH STREAMING TABLE bronze_erp_work_orders
COMMENT 'Raw ERP work orders CSV stream with source traceability'
AS
SELECT
  *,
  current_timestamp() AS _ingest_ts,
  _metadata.file_path AS _source_file
FROM STREAM read_files(
  '/Volumes/swati_konnuri/de075_bronze/raw_sources',
  format => 'csv',
  header => true,
  inferSchema => true,
  pathGlobFilter => '*.csv'
);

-- ---------------------------------------------------------------------------
-- 2. QUARANTINE LAYER: Zero Silent Data Loss for Contract Violations
-- ---------------------------------------------------------------------------
CREATE OR REFRESH MATERIALIZED VIEW quarantine_mes_contract_violations
COMMENT 'Isolated MES telemetry records failing contract completeness or range bounds'
AS
SELECT
  record_id,
  batch_id,
  work_order_id,
  plant_id,
  line_id,
  sku_code,
  units_produced,
  defect_units,
  temperature_c,
  vibration_mm_s,
  oee_pct,
  _ingest_ts,
  _source_file,
  _record_hash,
  concat_ws(
    '; ',
    CASE WHEN record_id IS NULL THEN 'NULL_RECORD_ID' END,
    CASE WHEN work_order_id IS NULL THEN 'NULL_WORK_ORDER_ID' END,
    CASE WHEN units_produced IS NULL OR units_produced <= 0 THEN 'INVALID_UNITS_PRODUCED' END,
    CASE WHEN defect_units IS NULL OR defect_units < 0 OR defect_units > units_produced THEN 'INVALID_DEFECT_UNITS' END,
    CASE WHEN temperature_c IS NULL OR temperature_c < 10 OR temperature_c > 140 THEN 'TEMPERATURE_OUT_OF_RANGE' END
  ) AS violation_reason
FROM bronze_mes_telemetry
WHERE
  record_id IS NULL
  OR work_order_id IS NULL
  OR units_produced IS NULL
  OR units_produced <= 0
  OR defect_units IS NULL
  OR defect_units < 0
  OR defect_units > units_produced
  OR temperature_c IS NULL
  OR temperature_c < 10
  OR temperature_c > 140;

-- ---------------------------------------------------------------------------
-- 3. SILVER LAYER: Deduplicated, Contract-Enforced & ERP-Reconciled Events
-- ---------------------------------------------------------------------------
CREATE OR REFRESH MATERIALIZED VIEW silver_manufacturing_events (
  CONSTRAINT valid_record_id EXPECT (record_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valid_work_order EXPECT (work_order_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valid_units EXPECT (units_produced > 0 AND defect_units >= 0 AND defect_units <= units_produced) ON VIOLATION DROP ROW,
  CONSTRAINT valid_temperature EXPECT (temperature_c BETWEEN 10 AND 140) ON VIOLATION DROP ROW
)
COMMENT 'Deduplicated, contract-validated manufacturing telemetry enriched with ERP work orders'
AS
WITH dedup_mes AS (
  SELECT
    *,
    ROW_NUMBER() OVER (PARTITION BY record_id ORDER BY _ingest_ts DESC) AS _rn
  FROM bronze_mes_telemetry
),
dedup_erp AS (
  SELECT
    *,
    ROW_NUMBER() OVER (PARTITION BY work_order_id ORDER BY _ingest_ts DESC) AS _rn
  FROM bronze_erp_work_orders
)
SELECT
  m.record_id,
  m.batch_id,
  m.work_order_id,
  m.plant_id,
  m.line_id,
  m.sku_code,
  CAST(m.units_produced AS DOUBLE) AS units_produced,
  CAST(m.defect_units AS DOUBLE) AS defect_units,
  ROUND((CAST(m.defect_units AS DOUBLE) / NULLIF(CAST(m.units_produced AS DOUBLE), 0)) * 100.0, 2) AS defect_rate_pct,
  CAST(m.temperature_c AS DOUBLE) AS temperature_c,
  CAST(m.vibration_mm_s AS DOUBLE) AS vibration_mm_s,
  CAST(m.oee_pct AS DOUBLE) AS oee_pct,
  (e.work_order_id IS NOT NULL) AS erp_matched,
  COALESCE(CAST(e.planned_units AS DOUBLE), 0.0) AS erp_planned_units,
  ROUND(COALESCE(CAST(e.planned_units AS DOUBLE) * CAST(e.unit_cost_usd AS DOUBLE), 0.0), 2) AS order_value_usd,
  ROUND(
    COALESCE(CAST(e.planned_units AS DOUBLE) * CAST(e.unit_cost_usd AS DOUBLE), 0.0)
    * (CAST(m.defect_units AS DOUBLE) / NULLIF(CAST(m.units_produced AS DOUBLE), 0)),
    2
  ) AS value_at_risk_usd,
  m._ingest_ts,
  m._source_file,
  m._record_hash
FROM dedup_mes m
LEFT JOIN dedup_erp e
  ON m.work_order_id = e.work_order_id AND e._rn = 1
WHERE m._rn = 1;

-- ---------------------------------------------------------------------------
-- 4. GOLD LAYER: Curated Plant & Line Contract KPIs
-- ---------------------------------------------------------------------------
CREATE OR REFRESH MATERIALIZED VIEW gold_plant_line_kpis
COMMENT 'Curated plant and production line KPIs for BI dashboards and contract governance'
AS
SELECT
  plant_id,
  line_id,
  COUNT(*) AS event_count,
  ROUND(SUM(units_produced), 0) AS total_units,
  ROUND(SUM(defect_units), 0) AS total_defects,
  ROUND(AVG(defect_rate_pct), 2) AS avg_defect_rate_pct,
  ROUND(AVG(oee_pct), 2) AS avg_oee_pct,
  ROUND(AVG(CASE WHEN erp_matched THEN 100.0 ELSE 0.0 END), 2) AS erp_match_rate_pct,
  ROUND(SUM(value_at_risk_usd), 2) AS total_value_at_risk_usd,
  current_timestamp() AS _refreshed_at
FROM silver_manufacturing_events
GROUP BY plant_id, line_id
ORDER BY total_value_at_risk_usd DESC;
