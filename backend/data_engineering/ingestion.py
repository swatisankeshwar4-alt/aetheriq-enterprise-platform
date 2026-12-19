"""Multi-format Ingestion Connectors (JSON + CSV + SHA-256 Traceability + Databricks SQL)."""

from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import json
from pathlib import Path
from typing import Any
import pandas as pd

from backend.config.settings import Settings
from backend.data_engineering.synthetic_generator import generate_manufacturing_sources


def compute_record_hash(row: dict[str, Any]) -> str:
    """Deterministic SHA-256 fingerprint for idempotency & audit evidence."""
    canonical = json.dumps(row, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


class BaseIngestor(ABC):
    source_id: str
    source_name: str
    source_type: str

    @abstractmethod
    def ingest(self, **kwargs: Any) -> dict[str, Any]:
        """Ingest source data and return structured payload."""


class MultiFormatManufacturingIngestor(BaseIngestor):
    """Reads BOTH MES JSON telemetry and ERP CSV work orders with SHA-256 traceability."""

    source_id = "src-mfg-multiformat"
    source_name = "MES JSON + ERP CSV Multi-Format Feeds"
    source_type = "JSON Stream + CSV Batch"

    def __init__(self, sources_dir: Path) -> None:
        self.sources_dir = sources_dir

    def ingest(
        self,
        run_id: str,
        days: int = 30,
        seed: int = 75,
        scenario: str = "happy_path",
        **_: Any,
    ) -> dict[str, Any]:
        gen_meta = generate_manufacturing_sources(
            sources_dir=self.sources_dir,
            days=days,
            seed=seed,
            scenario=scenario,
        )

        # 1. Read MES JSON file
        mes_path = Path(gen_meta["mes_json_path"])
        with mes_path.open("r", encoding="utf-8") as f:
            mes_raw_list: list[dict[str, Any]] = json.load(f)

        mes_df = pd.DataFrame(mes_raw_list)
        mes_df["_source_file"] = mes_path.name
        mes_df["_source_format"] = "JSON"
        mes_df["_ingest_run_id"] = run_id
        mes_df["_record_hash"] = [compute_record_hash(r) for r in mes_raw_list]

        # 2. Read ERP CSV file
        erp_path = Path(gen_meta["erp_csv_path"])
        erp_df = pd.read_csv(erp_path)
        erp_df["_source_file"] = erp_path.name
        erp_df["_source_format"] = "CSV"
        erp_df["_ingest_run_id"] = run_id
        erp_df["_record_hash"] = [
            compute_record_hash({k: v for k, v in r.items()})
            for r in erp_df.to_dict(orient="records")
        ]

        return {
            "mes_df": mes_df,
            "erp_df": erp_df,
            "is_synthetic": True,
            "dataset_label": "Synthetic Manufacturing Telemetry (MES JSON + ERP CSV)",
            "source_name": self.source_name,
            "fault_summary": gen_meta["fault_summary"],
            "mes_json_path": str(mes_path),
            "erp_csv_path": str(erp_path),
            "generated_at": gen_meta["generated_at"],
        }


class DatabricksSqlIngestor(BaseIngestor):
    """Connector for Diggibyte Databricks SQL Warehouse (swati_konnuri)."""

    source_id = "src-databricks-uc"
    source_name = "Databricks Unity Catalog (swati_konnuri)"
    source_type = "Databricks SQL Warehouse"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def ingest(self, query: str, **_: Any) -> dict[str, Any]:
        if not (self.settings.has_databricks_workspace and self.settings.databricks_sql_warehouse_id):
            raise RuntimeError(
                "Databricks SQL Warehouse credentials not configured. "
                "Set DATABRICKS_TOKEN and DATABRICKS_SQL_WAREHOUSE_ID in .env."
            )

        from databricks import sql as dbsql

        host = self.settings.databricks_host.replace("https://", "").rstrip("/")
        http_path = f"/sql/1.0/warehouses/{self.settings.databricks_sql_warehouse_id}"
        with dbsql.connect(
            server_hostname=host,
            http_path=http_path,
            access_token=self.settings.databricks_token,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()
                cols = [desc[0] for desc in cursor.description]

        return {
            "dataframe": pd.DataFrame(rows, columns=cols),
            "is_synthetic": False,
            "dataset_label": f"Databricks UC ({self.settings.databricks_catalog})",
            "source_name": self.source_name,
        }
