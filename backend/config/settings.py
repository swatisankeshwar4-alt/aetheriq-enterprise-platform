"""Application settings loaded from environment variables and .env file."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


class Settings(BaseModel):
    """Runtime settings for DE-075 Manufacturing Data Contract Enforcement Platform."""

    app_env: str = os.getenv("APP_ENV", "development")
    app_name: str = os.getenv("APP_NAME", "ContractPulse")
    data_mode: str = os.getenv("DATA_MODE", "synthetic")
    ai_provider: str = os.getenv("AI_PROVIDER", "auto")

    # Paths
    root_dir: Path = ROOT_DIR
    data_dir: Path = ROOT_DIR / "data"
    contracts_path: Path = ROOT_DIR / "backend" / "contracts" / "manufacturing_contracts.yaml"
    frontend_dist_dir: Path = ROOT_DIR / "frontend" / "dist"

    # Diggibyte Databricks Workspace (DE-075)
    databricks_host: str = os.getenv("DATABRICKS_HOST", "https://diggibyte.databricks.com")
    databricks_token: str | None = os.getenv("DATABRICKS_TOKEN") or None
    databricks_catalog: str = os.getenv("DATABRICKS_CATALOG", "swati_konnuri")
    databricks_sql_warehouse_name: str = os.getenv("DATABRICKS_SQL_WAREHOUSE_NAME", "swati_konnuri")
    databricks_sql_warehouse_id: str | None = os.getenv("DATABRICKS_SQL_WAREHOUSE_ID") or None
    databricks_ai_gateway_url: str = os.getenv(
        "DATABRICKS_AI_GATEWAY_URL",
        "https://dbc-a1adf718-02a7.cloud.databricks.com/ai-gateway/mlflow/v1",
    )
    databricks_ai_model: str = os.getenv("DATABRICKS_AI_MODEL", "system.ai.claude-haiku-5-5")

    # Optional OpenAI-compatible credentials
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_base_url: str | None = os.getenv("OPENAI_BASE_URL") or None
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    @property
    def has_databricks_workspace(self) -> bool:
        return bool(self.databricks_host and self.databricks_token)

    @property
    def has_databricks_ai_gateway(self) -> bool:
        return bool(
            self.databricks_token
            and self.databricks_ai_gateway_url
            and self.databricks_ai_model
        )

    @property
    def has_openai(self) -> bool:
        return bool(self.openai_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
