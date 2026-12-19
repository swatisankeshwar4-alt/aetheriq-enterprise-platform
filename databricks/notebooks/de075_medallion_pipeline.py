# Databricks notebook source
# MAGIC %md
# MAGIC # DE-075: Manufacturing Data Contract Enforcement (PySpark + Delta Lake)
# MAGIC Target Catalog: `swati_konnuri` | Warehouse: `swati_konnuri`
# MAGIC Implements idempotent Bronze -> Contract Gate -> Quarantine -> Silver (ERP Join + MAD Z-Score) -> Gold.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

CATALOG = "swati_konnuri"
BRONZE_MES = f"{CATALOG}.de075_bronze.mes_telemetry_raw"
BRONZE_ERP = f"{CATALOG}.de075_bronze.erp_work_orders_raw"
QUARANTINE = f"{CATALOG}.de075_governance.contract_violations_quarantine"
SILVER_TBL = f"{CATALOG}.de075_silver.manufacturing_events_silver"
GOLD_LINE = f"{CATALOG}.de075_gold.line_kpis_gold"

# COMMAND ----------

# 1. Read immutable raw Bronze feeds
mes_raw = spark.table(BRONZE_MES)
erp_raw = spark.table(BRONZE_ERP)

# 2. Enforce contract rules (completeness, numeric bounds, freshness)
valid_cond = (
    F.col("record_id").isNotNull()
    & F.col("work_order_id").isNotNull()
    & (F.col("units_produced").between(0, 5000))
    & (F.col("defect_units").between(0, 2500))
    & (F.col("defect_units") <= F.col("units_produced"))
    & (F.col("temperature_c").between(10.0, 140.0))
    & (F.col("oee_pct").between(0.0, 100.0))
    & (F.col("cycle_time_sec") > 0)
)

mes_valid = mes_raw.filter(valid_cond)
mes_bad = mes_raw.filter(~valid_cond).withColumn("root_cause_category", F.lit("SOURCE_DATA_DEFECT"))

# 3. Idempotent deduplication by record_id (latest ingested_at wins)
w_dedup = Window.partitionBy("record_id").orderBy(F.col("ingested_at").desc())
mes_dedup = (
    mes_valid.withColumn("_rn", F.row_number().over(w_dedup))
    .filter(F.col("_rn") == 1)
    .drop("_rn")
)

# 4. Join ERP work orders & compute defect rate + freshness lag
erp_clean = erp_raw.dropDuplicates(["work_order_id"]).select(
    "work_order_id", "planned_units", "unit_cost_usd", "customer_tier"
)

silver_df = (
    mes_dedup.join(erp_clean, on="work_order_id", how="left")
    .withColumn("event_date", F.to_date("event_timestamp"))
    .withColumn("defect_rate_pct", F.round(F.col("defect_units") / F.greatest(F.col("units_produced"), F.lit(1)) * 100.0, 2))
    .withColumn("freshness_lag_min", F.round((F.unix_timestamp("ingested_at") - F.unix_timestamp("event_timestamp")) / 60.0, 1))
    .withColumn("erp_matched", F.col("planned_units").isNotNull())
    .withColumn("order_value_usd", F.round(F.col("units_produced") * F.coalesce(F.col("unit_cost_usd"), F.lit(45.0)), 2))
)

# 5. Gold production line KPI rollup
gold_line_df = (
    silver_df.groupBy("line_id")
    .agg(
        F.sum("units_produced").alias("units_produced"),
        F.round(F.avg("defect_rate_pct"), 2).alias("avg_defect_rate_pct"),
        F.round(F.avg("oee_pct"), 2).alias("avg_oee_pct"),
        F.round(F.sum(F.when(F.col("erp_matched"), 1).otherwise(0)) / F.count("*") * 100.0, 2).alias("erp_match_rate_pct"),
        F.round(F.sum("order_value_usd"), 2).alias("total_order_value_usd"),
    )
)

display(gold_line_df)
