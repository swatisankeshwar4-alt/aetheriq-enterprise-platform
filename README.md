# AetherIQ — Reusable Enterprise AI & Data Intelligence Platform

A production-grade, modular **Data Engineering + Grounded AI Copilot** starter product designed to adapt cleanly to any enterprise hackathon problem statement.

## Architecture Overview

```
Source Systems (Telemetry / CSV / REST / Databricks SQL)
        │
        ▼
Ingestion Layer (BaseIngestor Connectors)
        │
        ▼
Bronze & Validation (Parquet + 5 Automated DQ Rules + Quarantine Guard)
        │
        ▼
Silver Transform (Deduplication + Null Imputation + Z-Score Anomaly Engine)
        │
        ▼
Gold Serving (Daily KPIs + Workstream Rollups)
        │
        ▼
Grounded AI & React UI (Databricks Serving / OpenAI / Transparent Deterministic Fallback)
```

## Key Capabilities

1. **Premium Dual-Theme UI**: Dark obsidian/navy default with electric blue, violet, and cyan accents + Light mode toggle, Framer Motion animations (`reducedMotion="user"` respected), animated KPI counters, and Recharts visualizations.
2. **Interactive End-to-End Architecture Flow**: Click any of the 6 pipeline stages to inspect input/output schemas, sample payloads, latency, throughput, and errors.
3. **Real Local Medallion Pipeline**: Executes actual Pandas + PyArrow Bronze -> Silver -> Gold transforms, deduplicates records, quarantines out-of-bounds payloads, and writes Parquet snapshots.
4. **Grounded AI Intelligence Center**: Strictly separates **Observed Facts** (with layer citations), **Interpretations**, **Prioritized Recommendations (P0/P1/P2)**, and **Assumptions**. Automatically integrates Databricks Model Serving or OpenAI when configured, and falls back transparently to a **Rule-Based Analytical Engine** (never mislabeled as an LLM).
5. **Databricks Workspace Readiness**: Includes read-only `databricks/workspace_preflight.py`, DABs `databricks/databricks.yml`, and Lakeflow `medallion_pipeline.py` / SQL templates for rapid workspace connection tomorrow.

## Running Locally

### 1. Run Verification Suite
```powershell
.\scripts\test.ps1
```

### 2. Launch Full-Stack Application (`http://127.0.0.1:8000`)
```powershell
.\scripts\start.ps1
```

### 3. Package Submission ZIP
```powershell
.\scripts\package_zip.ps1
```

## Adapting Tomorrow When Problem Statement Arrives

1. Run read-only preflight discovery once workspace profile is assigned:
   ```powershell
   python3.14.exe databricks/workspace_preflight.py --profile <PROFILE>
   ```
2. Update `backend/config/domain_config.py` with the assigned industry branding, workstreams/entities, KPI metadata, and AI starter prompts.
3. Point `backend/data_engineering/ingestion.py` (`DatabricksSqlIngestor` or `CsvJsonIngestor`) to the real dataset and adjust validation rules in `backend/data_engineering/validation.py`.
4. Configure `.env` with `DATABRICKS_SERVING_ENDPOINT` (or `OPENAI_API_KEY`) to activate live LLM synthesis while retaining deterministic fallback reliability.
