import re

# ---------- server: UI art route ----------
p = r"D:\stoneage\tools\assetforge\webapp.py"
s = open(p, encoding="utf-8").read()
anchor = '            m = re.fullmatch(r"/api/play/audio/(bgm|se)/([A-Za-z0-9_.-]+\\.wav)", path)'
assert anchor in s
if "/api/play/uiart/" not in s:
    block = '''            m = re.fullmatch(r"/api/play/uiart/([A-Za-z0-9_.-]+\\.png)", path)
            if m:
                from pathlib import Path as _P
                fp = _P(__file__).resolve().parents[2] / "docs" / "assets" / "ui" / m.group(1)
                if fp.is_file():
                    self._send(fp.read_bytes(), "image/png")
                else:
                    self._not_found()
                return
''' + anchor
    s = s.replace(anchor, block, 1)
    open(p, "w", encoding="utf-8").write(s)

# ---------- page: HUD ----------
p = r"D:\stoneage\tools\assetforge\playpage.py"
s = open(p, encoding="utf-8").read()

css = r'''
/* ===== original 2.5 HUD (exported from the client adrn) ===== */
#topbar{display:none!important}
#hudLeftWidget{position:fixed;left:2px;top:2px;z-index:9;transform:scale(1.25);transform-origin:left top;line-height:0;pointer-events:none}
#hudLeftWidget img{display:block;image-rendering:pixelated;max-width:none}
#hudRightWidget{position:fixed;right:2px;top:2px;z-index:9;transform:scale(1.25);transform-origin:right top;line-height:0;pointer-events:none}
#hudRightWidget img{display:block;image-rendering:pixelated;max-width:none}
#statusLine{position:fixed;left:0;right:0;bottom:30px;z-index:14;display:flex;justify-content:center;align-items:center;height:22px;padding:0 10px;
  pointer-events:none;color:#fff;text-shadow:1px 1px 0 #000,-1px -1px 0 #000,1px -1px 0 #000,-1px 1px 0 #000;font:13px/1.2 "Microsoft YaHei","SimSun",sans-serif;letter-spacing:.02em}
#statusLine #hudState{font-weight:400;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#actionBar{position:fixed;left:0;right:0;top:auto;bottom:0;height:30px;transform:none;display:flex;justify-content:center;align-items:flex-end;gap:0;padding:0;
  background:#2a1a0a url('/api/play/uiart/bar.png?v=80') center/100% 100% no-repeat;z-index:15;image-rendering:pixelated}
#actionBar button.obtn{flex:0 0 115px;width:115px;height:30px;min-width:0;padding:0;margin:0;border:0;border-radius:0;box-shadow:none;background-color:transparent;
  background-position:center;background-repeat:no-repeat;background-size:100% 100%;image-rendering:pixelated;cursor:pointer;font-size:0;letter-spacing:0;color:transparent}
#mapBtn{background-image:url('/api/play/uiart/btn-0.png?v=80')}
#menuBtn{background-image:url('/api/play/uiart/btn-1.png?v=80')}
#petsBtn{background-image:url('/api/play/uiart/btn-2.png?v=80')}
#itemsBtn{background-image:url('/api/play/uiart/btn-3.png?v=80')}
#mailBtn{background-image:url('/api/play/uiart/btn-4.png?v=80')}
#albumBtn{background-image:url('/api/play/uiart/btn-5.png?v=80')}
#sysBtn{background-image:url('/api/play/uiart/btn-6.png?v=80')}
#mapBtn:hover,#mapBtn.on{background-image:url('/api/play/uiart/btn-0-on.png?v=80')!important}
#menuBtn:hover{background-image:url('/api/play/uiart/btn-1-on.png?v=80')!important}
#petsBtn:hover{background-image:url('/api/play/uiart/btn-2-on.png?v=80')!important}
#itemsBtn:hover{background-image:url('/api/play/uiart/btn-3-on.png?v=80')!important}
#mailBtn:hover{background-image:url('/api/play/uiart/btn-4-on.png?v=80')!important}
#albumBtn:hover{background-image:url('/api/play/uiart/btn-5-on.png?v=80')!important}
#sysBtn:hover{background-image:url('/api/play/uiart/btn-6-on.png?v=80')!important}
#minimap{top:96px!important}
#sysMenu{position:fixed;inset:0;display:none;align-items:center;justify-content:center;background:rgba(3,2,1,.62);z-index:55}
#sysMenu.on{display:flex}
#sysMenu .syscard{width:min(380px,92vw)}
#sysMenu .sysgrid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#sysMenu .sysgrid button{margin:0}
#sysMenu #zoomBox{display:flex;align-items:center;gap:5px;color:#d8c7a1;font-size:12px;padding:4px 2px}
#sysMenu #muteBtn{width:auto;height:auto;border-radius:3px}
#sysMenu #encTest{display:block}
#sysMenu #encTest[hidden]{display:none}
.inbattle #actionBar{display:none!important}
'''
s = s.replace("</style>", css + "\n</style>", 1)

# ---- replace topbar + actionBar markup ----
a = s.index('<div id="topbar">')
b = s.index('<div id="minimap">')
new_hud = '''<div id="hudLeftWidget"><img src="/api/play/uiart/widget-left.png?v=80" alt=""></div>
<div id="hudRightWidget"><img src="/api/play/uiart/widget-right.png?v=80" alt=""></div>
<div id="topbar" hidden><span id="hudMap"></span><span id="hudPos"></span></div>
<div id="statusLine"><span id="hudState">载入中…</span></div>
<div id="actionBar">
  <button class="obtn" id="mapBtn" title="地图 (M)"></button>
  <button class="obtn" id="menuBtn" title="状态"></button>
  <button class="obtn" id="petsBtn" title="宠物"></button>
  <button class="obtn" id="itemsBtn" title="道具"></button>
  <button class="obtn" id="mailBtn" title="邮件"></button>
  <button class="obtn" id="albumBtn" title="相簿"></button>
  <button class="obtn" id="sysBtn" title="系统"></button>
</div>
'''
s = s[:a] + new_hud + s[b:]

# ---- system menu ----
sysmenu = '''<div id="sysMenu">
  <div class="skcard syscard">
    <h3>系统 · 石器时代 2.5 v8.0</h3>
    <div class="sysgrid">
      <button id="saveBtn">保存</button>
      <button id="healBtn">治疗</button>
      <button id="travelBtn">旅行</button>
      <button id="goIsland">前往大岛</button>
      <button id="encTest" hidden>遇敌</button>
      <button id="muteBtn" title="声音开关">♪ 声音开关</button>
    </div>
    <span id="zoomBox">缩放 <button id="zoomOut">−</button><span id="zoomLabel">1.5×</span><button id="zoomIn">＋</button></span>
    <button id="sysClose" class="close">关闭</button>
  </div>
</div>
'''
s = s.replace('<div id="menu">', sysmenu + '<div id="menu">', 1)

# ---- listeners: map opens the big map window; system menu ----
s = s.replace("document.getElementById('mapBtn').addEventListener('click', () => toggleMinimap());",
              "document.getElementById('mapBtn').addEventListener('click', () => openBigMap());", 1)
anchor_js = "document.getElementById('travelBtn').addEventListener('click', () => openTowns());"
assert anchor_js in s
add_js = anchor_js + '''
document.getElementById('sysBtn').addEventListener('click', () => document.getElementById('sysMenu').classList.toggle('on'));
document.getElementById('sysClose').addEventListener('click', () => document.getElementById('sysMenu').classList.remove('on'));
for (const id of ['saveBtn','healBtn','travelBtn','goIsland','encTest']) {
  const el = document.getElementById(id);
  if (el) el.addEventListener('click', () => document.getElementById('sysMenu').classList.remove('on'));
}
document.getElementById('mailBtn').addEventListener('click', () => { document.getElementById('hudState').textContent = '邮件功能暂未开放'; setTimeout(updateHudState, 1400); });
document.getElementById('albumBtn').addEventListener('click', () => { document.getElementById('hudState').textContent = '相簿功能暂未开放'; setTimeout(updateHudState, 1400); });
'''
s = s.replace(anchor_js, add_js, 1)

# ---- status line: original-style info ----
old_state = "  document.getElementById('hudState').textContent =\n    S.npcs.length + ' 个 NPC · ' + S.warps.length + ' 个传送点 · ' + P.gold + ' G · 药草 ' + P.potions + ' · 武器 ' + (P.weapon || '无');"
assert old_state in s
new_state = "  document.getElementById('hudState').textContent =\n    '一般频道    ' + (S.mapName || '') + ' (' + (S.mapId || '') + ')  坐标 (' + ((S.player && S.player.e) || 0) + ', ' + ((S.player && S.player.s) || 0) + ')    Lv' + P.level + '  HP ' + P.hp + '/' + P.maxhp + '  MP ' + P.mp + '/' + P.maxmp + '  ' + P.gold + ' G';"
s = s.replace(old_state, new_state, 1)

s = s.replace('v7.9', 'v8.0')
open(p, "w", encoding="utf-8").write(s)
print('patched UI')
