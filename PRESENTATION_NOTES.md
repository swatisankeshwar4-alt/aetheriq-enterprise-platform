# DE-075 Presentation Outline & 3-Minute Demo Recording Script

## Slide Deck Outline (8 Concise Slides)
1. **Title**: ContractPulse — DE-075: Data Contract Enforcement (Manufacturing Edition 75)
2. **Business Problem**: Fragmented MES JSON & ERP CSV feeds, silent defects, delayed manual checks, no root-cause separation.
3. **Architecture**: Dual-format Ingestion → SHA-256 Bronze Raw → YAML Contract Gate & Quarantine → Silver ERP Join + MAD Z-Score → Gold BI + Safe-Action App (Databricks `swati_konnuri`).
4. **Data Engineering (55%)**: 6 declarative contract checks, idempotent dedup, zero silent data loss, full end-to-end sample record traceability.
5. **Data Science (15%)**: Robust Modified Z-Score (MAD) + 4-weight Composite Risk (0–100) with real Precision / Recall / F1 / Confusion Matrix & feature attributions.
6. **Live Fault Injection Demo**: Happy Path → Schema Drift (`temp_celsius`) / Malformed Values (`999.9°C`, negative units) → Automated quarantine + Grounded AI Incident Brief + Safe-Action Approval.
7. **BI & Business Impact**: Plant OEE, First-Pass Yield, MES↔ERP reconciliation, Value at Risk ($), production line risk leaderboard.
8. **Limitations & Next Steps**: Synthetic dataset (ready to point to live UC tables in `swati_konnuri`), AI budget capped at \$40 (`system.ai.claude-haiku-5-5`), next step: CI producer-side contract checks.

---

## 3-Minute Demo Video Walkthrough Script
- **0:00 – 0:25 (Landing & Context)**: Show **ContractPulse** hero, effort split (`55% DE | 15% DS | 15% BI | 15% App`), and `swati_konnuri` catalog readiness.
- **0:25 – 0:55 (Happy Path & BI)**: Enter **Executive Overview** → highlight Contract Trust Score, `100%` MES↔ERP match, Plant OEE, and Line Risk Leaderboard.
- **0:55 – 1:30 (Fault Injection & Safe Approval)**: Open **Engineering Workspace** → click **Schema Drift** or **Malformed Values** → **Trigger Pipeline Run** → show violation routed to **Approval Queue** with root-cause tag (`SCHEMA_EVOLUTION` / `SOURCE_DATA_DEFECT`) and click **Dry-Run Test Mode** + **Approve Quarantine & Alert** to record an immutable audit entry.
- **1:30 – 2:05 (Record Traceability & Contracts)**: Open **Data Intelligence** → show YAML Contract Registry, circular Contract Trust gauge, and click a quarantined `record_id` in the **Sample Record End-to-End Lineage Tracer** to prove zero silent data loss.
- **2:05 – 2:40 (Explainable ML & Grounded AI)**: Open **AI & ML Risk Center** → show Precision/Recall/F1, Confusion Matrix, 4-component Risk Attribution chart, and submit a question to the **Grounded AI Incident Copilot**.
- **2:40 – 3:00 (Analytics Export & Databricks Readiness)**: Open **Analytics Studio** (show filter + CSV export) and **System Health** (`swati_konnuri` 9-step readiness checklist + SQL/notebook artifacts).
