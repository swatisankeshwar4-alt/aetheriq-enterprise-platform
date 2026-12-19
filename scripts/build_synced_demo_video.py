"""Build an audio-synchronized 1080p HD demo video of DE-075 ContractPulse.

- Uses Swati's real uploaded intro voice clip (`uploaded_media_1797662362674.m4a`)
  for the opening seconds (normalized to -16 LUFS).
- Uses Microsoft `edge-tts` (`en-IN-NeerjaNeural`) for the synced scene-by-scene
  walkthrough narration (transparently disclosed — no fake voice cloning).
- Dynamically times every Playwright scene (including the live Databricks AI/BI
  Dashboard screenshot showcase!) to exact audio clip durations so narration and
  visuals stay locked together from 00:00 to the very last second.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import subprocess
import time
import urllib.request
import wave

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

APP_URL = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[1]
AUDIO_DIR = ROOT / "data" / "demo_audio"
RAW_DIR = ROOT / "data" / "demo_raw"
BI_IMAGE = ROOT / "docs" / "screenshots" / "databricks_lakeview_bi.png"
SWATI_INTRO_SRC = Path(
    r"C:\Users\SwatiKonnuri\.gemini\antigravity\brain\4e234d88-4d91-4743-b061-82213707045d\.user_uploaded\uploaded_media_1797662362674.m4a"
)
OUT_SILENT_MP4 = ROOT / "DE075_ContractPulse_Demo_Video.mp4"
OUT_VOICED_MP4 = ROOT / "DE075_ContractPulse_Demo_With_Voice.mp4"
TIMINGS_JSON = ROOT / "data" / "demo_scene_timings.json"
SCRIPT_MD = ROOT / "DEMO_VOICEOVER_SCRIPT.md"

TTS_VOICE = "en-IN-NeerjaNeural"
TTS_RATE = "+4%"
GAP_SEC = 0.35

SCENE_SCRIPTS = [
    (
        "01_landing_body",
        "01 / 08",
        "DE-075 ContractPulse — Manufacturing Data Contract Enforcement",
        "Welcome to ContractPulse, my solution for DE-075, Data Contract Enforcement, Manufacturing Edition. Manufacturing teams depend on MES machine telemetry and ERP work orders every day, yet manual checks make it hard to trust published data. Using synthetic MES JSON and ERP CSV feeds, ContractPulse enforces declarative YAML contracts across a complete lakehouse platform.",
    ),
    (
        "02_overview",
        "02 / 08",
        "Executive Overview — Live Plant KPIs, OEE & AI Brief",
        "Opening the Executive Overview, we see live plant KPIs: Contract Trust Score, validated records, quarantined rows, plant OEE, MES to ERP reconciliation, and financial value at risk. Below, the thirty day performance trajectory, production line risk leaderboard, and grounded AI executive brief immediately highlight what is happening and which lines need attention first.",
    ),
    (
        "03_architecture",
        "03 / 08",
        "Interactive Medallion Architecture Flow (6 Stages)",
        "In Architecture Flow, reviewers can inspect all six stages interactively, from dual format JSON and CSV ingestion with SHA-256 hashing, to immutable Bronze storage, our six rule Contract Gate and Quarantine layer, deduplicated Silver enrichment with ML risk scoring, and curated Gold KPIs. Selecting any stage reveals live metrics, schemas, and sample payloads.",
    ),
    (
        "04_schema_drift",
        "04 / 08",
        "Fault Lab — Schema Drift & Auto-Expanded Diff Viewer",
        "Now let us inject a controlled fault inside the Engineering Workspace. I trigger Schema Drift, where temperature_c is renamed to temp_celsius and an unexpected firmware column arrives. The contract gate catches it immediately as SCHEMA_EVOLUTION, blocks silent destructive edits, and lets me run Dry-Run Test Mode with an audit trail. Switching to Data Intelligence, the Schema Diff Viewer auto-expands, highlighting matched green fields, missing red fields, and drifted amber columns.",
    ),
    (
        "05_quarantine_lineage",
        "05 / 08",
        "Malformed Values Quarantine & SHA-256 Record Lineage",
        "Next, I inject Malformed Values. Three corrupted records are routed straight to Quarantine instead of polluting Gold dashboards or disappearing silently. Operators can approve quarantine and producer alerting safely, captured permanently in the immutable audit log and exportable as JSON evidence. In Data Intelligence, the End-to-End Lineage Tracer follows any record by ID and SHA-256 hash from Source JSON through Bronze, the Contract Gate, and Quarantine or Gold.",
    ),
    (
        "06_ai_ml",
        "06 / 08",
        "Explainable ML (MAD Z-Score 3.5σ) & Grounded AI Copilot",
        "Inside the AI Intelligence Center, our data science layer uses a robust Modified Z-Score with a 3.5-sigma threshold plus a four-weight composite risk score. Instead of black-box answers, we show real Precision, Recall, F1 score, the confusion matrix, and exact feature attributions. Below, the grounded AI Copilot clearly separates observed facts from interpretations, prioritized recommendations, and explicit assumptions.",
    ),
    (
        "07_databricks_dashboard",
        "07 / 08",
        "Live Databricks AI/BI Dashboard — swati_konnuri (Horizontal Filters)",
        "Here is our live published Databricks AI BI Lakeview dashboard backed directly by my swati_konnuri Unity Catalog Delta tables. Notice the sleek horizontal inline filter bar for Plant, Production Line, and Event Date right above the sparkline KPI counters. Below, the multi-site OEE area trajectory, risk status donut, composite ML risk bars, and financial exposure chart give both engineers and business leaders clear, color-graded visibility.",
    ),
    (
        "08_health_close",
        "08 / 08",
        "System Health — Live Databricks Assets (9/9 Ready)",
        "Finally, in System Health, all nine Databricks deliverables inside swati_konnuri are live and verified, including Unity Catalog Delta tables, a serverless Lakeflow Declarative Pipeline, a Lakeflow orchestration job, the published Lakeview dashboard, and this live Databricks App. Thank you everyone for watching!",
    ),
]


def _fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def _normalize_to_wav(ffmpeg: str, src: Path, dst: Path) -> float:
    cmd = [
        ffmpeg, "-y",
        "-i", str(src),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", "44100",
        "-ac", "1",
        "-c:a", "pcm_s16le",
        str(dst),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Audio normalize failed for {src.name}:\n{proc.stderr[-1000:]}")
    return _wav_duration(dst)


def _make_silence_wav(path: Path, seconds: float) -> None:
    sr = 44100
    n_frames = int(sr * seconds)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"\x00\x00" * n_frames)


async def _generate_tts_clips() -> None:
    for clip_id, _, _, text in SCENE_SCRIPTS:
        out_mp3 = AUDIO_DIR / f"{clip_id}.mp3"
        comm = edge_tts.Communicate(text=text, voice=TTS_VOICE, rate=TTS_RATE)
        await comm.save(str(out_mp3))


def prepare_audio_track(ffmpeg: str) -> tuple[Path, dict[str, dict[str, float]]]:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for old in AUDIO_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    print("1. Normalizing Swati's real uploaded intro voice...")
    intro_wav = AUDIO_DIR / "00_swati_intro.wav"
    intro_dur = _normalize_to_wav(ffmpeg, SWATI_INTRO_SRC, intro_wav)
    print(f"   00_swati_intro.wav: {intro_dur:.2f}s")

    print(f"2. Synthesizing synced narration clips via edge-tts ({TTS_VOICE})...")
    asyncio.run(_generate_tts_clips())

    silence_wav = AUDIO_DIR / "silence.wav"
    _make_silence_wav(silence_wav, GAP_SEC)

    concat_files: list[Path] = [intro_wav, silence_wav]
    scene_windows: dict[str, dict[str, float]] = {}

    cursor = intro_dur + GAP_SEC
    # Scene 1 spans Swati's real intro + 01_landing_body
    body_wav = AUDIO_DIR / "01_landing_body.wav"
    body_dur = _normalize_to_wav(ffmpeg, AUDIO_DIR / "01_landing_body.mp3", body_wav)
    scene_windows["01_landing_body"] = {
        "start_sec": 0.0,
        "end_sec": round(cursor + body_dur + GAP_SEC, 2),
        "intro_end_sec": round(intro_dur, 2),
    }
    concat_files.extend([body_wav, silence_wav])
    cursor += body_dur + GAP_SEC

    for clip_id, _, _, _ in SCENE_SCRIPTS[1:]:
        wav_path = AUDIO_DIR / f"{clip_id}.wav"
        dur = _normalize_to_wav(ffmpeg, AUDIO_DIR / f"{clip_id}.mp3", wav_path)
        start = round(cursor, 2)
        end = round(cursor + dur + GAP_SEC, 2)
        scene_windows[clip_id] = {"start_sec": start, "end_sec": end}
        concat_files.extend([wav_path, silence_wav])
        cursor += dur + GAP_SEC
        print(f"   {clip_id}.wav: {dur:.2f}s ({_fmt_mmss(start)} - {_fmt_mmss(end)})")

    concat_list = AUDIO_DIR / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in concat_files),
        encoding="utf-8",
    )
    full_wav = AUDIO_DIR / "full_narration.wav"
    proc = subprocess.run(
        [
            ffmpeg, "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list),
            "-c:a", "pcm_s16le",
            str(full_wav),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg concat failed:\n{proc.stderr[-1000:]}")

    total_audio_dur = _wav_duration(full_wav)
    print(f"   Full narration WAV ready: {total_audio_dur:.2f}s ({_fmt_mmss(total_audio_dur)})")
    return full_wav, scene_windows


def write_dashboard_showcase_html() -> Path:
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
    animation: slowZoom 24s ease-in-out forwards;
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


def write_script_md(scene_windows: dict[str, dict[str, float]], total_sec: float) -> None:
    lines = [
        "# DE-075 ContractPulse — Synced Demo Voiceover Script",
        "",
        f"- **Voiced Demo Video:** `DE075_ContractPulse_Demo_With_Voice.mp4` (`1920×1080`, H.264 + AAC, `30 fps`, **`{_fmt_mmss(total_sec)}`**)",
        "- **Audio Disclosure:** Opens with Swati Konnuri's **real uploaded intro voice** (`00:00 – 00:07`), followed by crisp Indian-English neural narration (`en-IN-NeerjaNeural`) synced to every scene.",
        "- **Want 100% your own voice?** Record the lines below in one clip and run `python scripts/merge_audio.py your_audio.m4a` to swap the voice track instantly.",
        "",
        "---",
        "",
    ]
    intro_end = scene_windows["01_landing_body"].get("intro_end_sec", 7.0)
    lines.extend([
        f"### Opening — Swati's Real Voice Intro (`00:00 – {_fmt_mmss(intro_end)}`)",
        "> \"Hello everyone, I am Swati Konnuri, I am a Data Engineer at Diggibyte.\"",
        "",
    ])
    for clip_id, step, title, text in SCENE_SCRIPTS:
        w = scene_windows[clip_id]
        st = intro_end if clip_id == "01_landing_body" else w["start_sec"]
        lines.extend([
            f"### {step} — {title} (`{_fmt_mmss(st)} – {_fmt_mmss(w['end_sec'])}`)",
            f"> \"{text}\"",
            "",
        ])
    SCRIPT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    _wait_api_ready()
    _restore_happy_path()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    full_wav, scene_windows = prepare_audio_track(ffmpeg)
    total_audio_dur = _wav_duration(full_wav)
    showcase_html = write_dashboard_showcase_html()

    for old in RAW_DIR.glob("*.webm"):
        old.unlink()

    print("3. Recording 8-scene Playwright walkthrough locked to exact audio timestamps...")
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
        t0 = time.monotonic()

        # Scene 1: Swati's real intro + Landing page pillars
        page.goto(APP_URL, wait_until="networkidle")
        _inject_overlay(page, "01 / 08", "DE-075 ContractPulse — Manufacturing Data Contract Enforcement")
        _wait_until(t0, scene_windows["01_landing_body"]["intro_end_sec"] + 1.5)
        _smooth_scroll(page, 620, 2200)
        _wait_until(t0, scene_windows["01_landing_body"]["end_sec"] - 5.0)
        _smooth_scroll(page, 0, 1400)
        _wait_until(t0, scene_windows["01_landing_body"]["end_sec"] - 1.2)
        page.get_by_role("button", name="Launch Command Center").click()
        _wait_until(t0, scene_windows["01_landing_body"]["end_sec"])
        print("   Scene 1 done", flush=True)

        # Scene 2: Executive Overview
        _inject_overlay(page, "02 / 08", "Executive Overview — Live Plant KPIs, OEE & AI Brief")
        time.sleep(3.0)
        _smooth_scroll(page, 540, 2000)
        _wait_until(t0, scene_windows["02_overview"]["start_sec"] + 11.0)
        _smooth_scroll(page, 1020, 1800)
        _wait_until(t0, scene_windows["02_overview"]["end_sec"] - 2.0)
        _smooth_scroll(page, 0, 1300)
        _wait_until(t0, scene_windows["02_overview"]["end_sec"])
        print("   Scene 2 done", flush=True)

        # Scene 3: Interactive Medallion Architecture
        page.get_by_role("button", name="Architecture Flow").click()
        time.sleep(1.2)
        _inject_overlay(page, "03 / 08", "Interactive Medallion Architecture Flow (6 Stages)")
        time.sleep(3.5)
        page.get_by_text("Contract Gate & Quarantine").first.click()
        time.sleep(1.4)
        _smooth_scroll(page, 460, 1600)
        _wait_until(t0, (scene_windows["03_architecture"]["start_sec"] + scene_windows["03_architecture"]["end_sec"]) / 2.0 + 1.5)
        page.get_by_text("Silver Join & ML Risk").first.click()
        _wait_until(t0, scene_windows["03_architecture"]["end_sec"] - 1.2)
        _smooth_scroll(page, 0, 900)
        _wait_until(t0, scene_windows["03_architecture"]["end_sec"])
        print("   Scene 3 done", flush=True)

        # Scene 4: Schema Drift Fault Injection & Schema Diff Viewer
        page.get_by_role("button", name="Engineering Workspace").click()
        time.sleep(1.2)
        _inject_overlay(page, "04 / 08", "Fault Lab — Schema Drift & Auto-Expanded Diff Viewer")
        time.sleep(2.2)
        page.get_by_role("button", name="Schema Drift").first.click()
        time.sleep(0.9)
        page.get_by_role("button", name='Run "schema_drift"').click()
        time.sleep(3.6)
        dry_btn = page.get_by_role("button", name="Dry-Run Test Mode").first
        dry_btn.scroll_into_view_if_needed()
        time.sleep(1.2)
        dry_btn.click()
        time.sleep(3.0)
        page.get_by_role("button", name="Data Intelligence").click()
        time.sleep(1.4)
        _inject_overlay(page, "04 / 08", "Auto-Expanded Schema Diff Viewer (Missing & Drifted Columns)")
        _smooth_scroll(page, 180, 1000)
        _wait_until(t0, scene_windows["04_schema_drift"]["end_sec"] - 1.0)
        _smooth_scroll(page, 0, 800)
        _wait_until(t0, scene_windows["04_schema_drift"]["end_sec"])
        print("   Scene 4 done", flush=True)

        # Scene 5: Malformed Values Quarantine & SHA-256 Record Lineage
        page.get_by_role("button", name="Engineering Workspace").click()
        time.sleep(1.2)
        _inject_overlay(page, "05 / 08", "Malformed Values Quarantine & SHA-256 Record Lineage")
        page.get_by_role("button", name="Malformed Values").first.click()
        time.sleep(0.9)
        page.get_by_role("button", name='Run "malformed_values"').click()
        time.sleep(3.5)
        approve_btn = page.get_by_role("button", name="Approve Quarantine & Alert").first
        approve_btn.scroll_into_view_if_needed()
        time.sleep(1.2)
        approve_btn.click()
        time.sleep(2.6)
        _smooth_scroll(page, 620, 1300)
        time.sleep(2.5)
        page.get_by_role("button", name="Data Intelligence").click()
        time.sleep(1.4)
        _inject_overlay(page, "05 / 08", "End-to-End Sample Record Lineage Tracer (SHA-256)")
        _smooth_scroll(page, 560, 1300)
        time.sleep(4.2)
        quick_btns = page.locator("button.font-mono")
        if quick_btns.count() >= 5:
            quick_btns.nth(4).click()
        _wait_until(t0, scene_windows["05_quarantine_lineage"]["end_sec"])
        print("   Scene 5 done", flush=True)

        # Scene 6: Explainable ML & Grounded AI Copilot
        page.get_by_role("button", name="AI Intelligence Center").click()
        time.sleep(1.4)
        _inject_overlay(page, "06 / 08", "Explainable ML (MAD Z-Score 3.5σ) & Grounded AI Copilot")
        time.sleep(5.0)
        _smooth_scroll(page, 520, 1600)
        time.sleep(4.0)
        starter = page.get_by_text("Which production line carries the highest ML risk score").first
        if starter.count() > 0:
            starter.click()
            time.sleep(3.5)
        _smooth_scroll(page, 940, 1400)
        _wait_until(t0, scene_windows["06_ai_ml"]["end_sec"])
        print("   Scene 6 done", flush=True)

        # Scene 7: Live Databricks AI/BI Dashboard Showcase (Full-Bleed Image!)
        page.goto(showcase_html.as_uri(), wait_until="load")
        _inject_overlay(page, "07 / 08", "Live Databricks AI/BI Dashboard — Horizontal Filters & Color Grading")
        _wait_until(t0, scene_windows["07_databricks_dashboard"]["end_sec"])
        print("   Scene 7 (Databricks Dashboard) done", flush=True)

        # Scene 8: System Health (9/9 Live Databricks Assets) & Close
        page.goto(APP_URL, wait_until="networkidle")
        page.get_by_role("button", name="Launch Command Center").click()
        time.sleep(1.0)
        page.get_by_role("button", name="System Health").click()
        time.sleep(1.4)
        _inject_overlay(page, "08 / 08", "Live Databricks swati_konnuri — 9/9 Deliverables Ready")
        _smooth_scroll(page, 540, 1500)
        _wait_until(t0, scene_windows["08_health_close"]["end_sec"])
        print("   Scene 8 done", flush=True)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    _restore_happy_path()
    TIMINGS_JSON.write_text(
        json.dumps({"total_duration_sec": round(total_audio_dur, 2), "scenes": scene_windows}, indent=2),
        encoding="utf-8",
    )
    write_script_md(scene_windows, total_audio_dur)

    print("4. Encoding 1920x1080 H.264 video master...")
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
            str(OUT_SILENT_MP4),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if enc.returncode != 0:
        raise RuntimeError(f"FFmpeg video encode failed:\n{enc.stderr[-1500:]}")

    print("5. Muxing synchronized narration audio into DE075_ContractPulse_Demo_With_Voice.mp4...")
    mux = subprocess.run(
        [
            ffmpeg, "-y",
            "-i", str(OUT_SILENT_MP4),
            "-i", str(full_wav),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            "-movflags", "+faststart",
            str(OUT_VOICED_MP4),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if mux.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mux failed:\n{mux.stderr[-1500:]}")

    mb = OUT_VOICED_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE! Voiced HD Video: {OUT_VOICED_MP4} ({mb:.2f} MB, {_fmt_mmss(total_audio_dur)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
