"""Single source of truth for DE-075 Manufacturing Data Contract Enforcement branding & entities."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DomainConfig:
    """Manufacturing Edition 75 (DE-075) platform configuration."""

    brand_name: str = "ContractPulse"
    brand_subtitle: str = "Manufacturing Data Contract Platform • DE-075"
    hero_eyebrow: str = "DE-075 • MANUFACTURING DATA CONTRACT ENFORCEMENT"
    hero_headline: str = "Enforce Manufacturing Data Contracts With Explainable Lakehouse Intelligence"
    hero_description: str = (
        "Validate producer-consumer expectations across MES JSON telemetry and ERP CSV work orders "
        "with Bronze/Silver/Gold traceability, ML anomaly risk scoring, safe-action approvals, "
        "and grounded AI incident explanations."
    )
    dataset_label: str = "Synthetic Manufacturing Telemetry (MES JSON + ERP CSV)"
    plants: tuple[str, ...] = (
        "Plant-01 Detroit",
        "Plant-02 Stuttgart",
        "Plant-03 Pune",
        "Plant-04 Monterrey",
    )
    lines: tuple[str, ...] = (
        "CNC-Machining-A1",
        "Stamping-Press-B2",
        "Robotic-Weld-C3",
        "Paint-Shop-D4",
        "Final-Assembly-E5",
        "QA-Testing-F6",
    )
    starter_prompts: tuple[str, ...] = (
        "What contract violation or fault occurred in the latest run and why?",
        "Which production line carries the highest ML risk score and business exposure?",
        "Summarize MES vs ERP reconciliation status and affected work orders.",
        "Explain the ML anomaly model precision, recall, F1, and recommended next action.",
    )
    stage_descriptions: dict[str, dict[str, str]] = field(
        default_factory=lambda: {
            "source_systems": {
                "name": "MES & ERP Sources",
                "subtitle": "JSON Telemetry + CSV Orders",
                "description": (
                    "Representative manufacturing producer feeds: MES edge JSON machine telemetry "
                    "streams and SAP ERP CSV production work-order drops across 4 plants and 6 lines."
                ),
            },
            "ingestion_layer": {
                "name": "Multi-Format Ingestion",
                "subtitle": "JSON + CSV + SHA-256 Hashing",
                "description": (
                    "Reads raw JSON and CSV source files, stamps _ingest_run_id and SHA-256 _record_hash "
                    "for full source traceability, retry safety, and idempotent processing."
                ),
            },
            "bronze_validation": {
                "name": "Bronze Raw Layer",
                "subtitle": "Immutable Evidence Landing",
                "description": (
                    "Persists 100% of raw landed MES and ERP records in Parquet/Delta-ready Bronze storage. "
                    "No records are ever deleted here — preserving full audit evidence."
                ),
            },
            "contract_quarantine": {
                "name": "Contract Gate & Quarantine",
                "subtitle": "6 Rules + Root Cause Tagging",
                "description": (
                    "Evaluates declarative YAML contracts (Schema, Completeness, Uniqueness, Range Bounds, "
                    "Freshness SLA, MES<->ERP Reconciliation) and routes bad rows to Quarantine with root-cause tags."
                ),
            },
            "silver_transform": {
                "name": "Silver Join & ML Risk",
                "subtitle": "Dedup + ERP Enrich + MAD Z-Score",
                "description": (
                    "Idempotently deduplicates valid MES events by record_id, joins ERP work orders, "
                    "scores anomalies via Modified Z-Score, and computes Composite Operational Risk (0-100)."
                ),
            },
            "gold_serving": {
                "name": "Gold BI & AI Actions",
                "subtitle": "KPIs + Approvals + AI Explainer",
                "description": (
                    "Publishes curated plant/line OEE, First-Pass Yield, Contract Trust KPIs, ML validation metrics, "
                    "safe-action approval queue, and grounded AI incident explanations."
                ),
            },
        }
    )


DOMAIN_CONFIG = DomainConfig()
