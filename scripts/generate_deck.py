"""Generate polished light-themed 8-slide PowerPoint presentation for DE-075 ContractPulse."""

from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# ContractPulse Light Enterprise SaaS Palette
BG_LIGHT = RGBColor(0xF4, 0xF7, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x47, 0x55, 0x69)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
BLUE = RGBColor(0x25, 0x63, 0xEB)
TEAL = RGBColor(0x0D, 0x94, 0x88)
VIOLET = RGBColor(0x7C, 0x3A, 0xED)
ORANGE = RGBColor(0xF9, 0x73, 0x16)
EMERALD = RGBColor(0x10, 0xB9, 0x81)
ROSE = RGBColor(0xE1, 0x1D, 0x48)

DASHBOARD_URL = "https://diggibyte.databricks.com/sql/dashboardsv3/01f1fb6ed5331e6088c4ce32392e3b04?o=7474644116043573"
LIVE_APP_URL = "https://de075-contractpulse-swati-7474644116043573.aws.databricksapps.com"
REPO_URL = "https://github.com/swatisankeshwar4-alt/aetheriq-enterprise-platform"
SCREENSHOTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "screenshots"


def add_picture_fit(slide, img_path: Path, box_left: float, box_top: float, box_w: float, box_h: float) -> None:
    """Place an image centered inside the target box preserving exact aspect ratio."""
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / max(ih, 1)
    box_ratio = box_w / max(box_h, 0.01)
    if ratio >= box_ratio:
        w = box_w
        h = box_w / ratio
    else:
        h = box_h
        w = box_h * ratio
    left = box_left + (box_w - w) / 2.0
    top = box_top + (box_h - h) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(left), Inches(top), width=Inches(w), height=Inches(h))


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color=WHITE, border_color=BORDER, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(1)
    else:
        shp.line.fill.background()
    if radius and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.04
    return shp


def add_accent_bar(slide, left, top, width, color):
    return add_rect(slide, left, top, width, 0.08, fill_color=color, border_color=None, radius=False)


def add_text(slide, left, top, width, height, text, size=14, color=NAVY, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = "Segoe UI"
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    return box


def add_bullets(slide, left, top, width, height, items, size=13, color=SLATE):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        run = p.add_run()
        run.text = f"•  {item}"
        run.font.name = "Segoe UI"
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def add_slide_header(slide, eyebrow: str, title: str, page_num: int):
    set_bg(slide, BG_LIGHT)
    add_accent_bar(slide, 0, 0, 13.333, BLUE)
    add_text(slide, 0.65, 0.35, 9.0, 0.3, eyebrow.upper(), size=10, color=BLUE, bold=True)
    add_text(slide, 0.65, 0.62, 11.8, 0.55, title, size=26, color=NAVY, bold=True)
    add_text(slide, 11.8, 0.35, 0.9, 0.3, f"{page_num} / 10", size=10, color=SLATE, bold=True, align=PP_ALIGN.RIGHT)
    add_rect(slide, 0.65, 7.05, 12.03, 0.015, fill_color=BORDER, border_color=None, radius=False)
    add_text(slide, 0.65, 7.1, 8.5, 0.25, "ContractPulse • DE-075 Manufacturing Data Contract Enforcement • Diggibyte AI Day", size=9, color=SLATE)
    add_text(slide, 9.8, 7.1, 2.88, 0.25, "Swati Konnuri | swati_konnuri", size=9, color=BLUE, bold=True, align=PP_ALIGN.RIGHT)


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: TITLE
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, BG_LIGHT)
    add_rect(s1, 0, 0, 13.333, 0.14, fill_color=BLUE, border_color=None, radius=False)
    add_rect(s1, 0.75, 1.0, 3.85, 0.42, fill_color=WHITE, border_color=BLUE)
    add_text(s1, 0.92, 1.08, 3.6, 0.28, "DIGGIBYTE AI DAY • DE-075", size=11, color=BLUE, bold=True)

    add_text(s1, 0.75, 1.72, 7.6, 1.7, "ContractPulse:\nManufacturing Data\nContract Enforcement", size=42, color=NAVY, bold=True)
    add_text(
        s1, 0.75, 4.1, 7.2, 1.0,
        "End-to-end Lakehouse platform validating producer-consumer contracts across MES JSON telemetry and ERP CSV work orders — with explainable ML risk scoring, safe-action approvals, and live Databricks deployment.",
        size=16, color=SLATE,
    )
    add_rect(s1, 0.75, 5.5, 7.1, 1.0, fill_color=WHITE)
    add_text(s1, 1.0, 5.68, 6.6, 0.3, "PRESENTER:  Swati Konnuri  (swati.k@diggibyte.com)", size=13, color=NAVY, bold=True)
    add_text(s1, 1.0, 6.02, 6.6, 0.3, "CATALOG: swati_konnuri   |   EFFORT: 55% DE • 15% DS • 15% BI • 15% App", size=11, color=TEAL, bold=True)

    # Right Bento Metric Cards on Slide 1
    cards_s1 = [
        (8.6, 1.25, BLUE, WHITE, WHITE, "CONTRACT CHECKS", "6 Rules", "Schema • Null • Dedup • Range • SLA • Recon"),
        (8.6, 2.75, WHITE, NAVY, TEAL, "MES <-> ERP MATCH", "100.0%", "Verified live in swati_konnuri"),
        (8.6, 4.25, WHITE, NAVY, VIOLET, "ML ANOMALY F1", "92.3%", "MAD Z-Score (3.5σ, Recall 100%)"),
        (8.6, 5.75, WHITE, NAVY, ORANGE, "FAULT SCENARIOS", "5 Live", "Happy Path + 4 Injected Faults"),
    ]
    for x, y, bg, fg, accent, lbl, val, sub in cards_s1:
        add_rect(s1, x, y, 4.0, 1.22, fill_color=bg, border_color=None if bg == BLUE else BORDER)
        if bg != BLUE:
            add_accent_bar(s1, x, y, 4.0, accent)
        add_text(s1, x + 0.25, y + 0.16, 3.5, 0.22, lbl, size=9, color=WHITE if bg == BLUE else SLATE, bold=True)
        add_text(s1, x + 0.25, y + 0.38, 3.5, 0.48, val, size=24, color=fg, bold=True)
        add_text(s1, x + 0.25, y + 0.86, 3.5, 0.25, sub, size=10, color=RGBColor(0xDB, 0xEA, 0xFE) if bg == BLUE else SLATE)

    # SLIDE 2: BUSINESS PROBLEM
    s2 = prs.slides.add_slide(blank)
    add_slide_header(s2, "Business Context", "Why Manufacturing Teams Cannot Trust Unchecked Data", 2)
    pain_cols = [
        (0.65, ROSE, "Fragmented Feeds", [
            "MES edge JSON streams & SAP ERP CSV batches evolve independently.",
            "Manual spreadsheet checks miss silent defects until plant stand-ups.",
            "No automated distinction between transient retries vs source corruption.",
        ]),
        (4.78, ORANGE, "Operational & Financial Impact", [
            "Delayed decisions on thermal/vibration drift inflate scrap rates.",
            "Corrupted OEE (%) and negative costs pollute executive BI dashboards.",
            "Orphan work orders break cross-feed finance reconciliation.",
        ]),
        (8.91, TEAL, "Our DE-075 Solution", [
            "Declarative YAML producer-consumer contracts enforced before Silver.",
            "Zero silent data loss: immutable Bronze + SHA-256 + Quarantine.",
            "Human-in-the-loop safe approvals & grounded AI incident briefs.",
        ]),
    ]
    for x, col, head, bullets in pain_cols:
        add_rect(s2, x, 1.55, 3.77, 4.95, fill_color=WHITE)
        add_accent_bar(s2, x, 1.55, 3.77, col)
        add_text(s2, x + 0.28, 1.85, 3.2, 0.45, head, size=18, color=NAVY, bold=True)
        add_bullets(s2, x + 0.28, 2.5, 3.2, 3.7, bullets, size=13, color=SLATE)

    # SLIDE 3: ARCHITECTURE
    s3 = prs.slides.add_slide(blank)
    add_slide_header(s3, "System Architecture", "End-to-End Medallion Lakehouse on Databricks (swati_konnuri)", 3)
    stages = [
        ("01", "MES + ERP Sources", "JSON telemetry +\nCSV work orders", BLUE),
        ("02", "Ingestion & Hash", "_ingest_run_id +\nSHA-256 fingerprint", TEAL),
        ("03", "Bronze Raw Layer", "100% immutable\nUC Volume + Delta", ORANGE),
        ("04", "Contract Gate", "6 YAML checks +\nQuarantine routing", ROSE),
        ("05", "Silver + ML Risk", "Dedup + ERP join\n+ MAD Z-Score", VIOLET),
        ("06", "Gold BI + App", "Lakeview + App +\nAI Copilot", EMERALD),
    ]
    for idx, (num, name, desc, color) in enumerate(stages):
        col_i = idx % 3
        row_i = idx // 3
        x = 0.65 + col_i * 4.15
        y = 1.6 + row_i * 2.15
        add_rect(s3, x, y, 3.75, 1.75, fill_color=WHITE)
        add_accent_bar(s3, x, y, 3.75, color)
        add_text(s3, x + 0.25, y + 0.2, 0.8, 0.28, f"STAGE {num}", size=10, color=color, bold=True)
        add_text(s3, x + 0.25, y + 0.5, 3.25, 0.42, name, size=18, color=NAVY, bold=True)
        add_text(s3, x + 0.25, y + 0.96, 3.25, 0.65, desc, size=13, color=SLATE)

    add_rect(s3, 0.65, 5.95, 12.03, 0.8, fill_color=WHITE, border_color=BLUE)
    add_text(
        s3, 0.9, 6.17, 11.5, 0.4,
        "Governance Layer:   swati_konnuri.de075_governance.contract_violations_quarantine   |   contract_audit_log   |   AI Gateway (system.ai.claude-haiku-5-5, $40 cap)",
        size=12, color=NAVY, bold=True,
    )

    # SLIDE 4: DATA ENGINEERING (55%)
    s4 = prs.slides.add_slide(blank)
    add_slide_header(s4, "Data Engineering (55%)", "Metadata-Driven Contracts, Idempotency & Full Record Traceability", 4)
    add_rect(s4, 0.65, 1.5, 6.0, 5.1, fill_color=WHITE)
    add_accent_bar(s4, 0.65, 1.5, 6.0, BLUE)
    add_text(s4, 0.95, 1.78, 5.4, 0.4, "6 Declarative Contract Checks (YAML)", size=17, color=NAVY, bold=True)
    checks = [
        ("CTR-001 Schema Contract", "Missing & drifted extra columns (e.g. temp_celsius)"),
        ("CTR-002 Completeness", "Non-null record_id, plant, line, work_order_id"),
        ("CTR-003 Uniqueness", "Idempotent dedup by record_id + SHA-256 hash"),
        ("CTR-004 Range Bounds", "Valid temp (10-140°C), OEE (0-100%), units >= 0"),
        ("CTR-005 Freshness SLA", "Ingestion lag <= 60 min (MES) / 120 min (ERP)"),
        ("CTR-006 Reconciliation", "MES <-> ERP work_order_id match >= 98.0%"),
    ]
    y_c = 2.38
    for title_c, desc_c in checks:
        add_rect(s4, 0.95, y_c, 5.4, 0.6, fill_color=BG_LIGHT)
        add_text(s4, 1.12, y_c + 0.06, 5.1, 0.24, title_c, size=11, color=BLUE, bold=True)
        add_text(s4, 1.12, y_c + 0.30, 5.1, 0.24, desc_c, size=10, color=SLATE)
        y_c += 0.68

    add_rect(s4, 6.95, 1.5, 5.73, 5.1, fill_color=WHITE)
    add_accent_bar(s4, 6.95, 1.5, 5.73, TEAL)
    add_text(s4, 7.25, 1.78, 5.1, 0.4, "Sample Record Lineage Tracer (Verified)", size=17, color=NAVY, bold=True)
    add_text(s4, 7.25, 2.25, 5.1, 0.3, "Example Quarantined Record:  MES-BAD-78-02", size=12, color=ROSE, bold=True)
    trace_steps = [
        "1. Source Feed: mes_machine_telemetry.json (raw JSON event)",
        "2. Bronze Evidence: Persisted immutably • SHA-256: 7006c70a8cd0d4bc",
        "3. Contract Gate: BLOCKED (null work_order_id, defect > units, cycle < 0)",
        "4. Disposition: QUARANTINED (SOURCE_DATA_DEFECT) — zero silent loss",
    ]
    add_bullets(s4, 7.25, 2.75, 5.1, 2.1, trace_steps, size=13, color=SLATE)
    add_rect(s4, 7.25, 4.95, 5.1, 1.3, fill_color=BG_LIGHT, border_color=TEAL)
    add_text(s4, 7.48, 5.12, 4.7, 0.28, "Root-Cause Taxonomy (Automated)", size=12, color=TEAL, bold=True)
    add_text(s4, 7.48, 5.48, 4.7, 0.65, "SCHEMA_EVOLUTION  •  SOURCE_DATA_DEFECT\nTRANSIENT_TECHNICAL_RETRY  •  DOWNSTREAM_DEPENDENCY", size=11, color=NAVY, bold=True)

    # SLIDE 5: DATA SCIENCE (15%)
    s5 = prs.slides.add_slide(blank)
    add_slide_header(s5, "Data Science & AI (15%)", "Explainable MAD Z-Score Anomaly Detection & Grounded Incident AI", 5)
    metrics_s5 = [
        (0.65, BLUE, "Precision", "85.7%–100%", "Low false-alarm rate on normal lines"),
        (3.75, TEAL, "Recall", "100.0%", "All injected equipment faults caught"),
        (6.85, VIOLET, "F1-Score (Happy)", "92.3%", "Iglewicz & Hoaglin 3.5σ cutoff"),
        (9.95, EMERALD, "Accuracy", "97.8%–99.4%", "Validated vs labeled ground truth"),
    ]
    for x, col, lbl, val, sub in metrics_s5:
        add_rect(s5, x, 1.55, 2.73, 1.55, fill_color=WHITE)
        add_accent_bar(s5, x, 1.55, 2.73, col)
        add_text(s5, x + 0.22, 1.78, 2.3, 0.26, lbl.upper(), size=10, color=SLATE, bold=True)
        add_text(s5, x + 0.22, 2.08, 2.3, 0.5, val, size=24, color=col, bold=True)
        add_text(s5, x + 0.22, 2.66, 2.3, 0.3, sub, size=10, color=SLATE)

    add_rect(s5, 0.65, 3.4, 6.0, 3.2, fill_color=WHITE)
    add_accent_bar(s5, 0.65, 3.4, 6.0, VIOLET)
    add_text(s5, 0.95, 3.68, 5.4, 0.38, "Composite Operational Risk Score (0–100)", size=17, color=NAVY, bold=True)
    weights = [
        "35%  Contract Violation Severity (quarantine / schema / orphan)",
        "30%  Telemetry Anomaly Magnitude (max |Modified Z-Score| via MAD)",
        "20%  Freshness SLA Lag (minutes past 60m MES threshold)",
        "15%  Business Exposure (ERP order value × Tier-1 multiplier)",
    ]
    add_bullets(s5, 0.95, 4.25, 5.4, 2.1, weights, size=13, color=SLATE)

    add_rect(s5, 6.95, 3.4, 5.73, 3.2, fill_color=WHITE)
    add_accent_bar(s5, 6.95, 3.4, 5.73, BLUE)
    add_text(s5, 7.25, 3.68, 5.1, 0.38, "Live Databricks AI Verification", size=17, color=NAVY, bold=True)
    add_text(s5, 7.25, 4.18, 5.1, 0.3, "Executed ai_summarize() on swati_konnuri quarantine (LIMIT 1):", size=11, color=BLUE, bold=True)
    add_rect(s5, 7.25, 4.58, 5.1, 0.95, fill_color=BG_LIGHT, border_color=BORDER)
    add_text(
        s5, 7.45, 4.72, 4.7, 0.7,
        "VIO-DEF-180 | SOURCE_DATA_DEFECT\n\"Corrupted thermocouple reading with invalid units and OEE value.\"",
        size=11, color=NAVY, bold=True,
    )
    add_text(s5, 7.25, 5.75, 5.1, 0.5, "AI Gateway: system.ai.claude-haiku-5-5 (max_tokens=900) with transparent deterministic fallback.", size=11, color=SLATE)

    # SLIDE 6: FAULT INJECTION & SAFE APPROVALS
    s6 = prs.slides.add_slide(blank)
    add_slide_header(s6, "Operational App (15%)", "Controlled Fault Injection Lab & Human-in-the-Loop Approvals", 6)
    scenarios_s6 = [
        ("Happy Path", "Clean baseline MES + ERP • 100% Trust • 100% Recon", EMERALD),
        ("Schema Drift", "Renamed temp_celsius + extra col → SCHEMA_EVOLUTION", VIOLET),
        ("Duplicate Batch", "36 retry replays → Deduplicated by record_id + SHA-256", BLUE),
        ("Malformed Values", "Negative units, 999.9°C, null WO → Quarantined (4 violations)", ROSE),
        ("Late & Orphan", ">95m lag + 12 missing ERP orders → DOWNSTREAM_DEPENDENCY", ORANGE),
    ]
    y_s = 1.6
    for lbl, desc, col in scenarios_s6:
        add_rect(s6, 0.65, y_s, 6.2, 0.85, fill_color=WHITE)
        add_rect(s6, 0.65, y_s, 0.14, 0.85, fill_color=col, border_color=None, radius=False)
        add_text(s6, 0.98, y_s + 0.14, 5.6, 0.28, lbl, size=14, color=NAVY, bold=True)
        add_text(s6, 0.98, y_s + 0.44, 5.6, 0.28, desc, size=11, color=SLATE)
        y_s += 1.02

    add_rect(s6, 7.15, 1.6, 5.53, 4.93, fill_color=WHITE)
    add_accent_bar(s6, 7.15, 1.6, 5.53, ORANGE)
    add_text(s6, 7.45, 1.9, 4.9, 0.42, "Controlled Safe-Action Workflow", size=18, color=NAVY, bold=True)
    safe_items = [
        "No destructive auto-deletes — Bronze raw evidence is immutable.",
        "Dry-Run Test Mode validates action impact before commit.",
        "Approve Quarantine & Alert notifies producer teams safely.",
        "Safe Replay (Idempotent) guards against duplicate ingestion.",
        "Every approval stamps actor, timestamp & outcome in contract_audit_log.",
        "Verified live: VIO-DEF-180 → AUD-52DBC5 (dry_run_validated).",
    ]
    add_bullets(s6, 7.45, 2.52, 4.9, 3.6, safe_items, size=13, color=SLATE)

    # SLIDE 7: LIVE DATABRICKS DEPLOYMENT & BUSINESS IMPACT
    s7 = prs.slides.add_slide(blank)
    add_slide_header(s7, "Live Deployment & BI (15%)", "Deployed End to End in Databricks Catalog `swati_konnuri`", 7)
    tbl_rows = [
        ("de075_bronze.mes_telemetry_raw", "183", "Immutable MES JSON feed"),
        ("de075_bronze.erp_work_orders_raw", "181", "Immutable ERP CSV work orders"),
        ("de075_silver.manufacturing_events_silver", "180", "Deduped, joined & ML-scored"),
        ("de075_governance.contract_violations_quarantine", "4", "Raw evidence preserved"),
        ("de075_governance.contract_audit_log", "1", "Immutable governance audit"),
        ("de075_gold.plant_line_kpis_gold", "6", "Line OEE, Risk & Value at Risk"),
    ]
    add_rect(s7, 0.65, 1.55, 7.0, 4.5, fill_color=WHITE)
    add_accent_bar(s7, 0.65, 1.55, 7.0, BLUE)
    add_text(s7, 0.92, 1.78, 6.4, 0.35, "Live Unity Catalog Delta Tables (swati_konnuri)", size=16, color=NAVY, bold=True)
    y_t = 2.28
    for name, cnt, purp in tbl_rows:
        add_rect(s7, 0.92, y_t, 6.45, 0.52, fill_color=BG_LIGHT)
        add_text(s7, 1.08, y_t + 0.13, 3.9, 0.25, name, size=10, color=NAVY, bold=True)
        add_text(s7, 4.95, y_t + 0.13, 0.6, 0.25, cnt, size=11, color=BLUE, bold=True, align=PP_ALIGN.RIGHT)
        add_text(s7, 5.65, y_t + 0.13, 1.65, 0.25, purp[:24], size=9, color=SLATE)
        y_t += 0.6

    add_rect(s7, 7.95, 1.55, 4.73, 4.5, fill_color=WHITE)
    add_accent_bar(s7, 7.95, 1.55, 4.73, EMERALD)
    add_text(s7, 8.22, 1.78, 4.2, 0.35, "Gold Line Risk Highlights", size=16, color=NAVY, bold=True)
    add_bullets(s7, 8.22, 2.3, 4.2, 2.1, [
        "Top Risk Line: Robotic-Weld-C3 (Risk 26.5, OEE 81.2%, 3 anomalies, $64,168 exposed).",
        "Top Exposure: Final-Assembly-E5 ($66,766 Tier-1 value).",
        "Benchmark Line: QA-Testing-F6 (OEE 93.4%, defect 0.89%).",
        "All 6 lines reconciled at 100.0% MES↔ERP match.",
    ], size=12, color=SLATE)
    add_text(s7, 8.22, 4.8, 4.2, 0.3, "Artifacts Deployed Live:", size=12, color=TEAL, bold=True)
    add_text(s7, 8.22, 5.1, 4.2, 0.95, "• Lakeflow SDP Pipeline: COMPLETED (de075_pipeline)\n• Lakeflow Job: 652763412711869 (SUCCESS)\n• Lakeview AI/BI Dashboard (Horizontal Filters)\n• Databricks App: de075-contractpulse-swati (ACTIVE)", size=10, color=NAVY)

    add_rect(s7, 0.65, 6.22, 12.03, 0.55, fill_color=WHITE, border_color=BORDER)
    add_text(s7, 0.9, 6.37, 11.5, 0.28, f"GitHub: {REPO_URL}   |   11/11 Automated Tests Passing", size=10, color=BLUE, bold=True)

    # SLIDE 8: LIVE APPLICATION UI SHOWCASE
    s8_app = prs.slides.add_slide(blank)
    add_slide_header(s8_app, "Live Product Showcase", "ContractPulse Databricks App — Landing & Executive Overview", 8)

    add_rect(s8_app, 0.65, 1.48, 5.85, 4.65, fill_color=WHITE)
    add_accent_bar(s8_app, 0.65, 1.48, 5.85, BLUE)
    add_text(s8_app, 0.9, 1.66, 5.35, 0.3, "1. Product Landing & Effort Breakdown", size=13, color=NAVY, bold=True)
    landing_img = SCREENSHOTS_DIR / "app_landing.jpg"
    if landing_img.exists():
        add_picture_fit(s8_app, landing_img, 0.85, 2.04, 5.45, 3.85)

    add_rect(s8_app, 6.83, 1.48, 5.85, 4.65, fill_color=WHITE)
    add_accent_bar(s8_app, 6.83, 1.48, 5.85, TEAL)
    add_text(s8_app, 7.08, 1.66, 5.35, 0.3, "2. Executive Overview — Live KPIs, OEE & Risk Leaderboard", size=13, color=NAVY, bold=True)
    overview_img = SCREENSHOTS_DIR / "app_executive_overview.jpg"
    if overview_img.exists():
        add_picture_fit(s8_app, overview_img, 7.03, 2.04, 5.45, 3.85)

    add_rect(s8_app, 0.65, 6.28, 12.03, 0.52, fill_color=WHITE, border_color=BORDER)
    add_text(s8_app, 0.9, 6.42, 11.5, 0.25, f"Live Databricks App: {LIVE_APP_URL}", size=10, color=BLUE, bold=True)

    # SLIDE 9: LIVE DATABRICKS AI/BI DASHBOARD SHOWCASE
    s9_bi = prs.slides.add_slide(blank)
    add_slide_header(s9_bi, "Live BI Dashboard", "Color-Graded Databricks AI/BI Dashboard (Lakeview)", 9)

    add_rect(s9_bi, 0.65, 1.42, 12.03, 4.68, fill_color=WHITE)
    add_accent_bar(s9_bi, 0.65, 1.42, 12.03, VIOLET)
    bi_img = SCREENSHOTS_DIR / "databricks_lakeview_bi.png"
    if bi_img.exists():
        add_picture_fit(s9_bi, bi_img, 0.85, 1.62, 11.63, 4.32)

    bi_pills = [
        (0.65, BLUE, "Horizontal Inline Filters", "Plant • Production Line • Event Date"),
        (4.78, TEAL, "Multi-Site & Risk Visuals", "OEE Area • Risk Donut • ML Risk Bars"),
        (8.91, EMERALD, "Live swati_konnuri Delta", "Gold KPIs • Quarantine • Recon"),
    ]
    for x, col, head, sub in bi_pills:
        add_rect(s9_bi, x, 6.2, 3.77, 0.68, fill_color=WHITE, border_color=col)
        add_text(s9_bi, x + 0.18, 6.28, 3.4, 0.24, head, size=11, color=col, bold=True)
        add_text(s9_bi, x + 0.18, 6.53, 3.4, 0.22, sub, size=9.5, color=SLATE)

    # SLIDE 10: ASSUMPTIONS, LIMITATIONS & ROADMAP
    s10 = prs.slides.add_slide(blank)
    add_slide_header(s10, "Transparency & Roadmap", "Explicit Assumptions, Current Limitations & Next Steps", 10)
    cols_s8 = [
        (0.65, BLUE, "Explicit Assumptions", [
            "100% synthetic MES JSON & ERP CSV data — zero confidential production data.",
            "Freshness SLA: 60m (MES) and 120m (ERP); reconciliation target: >= 98%.",
            "ML Precision/Recall/F1 evaluated against injected ground-truth labels.",
            "Recoverable value assumes 42% reduction via early intervention.",
        ]),
        (4.78, ORANGE, "Current Limitations", [
            "App uses local synthetic/Parquet mode unless live UC SQL credentials are bound.",
            "Single-node batch scoring handles hundreds of rows per shift (spark UDF ready for scale).",
            "LLM calls capped at max_tokens=900 using Haiku to protect the $40 hackathon budget.",
        ]),
        (8.91, EMERALD, "Production Roadmap", [
            "Shift YAML contract validation left into producer CI/CD pipelines.",
            "Expand live Lakeflow SDP pipeline with Kafka/Event Hubs MES streaming.",
            "Connect Slack/Teams webhooks to Safe-Action Approval Queue notifications.",
        ]),
    ]
    for x, col, head, bullets in cols_s8:
        add_rect(s10, x, 1.55, 3.77, 4.95, fill_color=WHITE)
        add_accent_bar(s10, x, 1.55, 3.77, col)
        add_text(s10, x + 0.28, 1.85, 3.2, 0.45, head, size=18, color=NAVY, bold=True)
        add_bullets(s10, x + 0.28, 2.5, 3.2, 3.7, bullets, size=13, color=SLATE)

    out_path = Path(__file__).resolve().parents[1] / "DE075_ContractPulse_Presentation.pptx"
    try:
        prs.save(str(out_path))
    except PermissionError:
        out_path = Path(__file__).resolve().parents[1] / "DE075_ContractPulse_Presentation_Updated.pptx"
        prs.save(str(out_path))
    print(f"Generated presentation: {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
