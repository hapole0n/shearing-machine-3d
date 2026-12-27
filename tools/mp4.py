"""Films in full size for the release: H.264, no sound, no metadata."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _write(pattern: str, out: Path, fps: int, hold: float, extra="") -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = f"tpad=stop_mode=clone:stop_duration={hold}{extra},scale=1440:-2:flags=lanczos,format=yuv420p"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", pattern, "-vf", vf, "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-an",
                    "-map_metadata", "-1", "-movflags", "+faststart", str(out)], check=True)
    print(out.name, out.stat().st_size // 1000, "kB")


def mp4(frames: Path):
    out = Path(os.environ.get("SHEAR_RELEASE", ROOT / "build"))
    if not (frames / "hero").exists():
        raise SystemExit("no frames, run tools/films.py first")
    _write(str(frames / "hero/%03d.png"), out / "lever_shear_cut.mp4", 12, 1.5)
    _write(str(frames / "explode/%03d.png"), out / "lever_shear_exploded.mp4", 12, 2.0)
    _write(str(frames / "both_2025/%03d.png"), out / "design_2025_stops.mp4", 12, 2.0)
    _write(str(frames / "both_2026/%03d.png"), out / "design_2026_cuts.mp4", 12, 2.0)
