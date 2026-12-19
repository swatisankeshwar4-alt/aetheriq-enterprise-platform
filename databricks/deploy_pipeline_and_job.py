"""Create/update and run the DE-075 Serverless Lakeflow SDP Pipeline & Job in swati_konnuri."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = "de075-swati"
CATALOG = "swati_konnuri"
SCHEMA = "de075_pipeline"
WAREHOUSE_ID = "89c9182287adc5fb"
WORKSPACE_HOST = "https://diggibyte.databricks.com"
ORG_ID = "7474644116043573"

PIPELINE_NAME = "DE-075 ContractPulse Manufacturing Pipeline"
JOB_NAME = "DE-075 ContractPulse E2E Orchestration"
REMOTE_DIR = "/Workspace/Users/swati.k@diggibyte.com/de075_contractpulse/pipelines"
REMOTE_SQL_PATH = f"{REMOTE_DIR}/de075_lakeflow_sdp.sql"

ROOT = Path(__file__).resolve().parents[1]
LOCAL_SQL_PATH = ROOT / "databricks" / "pipelines" / "de075_lakeflow_sdp.sql"
ASSET_IDS_FILE = ROOT / "databricks" / "pipeline_assets.json"


def _cli(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["databricks", *args, "--profile", PROFILE],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"CLI FAILED: databricks {' '.join(args)}\nSTDERR: {proc.stderr}\nSTDOUT: {proc.stdout}"
        )
    return proc


def _exec_sql(w: WorkspaceClient, sql: str, schema: str = SCHEMA) -> list[list]:
    resp = w.statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        catalog=CATALOG,
        schema=schema,
        statement=sql,
        wait_timeout="50s",
    )
    if resp.status and resp.status.state != StatementState.SUCCEEDED:
        err = resp.status.error.message if resp.status.error else str(resp.status.state)
        raise RuntimeError(f"SQL FAILED: {err}\n{sql}")
    return list(resp.result.data_array) if resp.result and resp.result.data_array else []


def ensure_pipeline() -> str:
    cfg = {
        "name": PIPELINE_NAME,
        "catalog": CATALOG,
        "schema": SCHEMA,
        "serverless": True,
        "continuous": False,
        "development": True,
        "channel": "PREVIEW",
        "configuration": {
            "pipelines.numUpdateRetryAttempts": "0",
            "pipelines.maxFlowRetryAttempts": "0",
        },
        "libraries": [{"file": {"path": REMOTE_SQL_PATH}}],
    }

    listed = json.loads(_cli(["pipelines", "list-pipelines", "--output", "json"]).stdout or "[]")
    existing = next((p for p in listed if p.get("name") == PIPELINE_NAME), None)
    if existing:
        pid = existing["pipeline_id"]
        print(f"Updating existing pipeline: {pid}")
        _cli(["pipelines", "update", pid, "--json", json.dumps(cfg)])
        return pid

    created = json.loads(_cli(["pipelines", "create", "--json", json.dumps(cfg), "--output", "json"]).stdout)
    pid = created["pipeline_id"]
    print(f"Created new serverless Lakeflow pipeline: {pid}")
    return pid


def run_and_poll_pipeline(pipeline_id: str) -> str:
    started = json.loads(
        _cli(["pipelines", "start-update", pipeline_id, "--output", "json"]).stdout
    )
    update_id = started["update_id"]
    print(f"Started pipeline update: {update_id}")

    deadline = time.time() + 600
    while time.time() < deadline:
        upd = json.loads(
            _cli(["pipelines", "get-update", pipeline_id, update_id, "--output", "json"]).stdout
        )
        state = upd.get("update", {}).get("state", "UNKNOWN")
        print(f"  [{time.strftime('%H:%M:%S')}] update={update_id} state={state}", flush=True)
        if state in {"COMPLETED", "FAILED", "CANCELED"}:
            if state != "COMPLETED":
                events = json.loads(
                    _cli(
                        ["pipelines", "list-pipeline-events", pipeline_id, "--output", "json"],
                        check=False,
                    ).stdout
                    or "[]"
                )
                errors = [
                    {
                        "event_type": e.get("event_type"),
                        "message": (e.get("message") or "")[:300],
                        "exception": (
                            ((e.get("error") or {}).get("exceptions") or [{}])[0].get("message", "")
                        )[:1200],
                    }
                    for e in events
                    if e.get("level") == "ERROR"
                ][:5]
                print("PIPELINE ERRORS:", json.dumps(errors, indent=2))
                raise RuntimeError(f"Pipeline update {update_id} ended with state={state}")
            return update_id
        time.sleep(15)

    raise TimeoutError(f"Pipeline update {update_id} timed out after 600s")


def ensure_job(pipeline_id: str) -> int:
    job_cfg = {
        "name": JOB_NAME,
        "description": "Orchestrates DE-075 ContractPulse serverless Lakeflow SDP medallion pipeline in swati_konnuri.de075_pipeline",
        "tasks": [
            {
                "task_key": "run_contractpulse_sdp",
                "pipeline_task": {
                    "pipeline_id": pipeline_id,
                    "full_refresh": False,
                },
            }
        ],
        "max_concurrent_runs": 1,
    }

    listed = json.loads(_cli(["jobs", "list", "--output", "json"]).stdout or "[]")
    existing = next(
        (j for j in listed if (j.get("settings") or {}).get("name") == JOB_NAME),
        None,
    )
    if existing:
        job_id = int(existing["job_id"])
        print(f"Updating existing Lakeflow Job: {job_id}")
        _cli(["jobs", "reset", "--json", json.dumps({"job_id": job_id, "new_settings": job_cfg})])
        return job_id

    created = json.loads(_cli(["jobs", "create", "--json", json.dumps(job_cfg), "--output", "json"]).stdout)
    job_id = int(created["job_id"])
    print(f"Created new Lakeflow Job: {job_id}")
    return job_id


def main() -> int:
    w = WorkspaceClient(profile=PROFILE)

    print(f"1. Ensuring schema {CATALOG}.{SCHEMA} exists...")
    _exec_sql(w, f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}", schema="default")

    print(f"2. Uploading {LOCAL_SQL_PATH.name} to {REMOTE_SQL_PATH} (--format RAW)...")
    _cli(["workspace", "mkdirs", REMOTE_DIR])
    _cli([
        "workspace", "import", REMOTE_SQL_PATH,
        "--file", str(LOCAL_SQL_PATH),
        "--format", "RAW",
        "--overwrite",
    ])

    print("3. Creating/updating Serverless Lakeflow SDP pipeline...")
    pipeline_id = ensure_pipeline()

    print("4. Running pipeline update and polling until terminal state...")
    update_id = run_and_poll_pipeline(pipeline_id)

    print("5. Verifying row counts across all 5 pipeline tables...")
    tables = [
        "bronze_mes_telemetry",
        "bronze_erp_work_orders",
        "quarantine_mes_contract_violations",
        "silver_manufacturing_events",
        "gold_plant_line_kpis",
    ]
    counts: dict[str, int] = {}
    for tbl in tables:
        rows = _exec_sql(w, f"SELECT COUNT(*) FROM {CATALOG}.{SCHEMA}.{tbl}")
        cnt = int(rows[0][0]) if rows else 0
        counts[tbl] = cnt
        print(f"   {CATALOG}.{SCHEMA}.{tbl}: {cnt} rows")

    print("6. Creating/updating Lakeflow Job wrapping the pipeline...")
    job_id = ensure_job(pipeline_id)

    pipeline_url = f"{WORKSPACE_HOST}/pipelines/{pipeline_id}?o={ORG_ID}"
    job_url = f"{WORKSPACE_HOST}/jobs/{job_id}?o={ORG_ID}"

    assets = {
        "catalog": CATALOG,
        "schema": SCHEMA,
        "pipeline_id": pipeline_id,
        "pipeline_name": PIPELINE_NAME,
        "pipeline_url": pipeline_url,
        "update_id": update_id,
        "job_id": job_id,
        "job_name": JOB_NAME,
        "job_url": job_url,
        "table_counts": counts,
    }
    ASSET_IDS_FILE.write_text(json.dumps(assets, indent=2), encoding="utf-8")
    print(f"\nSaved pipeline assets -> {ASSET_IDS_FILE}")
    print(f"PIPELINE URL: {pipeline_url}")
    print(f"JOB URL:      {job_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
