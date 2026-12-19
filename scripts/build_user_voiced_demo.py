"""Build the FINAL 100% Swati-voiced 1080p HD demo video synced to her exact spoken timestamps.

Audio source: Swati Konnuri's real full voice recording (`uploaded_media_1797664861430.m4a`).
Processing:   Light rumble filter + gentle denoise + broadcast loudness norm (-16 LUFS).
              Zero AI voice synthesis — 100% her natural voice and tone.
Output:       DE075_ContractPulse_Final_Demo.mp4 (and copied to DE075_ContractPulse_Demo_With_Voice.mp4).
"""

from __future__ import annotations

from pathlib import Path
import json
import shutil
import subprocess
import time
import urllib.request
import wave

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

APP_URL = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "demo_raw"
AUDIO_DIR = ROOT / "data" / "demo_audio"
BI_IMAGE = ROOT / "docs" / "screenshots" / "databricks_lakeview_bi.png"
USER_VOICE_SRC = Path(
    r"C:\Users\SwatiKonnuri\.gemini\antigravity\brain\4e234d88-4d91-4743-b061-82213707045d\.user_uploaded\uploaded_media_1797664861430.m4a"
)
CLEAN_WAV = AUDIO_DIR / "swati_full_clean.wav"
OUT_SILENT = ROOT / "data" / "demo_raw" / "final_silent_1080p.mp4"
OUT_FINAL = ROOT / "DE075_ContractPulse_Final_Demo.mp4"
OUT_WITH_VOICE = ROOT / "DE075_ContractPulse_Demo_With_Voice.mp4"


def _fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def clean_user_voice(ffmpeg: str) -> float:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-y",
        "-i", str(USER_VOICE_SRC),
        "-af", "highpass=f=80,afftdn=nf=-25,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", "44100",
        "-ac", "1",
        "-c:a", "pcm_s16le",
        str(CLEAN_WAV),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg audio cleanup failed:\n{proc.stderr[-1200:]}")
    dur = _wav_duration(CLEAN_WAV)
    print(f"1. Cleaned Swati's real voice -> {CLEAN_WAV.name} ({dur:.2f}s / {_fmt_mmss(dur)})")
    return dur


def ensure_dashboard_showcase_html(zoom_seconds: float = 42.0) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    html_path = RAW_DIR / "dashboard_showcase.html"
    img_uri = BI_IMAGE.resolve().as_uri()
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Live Databricks AI/BI Dashboard Showcase</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1440px; height: 810px; overflow: hidden;
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #0B1220 100%);
    font-family: 'Segoe UI', Inter, system-ui, sans-serif;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    padding: 24px 36px 66px 36px; color: #F8FAFC;
  }}
  .top-bar {{
    width: 100%; display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 14px;
  }}
  .title-wrap {{ display: flex; align-items: center; gap: 12px; }}
  .badge {{
    background: linear-gradient(135deg, #2563EB, #7C3AED);
    color: #fff; font-size: 11px; font-weight: 700; letter-spacing: 0.06em;
    padding: 5px 12px; border-radius: 999px; text-transform: uppercase;
  }}
  h1 {{ font-size: 20px; font-weight: 700; color: #F8FAFC; }}
  .pills {{ display: flex; gap: 8px; }}
  .pill {{
    background: rgba(255,255,255,0.1); border: 1px solid rgba(148,163,184,0.3);
    color: #E2E8F0; font-size: 11px; font-weight: 600; padding: 5px 11px; border-radius: 999px;
  }}
  .frame {{
    width: 100%; flex: 1; border-radius: 16px; overflow: hidden;
    border: 1px solid rgba(96,165,250,0.35);
    box-shadow: 0 24px 70px rgba(0,0,0,0.55);
    background: #0B1220; display: flex; align-items: center; justify-content: center;
  }}
  .frame img {{
    width: 100%; height: 100%; object-fit: contain;
    animation: slowZoom {zoom_seconds:.1f}s ease-in-out forwards;
    transform-origin: center center;
  }}
  @keyframes slowZoom {{
    0% {{ transform: scale(1.0); }}
    100% {{ transform: scale(1.035); }}
  }}
</style>
</head>
<body>
  <div class="top-bar">
    <div class="title-wrap">
      <span class="badge">Live Databricks Lakeview BI</span>
      <h1>DE-075 ContractPulse Manufacturing BI — Catalog: swati_konnuri</h1>
    </div>
    <div class="pills">
      <span class="pill">Horizontal Inline Filters</span>
      <span class="pill">Color-Graded Charts</span>
      <span class="pill">Published Dashboard</span>
    </div>
  </div>
  <div class="frame">
    <img src="{img_uri}" alt="DE-075 Lakeview Dashboard" />
  </div>
</body>
</html>"""
    html_path.write_text(html, encoding="utf-8")
    return html_path


def _inject_overlay(page: Page, step_label: str, title: str) -> None:
    page.evaluate(
        """([stepLabel, titleText]) => {
            let el = document.getElementById('de075-demo-caption');
            if (!el) {
                el = document.createElement('div');
                el.id = 'de075-demo-caption';
                el.style.position = 'fixed';
                el.style.bottom = '16px';
                el.style.left = '50%';
                el.style.transform = 'translateX(-50%)';
                el.style.zIndex = '99999';
                el.style.display = 'flex';
                el.style.alignItems = 'center';
                el.style.gap = '10px';
                el.style.padding = '8px 16px';
                el.style.borderRadius = '999px';
                el.style.background = 'rgba(255, 255, 255, 0.96)';
                el.style.backdropFilter = 'blur(10px)';
                el.style.border = '1px solid rgba(37, 99, 235, 0.28)';
                el.style.boxShadow = '0 10px 30px rgba(15, 23, 42, 0.18)';
                el.style.fontFamily = 'Segoe UI, Inter, system-ui, sans-serif';
                el.style.fontSize = '13px';
                el.style.color = '#0F172A';
                el.style.pointerEvents = 'none';
                document.body.appendChild(el);
            }
            el.innerHTML = `<span style="background:linear-gradient(135deg,#2563EB,#4F46E5);color:#fff;font-weight:700;font-size:11px;padding:3px 9px;border-radius:999px;letter-spacing:0.04em;white-space:nowrap;">${stepLabel}</span><span style="font-weight:600;color:#0F172A;white-space:nowrap;">${titleText}</span>`;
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


def _wait_until(t0: float, target_sec: float) -> None:
    remaining = target_sec - (time.monotonic() - t0)
    if remaining > 0:
        time.sleep(remaining)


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
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    total_audio_dur = clean_user_voice(ffmpeg)
    showcase_html = ensure_dashboard_showcase_html(zoom_seconds=41.0)

    for old in RAW_DIR.glob("*.webm"):
        old.unlink()

    print("2. Recording 8-scene Playwright walkthrough synced to Swati's spoken cues...")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-gpu-sandbox", "--window-size=1440,810"],
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 810},
            record_video_dir=str(RAW_DIR),
            record_video_size={"width": 1440, "height": 810},
        )
        page = context.new_page()
        page.goto(APP_URL, wait_until="networkidle")
        t0 = time.monotonic()

        # Scene 1 (00:00 – 00:32): Landing Page & Problem Framing
        _inject_overlay(page, "01 / 08", "DE-075 ContractPulse — Manufacturing Data Contract Enforcement")
        _wait_until(t0, 15.0)
        _smooth_scroll(page, 620, 2000)
        _wait_until(t0, 26.0)
        _smooth_scroll(page, 0, 1400)
        _wait_until(t0, 31.2)
        page.get_by_role("button", name="Launch Command Center").click()
        _wait_until(t0, 32.0)
        print("   Scene 1 (00:00 - 00:32) done", flush=True)

        # Scene 2 (00:32 – 01:00): Executive Overview
        _inject_overlay(page, "02 / 08", "Executive Overview — Live Plant KPIs, OEE & AI Brief")
        _wait_until(t0, 46.0)
        _smooth_scroll(page, 540, 1800)
        _wait_until(t0, 53.0)
        _smooth_scroll(page, 980, 1600)
        _wait_until(t0, 58.2)
        _smooth_scroll(page, 0, 1200)
        _wait_until(t0, 60.0)
        print("   Scene 2 (00:32 - 01:00) done", flush=True)

        # Scene 3 (01:00 – 01:30): Interactive Medallion Architecture Flow
        page.get_by_role("button", name="Architecture Flow").click()
        time.sleep(0.8)
        _inject_overlay(page, "03 / 08", "Interactive Medallion Architecture Flow (6 Stages)")
        _wait_until(t0, 74.0)
        page.get_by_text("Contract Gate & Quarantine").first.click()
        _wait_until(t0, 81.0)
        _smooth_scroll(page, 460, 1400)
        page.get_by_text("Silver Join & ML Risk").first.click()
        _wait_until(t0, 88.5)
        _smooth_scroll(page, 0, 1000)
        _wait_until(t0, 90.0)
        print("   Scene 3 (01:00 - 01:30) done", flush=True)

        # Scene 4 (01:30 – 02:13): Schema Drift Fault Injection & Schema Diff Viewer
        page.get_by_role("button", name="Engineering Workspace").click()
        time.sleep(0.8)
        _inject_overlay(page, "04 / 08", "Fault Lab — Schema Drift & Auto-Expanded Diff Viewer")
        _wait_until(t0, 95.0)
        page.get_by_role("button", name="Schema Drift").first.click()
        time.sleep(0.6)
        page.get_by_role("button", name='Run "schema_drift"').click()
        _wait_until(t0, 108.0)
        dry_btn = page.get_by_role("button", name="Dry-Run Test Mode").first
        dry_btn.scroll_into_view_if_needed()
        _wait_until(t0, 114.5)
        dry_btn.click()
        _wait_until(t0, 120.5)
        page.get_by_role("button", name="Data Intelligence").click()
        time.sleep(1.0)
        _inject_overlay(page, "04 / 08", "Auto-Expanded Schema Diff Viewer (Missing & Drifted Columns)")
        _smooth_scroll(page, 160, 1000)
        _wait_until(t0, 132.0)
        _smooth_scroll(page, 0, 700)
        _wait_until(t0, 133.0)
        print("   Scene 4 (01:30 - 02:13) done", flush=True)

        # Scene 5 (02:13 – 02:51): Malformed Values Quarantine, Safe Approval & Lineage Tracer
        page.get_by_role("button", name="Engineering Workspace").click()
        time.sleep(0.8)
        _inject_overlay(page, "05 / 08", "Malformed Values Quarantine & SHA-256 Record Lineage")
        page.get_by_role("button", name="Malformed Values").first.click()
        time.sleep(0.6)
        page.get_by_role("button", name='Run "malformed_values"').click()
        _wait_until(t0, 144.5)
        approve_btn = page.get_by_role("button", name="Approve Quarantine & Alert").first
        approve_btn.scroll_into_view_if_needed()
        time.sleep(0.6)
        approve_btn.click()
        _wait_until(t0, 150.0)
        _smooth_scroll(page, 620, 1300)
        _wait_until(t0, 155.0)
        page.get_by_role("button", name="Data Intelligence").click()
        time.sleep(1.0)
        _inject_overlay(page, "05 / 08", "End-to-End Sample Record Lineage Tracer (SHA-256)")
        _smooth_scroll(page, 560, 1200)
        _wait_until(t0, 165.0)
        quick_btns = page.locator("button.font-mono")
        if quick_btns.count() >= 5:
            quick_btns.nth(4).click()
        _wait_until(t0, 171.0)
        print("   Scene 5 (02:13 - 02:51) done", flush=True)

        # Scene 6 (02:51 – 03:27): AI Intelligence Center (Explainable ML & AI Copilot)
        page.get_by_role("button", name="AI Intelligence Center").click()
        time.sleep(1.0)
        _inject_overlay(page, "06 / 08", "Explainable ML (MAD Z-Score 3.5σ) & Grounded AI Copilot")
        _wait_until(t0, 193.0)
        _smooth_scroll(page, 560, 1400)
        starter = page.get_by_text("Which production line carries the highest ML risk score").first
        if starter.count() > 0:
            starter.click()
        _wait_until(t0, 200.0)
        _smooth_scroll(page, 940, 1400)
        _wait_until(t0, 207.0)
        print("   Scene 6 (02:51 - 03:27) done", flush=True)

        # Scene 7 (03:27 – 04:07.5): Live Databricks AI/BI Dashboard Showcase
        page.goto(showcase_html.as_uri(), wait_until="load")
        _inject_overlay(page, "07 / 08", "Live Databricks AI/BI Dashboard — Horizontal Filters & Color Grading")
        _wait_until(t0, 247.5)
        print("   Scene 7 (03:27 - 04:08) Databricks Dashboard done", flush=True)

        # Scene 8 (04:07.5 – end): System Health (9/9 Ready) & Closing
        page.goto(APP_URL, wait_until="networkidle")
        page.get_by_role("button", name="Launch Command Center").click()
        time.sleep(0.8)
        page.get_by_role("button", name="System Health").click()
        time.sleep(0.9)
        _inject_overlay(page, "08 / 08", "Live Databricks swati_konnuri — 9/9 Deliverables Ready")
        _wait_until(t0, 254.0)
        _smooth_scroll(page, 540, 1500)
        _wait_until(t0, total_audio_dur + 0.5)
        print(f"   Scene 8 (04:08 - {_fmt_mmss(total_audio_dur)}) done", flush=True)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    _restore_happy_path()

    print("3. Encoding 1920x1080 H.264 video master...")
    enc = subprocess.run(
        [
            ffmpeg, "-y",
            "-i", str(video_path),
            "-vf", "scale=1920:1080:flags=lanczos",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "20",
            "-preset", "medium",
            "-r", "30",
            "-movflags", "+faststart",
            str(OUT_SILENT),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if enc.returncode != 0:
        raise RuntimeError(f"FFmpeg encode failed:\n{enc.stderr[-1500:]}")

    print("4. Muxing Swati's cleaned real voice into DE075_ContractPulse_Final_Demo.mp4...")
    mux = subprocess.run(
        [
            ffmpeg, "-y",
            "-i", str(OUT_SILENT),
            "-i", str(CLEAN_WAV),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            "-movflags", "+faststart",
            str(OUT_FINAL),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if mux.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed:\n{mux.stderr[-1500:]}")

    shutil.copy2(OUT_FINAL, OUT_WITH_VOICE)
    mb = OUT_FINAL.stat().st_size / (1024 * 1024)
    print(f"DONE! 100% Swati-Voiced HD Video ready: {OUT_FINAL} ({mb:.2f} MB, {_fmt_mmss(total_audio_dur)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
