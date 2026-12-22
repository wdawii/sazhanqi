"""HD-2D repaint request for Volcengine Ark (Seedream) image models.

    set ARK_API_KEY=...            (or pass --api-key)
    set ARK_IMAGE_MODEL=doubao-seedream-4-0-...   (copy the model id from the Ark console)

    python tools/hd2d_gen.py --anim 100021 --dir 0 --action 3 --frame 0 --size 1024x1024

It loads one original sprite frame, upscales it (nearest) so the edit model has
enough pixels, sends it with a shape-preserving HD-2D prompt, saves the returned
image and a side-by-side comparison. Nothing is sent unless the key is set.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assetforge.formats.client import ClientCatalog

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = "https://ark.cn-beijing.volces.com/api/v3"

PROMPT = (
    "将这张经典复古等距 RPG 像素精灵重绘为 HD-2D 风格：保持原角色/宠物的轮廓、姿势、比例、"
    "配色和构图完全不变，只提升材质细节——布料褶皱与柔和明暗过渡、头发分层与高光、皮肤自然过渡、"
    "金属与毛发质感、轻微边缘光；不要改变造型，不要添加新配件，不要加文字，不要加场景背景，"
    "纯色背景，单一角色居中，高分辨率游戏精灵美术。"
)


def make_source(anim: int, direction: int, action: int, frame: int, scale: int):
    cat = ClientCatalog()
    act = cat.sprite.find(anim, direction, action)
    if act is None or frame >= len(act.frames):
        raise SystemExit("找不到该动画帧")
    rgba = cat.rgba(act.frames[frame])
    rec = cat.adrn[act.frames[frame]]
    im = Image.fromarray(rgba, "RGBA")
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    # pad to at least 256 px on the short side; neutral light background for edit models
    w, h = im.size
    side = max(w, h, 320) + 64
    canvas = Image.new("RGB", (side, side), (235, 235, 230))
    canvas.paste(im, ((side - w) // 2, (side - h) // 2), im)
    cat.close()
    return canvas, rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anim", type=int, default=100021)
    ap.add_argument("--dir", type=int, default=0)
    ap.add_argument("--action", type=int, default=3)
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--scale", type=int, default=4, help="source upscale before sending")
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--model", default=os.environ.get("ARK_IMAGE_MODEL", ""))
    ap.add_argument("--api-key", default=os.environ.get("ARK_API_KEY", ""))
    ap.add_argument("--base", default=os.environ.get("ARK_BASE_URL", DEFAULT_BASE))
    ap.add_argument("--prompt", default=PROMPT)
    ap.add_argument("--out", default=str(ROOT / "research" / "hd2d"))
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--extra", default="{}", help="extra JSON fields merged into the request body")
    args = ap.parse_args()
    if not args.api_key:
        raise SystemExit("缺少 API Key：设置环境变量 ARK_API_KEY，或传 --api-key")
    if not args.model:
        raise SystemExit("缺少模型 ID：设置 ARK_IMAGE_MODEL 或传 --model（火山方舟控制台的模型 ID / 接入点 ID）")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    src, rec = make_source(args.anim, args.dir, args.action, args.frame, args.scale)
    stem = f"{args.anim}_{args.dir}_{args.action}_{args.frame}"
    src_path = out / f"{stem}_src.png"
    src.save(src_path)
    buf = io.BytesIO(); src.save(buf, "PNG")
    data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

    body = {
        "model": args.model,
        "prompt": args.prompt,
        "image": data_url,
        "size": args.size,
        "response_format": "b64_json",
        "watermark": False,
        "sequential_image_generation": "disabled",
    }
    if args.seed is not None:
        body["seed"] = args.seed
    try:
        body.update(json.loads(args.extra))
    except json.JSONDecodeError:
        raise SystemExit("--extra 不是合法 JSON")

    req = urllib.request.Request(
        args.base.rstrip("/") + "/images/generations",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + args.api_key},
        method="POST",
    )
    for attempt in range(3):
        req = urllib.request.Request(
            args.base.rstrip("/") + "/images/generations",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + args.api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                resp = json.loads(r.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            if e.code == 400 and "sequential_image_generation" in msg and "sequential_image_generation" in body:
                body.pop("sequential_image_generation", None)
                continue
            raise SystemExit(f"API 错误 {e.code}: {msg[:2000]}")
    else:
        raise SystemExit("API 重试失败")

    item = (resp.get("data") or [{}])[0]
    if item.get("b64_json"):
        png = base64.b64decode(item["b64_json"])
        dst = out / f"{stem}_hd2d.png"
        dst.write_bytes(png)
    elif item.get("url"):
        with urllib.request.urlopen(item["url"], timeout=120) as r:
            png = r.read()
        dst = out / f"{stem}_hd2d.png"
        dst.write_bytes(png)
    else:
        raise SystemExit("响应里没有图片：" + json.dumps(resp, ensure_ascii=False)[:1000])

    # side-by-side comparison
    result = Image.open(io.BytesIO(png)).convert("RGB")
    result.thumbnail((520, 520))
    src_small = src.copy(); src_small.thumbnail((520, 520))
    cmp = Image.new("RGB", (src_small.width + result.width + 12, max(src_small.height, result.height)), (24, 24, 24))
    cmp.paste(src_small, (0, 0)); cmp.paste(result, (src_small.width + 12, 0))
    cmp.save(out / f"{stem}_compare.png")
    print("saved", dst, "| compare", out / f"{stem}_compare.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
