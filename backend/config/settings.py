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
    """Runtime settings for backend, data engineering, Databricks, and AI providers."""

    app_env: str = os.getenv("APP_ENV", "development")
    app_name: str = os.getenv("APP_NAME", "AetherIQ")
    data_mode: str = os.getenv("DATA_MODE", "synthetic")
    ai_provider: str = os.getenv("AI_PROVIDER", "auto")

    # Paths
    root_dir: Path = ROOT_DIR
    data_dir: Path = ROOT_DIR / "data"
    frontend_dist_dir: Path = ROOT_DIR / "frontend" / "dist"

    # Databricks optional credentials (never assumed until configured)
    databricks_host: str | None = os.getenv("DATABRICKS_HOST") or None
    databricks_token: str | None = os.getenv("DATABRICKS_TOKEN") or None
    databricks_serving_endpoint: str | None = os.getenv("DATABRICKS_SERVING_ENDPOINT") or None
    databricks_sql_warehouse_id: str | None = os.getenv("DATABRICKS_SQL_WAREHOUSE_ID") or None
    databricks_catalog: str | None = os.getenv("DATABRICKS_CATALOG") or None
    databricks_schema: str | None = os.getenv("DATABRICKS_SCHEMA") or None

    # OpenAI-compatible optional credentials
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_base_url: str | None = os.getenv("OPENAI_BASE_URL") or None
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    @property
    def has_databricks_workspace(self) -> bool:
        return bool(self.databricks_host and self.databricks_token)

    @property
    def has_databricks_serving(self) -> bool:
        return bool(
            self.databricks_host
            and self.databricks_token
            and self.databricks_serving_endpoint
        )

    @property
    def has_openai(self) -> bool:
        return bool(self.openai_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
