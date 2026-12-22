"""Generate remaining HD-2D idle frames (frame 1..N) so breathing can animate."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\stoneage")
GEN = ROOT / "tools" / "hd2d_gen.py"
OUT = ROOT / "research" / "hd2d"
MODEL = "doubao-seedream-5-0-pro-260628"
PROMPT = (
    "HD-2D pixel-art game sprite in the style of Octopath Traveler: keep the original character or creature "
    "design, pose, facing direction, silhouette, colours and proportions EXACTLY unchanged. "
    "Low-resolution crisp pixel art with hard pixel edges, NO anti-aliasing, NO smooth painting, "
    "NO photorealistic toy figurine render. Only subtly enrich pixel-level material shading. "
    "Plain flat white background, no ground shadow, no text, single sprite centred."
)

TARGETS = [(100021, d, f) for d in range(8) for f in range(1, 4)] + [(100373, 3, f) for f in range(1, 8)]


def main() -> int:
    key = (ROOT / ".ark_key.txt").read_text(encoding="utf-8-sig").strip()
    env = dict(os.environ, ARK_API_KEY=key, ARK_IMAGE_MODEL=MODEL)
    for anim, d, f in TARGETS:
        target = OUT / f"{anim}_{d}_3_{f}_hd2d.png"
        if target.exists():
            continue
        print("generate", anim, "dir", d, "frame", f, flush=True)
        r = subprocess.run([sys.executable, str(GEN), "--anim", str(anim), "--dir", str(d),
                            "--action", "3", "--frame", str(f), "--size", "1024x1024",
                            "--prompt", PROMPT], env=env)
        print("  rc", r.returncode, flush=True)
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
