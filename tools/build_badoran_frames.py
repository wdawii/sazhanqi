# -*- coding: utf-8 -*-
"""Render contact sheets + an offline HTML explorer for original pet 100373 巴朵兰恩."""
import json, html
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"D:\stoneage\docs\battle\pet-100373-badoran")
IMG = OUT / "images"
META = json.loads((OUT / "anim.json").read_text(encoding="utf-8"))

DIR_NAMES = {0: "南 S", 1: "西南 SW", 2: "西 W", 3: "西北 NW",
             4: "北 N", 5: "东北 NE", 6: "东 E", 7: "东南 SE"}
ACTIONS = [
    (0, "攻击", "Attack", "原版攻击动作；命中标记帧 7 / 9 / 14"),
    (1, "受伤", "Hit", "受击反应，单帧"),
    (2, "倒地", "Down", "倒地 / 死亡动作"),
    (3, "待机", "Idle", "待机动作，原版 66 帧 / 7500ms"),
    (4, "行走", "Walk", "行走 / 移动动作"),
    (9, "捕捉失败", "Capture fail", "原版捕捉失败显示 Fail! 后播放的懊恼动作"),
    (10, "防御", "Guard", "防御 / 戒备姿态，单帧"),
]
SCALE = 0.8
PAD = 8
CHUNK = 17

def font(size, bold=False):
    return ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", size)

def resize(im, w, h):
    return im.resize((max(1, w), max(1, h)), Image.Resampling.LANCZOS)

def text(draw, xy, s, fnt, fill):
    draw.text(xy, s, font=fnt, fill=fill)

summary = {}
pages = {}
for a, cn, en, note in ACTIONS:
    clips = {d: META[f"{a}_{d}"] for d in range(8)}
    n = len(clips[0]["frames"])
    assert all(len(clips[d]["frames"]) == n for d in range(8))
    fr = [f for d in range(8) for f in clips[d]["frames"]]
    ims = {f["image"]: Image.open(IMG / f"{f['image']}.png").convert("RGBA") for f in fr}
    minx = min(f["ox"] for f in fr); maxx = max(f["ox"] + ims[f["image"]].width for f in fr)
    miny = min(f["oy"] for f in fr); maxy = max(f["oy"] + ims[f["image"]].height for f in fr)
    spanw, spanh = maxx - minx, maxy - miny
    summary[str(a)] = {"action": a, "name": cn, "en": en, "note": note,
                       "frames": n, "time_ms": clips[0]["time"],
                       "hits": clips[0].get("hits", []),
                       "unique_images": len({f["image"] for f in fr}),
                       "dirs": 8}
    pages[str(a)] = []
    for start in range(0, n, CHUNK):
        end = min(n, start + CHUNK)
        cols = end - start
        cellw, cellh = int(spanw * SCALE) + PAD * 2, int(spanh * SCALE) + PAD * 2
        left = 120; top = 60
        W, H = max(left + cols * cellw + 18, 720), top + 8 * cellh + 16
        sheet = Image.new("RGBA", (W, H), (22, 27, 22, 255))
        dr = ImageDraw.Draw(sheet)
        title = f"巴朵兰恩 100373 · 动作 {a} {cn} ({en})"
        if n > CHUNK:
            title += f"  ·  帧 {start + 1}–{end} / {n}"
        else:
            title += f"  ·  {n} 帧 / {clips[0]['time']} ms"
        text(dr, (14, 8), title, font(24, True), (255, 224, 150, 255))
        text(dr, (14, 36), "8 方向（S→SW→W→NW→N→NE→E→SE） × 帧。每格左上角数字为该方向帧序号（1 起）。", font(13), (154, 164, 143, 255))
        for d in range(8):
            y0 = top + d * cellh
            dr.rectangle((0, y0, left - 1, y0 + cellh - 1), fill=(31, 38, 30, 255))
            text(dr, (8, y0 + cellh // 2 - 16), str(d), font(20, True), (255, 215, 130, 255))
            text(dr, (36, y0 + cellh // 2 - 14), DIR_NAMES[d], font(14), (213, 219, 192, 255))
            for j in range(cols):
                x0 = left + j * cellw
                dr.rectangle((x0, y0, x0 + cellw - 1, y0 + cellh - 1), fill=(29, 36, 28, 255) if (j + d) % 2 else (36, 43, 33, 255), outline=(54, 66, 51, 255))
                f = clips[d]["frames"][start + j]
                im = ims[f["image"]]
                tw, th = max(1, round(im.width * SCALE)), max(1, round(im.height * SCALE))
                im2 = resize(im, tw, th)
                px = x0 + PAD + round((f["ox"] - minx) * SCALE)
                py = y0 + PAD + round((f["oy"] - miny) * SCALE)
                if (px, py) >= (0, 0):
                    sheet.alpha_composite(im2, (px, py))
                text(dr, (x0 + 5, y0 + 3), str(start + j + 1), font(12), (139, 151, 126, 255))
        name = f"action-{a}-{en.lower().replace(' ', '-')}"
        if n > CHUNK:
            name += f"-{start // CHUNK + 1}"
        fn = name + ".png"
        sheet.convert("RGB").save(OUT / fn, optimize=False, compress_level=3)
        pages[str(a)].append({"file": fn, "from": start + 1, "to": end,
                              "w": W, "h": H})

# save summary json
(OUT / "summary.json").write_text(json.dumps({"anim": 100373, "name": "巴朵兰恩",
    "dirs": DIR_NAMES, "actions": summary, "pages": pages,
    "frame_entries": 904, "unique_frame_images": 208}, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------- lightweight offline HTML explorer ----------
anim_data = {}
for a, *_ in ACTIONS:
    anim_data[str(a)] = {}
    for d in range(8):
        j = META[f"{a}_{d}"]
        anim_data[str(a)][str(d)] = {"time": j["time"], "frames": j["frames"], "hits": j.get("hits", [])}

rows = []
for a, cn, en, note in ACTIONS:
    s = summary[str(a)]
    pg = pages[str(a)]
    links = " ".join(f'<a href="{p["file"]}" target="_blank">第{p["from"]}–{p["to"]}帧</a>' for p in pg)
    if len(pg) == 1:
        links = f'<a href="{pg[0]["file"]}" target="_blank">打开完整大图 ({pg[0]["w"]}×{pg[0]["h"]})</a>'
    imgs = "".join(f'<a href="{p["file"]}" target="_blank"><img src="{p["file"]}" alt="action {a} frames {p["from"]}-{p["to"]}"></a>' for p in pg)
    rows.append(f'''
<section id="a{a}">
  <h2><span class="ac">动作 {a}</span> {cn} <small>{en} · {s["frames"]} 帧 / {s["time_ms"]} ms · {s["unique_images"]} 张不重复图</small></h2>
  <p>{html.escape(note)}　<span class="links">{links}</span></p>
  {imgs}
</section>''')

html_doc = '''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>巴朵兰恩 100373 · 原版动作帧总览</title>
<style>
html{background:#151a14;color:#e7e1c6;font-family:"Microsoft YaHei","PingFang SC",sans-serif}
body{margin:0 auto;max-width:1900px;padding:16px 20px 60px}
h1{color:#ffde91;font-size:25px;margin:6px 0 4px;letter-spacing:.02em}
h1 small{color:#a7b39b;font-size:13px;font-weight:400}
.lead{color:#aab5a0;font-size:13px;line-height:1.7;margin:0 0 14px}
.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:#222b21;border:1px solid #3b4a39;border-radius:5px;padding:10px 14px;margin:12px 0 16px}
select,button{font:13px "Microsoft YaHei";background:#344232;color:#f2e6b8;border:1px solid #718166;border-radius:3px;padding:4px 9px}
canvas{background:#293326;border:1px solid #56654f;border-radius:3px;image-rendering:pixelated}
#preview{display:flex;gap:16px;align-items:center}
#pvInfo{font-size:12px;color:#a9b49d;line-height:1.7}
.stats{width:100%;border-collapse:collapse;margin:8px 0 20px;font-size:13px}
.stats th,.stats td{border:1px solid #3e4c3b;padding:4px 8px;text-align:left}
.stats th{background:#2d3a2b;color:#ffde91}
.stats a{color:#9fd2a0}
section{margin:26px 0 32px}
h2{font-size:20px;color:#ffde91;border-bottom:1px solid #455640;padding-bottom:6px;margin:0 0 6px}
h2 small{color:#a7b39b;font-size:12px;font-weight:400;margin-left:10px}
.ac{display:inline-block;background:#3b4d37;border:1px solid #6d8167;border-radius:3px;padding:1px 8px;color:#fff0bf}
section p{margin:4px 0 8px;color:#b9c3ad;font-size:12px}
.links a{color:#9fd2a0;margin-right:8px}
img{display:block;max-width:100%;height:auto;margin:6px 0 10px;border:1px solid #3b4a39;border-radius:2px}
.back{color:#9fd2a0;font-size:12px}
</style></head><body>
<h1>巴朵兰恩 · 原版动作帧总览 <small>anim 100373 · 8 方向 × 7 动作 · 904 条帧记录 · 208 张不重复原图</small></h1>
<p class="lead">直接来自《石器时代 2.5》客户端的原始 256 色帧（未重绘、未超分）。每张表按方向排 8 行，列是帧序号。下方还可实时预览动作。<br>
<strong>注意：动作 3「待机」共 66 帧，分成 4 张表显示。</strong></p>
<div class="bar" id="preview">
  <canvas id="cv" width="300" height="260"></canvas>
  <div>
    <div>
      <select id="act"></select>　<select id="dir"></select>　<button id="play">▶ 播放</button> <button id="stop">■ 停止</button>
    </div>
    <div id="pvInfo" style="margin-top:8px"></div>
  </div>
</div>
<table class="stats"><thead><tr><th>动作</th><th>名称</th><th>帧数</th><th>时长</th><th>命中帧</th><th>卡片</th></tr></thead><tbody>
__ROWS__
</tbody></table>
__SECTIONS__
<p class="back">数据：<code>anim.json</code> · 统计：<code>summary.json</code> · 图片：<code>images/*.png</code></p>
<script>
const A = __DATA__;
const NAMES = __NAMES__;
const DIRS = __DIRS__;
const cv = document.getElementById('cv'), cx = cv.getContext('2d');
document.fonts.ready.then(()=>{});
for (const k of Object.keys(A)) { const o=document.createElement('option'); o.value=k; o.textContent=k+' · '+NAMES[k].name; document.getElementById('act').appendChild(o); }
for (const k of Object.keys(DIRS)) { const o=document.createElement('option'); o.value=k; o.textContent=k+' · '+DIRS[k]; document.getElementById('dir').appendChild(o); }
let imgs=[], timer=null, idx=0, started=0, clip=null;
function load() {
  clearInterval(timer); timer=null; idx=0;
  const a=document.getElementById('act').value, d=document.getElementById('dir').value;
  clip=A[a][d]; imgs=clip.frames.map(f=>{const i=new Image(); i.src='images/'+f.image+'.png'; return i;});
  document.getElementById('pvInfo').innerHTML='动作 '+a+' '+NAMES[a].name+' · 方向 '+d+' '+DIRS[d]+'<br>'+clip.frames.length+' 帧 / '+clip.time+' ms'+(clip.hits.length?' · hit: '+clip.hits.join(', '):'');
  draw(0); started=performance.now();
}
function draw(k) {
  cx.clearRect(0,0,cv.width,cv.height);
  if(!clip||!clip.frames.length) return;
  const f=clip.frames[k%clip.frames.length], im=imgs[k%clip.frames.length];
  if(!im.complete||!im.naturalWidth) { im.onload=()=>draw(k); return; }
  cx.drawImage(im, Math.round(150+f.ox*1.25), Math.round(180+f.oy*1.25), Math.round(im.naturalWidth*1.25), Math.round(im.naturalHeight*1.25));
  cx.fillStyle='#aab5a0'; cx.font='12px Microsoft YaHei'; cx.fillText('frame '+(k%clip.frames.length+1)+' / '+clip.frames.length, 8, 256);
  cx.fillStyle='#e7d79a'; cx.fillText('● anchor', 145, 197);
}
function tick(now) {
  if(!timer) return;
  const k=Math.floor((now-started)/clip.time*clip.frames.length)%clip.frames.length;
  draw(k); requestAnimationFrame(tick);
}
document.getElementById('act').onchange=load; document.getElementById('dir').onchange=load;
document.getElementById('play').onclick=()=>{ if(timer) clearInterval(timer); started=performance.now()- (idx||0)*clip.time/clip.frames.length; timer=1; requestAnimationFrame(tick); };
document.getElementById('stop').onclick=()=>{timer=null; draw(0);};
load();
</script>
</body></html>'''

stats_rows = []
for a, cn, en, note in ACTIONS:
    s = summary[str(a)]
    pg = pages[str(a)]
    links = "".join(f'<a href="{p["file"]}" target="_blank">{p["from"]}–{p["to"]}</a> ' for p in pg)
    stats_rows.append(f'<tr><td>{a}</td><td>{cn} <small>{en}</small></td><td>{s["frames"]}</td><td>{s["time_ms"]} ms</td><td>{", ".join(map(str,s["hits"])) or "—"}</td><td>{links}</td></tr>')

html_doc = html_doc.replace("__ROWS__", "".join(stats_rows)).replace("__SECTIONS__", "\n".join(rows))
html_doc = html_doc.replace("__DATA__", json.dumps(anim_data, ensure_ascii=False, separators=(",", ":")))
html_doc = html_doc.replace("__NAMES__", json.dumps({k: {"name": v[1]} for k, v in zip([str(a[0]) for a in ACTIONS], ACTIONS)}, ensure_ascii=False))
html_doc = html_doc.replace("__DIRS__", json.dumps({str(k): v for k, v in DIR_NAMES.items()}, ensure_ascii=False))
(OUT / "index.html").write_text(html_doc, encoding="utf-8")

print("sheets:", sum(len(v) for v in pages.values()), "html:", OUT / "index.html")
for a in [0,1,2,3,4,9,10]:
    print(a, summary[str(a)]["frames"], "pages", [p["file"] for p in pages[str(a)]])
