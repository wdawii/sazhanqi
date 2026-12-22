"""HD-2D material pass prototype (procedural, keeps the original silhouette).

For a sprite sheet frame: 4x nearest upscale -> soft edge blend -> rim light /
contact shadow / bloom / colour grade, composited over an ambient vignette.
Output is a side-by-side "original | HD-2D" comparison.
"""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, "tools")
from assetforge.formats.client import ClientCatalog


def up(a: np.ndarray, k: int) -> np.ndarray:
    return np.repeat(np.repeat(a, k, axis=0), k, axis=1)


def blur_rgb(a: np.ndarray, r: float) -> np.ndarray:
    im = Image.fromarray(a.astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float32)


def blur_alpha(a: np.ndarray, r: float) -> np.ndarray:
    im = Image.fromarray(a.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float32)


def process(rgba: np.ndarray, k: int = 4) -> Image.Image:
    a = up(rgba, k).astype(np.float32)
    rgb, alpha = a[..., :3], a[..., 3] / 255.0
    h, w = alpha.shape
    # 1) soften material: blend blurred colour into pixels (keeps sharp alpha)
    soft = blur_rgb(rgb, k * 0.55)
    mat = rgb * 0.68 + soft * 0.32
    # 2) micro-contrast (unsharp)
    hi = mat - blur_rgb(mat, k * 0.9)
    mat = np.clip(mat + hi * 0.55, 0, 255)
    # 3) rim light from top-left: pixels whose up-left neighbour is transparent
    al = (alpha > 0.5).astype(np.float32)
    up_left = np.roll(np.roll(al, 1, axis=0), 1, axis=1)
    down_right = np.roll(np.roll(al, -1, axis=0), -1, axis=1)
    rim = np.clip(al - up_left, 0, 1)
    rim = rim * (0.35 + 0.65 * np.clip(mat.mean(axis=2) / 255.0, 0, 1))
    mat = mat + (255.0 - mat) * (rim[..., None] * 0.55)
    # 4) contact AO on bottom-right edges
    ao = np.clip(al - down_right, 0, 1)
    mat = mat * (1.0 - ao[..., None] * 0.22)
    # 5) bloom on bright highlights
    lum = mat.mean(axis=2)
    hot = mat * np.clip((lum - 175) / 80.0, 0, 1)[..., None]
    bloom = blur_rgb(hot, k * 1.6)
    mat = 255.0 - (255.0 - mat) * (255.0 - bloom * 0.55) / 255.0
    # 6) grade: gentle saturation + contrast
    gray = mat.mean(axis=2, keepdims=True)
    mat = np.clip(gray + (mat - gray) * 1.12, 0, 255)
    mat = np.clip((mat - 128) * 1.06 + 128, 0, 255)
    out = np.dstack([np.clip(mat, 0, 255), a[..., 3]]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def panel(im: Image.Image, label: str, bg: tuple[int, int, int], size: tuple[int, int]) -> Image.Image:
    W, H = size
    canvas = Image.new("RGB", (W, H), bg)
    # ambient vignette + bokeh for the HD-2D side
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W * 0.5, H * 0.55
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (max(W, H) * 0.75)
    g = np.clip(1.0 - d * 0.75, 0.35, 1.0)
    arr = np.zeros((H, W, 3), np.float32) + np.array(bg, np.float32)
    arr = arr * g[..., None] + np.array([40, 64, 60], np.float32) * (1 - g[..., None]) * 0.8
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    # soft ground shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.ellipse((W / 2 - im.width * 0.42, H * 0.80, W / 2 + im.width * 0.42, H * 0.80 + im.height * 0.10),
               fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), sh)
    canvas.alpha_composite(im, ((W - im.width) // 2, int(H * 0.80 - im.height)))
    d2 = ImageDraw.Draw(canvas)
    d2.text((14, 12), label, fill=(250, 236, 190))
    return canvas.convert("RGB")


def main() -> int:
    cat = ClientCatalog()
    W, H = 420, 470
    panels = []
    for name, sid in (("玩家 100021", 100021), ("巴朵兰恩 100373", 100373)):
        act = cat.sprite.find(sid, 0, 3)
        fid = act.frames[0]
        rgba = cat.rgba(fid)
        src = Image.fromarray(up(rgba, 4), "RGBA")
        hd = process(rgba, 4)
        # fit panels
        def fit(im: Image.Image) -> Image.Image:
            sc = min(1.0, (H * 0.70) / im.height, (W - 40) / im.width)
            return im.resize((int(im.width * sc), int(im.height * sc)), Image.NEAREST)
        panels.append(panel(fit(src), "原版 " + name, (26, 34, 32), (W, H)))
        panels.append(panel(fit(hd), "HD-2D 原型 " + name, (26, 34, 32), (W, H)))
    sheet = Image.new("RGB", (W * 2, H * 2), (16, 16, 16))
    for i, p in enumerate(panels):
        sheet.paste(p, ((i % 2) * W, (i // 2) * H))
    sheet.save(r"D:\stoneage\docs\assets\hd2d-prototype.png")
    print("saved docs/assets/hd2d-prototype.png", sheet.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
