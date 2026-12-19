"""Pluggable ingestion connectors for Synthetic, File (CSV/JSON), REST API, and Databricks SQL."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
import httpx
import pandas as pd

from backend.config.settings import Settings
from backend.data_engineering.synthetic_generator import generate_synthetic_telemetry


class BaseIngestor(ABC):
    """Abstract base class for batch and incremental data ingestors."""

    source_id: str
    source_name: str
    source_type: str

    @abstractmethod
    def ingest(self, **kwargs: Any) -> dict[str, Any]:
        """Return dict with keys: dataframe, is_synthetic, dataset_label, source_name."""


class SyntheticIngestor(BaseIngestor):
    source_id = "src-synthetic-telemetry"
    source_name = "Synthetic Operational Telemetry Stream"
    source_type = "Synthetic Generator (Seeded)"

    def ingest(self, days: int = 45, seed: int = 42, scenario: str = "standard", **_: Any) -> dict[str, Any]:
        return generate_synthetic_telemetry(days=days, seed=seed, scenario=scenario)


class CsvJsonIngestor(BaseIngestor):
    source_id = "src-file-batch"
    source_name = "Local Batch File Connector (CSV / JSON / Parquet)"
    source_type = "Batch File"

    def ingest(self, file_path: str | Path, **_: Any) -> dict[str, Any]:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Batch ingestion file not found: {path}")

        suffix = path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(path)
        elif suffix == ".json":
            df = pd.read_json(path)
        elif suffix == ".parquet":
            df = pd.read_parquet(path)
        else:
            raise ValueError(f"Unsupported file extension: {suffix}")

        return {
            "dataframe": df,
            "is_synthetic": False,
            "dataset_label": f"Batch File ({path.name})",
            "source_name": self.source_name,
        }


class RestApiIngestor(BaseIngestor):
    source_id = "src-rest-api"
    source_name = "External REST API Connector"
    source_type = "REST API (HTTPX)"

    def ingest(self, url: str, headers: dict[str, str] | None = None, timeout: float = 15.0, **_: Any) -> dict[str, Any]:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(url, headers=headers or {})
            resp.raise_for_status()
            payload = resp.json()

        records = payload if isinstance(payload, list) else payload.get("data", payload.get("records", []))
        df = pd.DataFrame(records)
        return {
            "dataframe": df,
            "is_synthetic": False,
            "dataset_label": f"REST API ({url})",
            "source_name": self.source_name,
        }


class DatabricksSqlIngestor(BaseIngestor):
    source_id = "src-databricks-sql"
    source_name = "Databricks SQL Warehouse Connector"
    source_type = "Databricks Unity Catalog SQL"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def ingest(self, query: str, **_: Any) -> dict[str, Any]:
        if not (self.settings.has_databricks_workspace and self.settings.databricks_sql_warehouse_id):
            raise RuntimeError(
                "Databricks SQL Warehouse is not configured. Set DATABRICKS_HOST, "
                "DATABRICKS_TOKEN, and DATABRICKS_SQL_WAREHOUSE_ID first."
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

        df = pd.DataFrame(rows, columns=cols)
        return {
            "dataframe": df,
            "is_synthetic": False,
            "dataset_label": f"Databricks SQL ({self.settings.databricks_catalog or 'workspace'})",
            "source_name": self.source_name,
        }
