"""Single source of truth for domain branding, entities, KPIs, and stage templates.

Swap or extend this configuration when adapting AetherIQ to a specific hackathon
problem statement without rewriting the core architecture.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DomainConfig:
    """Reusable domain-agnostic platform configuration."""

    brand_name: str = "AetherIQ"
    brand_subtitle: str = "Enterprise AI & Data Intelligence Platform"
    hero_eyebrow: str = "MODULAR ENTERPRISE INTELLIGENCE FOUNDATION"
    hero_headline: str = "Turn Raw Enterprise Data Into Explainable Decisions"
    hero_description: str = (
        "A production-grade Medallion Data Engineering & Grounded AI Copilot foundation "
        "built for rapid adaptation to any enterprise problem statement."
    )
    dataset_label: str = "Synthetic Operational Telemetry (Reference Pack)"
    workstreams: tuple[str, ...] = (
        "Core Ingestion",
        "Customer Orders",
        "Risk & Fraud Scoring",
        "Inventory Sync",
        "Supply Chain Events",
        "Billing & Ledger",
    )
    regions: tuple[str, ...] = ("NA-East", "EU-West", "APAC-South")
    starter_prompts: tuple[str, ...] = (
        "Why did SLA compliance and error rate degrade in recent runs?",
        "Which workstream drives the highest latency and cost anomaly impact?",
        "Summarize data quality issues and prioritized engineering actions.",
        "What is the estimated business impact of our top operational bottlenecks?",
    )
    stage_descriptions: dict[str, dict[str, str]] = field(
        default_factory=lambda: {
            "source_systems": {
                "name": "Source Systems",
                "subtitle": "Operational Telemetry & Events",
                "description": (
                    "Multi-region operational event feeds, transaction logs, and telemetry "
                    "emitters generating raw batch and incremental records."
                ),
            },
            "ingestion_layer": {
                "name": "Ingestion Layer",
                "subtitle": "Batch, API & SQL Connectors",
                "description": (
                    "Pluggable ingestion connectors supporting Synthetic Reference streams, "
                    "CSV/JSON drops, REST APIs, and Databricks SQL Warehouses."
                ),
            },
            "bronze_validation": {
                "name": "Bronze & Validation",
                "subtitle": "Schema, Null & Anomaly Checks",
                "description": (
                    "Immutable Bronze landing layer with automated schema enforcement, "
                    "duplicate detection, range constraints, and rolling z-score checks."
                ),
            },
            "silver_transform": {
                "name": "Silver Transform",
                "subtitle": "Deduplication & Standardization",
                "description": (
                    "Cleansed, deduplicated, null-remediated, and enriched operational records "
                    "persisted in columnar Parquet / Delta-ready format."
                ),
            },
            "gold_serving": {
                "name": "Gold Serving",
                "subtitle": "Business KPIs & Aggregates",
                "description": (
                    "Curated daily and workstream-level aggregates powering executive KPIs, "
                    "SLA tracking, anomaly flags, and cost-efficiency analytics."
                ),
            },
            "ai_app_layer": {
                "name": "AI & App Layer",
                "subtitle": "Grounded Copilot & Decision UI",
                "description": (
                    "Context-engineered AI intelligence layer separating observed facts, "
                    "interpretations, recommendations, and assumptions."
                ),
            },
        }
    )


DOMAIN_CONFIG = DomainConfig()
