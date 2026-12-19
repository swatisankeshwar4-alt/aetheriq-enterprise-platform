"""Safe deployment helper to initialize DE-075 schemas/tables in Databricks catalog `swati_konnuri`.

Usage after creating a PAT or setting DATABRICKS_TOKEN & DATABRICKS_SQL_WAREHOUSE_ID in .env:
    python3.14.exe databricks/deploy_to_databricks.py
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.config.settings import get_settings


def main() -> int:
    settings = get_settings()
    if not (settings.has_databricks_workspace and settings.databricks_sql_warehouse_id):
        print(
            "Missing DATABRICKS_TOKEN or DATABRICKS_SQL_WAREHOUSE_ID in .env.\n"
            f"Target host: {settings.databricks_host}\n"
            f"Target catalog: {settings.databricks_catalog}\n"
            f"Target warehouse: {settings.databricks_sql_warehouse_name}"
        )
        return 1

    from databricks import sql as dbsql

    sql_path = ROOT / "databricks" / "sql" / "de075_lakehouse_setup.sql"
    raw_sql = sql_path.read_text(encoding="utf-8")
    statements = [
        stmt.strip()
        for stmt in raw_sql.split(";")
        if stmt.strip() and not all(line.strip().startswith("--") for line in stmt.strip().splitlines())
    ]

    host = settings.databricks_host.replace("https://", "").rstrip("/")
    http_path = f"/sql/1.0/warehouses/{settings.databricks_sql_warehouse_id}"

    with dbsql.connect(
        server_hostname=host,
        http_path=http_path,
        access_token=settings.databricks_token,
    ) as conn:
        with conn.cursor() as cur:
            for idx, stmt in enumerate(statements, 1):
                print(f"[{idx}/{len(statements)}] Executing SQL statement...")
                cur.execute(stmt)

    print(f"Successfully initialized DE-075 Delta schemas/tables in catalog '{settings.databricks_catalog}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
