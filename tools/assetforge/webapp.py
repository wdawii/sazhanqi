"""Local asset & data browser (stdlib HTTP server, no build step)."""
from __future__ import annotations

import io
import json
import os
import re
import threading
from collections import deque
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from PIL import Image

from . import config
from .game_content import GameContent
from .formats.client import ClientCatalog, load_map, load_sab, map_ids
from .families import family_public
from .playpage import PLAY_HTML
from .render import (
    render_action_strip,
    render_anim_strip,
    render_map_region,
    render_map_thumbnail,
    render_sab_background,
)
from .server.tables import (NpcSpawn, decode_text, load_server_data, _craft_tier,
                            is_spirit_equipment, is_hidden_spirit_equipment)
from .unit_styles import styled_unit_exists, styled_unit_png

INDEX_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>石器时代 2.5 · 资产浏览器</title>
<style>
:root{
  --bg:#12100c; --panel:#1d1913; --panel2:#262019; --line:#3a2f21;
  --ink:#efe3c8; --dim:#b9a888; --gold:#e7b856; --leaf:#8fbf6a; --red:#d3745c;
}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 50% -10%,#241d13,#12100c 60%);color:var(--ink);
  font:14px/1.5 "Microsoft YaHei","PingFang SC",system-ui,sans-serif}
header{display:flex;align-items:baseline;gap:14px;padding:18px 22px 12px;border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0;letter-spacing:.06em;color:var(--gold)}
.sub{color:var(--dim);font-size:12px}
.stats{display:flex;gap:8px;flex-wrap:wrap;padding:10px 22px}
.chip{background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:12px;color:var(--dim)}
.chip b{color:var(--ink)}
nav{display:flex;gap:4px;padding:0 18px;border-bottom:1px solid var(--line);flex-wrap:wrap}
nav button{background:none;border:0;color:var(--dim);padding:10px 14px;cursor:pointer;font-size:14px;border-bottom:2px solid transparent}
nav button.on{color:var(--gold);border-bottom-color:var(--gold)}
main{padding:16px 22px 40px}
.view{display:none}.view.on{display:block}
.row{display:flex;gap:16px;align-items:flex-start}
.col{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px}
.list{width:300px;max-height:calc(100vh - 240px);overflow:auto}
.list .item{padding:7px 9px;border-radius:7px;cursor:pointer;display:flex;justify-content:space-between;gap:8px}
.list .item:hover{background:var(--panel2)}
.list .item.on{background:#33281a;outline:1px solid #5a4527}
.list .item small{color:var(--dim)}
input[type=search],input[type=number],select{background:#0f0d0a;border:1px solid var(--line);color:var(--ink);
  border-radius:7px;padding:7px 10px;font:inherit;outline:none}
input:focus,select:focus{border-color:var(--gold)}
button.act{background:#2b2318;border:1px solid var(--line);color:var(--ink);border-radius:7px;padding:6px 11px;cursor:pointer}
button.act:hover{border-color:var(--gold);color:var(--gold)}
.stage{flex:1;min-width:0}
.screen{background:
   linear-gradient(45deg,#191510 25%,transparent 25%,transparent 75%,#191510 75%),
   linear-gradient(45deg,#191510 25%,#14110d 25%,#14110d 75%,#191510 75%);
  background-size:22px 22px;background-position:0 0,11px 11px;
  border:1px solid var(--line);border-radius:10px;min-height:360px;display:grid;place-items:center;overflow:hidden}
.screen img{max-width:100%;max-height:70vh;image-rendering:pixelated;display:block}
.meta{margin-top:8px;color:var(--dim);font-size:12px;line-height:1.7}
.meta b{color:var(--ink)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:8px;cursor:pointer}
.card:hover{border-color:var(--gold)}
.card .nm{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .no{color:var(--dim);font-size:11px}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #2a2319}
th{color:var(--dim);font-weight:600}
.bar{display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap}
.gap{background:#2a1c16;border:1px solid #5a3126;color:#f0b39f;border-radius:7px;padding:7px 10px;margin:6px 0;font-size:12.5px}
.ok{color:var(--leaf)}
.hint{color:var(--dim);font-size:12px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:4px 0 10px}
</style>
</head>
<body>
<header>
  <h1>石器时代 2.5 · 资产浏览器</h1>
  <span class="sub">assetforge 0.1 · 原始 256 色素材与服务端数据表</span>
  <span style="flex:1"></span>
  <a href="/play" style="color:var(--gold);text-decoration:none;border:1px solid var(--line);
     border-radius:8px;padding:5px 11px">进入游戏 Demo →</a>
</header>
<div class="stats" id="stats"></div>
<nav>
  <button data-v="overview" class="on">概览</button>
  <button data-v="map">地图</button>
  <button data-v="monster">怪物</button>
  <button data-v="anim">动画</button>
  <button data-v="item">道具</button>
  <button data-v="npc">NPC</button>
</nav>
<main>
  <section class="view on" id="v-overview">
    <div class="col" id="ovBody">加载中…</div>
  </section>

  <section class="view" id="v-map">
    <div class="row">
      <div class="col list">
        <div class="bar"><input type="search" id="mapSearch" placeholder="地图号 / 关键字" style="flex:1"></div>
        <div id="mapList"></div>
        <div class="bar" style="justify-content:center;margin-top:8px"><button class="act" id="mapMore">加载更多</button></div>
      </div>
      <div class="stage">
        <div class="bar">
          <span class="hint">拖动平移 · 滚轮缩放</span>
          <span style="flex:1"></span>
          <button class="act" id="mapReset">回到中心</button>
          <select id="mapZoom"><option value="1">1×</option><option value="2" selected>2×</option></select>
        </div>
        <div class="screen" id="mapScreen"><span class="hint">从左侧选择一张地图</span></div>
        <div class="meta" id="mapMeta"></div>
      </div>
    </div>
  </section>

  <section class="view" id="v-monster">
    <div class="row">
      <div class="col list">
        <div class="bar"><input type="search" id="monSearch" placeholder="名字 / 编号" style="flex:1"></div>
        <div id="monList"></div>
        <div class="bar" style="justify-content:center;margin-top:8px"><button class="act" id="monMore">加载更多</button></div>
      </div>
      <div class="stage">
        <div class="bar">
          <select id="monDir"></select>
          <select id="monAct"></select>
          <span class="hint" id="monHint"></span>
        </div>
        <div class="screen" id="monScreen"><span class="hint">从左侧选择一只怪物</span></div>
        <div class="meta" id="monMeta"></div>
      </div>
    </div>
  </section>

  <section class="view" id="v-anim">
    <div class="col">
      <div class="bar">
        <input type="number" id="animId" value="100000" min="100000" max="130200" style="width:130px">
        <select id="animDir"></select>
        <select id="animAct"></select>
        <button class="act" id="animGo">预览</button>
        <span class="hint" id="animHint"></span>
      </div>
      <div class="screen" id="animScreen"></div>
      <div class="meta" id="animMeta"></div>
    </div>
  </section>

  <section class="view" id="v-item">
    <div class="col">
      <div class="bar"><input type="search" id="itemSearch" placeholder="道具名 / 编号" style="flex:1;max-width:420px"></div>
      <div id="itemTable"></div>
      <div class="bar" style="justify-content:center;margin-top:10px"><button class="act" id="itemMore">加载更多</button></div>
      <div class="hint" style="margin-top:8px">图标字段尚未与图片表校准，P0 阶段先展示数值。</div>
    </div>
  </section>

  <section class="view" id="v-npc">
    <div class="col">
      <div class="bar"><input type="search" id="npcSearch" placeholder="NPC 名 / 地图号" style="flex:1;max-width:420px"></div>
      <div id="npcTable"></div>
    </div>
  </section>
</main>
<script>
const $ = s => document.querySelector(s);
const state = {map:null, mon:null, anim:null};
const API = (p,q={}) => fetch(p + (Object.keys(q).length?'?'+new URLSearchParams(q):'')).then(r=>{
  if(!r.ok) throw new Error(r.status+' '+r.statusText); return r.json();
});
function esc(s){return String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}

async function loadSummary(){
  const s = await API('/api/summary');
  const c = s.client, d = s.server;
  $('#stats').innerHTML = [
    ['图片', c.images], ['动画', c.animations], ['地图', c.maps],
    ['怪物', d.monsters], ['道具', d.items], ['技能', d.skills],
    ['NPC', d.npcs], ['遇敌区域', d.encounters]
  ].map(([k,v])=>`<span class="chip">${k} <b>${Number(v).toLocaleString()}</b></span>`).join('');
  const gaps = s.gaps || [];
  $('#ovBody').innerHTML = `
    <div class="hint" style="margin-bottom:10px">生成于 ${esc(s.generated_at||'刚刚')} · 调色板 ${esc(s.palette)}</div>
    <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(220px,1fr))">
      ${card('客户端图片', c.images.toLocaleString(), `动画帧唯一 ${c.unique_frames.toLocaleString()} / 动作 ${c.actions.toLocaleString()}`)}
      ${card('地图', c.maps.toLocaleString(), `地块种类 ${c.tiles.toLocaleString()} / 未解析 ${c.unresolved_tiles}`)}
      ${card('怪物', d.monsters.toLocaleString(), `有动画 ${d.monsters_with_anim.toLocaleString()}`)}
      ${card('道具', d.items.toLocaleString(), '名称/数值已导入')}
      ${card('技能', d.skills.toLocaleString(), 'MAGIC_* 行为已保留')}
      ${card('NPC', d.npcs.toLocaleString(), '地图/坐标/外观已解析')}
    </div>
    <h3 style="color:var(--gold);font-size:14px;margin:18px 0 6px">缺口</h3>
    ${gaps.length?gaps.map(g=>`<div class="gap">${esc(g)}</div>`).join(''):'<div class="ok">无</div>'}
    <p class="hint" style="margin-top:14px">这是 P0 的资产/数据校验界面：所有图片均由 real_15.bin 实时解码，地图由 DAT 两层实时合成。</p>`;
}
function card(t,a,b){return `<div class="col" style="background:var(--panel2)"><div class="hint">${t}</div>
  <div style="font-size:22px;color:var(--gold);font-weight:700">${a}</div><div class="hint">${b}</div></div>`;}

/* ---------- map ---------- */
let mapOffset=0, mapQuery='', mapTotal=0;
async function loadMaps(reset){
  if(reset){mapOffset=0; $('#mapList').innerHTML='';}
  const r = await API('/api/maps',{q:mapQuery, offset:mapOffset, size:40});
  mapTotal=r.total;
  $('#mapList').insertAdjacentHTML('beforeend', r.items.map(m=>
    `<div class="item" data-id="${m.id}"><span>#${m.id}</span><small>${m.width}×${m.height}</small></div>`).join(''));
  mapOffset += r.items.length;
  $('#mapMore').style.display = mapOffset>=mapTotal?'none':'';
}
$('#mapSearch').oninput = e => {mapQuery=e.target.value.trim(); loadMaps(true);};
$('#mapMore').onclick = ()=>loadMaps(false);
$('#mapList').onclick = e => {
  const it=e.target.closest('.item'); if(!it) return;
  document.querySelectorAll('#mapList .item').forEach(x=>x.classList.remove('on'));
  it.classList.add('on'); openMap(+it.dataset.id);
};
async function openMap(id){
  state.map={id, cx:0, cy:0};
  const info = await API('/api/map/'+id+'/info');
  state.map.cx = Math.max(0, Math.floor((info.width-32)/2));
  state.map.cy = Math.max(0, Math.floor((info.height-28)/2));
  $('#mapMeta').innerHTML = `<b>#${id}</b> · ${info.width}×${info.height} · NPC ${info.npcs} · 传送 ${info.warps}` +
    (info.npc_names.length?`<br>NPC：${info.npc_names.map(esc).join('、')}`:'');
  drawMap();
}
function drawMap(){
  if(!state.map) return;
  const z = +$('#mapZoom').value;
  const w=32, h=24;
  const url = `/api/map/${state.map.id}/region.png?cx=${state.map.cx}&cy=${state.map.cy}&w=${w}&h=${h}&z=1`;
  const img = new Image();
  img.onload = ()=>{ $('#mapScreen').innerHTML=''; $('#mapScreen').appendChild(img); };
  img.style.transform = `scale(${z})`;
  img.style.transformOrigin = 'center';
  img.style.imageRendering = 'pixelated';
  img.src = url;
}
$('#mapZoom').onchange = drawMap;
$('#mapReset').onclick = ()=>{ if(state.map) openMap(state.map.id); };
let drag=null;
$('#mapScreen').addEventListener('mousedown', e=>{ if(!state.map) return; drag={x:e.clientX,y:e.clientY,cx:state.map.cx,cy:state.map.cy}; });
window.addEventListener('mouseup', ()=>drag=null);
window.addEventListener('mousemove', e=>{
  if(!drag||!state.map) return;
  const dx=e.clientX-drag.x, dy=e.clientY-drag.y;
  const z=+$('#mapZoom').value;
  state.map.cx = drag.cx - Math.round((dx/z/64) + (dy/z/48));
  state.map.cy = drag.cy + Math.round((dy/z/48) - (dx/z/64));
  clearTimeout(drag.t); drag.t=setTimeout(drawMap, 80);
});
$('#mapScreen').addEventListener('wheel', e=>{ e.preventDefault();
  const sel=$('#mapZoom'); sel.value = e.deltaY>0 ? '1':'2'; drawMap(); }, {passive:false});

/* ---------- monsters ---------- */
let monOffset=0, monQuery='', monTotal=0, monCache=[];
async function loadMons(reset){
  if(reset){monOffset=0; monCache=[]; $('#monList').innerHTML='';}
  const r=await API('/api/monsters',{q:monQuery, offset:monOffset, size:48});
  monTotal=r.total; monCache.push(...r.items);
  $('#monList').insertAdjacentHTML('beforeend', r.items.map(m=>
    `<div class="item" data-id="${m.id}"><span>${esc(m.name)}</span><small>Lv${m.level}</small></div>`).join(''));
  monOffset+=r.items.length;
  $('#monMore').style.display = monOffset>=monTotal?'none':'';
}
$('#monSearch').oninput=e=>{monQuery=e.target.value.trim(); loadMons(true);};
$('#monMore').onclick=()=>loadMons(false);
$('#monList').onclick=e=>{
  const it=e.target.closest('.item'); if(!it) return;
  document.querySelectorAll('#monList .item').forEach(x=>x.classList.remove('on'));
  it.classList.add('on'); openMon(+it.dataset.id);
};
async function openMon(id){
  const m = await API('/api/monster/'+id);
  state.mon=m;
  if(!m.anim){
    $('#monScreen').innerHTML='<span class="hint">该条目没有可用的动画</span>';
    $('#monMeta').innerHTML=`<b>${esc(m.name)}</b> #{m.id} · Lv${m.level} · 动画 —`;
    return;
  }
  const acts = await API('/api/anim/'+m.anim+'/actions');
  fillSelect($('#monDir'), acts.dirs, d=>'方向 '+d);
  fillSelect($('#monAct'), acts.actions, a=>actionName(a));
  const fam = m.family;
  const famTraits = fam ? (fam.traits || []).map(t => (t && t.name) || t).join('、') : '';
  const famLine = fam ? `<br>族：${esc(fam.name)} · 初始 血${fam.initial.hp}/攻${fam.initial.attack}/防${fam.initial.defence}/敏${fam.initial.agility} · 每级成长 血+${fam.growth.hp}/攻+${fam.growth.attack}/防+${fam.growth.defence}/敏+${fam.growth.agility}（攻防敏合计+${fam.growth_total}） · 特性 ${esc(famTraits || '—')} · 天赋 ${fam.talent ? esc(fam.talent.name || '待设定') : '待设定'}` : '';
  $('#monMeta').innerHTML = `<b>${esc(m.name)}</b> #${m.id} · Lv${m.level} · 成长 ${m.growth} · 动画 ${m.anim??'—'}
    <br>HP ${m.hp} / 攻 ${m.attack} / 防 ${m.defence} / 敏 ${m.agility} · 掉落 ${m.drops.map(esc).join('、')||'—'}` + famLine;
  drawMon();
}
function actionName(a){
  return ({0:'走/待机',1:'攻击',2:'防御?',3:'受伤',4:'死亡?',5:'魔法',6:'特殊',7:'坐下',8:'挥手',9:'跑',10:'动作10'})[a] ?? ('动作 '+a);
}
function fillSelect(sel, values, label){
  sel.innerHTML = values.map(v=>`<option value="${v}">${label(v)}</option>`).join('');
}
function drawMon(){
  if(!state.mon || !state.mon.anim) return;
  const d=+$('#monDir').value, a=+$('#monAct').value;
  const img=new Image();
  img.onload=()=>{ $('#monScreen').innerHTML=''; $('#monScreen').appendChild(img); };
  img.src=`/api/anim/${state.mon.anim}/strip.png?dir=${d}&action=${a}&z=2`;
}
$('#monDir').onchange=drawMon; $('#monAct').onchange=drawMon;

/* ---------- anim ---------- */
async function openAnim(){
  const id=+$('#animId').value;
  try{
    const meta=await API('/api/anim/'+id+'/actions');
    state.anim=id;
    fillSelect($('#animDir'), meta.dirs, d=>'方向 '+d);
    fillSelect($('#animAct'), meta.actions, a=>actionName(a));
    $('#animHint').textContent=`${meta.actions.length} 个动作`;
    $('#animMeta').innerHTML=`动画 <b>${id}</b> · 动作 ${meta.actions.length} · 帧合计 ${meta.frames}`;
    drawAnim();
  }catch(e){ $('#animHint').textContent='没有这个动画'; }
}
function drawAnim(){
  if(!state.anim) return;
  const d=+$('#animDir').value, a=+$('#animAct').value;
  const img=new Image();
  img.onload=()=>{ $('#animScreen').innerHTML=''; $('#animScreen').appendChild(img); };
  img.src=`/api/anim/${state.anim}/strip.png?dir=${d}&action=${a}&z=2`;
}
$('#animGo').onclick=openAnim; $('#animDir').onchange=drawAnim; $('#animAct').onchange=drawAnim;

/* ---------- items ---------- */
let itemOffset=0,itemQuery='',itemTotal=0,itemRows=[];
async function loadItems(reset){
  if(reset){itemOffset=0;itemRows=[];}
  const r=await API('/api/items',{q:itemQuery,offset:itemOffset,size:60});
  itemTotal=r.total; itemRows.push(...r.items); itemOffset+=r.items.length;
  $('#itemTable').innerHTML=`<table><thead><tr><th>#</th><th>名称</th><th>价格</th><th>攻</th><th>防</th><th>敏</th></tr></thead><tbody>
    ${itemRows.map(i=>`<tr><td>${i.id}</td><td>${esc(i.name)}</td><td>${i.price}</td>
      <td>${i.attack}</td><td>${i.defence}</td><td>${i.agility}</td></tr>`).join('')}
  </tbody></table>`;
  $('#itemMore').style.display=itemOffset>=itemTotal?'none':'';
}
$('#itemSearch').oninput=e=>{itemQuery=e.target.value.trim(); loadItems(true);};
$('#itemMore').onclick=()=>loadItems(false);

/* ---------- npc ---------- */
let npcQuery='';
async function loadNpcs(){
  const r=await API('/api/npcs',{q:npcQuery,size:300});
  $('#npcTable').innerHTML=`<table><thead><tr><th>地图</th><th>坐标</th><th>名称</th><th>外观</th><th>脚本</th></tr></thead><tbody>
    ${r.items.map(n=>`<tr><td>#${n.floor}</td><td>${n.x},${n.y}</td><td>${esc(n.name)}</td><td>${n.graphic??'—'}</td><td class="hint">${esc(n.source)}</td></tr>`).join('')}
  </tbody></table><div class="hint" style="margin-top:6px">共 ${r.total} 条</div>`;
}
$('#npcSearch').oninput=e=>{npcQuery=e.target.value.trim(); loadNpcs();};

/* ---------- nav ---------- */
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('nav button').forEach(x=>x.classList.remove('on'));
  document.querySelectorAll('.view').forEach(x=>x.classList.remove('on'));
  b.classList.add('on'); $('#v-'+b.dataset.v).classList.add('on');
  if(b.dataset.v==='map' && !$('#mapList').children.length) loadMaps(true);
  if(b.dataset.v==='monster' && !$('#monList').children.length) loadMons(true);
  if(b.dataset.v==='item' && !$('#itemTable').children.length) loadItems(true);
  if(b.dataset.v==='npc' && !$('#npcTable').children.length) loadNpcs();
  if(b.dataset.v==='anim') openAnim();
});

loadSummary().catch(e=>$('#ovBody').textContent='加载失败：'+e.message);
loadMaps(true);
</script>
</body>
</html>
"""


class BrowserApp:
    def __init__(self, palette: str = "Palet_1.sap"):
        self.cat = ClientCatalog(palette)
        self.data = load_server_data()
        self.game = GameContent(config.GAME_CONTENT_DB)
        self._game_monster_ids = self.game.game_monster_ids()
        self._game_item_ids = self.game.game_item_ids()
        self._magic_by_id = {sk.magic_id: sk for sk in self.data.skills.values() if sk.magic_id >= 0}
        self.map_ids = map_ids(config.MAP_DIR)
        self.valid_maps = self._scan_valid_maps()
        self.map_set = set(self.valid_maps)
        self._lock = threading.Lock()
        self._png: dict[str, bytes] = {}
        self._maps: dict[int, object] = {}
        self._play_blocks: dict[int, list[int]] = {}
        self._atlases: dict[int, dict] = {}
        self._frames = sum(len(a.frames) for anim in self.cat.sprite.anims.values() for a in anim)
        self._actions = sum(len(anim) for anim in self.cat.sprite.anims.values())
        self._unique_frames = len({
            fid for anim in self.cat.sprite.anims.values() for a in anim for fid in a.frames
        })
        self._install_weapon_merchant()
        self._world_atlas = self._load_world_atlas()
        self._wild_by_map = {int(m["id"]): m for m in self._world_atlas.get("maps", [])}

    def close(self) -> None:
        """Close the image archive and game-content connections."""
        try:
            self.cat.close()
        finally:
            self.game.close()

    def _load_world_atlas(self) -> dict:
        """Read the world labels, replacing wild lists with game-content DB rows."""
        path = config.BUILD_ROOT / "world-atlas.json"
        try:
            atlas = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"summary": {}, "regions": [], "maps": []}
        wild_map_ids = set()
        for m in atlas.get("maps", []):
            mid = int(m["id"])
            wild = self.game.map_wild_monsters(mid)
            m["wild"] = wild
            m["has_encounters"] = self.game.map_has_encounter(mid)
            if wild:
                wild_map_ids.add(mid)
        summary = atlas.get("summary")
        if isinstance(summary, dict):
            summary["wild_species"] = len(self.game.wild_species_ids())
            summary["wild_maps"] = len(wild_map_ids)
        return atlas

    def _install_weapon_merchant(self) -> None:
        """Place a weapon merchant near the existing starting-town shop."""
        map_id = 1000
        marker = "npcgen_weaponshop"
        if map_id not in self.map_set:
            return
        if any(n.floor == map_id and n.enemy_file == marker for n in self.data.npcs):
            return
        data = self.map_data(map_id)
        if data is None:
            return
        npc_cells = {(n.x, n.y) for n in self.data.npcs if n.floor == map_id}
        warp_cells = set()
        for w in self.data.warps:
            if w.src_map == map_id:
                warp_cells.add((w.src_x, w.src_y))
            if w.dst_map == map_id:
                warp_cells.add((w.dst_x, w.dst_y))
        spawn = self._play_spawn(map_id, data, npc_cells)
        start = (spawn["e"], spawn["s"])
        shop_cells = [
            (n.x, n.y) for n in self.data.npcs
            if n.floor == map_id and n.enemy_file and n.enemy_file.startswith("npcgen_shop")
        ]
        anchor = shop_cells[0] if shop_cells else (94, 101)
        reachable = {start}
        queue = deque([start])
        while queue:
            e, s = queue.popleft()
            for de, ds in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ne, ns = e + de, s + ds
                if (ne, ns) in reachable or (ne, ns) in npc_cells:
                    continue
                if not self._play_walkable(data, ne, ns):
                    continue
                reachable.add((ne, ns))
                queue.append((ne, ns))
        candidates = [
            p for p in reachable
            if p != start and p not in npc_cells and p not in warp_cells
        ]
        if not candidates:
            return
        e, s = min(candidates, key=lambda p: (abs(p[0] - anchor[0]) + abs(p[1] - anchor[1]), p[1], p[0]))
        self.data.npcs.append(NpcSpawn(
            source="custom:weapon-shop",
            floor=map_id, x=e, y=s, graphic=16039,
            name="武器商人", enemy_file=marker, raw={"custom": "weapon-shop"},
        ))

    def _scan_valid_maps(self) -> list[int]:
        """Maps that can be rendered from this 2.5 client.

        The map folder also contains 8.0 maps whose tile ids fall into the 2.5
        client's UI/number images (everything turns blue).  Those maps have a
        huge share of ground tiles with id < 100, so they are filtered out.
        """
        import struct

        import numpy as np

        valid: list[int] = []
        for mid in self.map_ids:
            path = config.MAP_DIR / f"{mid}.DAT"
            if not path.exists():
                path = config.MAP_DIR / f"{mid}.dat"
            if not path.exists():
                continue
            try:
                raw = path.read_bytes()
                if len(raw) < 8:
                    continue
                w, h = struct.unpack_from("<2i", raw, 0)
                if w <= 0 or h <= 0:
                    continue
                cells = w * h
                if len(raw) < 8 + cells * 2:
                    continue
                ground = np.frombuffer(raw, dtype="<u2", count=cells, offset=8)
                nz = ground[ground > 0]
                if nz.size == 0:
                    continue
                low_ratio = float((nz < 100).sum()) / nz.size
                if low_ratio > 0.5:
                    continue
                valid.append(mid)
            except OSError:
                continue
        return valid

    # -- data ---------------------------------------------------------
    def map_data(self, map_id: int):
        if map_id not in self._maps:
            self._maps[map_id] = load_map(config.MAP_DIR, map_id)
        return self._maps[map_id]

    def summary(self) -> dict:
        audit_path = config.BUILD_ROOT / "audit.json"
        gaps: list[str] = []
        generated = None
        if audit_path.exists():
            try:
                report = json.loads(audit_path.read_text(encoding="utf-8"))
                gaps = report.get("gaps", [])
                generated = report.get("generated_at")
            except Exception:  # noqa: BLE001
                pass
        monsters_with_anim = sum(1 for m in self.data.monsters.values() if m.anim_id)
        unresolved = 0
        tiles = len(self.cat.adrn.by_map_id)
        if audit_path.exists():
            try:
                report = json.loads(audit_path.read_text(encoding="utf-8"))
                unresolved = report.get("maps", {}).get("unresolved_tile_count", 0)
                tiles = report.get("maps", {}).get("unique_tiles", tiles)
            except Exception:  # noqa: BLE001
                pass
        return {
            "palette": self.cat.palette_name,
            "generated_at": generated,
            "gaps": gaps,
            "client": {
                "images": len(self.cat.adrn),
                "animations": len(self.cat.sprite),
                "maps": len(self.valid_maps),
                "unique_frames": self._unique_frames,
                "actions": self._actions,
                "tiles": tiles,
                "unresolved_tiles": unresolved,
            },
            "server": {
                **self.data.counts,
                "monsters_with_anim": monsters_with_anim,
            },
            "world": self._world_atlas.get("summary", {}),
        }

    def monsters(self, q: str, offset: int, size: int) -> dict:
        items = []
        for row in self.game.monsters():
            if q and q.lower() not in row.name.lower() and str(row.id) != q:
                continue
            family = self.game.family(row.family_id)
            items.append({
                "id": row.id, "name": row.name, "level": row.level,
                "growth": row.growth, "anim": row.anim_id,
                "family": (family or {}).get("name"),
            })
        items.sort(key=lambda m: m["id"])
        page = items[offset:offset + size]
        return {
            "total": len(items),
            "items": page,
        }

    def monster(self, monster_id: int) -> dict | None:
        row = self.game.monster(monster_id)
        if not row:
            return None
        family = self.game.family(row.family_id)
        drop_payload = self.game.blob("monster_drops") or {}
        drops = (drop_payload.get("monsters") or {}).get(str(monster_id), [])
        return {
            "id": row.id, "name": row.name, "level": row.level, "growth": row.growth,
            "anim": row.anim_id, "hp": row.hp, "attack": row.attack,
            "defence": row.defence, "agility": row.agility, "drops": drops,
            "family": family_public(family) if family else None,
        }

    def items(self, q: str, offset: int, size: int) -> dict:
        items = [it for it in self.data.items.values()
                 if it.id in self._game_item_ids]
        if q:
            ql = q.lower()
            items = [i for i in items if ql in i.name.lower() or str(i.id) == q]
        items.sort(key=lambda i: i.id)
        page = items[offset:offset + size]
        return {
            "total": len(items),
            "items": [
                {"id": i.id, "name": i.name, "price": i.price, "attack": i.attack,
                 "defence": i.defence, "agility": i.agility, "type": i.type,
                 "hp": i.hp, "mp": i.mp, "level": i.level}
                for i in page
            ],
        }

    def maps(self, q: str, offset: int, size: int) -> dict:
        ids = self.valid_maps
        if q:
            try:
                target = int(q)
                ids = [i for i in ids if i == target]
            except ValueError:
                ids = []
        page = ids[offset:offset + size]
        out = []
        for mid in page:
            data = self.map_data(mid)
            if data is None:
                continue
            out.append({"id": mid, "width": data.width, "height": data.height})
        return {"total": len(ids), "items": out}

    def map_info(self, map_id: int) -> dict | None:
        data = self.map_data(map_id)
        if data is None:
            return None
        npcs = [n for n in self.data.npcs if n.floor == map_id]
        warps = sum(1 for w in self.data.warps if w.src_map == map_id or w.dst_map == map_id)
        return {
            "id": map_id, "width": data.width, "height": data.height,
            "npcs": len(npcs), "warps": warps,
            "npc_names": [n.name for n in npcs if n.name][:8],
        }

    def npcs(self, q: str, size: int) -> dict:
        items = self.data.npcs
        if q:
            items = [n for n in items if q in n.name or str(n.floor) == q]
        return {
            "total": len(items),
            "items": [
                {"floor": n.floor, "x": n.x, "y": n.y, "name": n.name,
                 "graphic": n.graphic, "source": n.source}
                for n in items[:size]
            ],
        }

    # -- images -------------------------------------------------------
    def png_map_region(self, map_id: int, cx: int, cy: int, w: int, h: int, z: int) -> bytes | None:
        key = f"map:{map_id}:{cx}:{cy}:{w}:{h}:{z}"
        cached = self._png.get(key)
        if cached:
            return cached
        data = self.map_data(map_id)
        if data is None:
            return None
        img = render_map_region(self.cat, data, cx, cy, w, h, scale=max(1, min(z, 2)))
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False, compress_level=3)
        value = buf.getvalue()
        self._cache(key, value)
        return value

    def png_anim(self, anim_id: int, direction: int, action: int, z: int):
        key = f"anim:{anim_id}:{direction}:{action}:{z}"
        cached = self._png.get(key)
        if cached:
            return cached
        img = render_anim_strip(self.cat, anim_id, direction, action, scale=max(1, min(z, 4)))
        if img is None:
            return None
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False)
        value = buf.getvalue()
        self._cache(key, value)
        return value

    def _cache(self, key: str, value: bytes) -> None:
        # Keep roughly 48 MB of rendered PNGs; drop the oldest entries first.
        self._png_bytes = getattr(self, "_png_bytes", 0) + len(value)
        self._png[key] = value
        while self._png_bytes > 48 * 1024 * 1024 and len(self._png) > 1:
            old_key = next(iter(self._png))
            self._png_bytes -= len(self._png.pop(old_key))


    # -- play runtime ------------------------------------------------
    MAP_NAMES = {
        1000: "萨姆吉尔", 100: "大岛",
        1001: "武器防具店", 1002: "道具店", 1003: "宠物店",
        1004: "肉店", 1005: "医院", 1006: "村长家",
    }

    def play_towns(self) -> list[dict]:
        out = []
        for map_id, name in self.MAP_NAMES.items():
            if map_id in self.valid_maps:
                out.append({"id": map_id, "name": name})
        return out

    def play_world(self) -> dict:
        """Full travel atlas: every renderable map, grouped region + wild pets."""
        return self._world_atlas

    def town_spawn(self, map_id: int) -> dict | None:
        if map_id not in self.valid_maps:
            return None
        data = self.map_data(map_id)
        if data is None:
            return None
        spawn = self._play_spawn(map_id, data)
        return {"map": map_id, "e": spawn["e"], "s": spawn["s"]}

    # Original mammoth bus scripts are plain argument files.  Most are GBK,
    # bus2.arg is Big5 (the other encoding decodes to private-use mojibake).
    _BUS_ENCODINGS = {"bus2.arg": "big5"}
    _BUS_NAMES = {
        "bus": "萨姆吉尔～玛丽那丝",
        "bus2": "加加～卡鲁它那",
        "bus3": "萨姆吉尔～柯奥",
        "bus4": "玛丽那丝～柯奥",
        "bus5": "加加～塔姆塔姆",
        "bus6": "卡鲁它那～塔姆塔姆",
    }

    def _play_buses(self) -> list[dict]:
        """Parse original chatroom/bus*.arg into rideable round-trip routes."""
        cached = getattr(self, "_bus_routes_cache", None)
        if cached is not None:
            return cached
        routes: list[dict] = []
        for n in self.data.npcs:
            enemy = n.enemy_file or ""
            if not enemy.startswith("bus|file:") or n.graphic != 100355:
                continue
            rel = enemy.split("file:", 1)[1].strip().replace("/", os.sep)
            path = config.SERVER_DATA / "npc" / rel
            if not path.exists():
                continue
            stem = path.stem
            enc = self._BUS_ENCODINGS.get(path.name, "gb18030")
            try:
                text = path.read_bytes().decode(enc, errors="replace")
            except (OSError, UnicodeDecodeError):
                continue

            def val(key: str) -> str:
                m = re.search(r"^" + re.escape(key) + r":(.*)$", text, re.M)
                return m.group(1).strip() if m else ""

            pts: list[dict] = []
            for part in val("routeto1").split(";"):
                bits = part.split(",")
                if len(bits) == 2 and bits[0].strip().isdigit() and bits[1].strip().isdigit():
                    pts.append({"e": int(bits[0]), "s": int(bits[1])})
            if len(pts) < 2:
                continue
            mdir = re.match(r"\s*(\d+)", str((n.raw or {}).get("dir", "")))
            facing = int(mdir.group(1)) if mdir else 0
            facing = facing if 0 <= facing <= 7 else 0
            # Original netproc.cpp: sprite animation direction is
            # (server direction + 3) % 8.  The old create-file raw dir4 is
            # server down-right -> art dir7, not art dir4 (up/rear view).
            art_facing = (facing + 3) % 8
            try:
                fare = int(val("needstone"))
            except ValueError:
                fare = 0
            try:
                waittime = int(val("waittime"))
            except ValueError:
                waittime = 180
            routes.append({
                "id": stem, "map": n.floor, "name": self._BUS_NAMES.get(stem, val("routename1")),
                "fare": fare, "wait": waittime,
                "npcE": n.x, "npcS": n.y, "dir": art_facing, "reverseDir": (art_facing + 4) % 8,
                "originalDir": facing,
                "points": pts,
                "msgGettingOn": val("msg_gettingon"), "msgNotParty": val("msg_notparty"),
                "msgOverParty": val("msg_overparty"), "msgDeniedItem": val("msg_denieditem"),
                "msgStone": val("msg_stone"), "msgStart": val("msg_start"), "msgEnd": val("msg_end"),
                "deniedItems": [2402, 2403, 2404, 2405, 2406, 2407, 2408, 2409, 2410, 2411, 2412, 2413],
            })
        # A parked mammoth and its rider need distinct cells.  Reserve every
        # original NPC and every synthetic return-stop endpoint while finding
        # the arrival tile for each direction.
        occupied: dict[int, set[tuple[int, int]]] = {}
        for n in self.data.npcs:
            occupied.setdefault(n.floor, set()).add((n.x, n.y))
        for r in routes:
            occupied.setdefault(r["map"], set()).add((r["points"][-1]["e"], r["points"][-1]["s"]))
        maps: dict[int, object] = {}

        def nearby(map_id: int, pt: dict) -> dict | None:
            data = maps.get(map_id)
            if data is None:
                data = self.map_data(map_id)
                maps[map_id] = data
            if data is None:
                return None
            for radius in range(1, 7):
                for ds in range(-radius, radius + 1):
                    for de in range(-radius, radius + 1):
                        if max(abs(de), abs(ds)) != radius:
                            continue
                        e, s = pt["e"] + de, pt["s"] + ds
                        if (e, s) in occupied.get(map_id, set()):
                            continue
                        if self._play_walkable(data, e, s):
                            return {"e": e, "s": s, "dir": 0}
            return None

        for r in routes:
            r["arrivalForward"] = nearby(r["map"], r["points"][-1]) or dict(r["points"][-1], dir=0)
            r["arrivalReverse"] = nearby(r["map"], r["points"][0]) or dict(r["points"][0], dir=0)

        # v8.74: the bus berths are marked by rows of four stone blocks.  In
        # the original map data those rails are objects 12619/12620 occupying
        # four consecutive grid cells.  A north-south (+s) rail runs down-right
        # on screen -> original art7.  At Jaja the rows run +e (up-right);
        # the original parked Jaja buses face the opposite way along that rail
        # axis, down-left art1.  This is the heading rule supplied by the user;
        # guides are only a last-resort fallback when no rail is nearby.
        def stop_facing(map_id: int, pt: dict, fallback: int) -> int:
            data = maps.get(map_id)
            if data is None:
                data = self.map_data(map_id)
                maps[map_id] = data
            if data is not None:
                w, h = data.width, data.height
                for ss in range(max(0, pt["s"] - 15), min(h, pt["s"] + 16)):
                    for ee in range(max(0, pt["e"] - 15), min(w, pt["e"] + 16)):
                        oid = data.objects[ss * w + ee]
                        if oid not in (12619, 12620):
                            continue
                        for de, ds, heading in ((0, 1, 7), (1, 0, 1)):
                            run = 1
                            qe, qs = ee + de, ss + ds
                            while 0 <= qe < w and 0 <= qs < h and data.objects[qs * w + qe] == oid:
                                run += 1
                                qe += de
                                qs += ds
                            if run >= 4:
                                return heading
            guides: list[tuple[int, int]] = []
            for g in self.data.npcs:
                if g.floor != map_id or g.graphic not in (100355, 16026, 16027, 16065, 16067):
                    continue
                if (g.enemy_file or "").startswith("bus|"):
                    continue
                dist = max(abs(g.x - pt["e"]), abs(g.y - pt["s"]))
                if dist > 12:
                    continue
                m = re.match(r"\s*(\d+)", str((g.raw or {}).get("dir", "")))
                raw = int(m.group(1)) if m and 0 <= int(m.group(1)) <= 7 else 5
                fd = (raw + 3) % 8
                guides.append((dist, fd))
            if guides:
                return min(guides)[1]
            originals: list[tuple[int, int]] = []
            for other in routes:
                if other["map"] != map_id:
                    continue
                dist = max(abs(other["npcE"] - pt["e"]), abs(other["npcS"] - pt["s"]))
                if dist <= 6:
                    originals.append((dist, (other.get("originalDir", 0) + 3) % 8))
            return min(originals)[1] if originals else fallback

        for r in routes:
            r["dir"] = stop_facing(r["map"], r["points"][0], r["dir"])
            r["reverseDir"] = stop_facing(r["map"], r["points"][-1], (r["dir"] + 4) % 8)
        # v8.80: the script's routeto1 is sparse turning points, not the full
        # walk. Expand them over the actual walkable block grid; the client
        # moves one dense cell per 200ms with no map teleport, matching real
        # on-map party movement. Forward starts at the actual parked NPC cell.
        for r in routes:
            walk = self._walk_route_points(r["map"], {"e": r["npcE"], "s": r["npcS"]}, r["points"])
            if walk:
                r["walkForward"] = walk
                r["walkReverse"] = list(reversed(walk))
        self._bus_routes_cache = routes
        return routes

    def _play_buses_for_map(self, map_id: int) -> list[dict]:
        return [r for r in self._play_buses() if r["map"] == map_id]

    def play_battle_theme(self, map_id: int, e: int, s: int) -> str:
        """Classify the ground underfoot into a battle-board biome."""
        data = self.map_data(map_id)
        if data is None or not (0 <= e < data.width and 0 <= s < data.height):
            return "grass"
        tile = data.ground[s * data.width + e]
        idx = self.cat.adrn.by_map_id.get(tile)
        if idx is None:
            return "grass"
        arr = self.cat.rgba(idx)
        opaque = arr[arr[..., 3] > 127]
        if not len(opaque):
            return "grass"
        r, g, b = (float(x) for x in opaque[:, :3].mean(axis=0))
        bright = (r + g + b) / 3.0
        if r > g * 1.55 and r > b * 1.8 and r > 110:
            return "lava"
        if b > r + 22 and b > g * 0.98 and b > 120:
            return "water"
        if bright < 112 and abs(r - g) < 28 and abs(g - b) < 28:
            return "cave"
        if bright > 185 and max(r, g, b) - min(r, g, b) < 48:
            return "snow"
        if r > g + 8 and g > b + 10 and bright > 145:
            return "sand"
        if g > r + 8 and g > b + 8:
            return "grass"
        if bright < 142:
            return "cave"
        if r >= g and g >= b:
            return "sand"
        if g > r:
            return "grass"
        return "water"

    def _walk_route_points(self, map_id: int, start: dict, waypoints: list[dict]) -> list[dict] | None:
        """Expand sparse bus waypoints into real adjacent walkable map cells."""
        import heapq
        data = self.map_data(map_id)
        if data is None:
            return None
        w, h = data.width, data.height
        block = self._play_block_grid(data)

        def ok(e: int, s: int) -> bool:
            return 0 <= e < w and 0 <= s < h and block[s * w + e] == 0

        def astar(sx: int, sy: int, tx: int, ty: int):
            sk, tk = sy * w + sx, ty * w + tx
            if sk == tk:
                return [sk]
            if not ok(tx, ty):
                return None
            best = {sk: 0}
            parent = {}
            heap = [(max(abs(tx - sx), abs(ty - sy)), 0, sk)]
            while heap:
                _f, g, k = heapq.heappop(heap)
                if g != best.get(k):
                    continue
                if k == tk:
                    out = []
                    while k != sk:
                        out.append(k)
                        k = parent[k]
                    out.append(sk)
                    return out[::-1]
                r, c = divmod(k, w)
                nxt = []
                for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    nr, nc = r + dr, c + dc
                    if not ok(nc, nr):
                        continue
                    if dr and dc and not (ok(c + dc, r) and ok(c, r + dr)):
                        continue
                    nxt.append((abs(tx - nc) + abs(ty - nr), nr * w + nc))
                nxt.sort()
                for _d, nk in nxt:
                    ng = g + 1
                    if ng < best.get(nk, 10**9):
                        best[nk] = ng
                        parent[nk] = k
                        nr, nc = divmod(nk, w)
                        heapq.heappush(heap, (ng + max(abs(tx - nc), abs(ty - nr)), ng, nk))
            return None

        seq = [start]
        for goal in waypoints:
            a = seq[-1]
            # A few original sparse turning points land on a blocked prop
            # cell (e.g bus2 waypoint 495,378). The original NPC slides around
            # obstacles; drop that checkpoint and route onward to the next
            # real walkable one instead of stopping forever at the prop.
            if not ok(goal["e"], goal["s"]):
                continue
            if a["e"] == goal["e"] and a["s"] == goal["s"]:
                continue
            part = astar(a["e"], a["s"], goal["e"], goal["s"])
            if part is None:
                return None
            seq.extend({"e": k % w, "s": k // w} for k in part[1:])
        return seq

    def play_map(self, map_id: int) -> dict | None:
        if map_id not in self.valid_maps:
            return None
        data = self.map_data(map_id)
        if data is None:
            return None
        tiles: dict[str, list[int]] = {}
        for layer in (data.ground, data.objects):
            for tid in set(layer):
                if not tid or tid <= 99 or str(tid) in tiles:
                    continue
                index = self.cat.adrn.by_map_id.get(tid)
                if index is None:
                    continue
                rec = self.cat.adrn[index]
                # the client treats hit==0 as blocking (hit==2 walks)
                solid = 1 if (rec.hit in (0, 2) and rec.hit == 0) else 0
                # The live renderer also needs the original sort/footprint metadata:
                # occ_e/occ_s (atari footprint) and priority (front/back sort type).
                tiles[str(tid)] = [rec.ox, rec.oy, rec.w, rec.h, solid, rec.hit,
                                   rec.occ_e, rec.occ_s, rec.priority,
                                   "soft-focus" if styled_unit_exists(index) else ""]
        npcs = []
        for n in self.data.npcs:
            if n.floor != map_id:
                continue
            script = self.play_npc(map_id, n.x, n.y) or {}
            # v8.56: original NPC rows carry a facing (`dir`, 0-7).  Animated
            # NPCs such as the mammoth buses must use that facing when their
            # first graphic frame is selected; otherwise every NPC faces down.
            mdir = re.match(r"\s*(\d+)", str((n.raw or {}).get("dir", "")))
            facing = int(mdir.group(1)) if mdir else 0
            if not 0 <= facing <= 7:
                facing = 0
            npcs.append({"e": n.x, "s": n.y, "graphic": n.graphic,
                         "name": "长毛象公交" if script.get("kind") == "bus" else n.name, "kind": script.get("kind", "talk"),
                         "dir": facing,
                         "warp": bool(script.get("warp")),
                         # Original no-graphic npcgen_warp markers are doors /
                         # cave transitions.  Keep them discoverable.
                         "portal": bool(not n.graphic and script.get("kind") == "warp")})
        warps = [
            {"src_x": w.src_x, "src_y": w.src_y, "dst_map": w.dst_map,
             "dst_x": w.dst_x, "dst_y": w.dst_y}
            for w in self.data.warps
            if w.src_map == map_id and w.dst_map in self.valid_maps
        ]
        spawn = self._play_spawn(map_id, data, {(n["e"], n["s"]) for n in npcs})
        return {
            "id": map_id,
            "name": self.MAP_NAMES.get(map_id, self._wild_by_map.get(map_id, {}).get("name", f"地图 {map_id}")),
            "width": data.width,
            "height": data.height,
            "tiles": tiles,
            "block": self._play_block_grid(data),
            "npcs": npcs,
            "warps": warps,
            "spawn": spawn,
            "battle_theme": self.play_battle_theme(map_id, spawn["e"], spawn["s"]),
            "has_encounters": self._map_has_wild_encounter(map_id),
            "region": self._wild_by_map.get(map_id, {}).get("region", ""),
            "island": self._wild_by_map.get(map_id, {}).get("island", ""),
            "wild": self._wild_by_map.get(map_id, {}).get("wild", []),
            "buses": self._play_buses_for_map(map_id),
        }

    def _play_spawn(self, map_id: int, data, occupied: set[tuple[int, int]] | None = None) -> dict:
        w, h = data.width, data.height
        occupied = occupied or set()
        # Prefer the destination of a warp that leads into this map: that is the
        # village gate / cave mouth rather than the middle of a pond.
        for warp in self.data.warps:
            if warp.dst_map != map_id:
                continue
            e, s = warp.dst_x, warp.dst_y
            if 0 <= e < w and 0 <= s < h and (e, s) not in occupied and self._play_walkable(data, e, s):
                return {"e": e, "s": s, "dir": 0}
        cx, cy = w // 2, h // 2
        for radius in range(0, 40):
            for ds in range(-radius, radius + 1):
                for de in range(-radius, radius + 1):
                    e, s = cx + de, cy + ds
                    if (e, s) in occupied:
                        continue
                    if self._play_walkable(data, e, s):
                        return {"e": e, "s": s, "dir": 0}
        # Some original special rooms / flooded maps have no path near the
        # centre.  Scan the whole grid before giving up so atlas travel can
        # always drop the player on an actual walkable cell.
        for s in range(h):
            for e in range(w):
                if (e, s) in occupied:
                    continue
                if self._play_walkable(data, e, s):
                    return {"e": e, "s": s, "dir": 0}
        return {"e": cx, "s": cy, "dir": 0}

    WATER_OBJECT_IDS = {2}
    BLOCKED_TILE_IDS = {0, 1, 2, 5, 6, 9, 10}
    BLOCKED_PROP_IDS = {1, 2, 5, 6, 9, 10}

    def _play_walkable(self, data, e: int, s: int) -> bool:
        if not (0 <= e < data.width and 0 <= s < data.height):
            return False
        return self._play_block_grid(data)[s * data.width + e] == 0

    def _play_block_grid(self, data) -> list[int]:
        """Original readHitMap semantics, including hit=2 forced-walk bridges.

        A point check of ground+object is wrong for bridges: water(ground
        hit0) plus bridge(object hit2) is walkable because 'forced pass' wins.
        Objects also cover their whole east/south footprint.  Return 1 for
        blocked and 0 for walkable, matching the original map's block grid.
        """
        cached = self._play_blocks.get(data.map_id)
        if cached is not None:
            return cached
        w, h = data.width, data.height
        adrn = self.cat.adrn
        small_block = {1, 2, 5, 6, 9, 10}

        def state(no: int) -> int:
            # 0 = normal walk, 1 = blocks, 2 = forced walk (overrides block)
            if no > 99 or 60 <= no <= 79:
                idx = adrn.by_map_id.get(no)
                hit = adrn[idx].hit if idx is not None else 1
                return 1 if hit == 0 else (2 if hit == 2 else 0)
            if no == 0 or no in small_block:
                return 1
            return 2 if no == 4 else 0

        ground_states = {no: state(no) for no in set(data.ground)}
        hm = [ground_states[no] for no in data.ground]
        covers: dict[int, tuple[int, int, int]] = {}
        for no in set(data.objects):
            if not no:
                continue
            value = state(no)
            if not value:
                continue
            idx = adrn.by_map_id.get(no) if no > 99 else None
            if idx is not None:
                rec = adrn[idx]
                hx, hy = max(1, rec.occ_e), max(1, rec.occ_s)
            else:
                hx = hy = 1
            covers[no] = (value, hx, hy)
        for k, no in enumerate(data.objects):
            cover = covers.get(no)
            if cover is None:
                continue
            value, hx, hy = cover
            if hx == hy == 1:
                hm[k] = max(hm[k], value)
                continue
            i, j = divmod(k, w)
            for y in range(i, max(-1, i - hy), -1):
                for x in range(j, min(w, j + hx)):
                    idx = y * w + x
                    hm[idx] = max(hm[idx], value)
        out = [1 if v == 1 else 0 for v in hm]
        self._play_blocks[data.map_id] = out
        return out

    def play_layers_bin(self, map_id: int) -> bytes | None:
        data = self.map_data(map_id)
        if data is None:
            return None
        import struct

        cells = data.cell_count
        header = struct.pack("<4sHHB3x", b"SAML", data.width, data.height, 3)
        body = bytearray()
        for layer in (data.ground, data.objects, data.flags):
            body += struct.pack(f"<{cells}H", *layer)
        return header + bytes(body)

    def play_atlas(self, map_id: int) -> dict | None:
        """Pack every tile of a map into a few 2048² pages (one request per page)."""
        cached = self._atlases.get(map_id)
        if cached is not None:
            return cached["meta"]
        data = self.map_data(map_id)
        if data is None:
            return None
        import numpy as np

        unique: list[int] = []
        seen: set[int] = set()
        for layer in (data.ground, data.objects):
            for tid in layer:
                if tid and tid not in seen:
                    seen.add(tid)
                    unique.append(tid)
        entries = []
        for tid in unique:
            index = self.cat.adrn.by_map_id.get(tid)
            if index is None:
                continue
            rec = self.cat.adrn[index]
            entries.append((tid, rec.w, rec.h, index, rec.ox, rec.oy,
                            1 if (rec.hit in (0, 2) and rec.hit == 0) else 0))
        entries.sort(key=lambda e: -e[2])

        size = 2048
        pages: list[object] = []
        mapping: dict[str, list[int]] = {}
        page = np.zeros((size, size, 4), dtype=np.uint8)
        x = y = row_h = 0
        page_no = 0
        for tid, w, h, index, ox, oy, solid in entries:
            if w <= 0 or h <= 0:
                continue
            if x + w > size:
                x = 0
                y += row_h
                row_h = 0
            if y + h > size:
                pages.append(page)
                page = np.zeros((size, size, 4), dtype=np.uint8)
                page_no += 1
                x = y = row_h = 0
            page[y:y + h, x:x + w] = self.cat.rgba(index)
            mapping[str(tid)] = [page_no, x, y, w, h, ox, oy, solid]
            x += w
            row_h = max(row_h, h)
        pages.append(page)
        self._atlases[map_id] = {"pages": pages, "meta": {"pages": len(pages), "tiles": mapping}}
        if len(self._atlases) > 3:
            self._atlases.pop(next(iter(self._atlases)))
        return self._atlases[map_id]["meta"]

    def play_atlas_png(self, map_id: int, page_no: int) -> bytes | None:
        meta = self.play_atlas(map_id)
        if meta is None or not 0 <= page_no < meta["pages"]:
            return None
        key = f"atlas:{map_id}:{page_no}"
        cached = self._png.get(key)
        if cached:
            return cached
        page = self._atlases[map_id]["pages"][page_no]
        img = Image.fromarray(page, "RGBA")
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False, compress_level=3)
        value = buf.getvalue()
        self._cache(key, value)
        return value

    def play_tile_png(self, tile_id: int) -> bytes | None:
        key = f"tile:{tile_id}"
        cached = self._png.get(key)
        if cached:
            return cached
        index = self.cat.adrn.by_map_id.get(tile_id)
        if index is None:
            return None
        # v8.76: world HD cache is xBRZ4x+SoftFocus raw4x.  Downsample each
        # tile once to its original logical w/h before serving: this keeps the
        # existing isometric anchors/seams, bounds browser memory, and avoids
        # doing hundreds of expensive filtered 4x->1x canvas draws per frame.
        styled = styled_unit_png(index)
        if styled:
            rec = self.cat.adrn[index]
            try:
                with Image.open(io.BytesIO(styled)) as src:
                    if src.width == rec.w * 4 and src.height == rec.h * 4:
                        # BOX averages each exact 4x4 block. LANCZOS rings at
                        # hard tile edges (xBRZ also interpolates alpha), which
                        # showed a grid of semi-transparent seams between
                        # neighbouring isometric ground tiles. Restore the
                        # original alpha mask exactly after the color-only HD
                        # downsample so tiles abut seamlessly as before.
                        img = src.convert("RGBA").resize((rec.w, rec.h), Image.Resampling.BOX)
                        original = self.cat.rgba(index)
                        img.putalpha(Image.fromarray(original[..., 3], "L"))
                    else:
                        img = None
                if img is not None:
                    buf = io.BytesIO()
                    img.save(buf, "PNG", optimize=False, compress_level=3)
                    value = buf.getvalue()
                    self._cache(key, value)
                    return value
            except (OSError, ValueError):
                pass
        return self._image_png(index, key)


    def _minimap_base(self, map_id: int):
        """Full-map schematic at one pixel per cell, cached as a PIL image."""
        cache = getattr(self, "_minimap_bases", None)
        if cache is None:
            cache = self._minimap_bases = {}
        if map_id in cache:
            return cache[map_id]
        data = self.map_data(map_id)
        if data is None:
            return None
        w, h = data.width, data.height
        img = Image.new("RGBA", (w, h), (16, 22, 30, 255))
        px = img.load()
        colours: dict[int, tuple[int, int, int]] = {}
        for sy in range(h):
            row = sy * w
            for sx in range(w):
                i = row + sx
                tile = data.ground[i]
                if tile <= 99:
                    colour = (16, 22, 30)
                else:
                    colour = colours.get(tile)
                    if colour is None:
                        index = self.cat.adrn.by_map_id.get(tile)
                        if index is None:
                            colour = (58, 48, 36)
                        else:
                            arr = self.cat.rgba(index)
                            opaque = arr[..., 3] > 0
                            if opaque.any():
                                mean = arr[..., :3][opaque].mean(axis=0)
                                colour = (int(mean[0]), int(mean[1]), int(mean[2]))
                            else:
                                colour = (58, 48, 36)
                        colours[tile] = colour
                if not (data.flags[i] & 0x8000):
                    if colour[2] > colour[0] + 12 and colour[2] > colour[1] + 6:
                        colour = (colour[0] // 2, colour[1] // 2, colour[2] // 2)
                    else:
                        colour = (int(colour[0] * 0.45 + 200 * 0.55),
                                  int(colour[1] * 0.45 + 194 * 0.55),
                                  int(colour[2] * 0.45 + 184 * 0.55))
                if colour[0] + colour[1] + colour[2] < 48:
                    colour = (16, 22, 30)
                px[sx, sy] = (colour[0], colour[1], colour[2], 255)
        # Second pass: stamp large objects (buildings, trees, statues) with
        # their own average colour so the map shows real structure silhouettes.
        obj_cache: dict[int, tuple[int, int, int]] = {}
        for sy in range(h):
            row = sy * w
            for sx in range(w):
                i = row + sx
                oid = data.objects[i]
                if oid <= 99:
                    continue
                index = self.cat.adrn.by_map_id.get(oid)
                if index is None:
                    continue
                rec = self.cat.adrn[index]
                if rec.w * rec.h < 10000 or rec.hit == 2:
                    continue
                colour = obj_cache.get(oid)
                if colour is None:
                    arr = self.cat.rgba(index)
                    opaque = arr[..., 3] > 0
                    if opaque.any():
                        mean = arr[..., :3][opaque].mean(axis=0)
                        colour = (int(mean[0]), int(mean[1]), int(mean[2]))
                    else:
                        colour = (120, 110, 95)
                    obj_cache[oid] = colour
                ex = max(1, min(6, rec.occ_e or 1))
                ey = max(1, min(6, rec.occ_s or 1))
                for dy in range(ey):
                    ty = sy - dy
                    if ty < 0:
                        continue
                    for dx in range(ex):
                        tx = sx + dx
                        if tx >= w:
                            continue
                        base = px[tx, ty]
                        px[tx, ty] = (
                            int(base[0] * 0.35 + colour[0] * 0.65),
                            int(base[1] * 0.35 + colour[1] * 0.65),
                            int(base[2] * 0.35 + colour[2] * 0.65),
                            255,
                        )
        cache[map_id] = img
        return img

    def _minimap_bbox(self, map_id: int):
        """Bounding box of visibly non-empty map cells (ignores the black void)."""
        cache = getattr(self, "_minimap_boxes", None)
        if cache is None:
            cache = self._minimap_boxes = {}
        if map_id in cache:
            return cache[map_id]
        base = self._minimap_base(map_id)
        if base is None:
            return None
        w, h = base.size
        px = base.load()
        left, top, right, bottom = w, h, -1, -1
        for sy in range(h):
            for sx in range(w):
                r, g, b, a = px[sx, sy]
                if a > 0 and (r + g + b) > 135:
                    if sx < left: left = sx
                    if sx > right: right = sx
                    if sy < top: top = sy
                    if sy > bottom: bottom = sy
        if right < left or bottom < top:
            box = (0, 0, w, h)
        else:
            left = max(0, left - 2); top = max(0, top - 2)
            right = min(w - 1, right + 2); bottom = min(h - 1, bottom + 2)
            box = (left, top, right - left + 1, bottom - top + 1)
        cache[map_id] = box
        return box

    def play_minimap_png(self, map_id: int, e: int | None = None, s: int | None = None,
                         radius: int | None = None, size: int = 192,
                         fit: bool = False) -> bytes | None:
        """Schematic map. With e/s/radius it returns the local area around a cell."""
        base = self._minimap_base(map_id)
        if base is None:
            return None
        size = max(48, min(800, int(size)))
        key = f"minimap:{map_id}:{e}:{s}:{radius}:{size}:{fit}"
        cached = self._png.get(key)
        if cached:
            return cached
        w, h = base.size
        if e is not None and s is not None and radius:
            half = max(4, min(80, int(radius)))
            span = half * 2 + 1
            left = max(0, min(int(e) - half, max(0, w - span)))
            top = max(0, min(int(s) - half, max(0, h - span)))
            box = (left, top, min(w, left + span), min(h, top + span))
            img = base.crop(box).resize((size, size), Image.NEAREST)
        else:
            if fit:
                box = self._minimap_bbox(map_id)
                if box:
                    left, top, bw, bh = box
                    base = base.crop((left, top, left + bw, top + bh))
            img = base.resize((size, size), Image.NEAREST)
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False, compress_level=3)
        value = buf.getvalue()
        self._cache(key, value)
        return value

    def play_skills(self, level: int) -> list[dict]:
        out = []
        for skill in self.data.skills.values():
            if skill.level > level:
                continue
            out.append({
                "id": skill.id, "name": skill.name, "description": skill.description,
                "power": skill.power, "level": skill.level, "code": getattr(skill, "code", ""),
                "mp": max(3, min(30, skill.power // 8 or 3)),
            })
            if len(out) >= 8:
                break
        return out

    def _spell_payload(self, item) -> dict | None:
        """Client-facing active spirit metadata for an equipped item."""
        if item.magic_id < 0:
            return None
        index = getattr(self, "_magic_by_id", None)
        if index is None:
            index = {sk.magic_id: sk for sk in self.data.skills.values() if sk.magic_id >= 0}
            self._magic_by_id = index
        skill = index.get(item.magic_id)
        if skill is None:
            return None
        return {
            "id": item.magic_id,
            "name": skill.name,
            "description": skill.description,
            "code": skill.code,
            "kind": skill.effect_kind,
            "target": skill.target_type,
            "deadTarget": skill.dead_target,
            "status": skill.effect_status,
            "duration": skill.effect_duration,
            "chance": skill.effect_chance,
            "power": skill.effect_power,
            "mp": item.magic_mp,
            "aoe": skill.target_type in (2, 3, 4, 8),
            "element": skill.effect_element,
        }

    def play_items(self, ids: list[int]) -> list[dict]:
        return self.game.items(ids)

    def play_weapon_shop(self) -> list[dict]:
        """One fixed standard weapon per type/tier for the test shop."""
        order = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 17: 5, 18: 6}
        groups: dict[tuple[int, int], list] = {}
        for item in self.data.items.values():
            if item.type not in order or "测试" in item.name:
                continue
            tier = _craft_tier(item.type, item.name)
            if tier is None:
                continue
            groups.setdefault((item.type, tier), []).append(item)
        out = []
        for (item_type, tier), arr in sorted(groups.items(), key=lambda kv: (order[kv[0][0]], kv[0][1])):
            normal = [it for it in arr if "[" not in it.name]
            chosen = sorted(normal or arr, key=lambda it: it.id)[0]
            if chosen.id not in self._game_item_ids:
                continue
            out.append({
                "id": chosen.id, "name": chosen.display_name or chosen.name, "description": chosen.description,
                "icon": chosen.icon, "price": chosen.price,
                "attack": chosen.attack, "defence": chosen.defence, "agility": chosen.agility,
                "type": chosen.type, "hp": chosen.hp, "mp": chosen.mp,
                "tier": tier, "level": chosen.level,
                "baseTier": chosen.base_tier, "spiritName": chosen.spirit_name,
                "spiritLevel": chosen.spirit_level,
                "spell": self._spell_payload(chosen),
            })
        return out

    def play_item_png(self, item_id: int) -> bytes | None:
        """Item icon: items.txt `icon` is a map id resolved through ADRN."""
        if item_id not in self._game_item_ids:
            return None
        item = self.data.items.get(item_id)
        if item is None or not item.icon:
            return None
        index = self.cat.adrn.by_map_id.get(item.icon)
        if index is None:
            return None
        # v8.76: item/skill/equipment icons use the same catalog-wide HD cache.
        return self.play_image_png(index, styled=True)

    def play_image_png(self, index: int, styled: bool = False) -> bytes | None:
        key = f"unit4x:{index}" if styled else f"img:{index}"
        cached = self._png.get(key)
        if cached:
            return cached
        if not 0 <= index < len(self.cat.adrn):
            return None
        return self._image_png(index, key, styled=styled)

    def _image_png(self, index: int, key: str, styled: bool = False) -> bytes:
        # The xBRZ 4x / Soft Focus cache is local-only (~4 GB) and is used only
        # by the dedicated unit-frame loader.  NPC graphics, map tiles, items
        # and other images keep using the untouched original client records.
        if styled:
            processed = styled_unit_png(index)
            if processed is not None:
                self._cache(key, processed)
                return processed
        arr = self.cat.rgba(index)
        img = Image.fromarray(arr, "RGBA")
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False, compress_level=3)
        value = buf.getvalue()
        self._cache(key, value)
        return value

    def play_graphic(self, graphic: int, direction: int = 0) -> dict | None:
        anim = self.cat.sprite.anims.get(graphic)
        if anim:
            act = None
            for a in anim:
                if a.direction == direction and a.action == 0:
                    act = a
                    break
            # Keep the old down-facing default if the requested direction or
            # idle action does not exist for this graphic.
            if act is None:
                for a in anim:
                    if a.direction == 0 and a.action == 0:
                        act = a
                        break
            if act is None and anim:
                act = anim[0]
            for fid in act.frames:
                if fid == 0xFFFFFFFF:
                    continue
                rec = self.cat.adrn[fid]
                out = {"image": fid, "ox": rec.ox, "oy": rec.oy, "w": rec.w, "h": rec.h}
                if styled_unit_exists(fid):
                    out["unitStyle"] = "soft-focus"
                return out
            return None
        # Legacy static NPCs use a *map image number* below 100000 (e.g.
        # graphicname=16017 for a villager).  It is NOT an ADRN record
        # index: image ids can collide with animation frame indices.
        # Resolve through the map-id index, then return the record index
        # used by /api/play/image/<index>.png.
        index = self.cat.adrn.by_map_id.get(graphic)
        if index is not None:
            rec = self.cat.adrn[index]
            out = {"image": index, "ox": rec.ox, "oy": rec.oy, "w": rec.w, "h": rec.h}
            if styled_unit_exists(index):
                out["unitStyle"] = "soft-focus"
            return out
        return None

    def play_npc(self, map_id: int, e: int, s: int) -> dict | None:
        """Resolve a clicked NPC into dialogue / shop / warp / save data."""
        npc = next((n for n in self.data.npcs if n.floor == map_id and n.x == e and n.y == s), None)
        if npc is None:
            return None
        enemy = npc.enemy_file or ""
        kind = "talk"
        text = ""
        shop: list[dict] = []
        warp = None
        trade = None
        bus_route = None

        if enemy.startswith("bus|file:"):
            # Original NPC_Bus: pay needstone, carry no delivery luggage,
            # follow routeto1 and show the scripted boarding/departure lines.
            stem = os.path.basename(os.path.splitext(enemy.split("file:", 1)[1].strip().replace("/", os.sep))[0])
            bus_route = next((r for r in self._play_buses() if r["id"] == stem), None)
            if bus_route:
                kind = "bus"
                text = bus_route["msgGettingOn"] + "\n" + bus_route["name"] + "｜票价 " + str(bus_route["fare"]) + " G"
        elif enemy.startswith("npcgen_warp"):
            kind = "warp"
            parts = enemy.split("|")
            if len(parts) >= 4 and parts[1].isdigit():
                warp = {"map": int(parts[1]), "x": int(parts[2]), "y": int(parts[3])}
            text = "要传送到哪里呢？"
        elif enemy.startswith("npcgen_shop"):
            kind = "shop"
        elif enemy.startswith("npcgen_limitshop"):
            # Buy-only / special-price item merchants use the same item-shop
            # protocol in the original server (npc_itemshop.c LIMITSHOP).
            kind = "shop"
        elif enemy.startswith("npcgen_weaponshop"):
            kind = "shop"
        elif enemy.startswith("npcgen_savepoint"):
            kind = "save"
        elif enemy.startswith("npcgen_signboard"):
            kind = "sign"

        script_text = ""
        if "file:" in enemy and not enemy.startswith("bus|"):
            rel = enemy.split("file:", 1)[1].strip().replace("/", os.sep)
            path = config.SERVER_DATA / "npc" / rel
            if path.exists():
                script_text = decode_text(path.read_bytes())
        if not script_text and "|" in enemy:
            inline = enemy.split("|", 1)[1].strip()
            if inline and not inline.startswith("file:"):
                text = inline.replace("\\n", "\n")

        if script_text:
            values: dict[str, str] = {}
            plain: list[str] = []
            for line in script_text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip().lower()
                    values[key] = value.strip()
                elif line.startswith("WARP:"):
                    pass
                else:
                    plain.append(line)
            for key in ("nomalmainmsg", "nomalwindowmsg", "main_msg", "startmsg",
                        "askbattlemsg1", "freemsg", "buy_main", "nomalmsg"):
                if values.get(key):
                    text = values[key]
                    break
            if kind == "warp" and warp is None and values.get("warp"):
                bits = values["warp"].replace(" ", "").split(",")
                if len(bits) >= 3 and all(b.lstrip("-").isdigit() for b in bits[:3]):
                    dst_map, dst_x, dst_y = (int(b) for b in bits[:3])
                    if dst_map in self.valid_maps:
                        warp = {"map": dst_map, "x": dst_x, "y": dst_y}
            if not text and plain:
                text = "\n".join(plain[:4])
            item_list = values.get("itemlist", "")
            if kind == "shop" and item_list:
                trade = self._merchant_terms(values)
                shop = self._shop_items(item_list, trade["buy_rate"])
            elif kind == "shop":
                trade = self._merchant_terms(values)

        test_gold = False
        if enemy.startswith("npcgen_weaponshop"):
            kind = "shop"
            text = "要买点武器吗？"
            shop = self.play_weapon_shop()
            test_gold = True
            trade = {"buy_rate": 1.0, "sell_rate": 0.5, "special_rate": None,
                     "special_ranges": [], "buy_prompt": "想买点什么呢？", "sell_prompt": "有什么要卖的吗？"}
        text = text.replace("\\n", "\n")
        for token in ("%s", "%4d", "%d"):
            text = text.replace(token, "")
        return {
            "name": "长毛象公交" if bus_route else (npc.name or "？"),
            "kind": kind,
            "text": text.strip(),
            "shop": shop,
            "test_gold": test_gold,
            "trade": trade,
            "warp": warp,
            "bus": bus_route,
            "graphic": npc.graphic,
        }

    @staticmethod
    def _item_ranges(spec: str) -> list[list[int]]:
        """Parse the original item list syntax: `12,15-19,21` -> inclusive ranges."""
        out: list[list[int]] = []
        for part in str(spec or "").replace(" ", "").split(","):
            if not part:
                continue
            if "-" in part:
                bits = part.split("-", 1)
                if not bits[0].isdigit() or not bits[1].isdigit():
                    continue
                a, b = int(bits[0]), int(bits[1])
                if a > b:
                    a, b = b, a
                out.append([a, b])
            elif part.isdigit():
                v = int(part)
                out.append([v, v])
        return out

    @classmethod
    def _merchant_terms(cls, values: dict[str, str]) -> dict:
        """Translate item-shop script rates into buying/selling terms.

        The original NPCs carried LimitItemType / LimitItemNo as sell filters.
        We intentionally do not carry those filters to the client: every item
        merchant buys every sellable item type.  Per-merchant price rates and
        the original "special item" rate still apply.
        """
        def rate(key: str, default: float) -> float:
            try:
                v = float(values.get(key, ""))
                return v if 0 <= v <= 1000 else default
            except (TypeError, ValueError):
                return default

        raw_special = values.get("special_rate", "").strip()
        special = None
        if raw_special:
            try:
                v = float(raw_special)
                if 0 <= v <= 1000:
                    special = v
            except ValueError:
                pass
        return {
            "buy_rate": rate("buy_rate", 1.0),
            "sell_rate": rate("sell_rate", 0.5),
            "special_rate": special,
            "special_ranges": cls._item_ranges(values.get("special_item", "")),
            "buy_prompt": (values.get("buy_main") or "想买点什么呢？").replace("\\n", "\n"),
            "sell_prompt": (values.get("sell_main") or "有什么要卖的吗？").replace("\\n", "\n"),
        }

    def _shop_items(self, spec: str, buy_rate: float = 1.0) -> list[dict]:
        out: list[dict] = []
        seen: set[int] = set()
        # The retail server uses MAXSHOPITEM=33.  Do not silently stop at 24.
        for start, end in self._item_ranges(spec):
            for item_id in range(start, end + 1):
                if item_id in seen:
                    continue
                item = self.data.items.get(item_id)
                if item is None:
                    continue
                if item_id not in self._game_item_ids:
                    continue
                if is_hidden_spirit_equipment(item):
                    sk = getattr(self, "_magic_by_id", {}).get(item.magic_id)
                    if not (sk and sk.effect_kind in ("field", "reverse")):
                        continue
                seen.add(item_id)
                out.append({
                    "id": item.id, "name": item.display_name or item.name,
                    "price": max(0, int(item.price * buy_rate)),
                    "base_price": item.price,
                    "description": item.description,
                    "baseTier": item.base_tier, "spiritName": item.spirit_name,
                    "spiritLevel": item.spirit_level,
                    "spell": self._spell_payload(item),
                })
                if len(out) >= 33:
                    return out
        return out

    def play_anim(self, anim_id: int, direction: int, action: int) -> dict | None:
        act = self.cat.sprite.find(anim_id, direction, action)
        if act is None:
            return None
        frames = []
        offsets = act.offsets or ()
        for n, fid in enumerate(act.frames):
            if fid == 0xFFFFFFFF or not 0 <= fid < len(self.cat.adrn):
                continue
            if n < len(offsets) and (offsets[n][0] or offsets[n][1]):
                fx, fy = offsets[n]
            else:
                rec = self.cat.adrn[fid]
                fx, fy = rec.ox, rec.oy
            rec = self.cat.adrn[fid]
            frame = {"image": fid, "ox": fx, "oy": fy, "w": rec.w, "h": rec.h}
            if styled_unit_exists(fid):
                frame["unitStyle"] = "soft-focus"
            frames.append(frame)
        hits = [n for n, sound in enumerate(act.sounds) if sound >= 10000]
        return {"anim": anim_id, "dir": direction, "action": action,
                "time": act.time_ms, "frames": frames, "hits": hits}

    # -- battle ------------------------------------------------------
    def battle_bg_at(self, map_id: int, e: int, s: int) -> bytes | None:
        """Battle floor: the local terrain cropped to a full rectangular stage.

        The region is drawn much larger than the stage so the isometric
        diamond always contains the 1280x959 crop; the corners therefore show
        ground instead of the black diamond tips.
        """
        key = f"battlefloor:{map_id}:{e // 4}:{s // 4}"
        cached = self._png.get(key)
        if cached:
            return cached
        data = self.map_data(map_id)
        if data is None:
            return None
        w, h = 44, 40
        cx = max(0, min(e - w // 2, data.width - w))
        cy = max(0, min(s - h // 2, data.height - h))
        img = render_map_region(self.cat, data, cx, cy, w, h, scale=1,
                                background=(12, 11, 8, 0), include_objects=False)
        iw, ih = img.size
        left = max(0, (iw - 1280) // 2)
        top = max(0, (ih - 959) // 2)
        img = img.crop((left, top, min(iw, left + 1280), min(ih, top + 959)))
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False, compress_level=3)
        value = buf.getvalue()
        self._cache(key, value)
        return value

    def battle_bg_png(self, index: int) -> bytes | None:
        key = f"battlebg:{index}"
        cached = self._png.get(key)
        if cached:
            return cached
        path = config.DATA / "battleMap" / f"battle{index:02d}.sab"
        if not path.exists():
            return None
        battle_map = load_sab(path)
        img = render_sab_background(self.cat, battle_map)
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False, compress_level=3)
        value = buf.getvalue()
        self._cache(key, value)
        return value

    def _wild_visual_anim(self, mid: int) -> int | None:
        """Return the game monster's own 2.5 animation, or None."""
        m = self.data.monsters.get(mid)
        if m is None or mid not in self._game_monster_ids:
            return None
        return m.anim_id if m.anim_id and self.cat.sprite.anims.get(m.anim_id) else None

    def _play_wild_zone(self, map_id: int, e: int, s: int):
        """Return the game-content encounter zone containing this cell, if any."""
        zone, groups = self.game.encounter_group_candidates(map_id, e, s)
        if zone is None:
            return None
        from types import SimpleNamespace
        return SimpleNamespace(
            id=zone["id"], floor=zone["map_id"], x1=zone["x1"], y1=zone["y1"],
            x2=zone["x2"], y2=zone["y2"], zorder=zone["zorder"],
            max_enemies=zone["max_enemies"], rate_min=zone["rate_min"],
            rate_max=zone["rate_max"], group_ids=[g["id"] for g in groups],
            group_weights=[g["zone_weight"] for g in groups],
        )

    def _map_has_wild_encounter(self, map_id: int) -> bool:
        return self.game.map_has_encounter(map_id)

    def play_encounter(self, map_id: int, e: int, s: int, player_level: int = 1,
                       held_items: set[int] | None = None) -> dict | None:
        """Roll only game monsters/groups/material gates from the SQLite DB."""
        return self.game.roll_encounter(map_id, e, s, held_items, player_level)

    def play_test_encounter(self, monster_ids: str, player_level: int = 1) -> dict | None:
        """Dev-only: fixed enemy roster for visual battle tests (not a random zone roll)."""
        return self.game.test_encounter(monster_ids, player_level)


class Handler(BaseHTTPRequestHandler):
    app: BrowserApp

    def log_message(self, fmt, *args):  # keep console quiet
        pass

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        try:
            if path in ("/", "/index.html"):
                self._send(INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
                return
            if path in ("/play", "/play/"):
                self._send(PLAY_HTML.encode("utf-8"), "text/html; charset=utf-8")
                return
            m = re.fullmatch(r"/api/play/map/(\d+)", path)
            if m:
                payload = self.app.play_map(int(m.group(1)))
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/map/(\d+)/atlas\.json", path)
            if m:
                payload = self.app.play_atlas(int(m.group(1)))
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/map/(\d+)/atlas/(\d+)\.png", path)
            if m:
                payload = self.app.play_atlas_png(int(m.group(1)), int(m.group(2)))
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/map/(\d+)/layers\.bin", path)
            if m:
                payload = self.app.play_layers_bin(int(m.group(1)))
                if payload:
                    self._send(payload, "application/octet-stream")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/tile/(\d+)\.png", path)
            if m:
                payload = self.app.play_tile_png(int(m.group(1)))
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/hd/([A-Za-z0-9_.-]+\.(?:png|json))", path)
            if m:
                from pathlib import Path as _P
                fp = _P(__file__).resolve().parents[2] / "docs" / "assets" / "hd" / m.group(1)
                if fp.is_file():
                    ctype = "image/png" if fp.suffix == ".png" else "application/json"
                    self._send(fp.read_bytes(), ctype)
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/uiart/([A-Za-z0-9_.-]+\.png)", path)
            if m:
                from pathlib import Path as _P
                # v8.76: tracked original UI art is xBRZ4x at .tools/ui-hd-4x.
                hd = config.PROJECT_ROOT / ".tools" / "ui-hd-4x" / m.group(1)
                fp = hd if hd.is_file() else _P(__file__).resolve().parents[2] / "docs" / "assets" / "ui" / m.group(1)
                if fp.is_file():
                    self._send(fp.read_bytes(), "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/audio/(bgm|se)/([A-Za-z0-9_.-]+\.wav)", path)
            if m:
                folder, name = m.group(1), m.group(2)
                audio_path = config.DATA / folder / name
                if audio_path.is_file():
                    self._send(audio_path.read_bytes(), "audio/wav")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/minimap/meta/(\d+)\.json", path)
            if m:
                box = self.app._minimap_bbox(int(m.group(1)))
                if box:
                    left, top, bw, bh = box
                    self._json({"left": left, "top": top, "w": bw, "h": bh})
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/minimap/(\d+)\.png", path)
            if m:
                q = {k: v[0] for k, v in parse_qs(parsed.query).items()}
                try:
                    pe = int(q["e"]) if "e" in q else None
                    ps = int(q["s"]) if "s" in q else None
                    pr = int(q["r"]) if "r" in q else None
                    psize = int(q.get("size", 192))
                    pfit = q.get("fit") == "1"
                except ValueError:
                    pe = ps = pr = None
                    psize = 192
                    pfit = False
                payload = self.app.play_minimap_png(int(m.group(1)), pe, ps, pr, psize, pfit)
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/world", path)
            if m:
                self._json(self.app.play_world())
                return
            m = re.fullmatch(r"/api/play/towns", path)
            if m:
                self._json({"towns": self.app.play_towns()})
                return
            m = re.fullmatch(r"/api/play/townspawn/(\d+)", path)
            if m:
                payload = self.app.town_spawn(int(m.group(1)))
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/skills", path)
            if m:
                q = {k: v[0] for k, v in parse_qs(parsed.query).items()}
                try:
                    lv = int(q.get("lv", 1))
                except ValueError:
                    lv = 1
                self._json({"skills": self.app.play_skills(lv)})
                return
            m = re.fullmatch(r"/api/play/items", path)
            if m:
                raw = parse_qs(parsed.query).get("ids", [""])[0]
                ids = [int(v) for v in raw.split(",") if v.strip().isdigit()]
                self._json({"items": self.app.play_items(ids[:40])})
                return
            m = re.fullmatch(r"/api/play/weapon-shop", path)
            if m:
                self._json({"items": self.app.play_weapon_shop()})
                return
            m = re.fullmatch(r"/api/play/item/(\d+)\.png", path)
            if m:
                payload = self.app.play_item_png(int(m.group(1)))
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/image/(\d+)\.png", path)
            if m:
                payload = self.app.play_image_png(int(m.group(1)))
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/unit-image/(\d+)\.png", path)
            if m:
                payload = self.app.play_image_png(int(m.group(1)), styled=True)
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/npc/(\d+)/(\d+)/(\d+)", path)
            if m:
                payload = self.app.play_npc(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/test-encounter/([0-9,]+)", path)
            if m:
                payload = self.app.play_test_encounter(m.group(1), int(query.get("lv", 1)))
                if payload:
                    self._json(payload)
                else:
                    self._json({"error": "no test encounter"}, status=404)
                return
            m = re.fullmatch(r"/api/play/encounter/(\d+)/(\d+)/(\d+)", path)
            if m:
                held = set()
                for token in query.get("items", [""])[0].split(","):
                    try:
                        held.add(int(token))
                    except (TypeError, ValueError):
                        pass
                payload = self.app.play_encounter(
                    int(m.group(1)), int(m.group(2)), int(m.group(3)),
                    int(query.get("lv", 1)), held_items=held)
                if payload:
                    self._json(payload)
                else:
                    self._json({"error": "no encounter"}, status=404)
                return
            m = re.fullmatch(r"/api/play/battle/bg/(\d+)/(\d+)/(\d+)\.png", path)
            if m:
                payload = self.app.battle_bg_at(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/battle/theme/(\d+)/(\d+)/(\d+)", path)
            if m:
                self._json({"theme": self.app.play_battle_theme(int(m.group(1)), int(m.group(2)), int(m.group(3)))})
                return
            m = re.fullmatch(r"/api/play/battle/bg/(\d+)\.png", path)
            if m:
                payload = self.app.battle_bg_png(int(m.group(1)))
                if payload:
                    self._send(payload, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/graphic/(\d+)", path)
            if m:
                try:
                    facing = int(query.get("dir", 0))
                except (TypeError, ValueError):
                    facing = 0
                if not 0 <= facing <= 7:
                    facing = 0
                payload = self.app.play_graphic(int(m.group(1)), facing)
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/play/anim/(\d+)/(\d+)/(\d+)\.json", path)
            if m:
                payload = self.app.play_anim(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            if path == "/api/summary":
                self._json(self.app.summary())
                return
            if path == "/api/monsters":
                self._json(self.app.monsters(query.get("q", ""),
                                             int(query.get("offset", 0)), min(int(query.get("size", 48)), 200)))
                return
            m = re.fullmatch(r"/api/monster/(\d+)", path)
            if m:
                payload = self.app.monster(int(m.group(1)))
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            if path == "/api/items":
                self._json(self.app.items(query.get("q", ""),
                                          int(query.get("offset", 0)), min(int(query.get("size", 60)), 200)))
                return
            if path == "/api/maps":
                self._json(self.app.maps(query.get("q", ""),
                                         int(query.get("offset", 0)), min(int(query.get("size", 40)), 200)))
                return
            if path == "/api/npcs":
                self._json(self.app.npcs(query.get("q", ""), min(int(query.get("size", 300)), 1000)))
                return
            m = re.fullmatch(r"/api/map/(\d+)/info", path)
            if m:
                payload = self.app.map_info(int(m.group(1)))
                if payload:
                    self._json(payload)
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/map/(\d+)/region\.png", path)
            if m:
                data = self.app.png_map_region(
                    int(m.group(1)), int(query.get("cx", 0)), int(query.get("cy", 0)),
                    min(int(query.get("w", 40)), 80), min(int(query.get("h", 30)), 60),
                    int(query.get("z", 1)))
                if data:
                    self._send(data, "image/png")
                else:
                    self._not_found()
                return
            m = re.fullmatch(r"/api/anim/(\d+)/actions", path)
            if m:
                anim = self.app.cat.sprite.anims.get(int(m.group(1)))
                if anim is None:
                    self._not_found()
                    return
                dirs = sorted({a.direction for a in anim})
                actions = sorted({a.action for a in anim})
                self._json({"anim": int(m.group(1)), "dirs": dirs, "actions": actions,
                            "frames": sum(len(a.frames) for a in anim)})
                return
            m = re.fullmatch(r"/api/anim/(\d+)/strip\.png", path)
            if m:
                data = self.app.png_anim(int(m.group(1)), int(query.get("dir", 0)),
                                         int(query.get("action", 0)), int(query.get("z", 2)))
                if data:
                    self._send(data, "image/png")
                else:
                    self._not_found()
                return
            self._not_found()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001
            self._json({"error": str(exc)}, status=500)

    def _send(self, payload: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        # HTML/JSON must never be cached while we iterate on the demo; textures
        # and packed binaries are content-addressed enough to cache.
        if content_type.startswith("image/"):
            self.send_header("Cache-Control", "public, max-age=3600")
        else:
            self.send_header("Cache-Control", "no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(payload)

    def _json(self, payload, status: int = 200) -> None:
        self._send(json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8", status)

    def _not_found(self) -> None:
        self._json({"error": "not found"}, status=404)


def serve(port: int = 8777, host: str = "127.0.0.1") -> None:
    app = BrowserApp()
    handler = type("BoundHandler", (Handler,), {"app": app})
    httpd = ThreadingHTTPServer((host, port), handler)
    print(f"asset browser: http://{host}:{port}/")
    print("Ctrl+C to stop")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        app.cat.close()
