"""Reusable Lakeflow Spark Declarative Pipeline (Medallion Bronze/Silver/Gold) template.

Adapt source path and column expectations to tomorrow's assigned dataset.
"""

from pyspark import pipelines as dp
from pyspark.sql import functions as F
from pyspark.sql.window import Window


@dp.table(
    name="telemetry_bronze",
    comment="Raw ingested operational telemetry landing table.",
)
def telemetry_bronze():
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.inferColumnTypes", "true")
        .load("/Volumes/${catalog}/${schema}/raw_landing/")
        .withColumn("_ingested_at", F.current_timestamp())
    )


@dp.table(
    name="telemetry_silver",
    comment="Validated, deduplicated, and standardized operational telemetry.",
)
@dp.expect_or_drop("valid_volume", "records_processed > 0")
@dp.expect_or_drop("valid_latency", "avg_latency_ms > 0")
@dp.expect_or_drop("valid_cost", "cost_usd >= 0")
def telemetry_silver():
    window_spec = Window.partitionBy("event_id").orderBy(F.col("_ingested_at").desc())
    return (
        spark.readStream.table("telemetry_bronze")
        .withColumn("region", F.coalesce(F.nullif(F.trim(F.col("region")), F.lit("")), F.lit("GLOBAL-DEFAULT")))
        .withColumn("event_date", F.to_date("event_date"))
        .withColumn("_rn", F.row_number().over(window_spec))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
    )


@dp.materialized_view(
    name="daily_kpis_gold",
    comment="Curated daily KPI aggregates powering executive overview and AI context.",
)
def daily_kpis_gold():
    return (
        spark.read.table("telemetry_silver")
        .groupBy("event_date", "workstream")
        .agg(
            F.sum("records_processed").alias("records_processed"),
            F.avg("avg_latency_ms").alias("avg_latency_ms"),
            F.avg("error_rate_pct").alias("error_rate_pct"),
            F.avg("sla_compliance_pct").alias("sla_compliance_pct"),
            F.sum("cost_usd").alias("cost_usd"),
        )
    )
