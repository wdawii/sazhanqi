"""Build the cinematic-look proof-of-concept comparison boards and metrics.

Run after ``palette_grade.py`` exists and after ``cinematic_lab.py`` has been
run at least once (it produces the final frame + intermediate stages):

    python tools/cinematic_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assetforge import preview
from assetforge.formats.client import ClientCatalog
from assetforge.palette_grade import apply_palette_grade

OUT = ROOT / "docs" / "assets" / "cinematic"
BG = (17, 19, 21)
MUTED = (154, 156, 152)
TEXT = (236, 233, 224)
ACCENT = (240, 197, 110)
FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def font(size: int, bold: bool = False):
    for path in ((FONT_BOLD if bold else FONT_REG), FONT_REG):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def palette_only_frame() -> Image.Image:
    """Render the same map through the palette-grade-only pipeline (previous step)."""
    content = json.loads((ROOT / "assets-build" / "content.json").read_text(encoding="utf-8"))
    npcs = [{"e": n["x"], "s": n["y"], "graphic": n.get("graphic")}
            for n in content["npcs"] if n.get("floor") == 1002]
    cat = ClientCatalog("Palet_1.sap")
    try:
        apply_palette_grade(cat, "balanced")
        im = preview.render_world_frame(cat, 1002, 15, 15, vw=360, vh=240, zoom=2,
                                        player_anim=100021, player_dir=0, npcs=npcs)
        return im.convert("RGB")
    finally:
        cat.close()


def board(path, panels, title, subtitle, footer, width=720, height=480, gap=24, margin=24):
    """panels: [(caption, PIL image)] laid out horizontally with captions."""
    n = len(panels)
    W = margin * 2 + n * width + (n - 1) * gap
    H = 128 + 30 + height + 52
    c = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(c)
    d.text((margin, 22), title, font=font(33, True), fill=TEXT)
    d.text((W - margin, 37), subtitle, font=font(17), fill=MUTED, anchor="ra")
    for i, (cap, im) in enumerate(panels):
        x = margin + i * (width + gap)
        d.text((x, 88), cap, font=font(19, True), fill=ACCENT if i == n - 1 else TEXT)
        col = im.convert("RGB")
        if col.size != (width, height):
            # letterbox-cover the target aspect where needed
            col = col.resize((width, height), Image.LANCZOS) if i < n - 1 else col.resize((width, height), Image.LANCZOS)
        c.paste(col.resize((width, height), Image.LANCZOS), (x, 122))
    d.text((margin, H - 35), footer, font=font(16), fill=MUTED)
    c.save(path)


def stats(a_u8: np.ndarray) -> dict:
    a = a_u8.astype(np.float32) / 255.0
    l = a @ LUMA
    mx = a.max(-1); mn = a.min(-1)
    sat = np.where(mx > 1e-5, (mx - mn) / np.maximum(mx, 1e-6), 0)
    p = np.percentile(l, [5, 25, 50, 75, 95, 99])
    return {
        "mean_rgb": [round(float(v), 3) for v in a.mean((0, 1))],
        "luma_p5_p25_p50_p75_p95_p99": [round(float(v), 3) for v in p],
        "mean_saturation": round(float(sat.mean()), 3),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    orig = Image.open(OUT / "original-1002.png").convert("RGB")
    final = Image.open(OUT / "cinematic-1002.png").convert("RGB")
    pal = palette_only_frame()
    pal.save(OUT / "palette-only-1002.png")

    board(OUT / "compare-1002.png",
          [("① 原版渲染 · Palet_1", orig),
           ("② 上一轮：只换调色板（balanced）", pal),
           ("③ 本轮 CINE-1：局部光照 + 镜头 + 调色", final)],
          "从“换配色”到“重打光”：同一帧 StoneAge 室内画面的三级跳",
          "全流程非 AI · 无重绘 · 同一帧/同一玩家/同一 NPC · 720×480 → 2× 输出",
          "①→② 只换 256 项表：形不变，但曝光/光向/景深没变，所以观感提升有限；"
          "③ 才是参考图那种方向：先改“怎么被照亮”，再改镜头。")

    stages = [(cap, Image.open(OUT / f).convert("RGB")) for f, cap in [
        ("stage-0-input.png", "0 · 输入（原版渲染）"),
        ("stage-1-relight.png", "1 · 浮雕光照 + 暖/紫光场 + ACES + gamma"),
        ("stage-2-grade.png", "2 · 荧光 / 高光去饱和 + 分离色调 + 紫中间调"),
        ("stage-4-final.png", "3 · 泛光 + 暗角 + 清晰度 + 移轴景深 + 颗粒"),
    ]]
    board(OUT / "stages-1002.png", stages,
          "CINE-1 处理顺序：光 → 色彩 → 镜头",
          "屏幕空间、单帧原型 · 每一格都可复现",
          "光场（5 盏暖/紫 key/fill）→ ACES filmic → gamma 2.62 → 高光去饱和 → split-tone → 三尺度 bloom → vignette → clarity → tilt-shift DOF → grain。",
          width=600, height=400, gap=16, margin=20)

    # reference is user-supplied and has a different aspect ratio: fit it into 720x480 with letterbox
    ref = Image.open(OUT / "reference-target.png").convert("RGB")
    rw, rh = ref.size
    fit_w = 720; fit_h = int(round(rh * fit_w / rw))
    if fit_h > 480:
        fit_h = 480; fit_w = int(round(rw * fit_h / rh))
    refpad = Image.new("RGB", (720, 480), (0, 0, 0)); refpad.paste(ref.resize((fit_w, fit_h), Image.LANCZOS), ((720 - fit_w) // 2, (480 - fit_h) // 2))
    board(OUT / "reference-vs-result.png",
          [("目标参考（用户提供，1694×854，不同美术资产）", refpad),
           ("本轮 CINE-1 结果（同一旧素材，非重绘）", final.resize((720, 480), Image.LANCZOS))],
          "距离目标还有多远：目标参考 vs 本轮原型",
          "不是等质对比：参考是新一代 HD-2D 画面，我们只有 1999 年的 256 色旧贴图",
          "能对上的是“暗调 + 暖主光 + 紫冷补光 + 泛光/景深 + 暖肤色”的影调方向；对不上的是原生高分辨率、3D 场景/材质和真实灯光。",
          width=720, height=480, gap=24, margin=24)

    metrics = {
        "prototype": "CINE-1 (offline still, screen-space)",
        "source": "world_frame map 1002, camera (15,15), 360x240 viewport @zoom2 -> 720x480; final Lanczos 2x -> 1440x960",
        "not_runtime": True,
        "original": stats(np.asarray(orig)),
        "palette_only_balanced": stats(np.asarray(pal)),
        "cinematic_cine1": stats(np.asarray(final)),
        "reference_target_user_supplied": stats(np.asarray(ref)),
        "light_rig_is_hand_tuned_for_this_frame": True,
        "pipeline": [
            "luminance-gradient pseudo-relief (specular, k=18, amt=0.32)",
            "5-light screen-space rig: 2 warm keys, small warm practical, warm fill, violet fill; violet ambient",
            "ACES filmic + exposure 0.85",
            "display gamma 2.62 (crush mid-tones), vibrance 1.06, highlight desat 0.75",
            "split-tone: wine shadows, warm highlights, violet mid wash",
            "soft-knee bloom 0.50 / strength 0.95 (3 radii 3/9/22 px, warm tint)",
            "vignette 0.74, clarity 0.30, tilt-shift DOF sigma up to 4.5px, film grain 0.014",
            "Lanczos 2x (classical, no AI upscaler)",
        ],
        "honest_limits": [
            "not wired into the runtime; a per-frame GPU port is needed",
            "screen-space lights are hand-tuned to this one indoor frame; other maps blow out or lose focus without a per-map light table",
            "pixel grid is still visible: no non-AI upscaler was used here, and repainting/new 3D art is out of scope",
            "reference is a different, much higher-resolution production; only the tonal/lighting language was targeted",
        ],
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: metrics[k] for k in ("original", "palette_only_balanced", "cinematic_cine1", "reference_target_user_supplied")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
