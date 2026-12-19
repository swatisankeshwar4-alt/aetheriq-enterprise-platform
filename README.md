# ContractPulse — DE-075: Manufacturing Data Contract Enforcement

**Diggibyte AI Day Hackathon Submission**
**Effort Mix**: Data Engineering (55%) | Data Science (15%) | Data Analytics & BI (15%) | Development (15%)

### Live Submission Links
- **Live Databricks App**: [de075-contractpulse-swati](https://de075-contractpulse-swati-7474644116043573.aws.databricksapps.com) (`RUNNING` & `ACTIVE`)
- **Published Lakeview AI/BI Dashboard #1 (Executive & Governance BI)**: [DE-075 ContractPulse Manufacturing BI](https://diggibyte.databricks.com/sql/dashboardsv3/01f1fb6ed5331e6088c4ce32392e3b04?o=7474644116043573)
- **Published Lakeview AI/BI Dashboard #2 (Pipeline Health, DQ & Anomaly Triage)**: [DE-075 Pipeline Health, Data Quality & Anomaly Triage](https://diggibyte.databricks.com/sql/dashboardsv3/01f1fb85f9d21854958fd966401cac82?o=7474644116043573)
- **Serverless Lakeflow SDP Pipeline**: [DE-075 ContractPulse Manufacturing Pipeline](https://diggibyte.databricks.com/pipelines/07b17061-5abc-4f81-a1e0-6dcdc283bfaf?o=7474644116043573) (`COMPLETED`, schema `swati_konnuri.de075_pipeline`)
- **Lakeflow Orchestration Job**: [DE-075 ContractPulse E2E Orchestration](https://diggibyte.databricks.com/jobs/652763412711869?o=7474644116043573) (`SUCCESS`, Job `652763412711869`)
- **Databricks Workspace Catalog**: [swati_konnuri](https://diggibyte.databricks.com/explore/data/swati_konnuri?o=7474644116043573) (`de075_bronze`, `de075_silver`, `de075_gold`, `de075_governance`, `de075_pipeline`)
- **Imported PySpark Notebook**: `/Workspace/Users/swati.k@diggibyte.com/de075_contractpulse/de075_medallion_pipeline`

---

## Problem Solved
Manufacturing teams rely on distributed **MES JSON machine telemetry** and **SAP ERP CSV work orders**. Manual spreadsheet checks delay detection of schema drift, duplicate retries, malformed sensor readings, late arrivals, and orphan work orders — eroding trust in plant OEE and financial reporting.

**ContractPulse** delivers an end-to-end, reproducible Medallion lakehouse platform with:
1. **Multi-Format Ingestion**: Reads real `data/sources/mes_machine_telemetry.json` (JSON) and `data/sources/erp_work_orders.csv` (CSV), stamping `_ingest_run_id` and SHA-256 `_record_hash`.
2. **Metadata-Driven Contract Enforcement (`backend/contracts/manufacturing_contracts.yaml`)**: Evaluates 6 checks (**Schema**, **Completeness**, **Uniqueness/Idempotency**, **Range Bounds**, **Freshness SLA <= 60m**, **MES↔ERP Reconciliation >= 98%**).
3. **Immutable Bronze + Quarantine**: Zero silent data loss; bad records are routed to Quarantine with raw JSON evidence and tagged by root-cause category (`SCHEMA_EVOLUTION`, `SOURCE_DATA_DEFECT`, `TRANSIENT_TECHNICAL_RETRY`, `DOWNSTREAM_DEPENDENCY`).
4. **Explainable Data Science (`backend/data_science/anomaly_risk_model.py`)**: Per-line **Robust Modified Z-Score (Median + MAD)** + documented 4-weight **Composite Operational Risk Score (0–100)** with per-feature attribution and real **Precision / Recall / F1 / Confusion Matrix** validation.
5. **Grounded AI Incident Explainer**: Connects to **Diggibyte Databricks AI Gateway** (`system.ai.claude-haiku-5-5`, budget-capped with `max_tokens=900` under the \$40 cap) or falls back transparently to a deterministic **Rule-Based Analytical Engine**.
6. **Operational App & Safe-Action Approvals**: Interactive **Fault Injection Lab** (5 scenarios), **Contract Schema Diff Viewer** (auto-expands on drift), **End-to-End Sample Record Lineage Tracer**, **Controlled Safe-Action Approval Queue** (dry-run test, approve quarantine, safe replay, defer — never deletes Bronze evidence), **One-Click Reproducible Evidence JSON Export** (`/api/v1/evidence/export`), sortable Analytics Studio, and CSV/JSON exports.
7. **Live Databricks Lakeflow SDP Pipeline & Job**: Modern declarative SQL pipeline (`databricks/pipelines/de075_lakeflow_sdp.sql`) with Auto Loader JSON+CSV ingestion, quarantine split, 4 SDP `CONSTRAINT ... EXPECT` rules, and Gold KPI rollup orchestrated by Lakeflow Job `652763412711869`.

---

## Explicit Assumptions
- All data is **100% synthetic manufacturing telemetry** (zero real customer, employee, or confidential production data).
- Freshness SLA defaults to `60 min` (MES JSON) and `120 min` (ERP CSV); reconciliation threshold defaults to `98%`.
- ML Precision/Recall/F1 are evaluated against deterministic injected `_ground_truth_anomaly` labels inside the synthetic feed.
- Recoverable business value assumes 42% reduction in scrap/SLA penalty exposure from early intervention.

---

## Quick Reproduction (Local)

### 1. Run Backend Tests & Frontend Build
```powershell
.\scripts\test.ps1
```

### 2. Launch Full-Stack Application (`http://127.0.0.1:8000`)
```powershell
.\scripts\start.ps1
```

### 3. Optional: Connect Live Databricks (`swati_konnuri`)
1. Copy `.env.example` → `.env` and add `DATABRICKS_TOKEN` (with `ai-gateway` & SQL scopes) and `DATABRICKS_SQL_WAREHOUSE_ID`.
2. Deploy Delta schemas/tables/reconciliation view into `swati_konnuri`:
   ```powershell
   python3.14.exe databricks/deploy_to_databricks.py
   ```
3. Run or import `databricks/notebooks/de075_medallion_pipeline.py` and `databricks/sql/de075_lakehouse_setup.sql` inside Diggibyte Databricks.

---

## Project Structure
- `backend/contracts/manufacturing_contracts.yaml` — Declarative producer-consumer YAML contracts
- `backend/data_engineering/` — Multi-format JSON+CSV generator, ingestor, contract gate, Medallion executor, lineage tracer & approval store
- `backend/data_science/anomaly_risk_model.py` — Modified Z-Score (MAD) + 4-weight risk scorer + validation metrics
- `backend/ai/` — Databricks AI Gateway (`system.ai.claude-haiku-5-5`) + grounded incident explainer + deterministic fallback
- `backend/api/routes.py` — FastAPI REST endpoints (`/api/v1/*`)
- `databricks/` — `swati_konnuri` SQL DDL + `ai_summarize()` example, PySpark notebook, DABs `databricks.yml`, deploy helper
- `frontend/` — Premium light-theme React + TypeScript + Tailwind + Framer Motion + Recharts UI
- `tests/` — 11 automated unit & integration tests covering all 5 fault scenarios, idempotency, ML metrics, schema diff, evidence export, tracer, approvals, and exports
