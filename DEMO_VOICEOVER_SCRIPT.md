# DE-075 ContractPulse — Synced Demo Voiceover Script

- **Voiced Demo Video:** `DE075_ContractPulse_Demo_With_Voice.mp4` (`1920×1080`, H.264 + AAC, `30 fps`, **`04:09`**)
- **Audio Disclosure:** Opens with Swati Konnuri's **real uploaded intro voice** (`00:00 – 00:07`), followed by crisp Indian-English neural narration (`en-IN-NeerjaNeural`) synced to every scene.
- **Want 100% your own voice?** Record the lines below in one clip and run `python scripts/merge_audio.py your_audio.m4a` to swap the voice track instantly.

---

### Opening — Swati's Real Voice Intro (`00:00 – 00:07`)
> "Hello everyone, I am Swati Konnuri, I am a Data Engineer at Diggibyte."

### 01 / 08 — DE-075 ContractPulse — Manufacturing Data Contract Enforcement (`00:07 – 00:38`)
> "Welcome to ContractPulse, my solution for DE-075, Data Contract Enforcement, Manufacturing Edition. Manufacturing teams depend on MES machine telemetry and ERP work orders every day, yet manual checks make it hard to trust published data. Using synthetic MES JSON and ERP CSV feeds, ContractPulse enforces declarative YAML contracts across a complete lakehouse platform."

### 02 / 08 — Executive Overview — Live Plant KPIs, OEE & AI Brief (`00:38 – 01:05`)
> "Opening the Executive Overview, we see live plant KPIs: Contract Trust Score, validated records, quarantined rows, plant OEE, MES to ERP reconciliation, and financial value at risk. Below, the thirty day performance trajectory, production line risk leaderboard, and grounded AI executive brief immediately highlight what is happening and which lines need attention first."

### 03 / 08 — Interactive Medallion Architecture Flow (6 Stages) (`01:05 – 01:32`)
> "In Architecture Flow, reviewers can inspect all six stages interactively, from dual format JSON and CSV ingestion with SHA-256 hashing, to immutable Bronze storage, our six rule Contract Gate and Quarantine layer, deduplicated Silver enrichment with ML risk scoring, and curated Gold KPIs. Selecting any stage reveals live metrics, schemas, and sample payloads."

### 04 / 08 — Fault Lab — Schema Drift & Auto-Expanded Diff Viewer (`01:32 – 02:07`)
> "Now let us inject a controlled fault inside the Engineering Workspace. I trigger Schema Drift, where temperature_c is renamed to temp_celsius and an unexpected firmware column arrives. The contract gate catches it immediately as SCHEMA_EVOLUTION, blocks silent destructive edits, and lets me run Dry-Run Test Mode with an audit trail. Switching to Data Intelligence, the Schema Diff Viewer auto-expands, highlighting matched green fields, missing red fields, and drifted amber columns."

### 05 / 08 — Malformed Values Quarantine & SHA-256 Record Lineage (`02:07 – 02:41`)
> "Next, I inject Malformed Values. Three corrupted records are routed straight to Quarantine instead of polluting Gold dashboards or disappearing silently. Operators can approve quarantine and producer alerting safely, captured permanently in the immutable audit log and exportable as JSON evidence. In Data Intelligence, the End-to-End Lineage Tracer follows any record by ID and SHA-256 hash from Source JSON through Bronze, the Contract Gate, and Quarantine or Gold."

### 06 / 08 — Explainable ML (MAD Z-Score 3.5σ) & Grounded AI Copilot (`02:41 – 03:14`)
> "Inside the AI Intelligence Center, our data science layer uses a robust Modified Z-Score with a 3.5-sigma threshold plus a four-weight composite risk score. Instead of black-box answers, we show real Precision, Recall, F1 score, the confusion matrix, and exact feature attributions. Below, the grounded AI Copilot clearly separates observed facts from interpretations, prioritized recommendations, and explicit assumptions."

### 07 / 08 — Live Databricks AI/BI Dashboard — swati_konnuri (Horizontal Filters) (`03:14 – 03:47`)
> "Here is our live published Databricks AI BI Lakeview dashboard backed directly by my swati_konnuri Unity Catalog Delta tables. Notice the sleek horizontal inline filter bar for Plant, Production Line, and Event Date right above the sparkline KPI counters. Below, the multi-site OEE area trajectory, risk status donut, composite ML risk bars, and financial exposure chart give both engineers and business leaders clear, color-graded visibility."

### 08 / 08 — System Health — Live Databricks Assets (9/9 Ready) (`03:47 – 04:09`)
> "Finally, in System Health, all nine Databricks deliverables inside swati_konnuri are live and verified, including Unity Catalog Delta tables, a serverless Lakeflow Declarative Pipeline, a Lakeflow orchestration job, the published Lakeview dashboard, and this live Databricks App. Thank you everyone for watching!"
