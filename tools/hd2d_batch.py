"""Batch HD-2D repaint for the 8-direction front idle frame (frame 0).

Reuses tools/hd2d_gen.py. Skips frames already generated.
The API key is read from D:\\stoneage\\.ark_key.txt and passed via env only.
"""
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


def main() -> int:
    key = (ROOT / ".ark_key.txt").read_text(encoding="utf-8-sig").strip()
    env = dict(os.environ, ARK_API_KEY=key, ARK_IMAGE_MODEL=MODEL)
    done = 0
    for anim in (100021, 100373):
        for d in range(8):
            target = OUT / f"{anim}_{d}_3_0_hd2d.png"
            if target.exists():
                continue
            print("generate", anim, "dir", d, flush=True)
            r = subprocess.run([sys.executable, str(GEN), "--anim", str(anim), "--dir", str(d),
                                "--action", "3", "--frame", "0", "--size", "1024x1024",
                                "--prompt", PROMPT], env=env)
            if r.returncode != 0:
                print("  failed", r.returncode, flush=True)
            else:
                done += 1
    print("done", done, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
