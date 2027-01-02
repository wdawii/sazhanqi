"""Final xBRZ pass for original 2.5 unit frames used by sazanqi (2x pipeline).

Pipeline (per frame):

1. xBRZ scale the original 1x RGBA frame by 2x.
2. Apply the selected style at 2x; the current default is Soft Focus
   (Oil Paint is still available with --style oil).
3. Erode the alpha silhouette by 1 pixel (at 2x resolution; this keeps the
   same 0.5 logical-pixel edge reduction as the previous 4x/2px pipeline).
4. Replace every opaque near-black neutral pixel (including original pure
   black and the common (20,20,20) shadow black) with the dark brown
   #3a2c22.

The source directory is expected to contain the original 1x unit PNGs (for
example the frames exported from `stoneage2.5` or a 2.5 `bitmaps/` folder).
It is intentionally a standalone tool: the portable runtime does not need to
run xBRZ, and the generated HD PNGs can be dropped into the normal image
frame endpoint.

Example:

    python3 tools/xbrz_finalize_units.py \
        --src /path/to/unit-1x-frames \
        --out /path/to/unit-2x-final \
        --scale 2 \
        --erode 1 \
        --jobs 8

Requires Python 3.11+ and the packages in tools/requirements-upscale.txt.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from scalerack import xbrz

try:
    from style_lab import oil_paint, soft_focus
except ImportError:  # importable as tools.xbrz_finalize_units from the repo root
    from tools.style_lab import oil_paint, soft_focus

TARGET_BROWN = np.array((58, 44, 34), dtype=np.uint8)
# Original shadows are not always pure (0,0,0): many source frames use a
# neutral (20,20,20) black, and the oil pass darkens it further. Detect this
# near-black neutral range so the shadow recolour actually takes effect.
SHADOW_MAX_CHANNEL = 32
SHADOW_MAX_CHROMA = 10


def erode_alpha(alpha: np.ndarray, iterations: int) -> np.ndarray:
    """Return the alpha after `iterations` of 4-connected (cross) erosion.

    This intentionally matches the 4-neighbour erosion used when the final
    reference frames were tuned.  A square 3x3 erosion removes noticeably more
    silhouette and was not what the approved samples used.
    """
    mask = alpha > 0
    h, w = mask.shape
    for _ in range(iterations):
        padded = np.pad(mask, 1, mode="constant", constant_values=False)
        grown = mask.copy()
        grown &= padded[:h, 1 : w + 1]       # up
        grown &= padded[2 : h + 2, 1 : w + 1]  # down
        grown &= padded[1 : h + 1, :w]       # left
        grown &= padded[1 : h + 1, 2 : w + 2]  # right
        mask = grown
    return np.where(mask, alpha, 0)


def recolor_shadows(rgba: np.ndarray, brown: np.ndarray = TARGET_BROWN) -> np.ndarray:
    """Replace near-black neutral pixels, including original (20,20,20) black."""
    out = rgba.copy()
    rgb = out[..., :3]
    hi = rgb.max(axis=2)
    lo = rgb.min(axis=2)
    shadow = (out[..., 3] > 0) & (hi <= SHADOW_MAX_CHANNEL) & ((hi - lo) <= SHADOW_MAX_CHROMA)
    out[shadow, :3] = brown
    return out


STYLE_SOFT_FOCUS = "soft-focus"
STYLE_OIL = "oil"
STYLE_NONE = "none"
STYLE_CHOICES = (STYLE_SOFT_FOCUS, STYLE_OIL, STYLE_NONE)


def style_rgba(
    scaled: np.ndarray,
    style: str = STYLE_SOFT_FOCUS,
    oil_radius: int = 7,
) -> np.ndarray:
    """Apply Soft Focus/Oil to the opaque area of an RGBA frame.

    Transparent pixels are filled with the nearest opaque colour before the
    filter, otherwise the filter blends them with black and creates a dark
    halo around the sprite.
    """
    if style == STYLE_NONE:
        return scaled
    if style == STYLE_OIL and oil_radius <= 0:
        return scaled
    alpha = scaled[..., 3]
    rgb = scaled[..., :3].astype(np.float32) / 255.0
    opaque = alpha > 0
    if not opaque.any():
        return scaled
    if (~opaque).any():
        _, nearest = distance_transform_edt(~opaque, return_indices=True)
        filled = rgb[nearest[0], nearest[1]]
        rgb = np.where(opaque[..., None], rgb, filled)
    if style == STYLE_OIL:
        styled = oil_paint(rgb, radius=oil_radius)
    elif style == STYLE_SOFT_FOCUS:
        styled = soft_focus(rgb)
    else:
        raise ValueError(f"unknown style: {style}")
    out = scaled.copy()
    out[..., :3] = np.clip(styled * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = alpha
    return out


def finalize_rgba(
    src: Image.Image,
    erode: int = 1,
    brown: np.ndarray = TARGET_BROWN,
    oil_radius: int = 7,
    style: str = STYLE_SOFT_FOCUS,
    scale: int = 2,
) -> Image.Image:
    """Run xBRZ 2x -> style -> erode -> shadow recolor on one frame."""
    scaled = np.asarray(xbrz(src.convert("RGBA"), factor=scale), dtype=np.uint8).copy()
    scaled = style_rgba(scaled, style, oil_radius)

    # The erosion is alpha-only; surviving pixels keep their original alpha.
    scaled[..., 3] = erode_alpha(scaled[..., 3], max(0, erode))

    scaled = recolor_shadows(scaled, brown)
    return Image.fromarray(scaled, "RGBA")


def process_file(args: tuple[str, str, int, int, str, int]) -> str:
    src_path, out_path, erode, oil_radius, style, scale = args
    with Image.open(src_path) as im:
        out = finalize_rgba(im, erode, TARGET_BROWN, oil_radius, style, scale)
    out.save(out_path, "PNG", optimize=True)
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", required=True, type=Path, help="directory with original 1x PNG frames")
    parser.add_argument("--out", required=True, type=Path, help="directory for finished HD PNG frames")
    parser.add_argument("--jobs", type=int, default=1, help="worker processes (default: 1)")
    parser.add_argument("--scale", type=int, choices=(2, 3, 4), default=2,
                        help="xBRZ output scale (default: 2)")
    parser.add_argument("--erode", type=int, default=1, help="alpha erosion passes at target scale (default: 1)")
    parser.add_argument("--style", choices=STYLE_CHOICES, default=STYLE_SOFT_FOCUS,
                        help="style pass after xBRZ (default: soft-focus; oil also available)")
    parser.add_argument("--oil-radius", type=int, default=7, help="Kuwahara radius when --style oil (default: 7; 0 disables)")
    args = parser.parse_args()

    if args.jobs < 1:
        parser.error("--jobs must be >= 1")
    if args.erode < 0:
        parser.error("--erode must be >= 0")
    if args.oil_radius < 0:
        parser.error("--oil-radius must be >= 0")

    src_dir = args.src.resolve()
    out_dir = args.out.resolve()
    if not src_dir.is_dir():
        parser.error(f"source directory not found: {src_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(src_dir.glob("*.png"))
    if not files:
        parser.error(f"no PNG frames found in {src_dir}")

    tasks = [(str(path), str(out_dir / path.name), args.erode, args.oil_radius, args.style, args.scale) for path in files]
    if args.jobs == 1:
        for task in tasks:
            process_file(task)
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            # the executor keeps results ordered; this is just progress
            for _ in pool.map(process_file, tasks, chunksize=16):
                pass

    print(f"processed {len(files)} frames -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
