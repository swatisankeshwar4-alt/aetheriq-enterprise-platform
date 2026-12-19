"""Record a crisp, smooth 1080p walkthrough video of DE-075 ContractPulse with exact scene timings."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import Page, sync_playwright
import imageio_ffmpeg

APP_URL = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[1]
RAW_VIDEO_DIR = ROOT / "data" / "demo_raw"
TIMINGS_JSON = ROOT / "data" / "demo_scene_timings.json"
OUT_MP4 = ROOT / "DE075_ContractPulse_Demo_Video.mp4"


def _fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def _inject_overlay(page: Page, step_label: str, title: str) -> None:
    page.evaluate(
        """([stepLabel, titleText]) => {
            let el = document.getElementById('de075-demo-caption');
            if (!el) {
                el = document.createElement('div');
                el.id = 'de075-demo-caption';
                el.style.position = 'fixed';
                el.style.bottom = '18px';
                el.style.left = '50%';
                el.style.transform = 'translateX(-50%)';
                el.style.zIndex = '99999';
                el.style.display = 'flex';
                el.style.alignItems = 'center';
                el.style.gap = '10px';
                el.style.padding = '8px 16px';
                el.style.borderRadius = '999px';
                el.style.background = 'rgba(255, 255, 255, 0.94)';
                el.style.backdropFilter = 'blur(10px)';
                el.style.border = '1px solid rgba(37, 99, 235, 0.25)';
                el.style.boxShadow = '0 10px 30px rgba(15, 23, 42, 0.12)';
                el.style.fontFamily = 'Inter, system-ui, sans-serif';
                el.style.fontSize = '13px';
                el.style.color = '#0F172A';
                el.style.pointerEvents = 'none';
                document.body.appendChild(el);
            }
            el.innerHTML = `<span style="background:linear-gradient(135deg,#2563EB,#4F46E5);color:#fff;font-weight:700;font-size:11px;padding:3px 9px;border-radius:999px;letter-spacing:0.04em;">${stepLabel}</span><span style="font-weight:600;color:#0F172A;">${titleText}</span>`;
        }""",
        [step_label, title],
    )


def _smooth_scroll(page: Page, y_target: int, duration_ms: int = 1400) -> None:
    page.evaluate(
        """([target, dur]) => new Promise(resolve => {
            const start = window.scrollY;
            const dist = target - start;
            const t0 = performance.now();
            function tick(now) {
                const p = Math.min(1, (now - t0) / dur);
                const ease = p < 0.5 ? 2*p*p : 1 - Math.pow(-2*p+2, 2)/2;
                window.scrollTo(0, start + dist * ease);
                if (p < 1) requestAnimationFrame(tick);
                else resolve();
            }
            requestAnimationFrame(tick);
        })""",
        [y_target, duration_ms],
    )


def _wait_api_ready() -> None:
    for _ in range(15):
        try:
            with urllib.request.urlopen(f"{APP_URL}/api/v1/meta", timeout=3) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(1)
    raise RuntimeError(f"App server not reachable at {APP_URL}")


def _restore_happy_path() -> None:
    req = urllib.request.Request(
        f"{APP_URL}/api/v1/engineering/run",
        data=json.dumps({"scenario": "happy_path"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()


def main() -> int:
    _wait_api_ready()
    _restore_happy_path()

    RAW_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    for old in RAW_VIDEO_DIR.glob("*.webm"):
        old.unlink()

    timings: list[dict[str, object]] = []
    t_start = 0.0

    def start_scene(scene_id: str, step: str, title: str) -> dict[str, object]:
        return {
            "id": scene_id,
            "step": step,
            "title": title,
            "start_sec": round(time.monotonic() - t_start, 2),
        }

    def end_scene(entry: dict[str, object]) -> None:
        entry["end_sec"] = round(time.monotonic() - t_start, 2)
        entry["duration_sec"] = round(float(entry["end_sec"]) - float(entry["start_sec"]), 2)
        entry["range"] = f"{_fmt_mmss(float(entry['start_sec']))} – {_fmt_mmss(float(entry['end_sec']))}"
        timings.append(entry)
        print(f"Recorded {entry['step']} ({entry['range']}): {entry['title']}", flush=True)

    print("Launching Chrome headless to record DE-075 walkthrough...")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-gpu-sandbox", "--window-size=1440,810"],
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 810},
            record_video_dir=str(RAW_VIDEO_DIR),
            record_video_size={"width": 1440, "height": 810},
        )
        page = context.new_page()
        t_start = time.monotonic()

        # Scene 1: Landing Page & Problem Framing (~15s)
        s = start_scene("landing", "SCENE 1", "DE-075 ContractPulse — Problem & Platform Intro")
        page.goto(APP_URL, wait_until="networkidle")
        _inject_overlay(page, "01 / 07", "DE-075 ContractPulse — Manufacturing Data Contract Enforcement")
        time.sleep(5.5)
        _smooth_scroll(page, 620, 1800)
        time.sleep(4.2)
        _smooth_scroll(page, 0, 1400)
        time.sleep(1.8)
        page.get_by_role("button", name="Launch Command Center").click()
        time.sleep(1.8)
        end_scene(s)

        # Scene 2: Executive Overview (~18s)
        s = start_scene("overview", "SCENE 2", "Executive Overview — Live KPIs, OEE & AI Brief")
        _inject_overlay(page, "02 / 07", "Executive Overview — Live Plant KPIs, Risk & AI Brief")
        time.sleep(5.5)
        _smooth_scroll(page, 540, 1800)
        time.sleep(5.5)
        _smooth_scroll(page, 1020, 1600)
        time.sleep(3.5)
        _smooth_scroll(page, 0, 1400)
        end_scene(s)

        # Scene 3: Interactive Medallion Architecture (~20s)
        s = start_scene("architecture", "SCENE 3", "Interactive Architecture — Bronze, Gate, Silver & Gold")
        page.get_by_role("button", name="Architecture Flow").click()
        time.sleep(1.4)
        _inject_overlay(page, "03 / 07", "Interactive Medallion Architecture Flow (6 Stages)")
        time.sleep(4.5)
        # Click Contract Gate & Quarantine stage card
        gate_btn = page.get_by_text("Contract Gate & Quarantine").first
        gate_btn.click()
        time.sleep(1.6)
        _smooth_scroll(page, 460, 1500)
        time.sleep(4.5)
        silver_btn = page.get_by_text("Silver Join & ML Risk").first
        silver_btn.click()
        time.sleep(4.2)
        _smooth_scroll(page, 0, 1000)
        end_scene(s)

        # Scene 4: Schema Drift Fault Injection & Schema Diff Viewer (~28s)
        s = start_scene("schema_drift", "SCENE 4", "Controlled Fault Injection — Schema Drift & Diff Viewer")
        page.get_by_role("button", name="Engineering Workspace").click()
        time.sleep(1.5)
        _inject_overlay(page, "04 / 07", "Fault Lab — Inject Schema Drift & Inspect Approval Queue")
        time.sleep(3.5)
        page.get_by_role("button", name="Schema Drift").first.click()
        time.sleep(1.2)
        page.get_by_role("button", name='Run "schema_drift"').click()
        time.sleep(4.0)
        # Click Dry-Run Test Mode on approval card
        dry_btn = page.get_by_role("button", name="Dry-Run Test Mode").first
        dry_btn.scroll_into_view_if_needed()
        time.sleep(1.5)
        dry_btn.click()
        time.sleep(3.5)
        # Hop to Data Intelligence to show auto-expanded Schema Diff Viewer
        page.get_by_role("button", name="Data Intelligence").click()
        time.sleep(1.6)
        _inject_overlay(page, "04 / 07", "Auto-Expanded Schema Diff Viewer (Missing & Drifted Columns)")
        _smooth_scroll(page, 180, 1000)
        time.sleep(7.5)
        _smooth_scroll(page, 0, 800)
        end_scene(s)

        # Scene 5: Malformed Values Quarantine, Safe Approval & Lineage Tracer (~32s)
        s = start_scene("quarantine_trace", "SCENE 5", "Malformed Values Quarantine & SHA-256 Record Lineage")
        page.get_by_role("button", name="Engineering Workspace").click()
        time.sleep(1.5)
        _inject_overlay(page, "05 / 07", "Malformed Values — Zero Silent Loss & Safe Approval")
        page.get_by_role("button", name="Malformed Values").first.click()
        time.sleep(1.2)
        page.get_by_role("button", name='Run "malformed_values"').click()
        time.sleep(4.0)
        approve_btn = page.get_by_role("button", name="Approve Quarantine & Alert").first
        approve_btn.scroll_into_view_if_needed()
        time.sleep(1.5)
        approve_btn.click()
        time.sleep(3.0)
        _smooth_scroll(page, 620, 1400)
        time.sleep(3.2)
        # Jump to Data Intelligence Record Lineage Tracer
        page.get_by_role("button", name="Data Intelligence").click()
        time.sleep(1.6)
        _inject_overlay(page, "05 / 07", "End-to-End Sample Record Lineage Tracer (SHA-256)")
        _smooth_scroll(page, 560, 1400)
        time.sleep(5.0)
        # Click a healthy/quick record ID button if present
        quick_btns = page.locator("button.font-mono")
        if quick_btns.count() >= 5:
            quick_btns.nth(4).click()
            time.sleep(4.5)
        end_scene(s)

        # Scene 6: Explainable ML Validation & Grounded AI Copilot (~24s)
        s = start_scene("ai_ml", "SCENE 6", "Explainable ML (MAD Z-Score) & Grounded AI Copilot")
        page.get_by_role("button", name="AI Intelligence Center").click()
        time.sleep(1.6)
        _inject_overlay(page, "06 / 07", "ML Anomaly Validation (Precision / Recall / F1) & AI Copilot")
        time.sleep(6.0)
        _smooth_scroll(page, 520, 1600)
        time.sleep(4.5)
        starter = page.get_by_text("Which production line carries the highest ML risk score").first
        if starter.count() > 0:
            starter.click()
            time.sleep(4.5)
        _smooth_scroll(page, 940, 1500)
        time.sleep(4.5)
        end_scene(s)

        # Scene 7: Analytics Studio & Live Databricks Assets (9/9 Ready) (~24s)
        s = start_scene("analytics_health", "SCENE 7", "Analytics Studio & Live Databricks Assets (9/9 Ready)")
        page.get_by_role("button", name="Analytics Studio").click()
        time.sleep(1.6)
        _inject_overlay(page, "07 / 07", "Analytics Studio — Interactive Filters, Trends & Exports")
        time.sleep(4.5)
        _smooth_scroll(page, 480, 1400)
        time.sleep(4.0)
        page.get_by_role("button", name="System Health").click()
        time.sleep(1.6)
        _inject_overlay(page, "07 / 07", "Live Databricks swati_konnuri — 9/9 Assets Ready")
        _smooth_scroll(page, 560, 1500)
        time.sleep(7.5)
        end_scene(s)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    # Restore clean baseline state on local server
    _restore_happy_path()

    total_sec = round(sum(float(t["duration_sec"]) for t in timings), 2)
    TIMINGS_JSON.write_text(
        json.dumps({"total_duration_sec": total_sec, "scenes": timings}, indent=2),
        encoding="utf-8",
    )

    print(f"Encoding raw recording {video_path.name} -> {OUT_MP4.name} (1920x1080 H.264 MP4)...")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg, "-y",
        "-i", str(video_path),
        "-vf", "scale=1920:1080:flags=lanczos",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "20",
        "-preset", "medium",
        "-r", "30",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        print("FFMPEG FAILED:", proc.stderr[-1500:])
        return 1

    mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE! Saved {OUT_MP4} ({mb:.2f} MB, ~{_fmt_mmss(total_sec)})")
    print(f"Scene timings saved -> {TIMINGS_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
