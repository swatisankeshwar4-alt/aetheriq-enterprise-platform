"""Merge any user-uploaded voiceover audio file onto DE075_ContractPulse_Demo_Video.mp4."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VIDEO = ROOT / "DE075_ContractPulse_Demo_Video.mp4"
DEFAULT_OUT = ROOT / "DE075_ContractPulse_Demo_With_Voice.mp4"


def merge_audio(audio_path: Path, video_path: Path = DEFAULT_VIDEO, out_path: Path = DEFAULT_OUT) -> Path:
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio not found: {audio_path}")

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg, "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-shortest",
        "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg merge failed:\n{proc.stderr[-1500:]}")
    return out_path


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python scripts/merge_audio.py <path-to-audio-file> [output-mp4]")
        return 1
    audio = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve() if len(sys.argv) >= 3 else DEFAULT_OUT
    result = merge_audio(audio, DEFAULT_VIDEO, out)
    mb = result.stat().st_size / (1024 * 1024)
    print(f"MERGED VIDEO READY: {result} ({mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
