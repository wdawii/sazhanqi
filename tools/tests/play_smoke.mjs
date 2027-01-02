// Headless smoke test for /play: runs the page script in a vm with stubbed
// canvas/Image, then drives ticks and asserts the world loads and moves.
import vm from 'node:vm';

const BASE = process.env.SA_BASE || 'http://127.0.0.1:8777';
const MOTION_MODE = process.env.SA_MOTION || 'full';
const MOTION_QUERY = MOTION_MODE === 'full' ? '&motion=full' : '';

const html = await fetch(BASE + '/play?noauto=1' + MOTION_QUERY).then(r => r.text());
const blocks = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
const script = blocks.sort((a, b) => b.length - a.length)[0];
// v8.54: character/pet columns are pinned top-left; bag is pinned top-right.
const menuStart = html.indexOf('<div id="classicMenu">');
const menuEnd = html.indexOf('<div id="menu">');
const menuHtml = menuStart >= 0 && menuEnd > menuStart ? html.slice(menuStart, menuEnd) : '';
const leftSide = menuHtml.indexOf('ui2-side ui2-left');
const rightSide = menuHtml.indexOf('ui2-side ui2-right');
const leftBlock = leftSide >= 0 && rightSide > leftSide ? menuHtml.slice(leftSide, rightSide) : '';
const rightBlock = rightSide >= 0 ? menuHtml.slice(rightSide) : '';
const cornersOk = menuHtml && leftBlock.includes('id="cmPanel"') && leftBlock.includes('id="petPanel"') &&
  !leftBlock.includes('id="bagPanel"') && rightBlock.includes('id="bagPanel"') && !rightBlock.includes('id="cmPanel"');
console.log('panel corners', JSON.stringify({ leftHasCharPet: leftBlock.includes('id="cmPanel"') && leftBlock.includes('id="petPanel"'),
  rightHasBag: rightBlock.includes('id="bagPanel"'), pinnedCss: html.includes('id="panel-fixed-corners-v854"') }));
if (!cornersOk || !html.includes('id="panel-fixed-corners-v854"') || !html.includes('flex-direction:row')) {
  console.log('FAIL: character/pet must be in the top-left column and bag in the top-right column with pinned-corner CSS'); process.exit(1);
}

// v8.56: the elephant buses are animated NPCs (graphic 100355); their original
// dir from bus.create must reach the direction-specific idle frame, not dir 0.
const busMap = await fetch(BASE + '/api/play/map/200').then(r => r.json());
const busNpcs = (busMap.npcs || []).filter(n => n.graphic === 100355 && Math.abs(n.e - 566) <= 2);
const busDir0 = await fetch(BASE + '/api/play/graphic/100355?dir=0').then(r => r.json());
const busDir6 = await fetch(BASE + '/api/play/graphic/100355?dir=6').then(r => r.json());
console.log('elephant bus', JSON.stringify({ n: busNpcs.length, dirs: busNpcs.map(n => n.dir), dir0: busDir0 && busDir0.image, dir6: busDir6 && busDir6.image }));
if (busNpcs.length < 2 || busNpcs.some(n => n.dir !== 6)) {
  console.log('FAIL: map-200 elephant buses must carry their original dir=6 facing'); process.exit(1);
}
if (!busDir6 || !busDir6.image || !busDir0 || busDir6.image === busDir0.image) {
  console.log('FAIL: animated bus graphic does not expose a distinct dir=6 idle frame'); process.exit(1);
}
if (!script.includes("'/api/play/graphic/' + x.graphic + '?dir=' + facing")) {
  console.log('FAIL: world NPC sprite loader does not request the NPC’s original facing'); process.exit(1);
}

const handlers = {};
const elements = new Map();
function el(id) {
  if (!elements.has(id)) {
    elements.set(id, {
      textContent: '', value: '', style: {}, hidden: false,
      classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
      dataset: {},
      appendChild() {},
      addEventListener() {},
      removeAttribute() {}, setAttribute() {}, getAttribute() { return null; },
      querySelector(sel) { return el(sel); }, querySelectorAll() { return []; },
      closest() { return null; },
      scrollTop: 0, scrollHeight: 0,
    });
  }
  return elements.get(id);
}

let drawCalls = 0;
const ctxTrace = { textCalls: 0, gradientCalls: 0, radialCalls: 0, texts: [], draws: [] };
const ctxStates = [];
const ctx = {
  trace: ctxTrace,
  imageSmoothingEnabled: true, imageSmoothingQuality: 'low', globalAlpha: 1, textAlign: 'left', font: '', fillStyle: '',
  setTransform() {}, scale() {}, clearRect() {}, fillRect() {},
  save() { ctxStates.push({ globalAlpha: this.globalAlpha, imageSmoothingEnabled: this.imageSmoothingEnabled, imageSmoothingQuality: this.imageSmoothingQuality }); },
  restore() { const s = ctxStates.pop(); if (s) Object.assign(this, s); },
  translate() {}, rotate() {}, stroke() {}, arc() {}, ellipse() {}, quadraticCurveTo() {},
  arcTo() {}, roundRect() {}, clip() {}, rect() {},
  drawImage(...args) { drawCalls++; ctxTrace.draws.push({ alpha: this.globalAlpha, w: args[3], h: args[4],
    x: args[1], y: args[2], src: args[0] && args[0]._src }); if (ctxTrace.draws.length > 4000) ctxTrace.draws.splice(0, 1000); },
  fillText(s) { ctxTrace.textCalls++; ctxTrace.texts.push(String(s)); }, strokeText(s) { ctxTrace.textCalls++; ctxTrace.texts.push(String(s)); }, measureText: s => ({ width: String(s).length * 6 }),
  beginPath() {}, moveTo() {}, lineTo() {}, closePath() {}, fill() {},
  createLinearGradient() { ctxTrace.gradientCalls++; return { addColorStop() {} }; },
  createRadialGradient() { ctxTrace.gradientCalls++; ctxTrace.radialCalls++; return { addColorStop() {} }; },
};

let rafCb = null;
const sandbox = {
  console,
  setTimeout, clearTimeout, Promise,
  performance: { now: () => Date.now() },
  innerWidth: 1280, innerHeight: 800, devicePixelRatio: 1,
  fetch: (url, opt) => fetch(url.startsWith('http') ? url : BASE + url, opt),
  Image: class {
    constructor() { this.width = 64; this.height = 47; this.complete = true; }
    set src(v) { this._src = v; setTimeout(() => this.onload && this.onload(), 0); }
    get src() { return this._src; }
  },
  document: {
    body: { classList: { add() {}, remove() {}, toggle() {} } },
    addEventListener() {}, removeEventListener() {},
    getElementById: id => id === 'game'
      ? { getContext: () => ctx, width: 0, height: 0, style: {}, addEventListener() {} }
      : el(id),
    querySelector: sel => el(sel),
    querySelectorAll: () => [],
    createElement: () => ({
      innerHTML: '', textContent: '', className: '', onclick: null, style: {},
      width: 0, height: 0, getContext: () => ctx,
      appendChild() {}, addEventListener() {},
      classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    }),
  },
  localStorage: {
    store: {},
    getItem(k) { return Object.prototype.hasOwnProperty.call(this.store, k) ? this.store[k] : null; },
    setItem(k, v) { this.store[k] = String(v); },
  },
  window: {
    devicePixelRatio: 1,
    addEventListener: (type, fn) => { handlers[type] = fn; },
  },
  requestAnimationFrame: cb => { rafCb = cb; return 1; },
  innerWidth: 1280, innerHeight: 800,
  location: { search: '?noauto=1' + MOTION_QUERY },
};
sandbox.globalThis = sandbox;
const context = vm.createContext(sandbox);
vm.runInContext(script, context, { filename: 'play.js' });

async function waitReady(timeout = 30000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    if (vm.runInContext('S.ready', context)) return true;
    await new Promise(r => setTimeout(r, 100));
  }
  return false;
}

async function waitPlayerDirs(timeout = 15000) {
  const deadline = Date.now() + timeout;
  let dirs = [];
  while (Date.now() < deadline) {
    dirs = JSON.parse(vm.runInContext(
      "JSON.stringify([0,1,2,3,4,5,6,7].filter(d => { const a = S.anims[d]; return !!(a && a.walk && a.walk.length && a.idle); }))",
      context));
    if (dirs.length === 8) return dirs;
    await new Promise(r => setTimeout(r, 50));
  }
  return dirs;
}

const ok = await waitReady();
if (!ok) {
  console.log('FAIL: world never became ready');
  console.log(vm.runInContext('document.getElementById("loadTxt").textContent', context));
  process.exit(1);
}
const preloadDirs = await waitPlayerDirs();
console.log('player anim preload:', JSON.stringify({ dirs: preloadDirs }));
if (preloadDirs.length !== 8) { console.log('FAIL: all eight player facings were not preloaded after world boot'); process.exit(1); }
const preloadGate = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const p = S.player;
  for (const [de, ds] of [[1,0],[-1,0],[0,1],[0,-1]]) {
    const ne = p.e + de, ns = p.s + ds, dir = dirForDelta(de, ds);
    if (!walkable(ne, ns) || !S.anims[dir]) continue;
    const saved = S.anims[dir], beforeDir = p.dir;
    delete S.anims[dir];
    S.path = [{ e: ne, s: ns }];
    continuePath();
    const clickWaited = S.path.length === 1 && !p.moving;
    const inFlight = PLAYER_ANIM_LOADS.has(playerAnimId() + ':' + dir);
    const started = stepTo(de, ds, dir);
    const moveRefused = started === false && !p.moving && p.dir === beforeDir;
    S.anims[dir] = saved;
    S.path = [];
    return { dir: dir, clickWaited: clickWaited, inFlight: inFlight, moveRefused: moveRefused };
  }
  return { skipped: true };
})())`, context));
console.log('player anim gate:', JSON.stringify(preloadGate));
if (preloadGate.skipped || !preloadGate.clickWaited || !preloadGate.inFlight || !preloadGate.moveRefused) {
  console.log('FAIL: movement must wait for the next facing walk frames instead of translating a static sprite');
  process.exit(1);
}
// v8.55: world map and battle share the fixed 1.1× view (+10% from the old 1× lock).
const zoomInfo = JSON.parse(vm.runInContext("JSON.stringify({zoom:S.zoom, level:S.zoomLevel, levels:ZOOM_LEVELS, vw:S.vw, vh:S.vh, label:document.getElementById('zoomLabel').textContent, stored:localStorage.getItem('sa_zoom')})", context));
console.log('zoom:', JSON.stringify(zoomInfo));
if (Math.abs(zoomInfo.zoom - 1.1) > 1e-9 || Math.abs(zoomInfo.level - 1.1) > 1e-9 || zoomInfo.levels.length !== 1 || Math.abs(zoomInfo.levels[0] - 1.1) > 1e-9 ||
    !zoomInfo.label.includes('1.1') || zoomInfo.stored !== '1.1' || !html.includes('title="画面缩放固定为 1.1×"')) {
  console.log('FAIL: fixed 1.1x zoom is not applied to the view / zoom label / storage'); process.exit(1);
}
if (Math.abs(zoomInfo.vw * 1.1 - 1280) > 1e-6 || Math.abs(zoomInfo.vh * 1.1 - 800) > 1e-6) {
  console.log('FAIL: zoomed viewport does not preserve the 1280x800 canvas mapping'); process.exit(1);
}
if (!/function draw\(\) \{[\s\S]{0,700}?const sc = S\.zoom \* S\.dpr;/.test(script) ||
    !/function drawBattle\(\) \{[\s\S]{0,700}?const sc = S\.zoom \* S\.dpr;/.test(script)) {
  console.log('FAIL: world draw and drawBattle must both use S.zoom * S.dpr'); process.exit(1);
}
vm.runInContext("zoomStep(1); zoomStep(-1);", context);
const zoomLocked = JSON.parse(vm.runInContext("JSON.stringify({zoom:S.zoom, level:S.zoomLevel, label:document.getElementById('zoomLabel').textContent, stored:localStorage.getItem('sa_zoom')})", context));
if (Math.abs(zoomLocked.zoom - 1.1) > 1e-9 || !zoomLocked.label.includes('1.1') || zoomLocked.stored !== '1.1') {
  console.log('FAIL: zoom is not locked at 1.1x through buttons/wheel/+/-'); process.exit(1);
}
// v8.45: human starts with 20 primary points; allocate a balanced test build.
const primary = vm.runInContext('JSON.stringify({vital:P.vital,str:P.str,tough:P.tough,dex:P.dex,points:P.points})', context);
console.log('primary', primary);
vm.runInContext("P.vital=5;P.str=5;P.tough=5;P.dex=5;P.points=0;recalcPlayerStats({fullHeal:true});closeMenu();", context);
console.log('player derived', vm.runInContext("JSON.stringify({hp:P.maxhp,atk:P.attack,def:P.defence,agi:P.agility,arm:P.equip&&P.equip.arm&&P.equip.arm.name})", context));

const dims = vm.runInContext('[S.W,S.H,S.mapId,Object.keys(S.tiles).length,S.npcs.length,S.warps.length]', context);
console.log('map', dims);

// draw one frame
rafCb(Date.now());
console.log('drawCalls after one frame:', drawCalls);
if (drawCalls < 50) { console.log('FAIL: too few tiles drawn'); process.exit(1); }
const worldTweaks = JSON.parse(vm.runInContext(`JSON.stringify({tileMs:TILE_MS,speedGain:240/TILE_MS,npcBob:draw.toString().includes('Math.sin(S.idlePhase / 700'),idleScale:IDLE_FREQUENCY_SCALE,idleSlow:IDLE_FREQUENCY_SCALE*100})`, context));
console.log('world tweaks:', JSON.stringify(worldTweaks));
const motionModeProbe = JSON.parse(vm.runInContext(`JSON.stringify({full:BATTLE_MOTION_FULL,scale:IDLE_FREQUENCY_SCALE})`, context));
if (motionModeProbe.full !== (MOTION_MODE === 'full') || motionModeProbe.scale !== 1) { console.log('FAIL: smoke motion mode or restored idle speed mismatch'); process.exit(1); }
if (worldTweaks.tileMs !== 160 || worldTweaks.speedGain !== 1.5 || worldTweaks.npcBob || worldTweaks.idleScale !== 1 || worldTweaks.idleSlow !== 100) {
  console.log('FAIL: expected 1.5x world walking speed, no NPC/sign bob, and restored 1.0x idle breathing frequency'); process.exit(1);
}
const idleTimingProbe = JSON.parse(vm.runInContext(`(() => {
  const set = {idleFrames:['a','b','c'], idle:['a'], idleMs:100};
  return JSON.stringify({old100:pingPong(set.idleFrames,100/100), new100:idleFrame(set,100), new200:idleFrame(set,200)});
})()`, context));
console.log('idle timing:', JSON.stringify(idleTimingProbe));
if (idleTimingProbe.old100 !== 'b' || idleTimingProbe.new100 !== 'b' || idleTimingProbe.new200 !== 'c') {
  console.log('FAIL: idle/breathing frames were not restored to original frequency'); process.exit(1);
}
const overheadProbe = JSON.parse(vm.runInContext(`(() => {
  const t0 = {text:ctx.trace.textCalls, grad:ctx.trace.gradientCalls, radial:ctx.trace.radialCalls, texts:ctx.trace.texts.length};
  const ep = drawUnitPlate({cx:200,dy:140}, '长名字敌人', 9, 25, 100, {tone:'enemy'});
  const enemyTexts = ctx.trace.texts.slice(t0.texts);
  const t1 = {text:ctx.trace.textCalls, grad:ctx.trace.gradientCalls, radial:ctx.trace.radialCalls, texts:ctx.trace.texts.length};
  const pp = drawUnitPlate({cx:200,dy:140}, '长名字玩家', 5, 26, 35, {tone:'player',player:true,mp:7,maxmp:20});
  const playerTexts = ctx.trace.texts.slice(t1.texts);
  const t2 = {text:ctx.trace.textCalls, grad:ctx.trace.gradientCalls, radial:ctx.trace.radialCalls, texts:ctx.trace.texts.length};
  return JSON.stringify({enemy:ep, player:pp, enemyText:t1.text-t0.text, enemyGrad:t1.grad-t0.grad,
    playerText:t2.text-t1.text, playerGrad:t2.grad-t1.grad, enemyTexts, playerTexts,
    enemyIcons:battleElementIconLayout({}).length, playerIcons:battleElementIconLayout(P).length,
    enemyRadial:t1.radial-t0.radial, playerRadial:t2.radial-t1.radial,
    enemyAboveBar:ep.y < Math.round(140 - 5.2 - 6)});
})()`, context));
console.log('overhead meters:', JSON.stringify(overheadProbe));
if (overheadProbe.enemyText !== 0 || overheadProbe.playerText !== 0 ||
    overheadProbe.enemyGrad !== overheadProbe.enemyIcons + 1 ||
    overheadProbe.playerGrad !== overheadProbe.playerIcons + 2 ||
    overheadProbe.enemyRadial !== overheadProbe.enemyIcons ||
    overheadProbe.playerRadial !== overheadProbe.playerIcons ||
    !overheadProbe.enemyAboveBar || overheadProbe.enemy.hasMana || !overheadProbe.player.hasMana ||
    !(overheadProbe.enemy.h < overheadProbe.player.h)) {
  console.log('FAIL: overhead plates must draw HP/MP meters plus element emblem icons above the HP bar without name/level/value text'); process.exit(1);
}
const elementIconProbe = JSON.parse(vm.runInContext(`JSON.stringify({
  single: battleElementIconLayout({elements:{earth:10,water:0,fire:0,wind:0}}),
  equal: battleElementIconLayout({elements:{earth:0,water:5,fire:5,wind:0}}),
  weighted: battleElementIconLayout({elements:{earth:0,water:3,fire:7,wind:0}}),
  reversed: battleElementIconLayout({elements:{earth:10,water:0,fire:0,wind:0},reversed:true})
})`, context));
console.log('element icon layout:', JSON.stringify(elementIconProbe));
if (elementIconProbe.single.length !== 1 || elementIconProbe.single[0].key !== 'earth' || elementIconProbe.single[0].size !== 24 ||
    elementIconProbe.equal.length !== 2 || elementIconProbe.equal.map(i => i.size).join(',') !== '24,24' ||
    elementIconProbe.equal.map(i => i.key).join(',') !== 'water,fire' ||
    elementIconProbe.weighted.length !== 2 || elementIconProbe.weighted.map(i => i.size).join(',') !== '24,20' ||
    elementIconProbe.weighted.map(i => i.key).join(',') !== 'fire,water' ||
    elementIconProbe.reversed.length !== 1 || elementIconProbe.reversed[0].key !== 'fire') {
  console.log('FAIL: element icons must follow single / equal-dual / weighted-dual sizing rules and effective elements'); process.exit(1);
}
const tooltipProbe = JSON.parse(vm.runInContext(`(() => {
  const e = {name:'测试怪',level:9,hp:25,max_hp:100,anim:100250};
  const ed = unitTooltipData({kind:'enemy',unit:e});
  const pd = unitTooltipData({kind:'player',unit:P});
  const pt = unitTooltipData({kind:'pet',unit:P.pets[0]});
  return JSON.stringify({enemy:ed,player:pd,pet:pt,expected:{hp:P.hp + ' / ' + P.maxhp, mp:P.mp + ' / ' + P.maxmp, petHp:P.pets[0].hp + ' / ' + P.pets[0].max_hp}});
})()`, context));
console.log('tooltip stats:', JSON.stringify({enemy:{title:tooltipProbe.enemy.title,sub:tooltipProbe.enemy.sub,stats:tooltipProbe.enemy.stats},
  player:{title:tooltipProbe.player.title,sub:tooltipProbe.player.sub,stats:tooltipProbe.player.stats},
  pet:{title:tooltipProbe.pet.title,sub:tooltipProbe.pet.sub,stats:tooltipProbe.pet.stats}}));
if (tooltipProbe.enemy.title !== '测试怪' || !tooltipProbe.enemy.sub.includes('Lv9') || tooltipProbe.enemy.stats[0].value !== '25 / 100' ||
    !tooltipProbe.player.sub.includes('Lv') || tooltipProbe.player.stats[0].value !== tooltipProbe.expected.hp ||
    tooltipProbe.player.stats[1].value !== tooltipProbe.expected.mp || !tooltipProbe.pet.sub.includes('Lv') ||
    tooltipProbe.pet.stats[0].value !== tooltipProbe.expected.petHp) {
  console.log('FAIL: tooltip must include unit name, level and exact HP/MP values'); process.exit(1);
}

// Startup autosave: a freshly rolled starter must be written immediately (not
// only at the first battle / unload), otherwise each new launch rerolls it.
await new Promise(r => setTimeout(r, 500));
const firstAutosave = JSON.parse(vm.runInContext("localStorage.getItem('sa_save') || 'null'", context));
const firstLivePet = JSON.parse(vm.runInContext("JSON.stringify(P.pets[0] || null)", context));
console.log('startup autosave:', JSON.stringify(firstAutosave && {map:firstAutosave.map,pets:firstAutosave.P.pets.map(p=>({name:p.name,uid:p.uid,seed:p.growthSeed,source:p.growthSource}))}));
if (!firstAutosave || !firstAutosave.P || !firstAutosave.P.pets || !firstAutosave.P.pets.length || !firstLivePet ||
    !firstLivePet.uid || firstAutosave.P.pets[0].uid !== firstLivePet.uid ||
    firstAutosave.P.pets[0].growthSeed !== firstLivePet.growthSeed ||
    JSON.stringify(firstAutosave.P.pets[0].growth) !== JSON.stringify(firstLivePet.growth)) {
  console.log('FAIL: refreshed/new starter was not frozen by startup autosave'); process.exit(1);
}

// Full world atlas: wild lists are generated from the game-content database's
// map_wild_species / encounter members, not from the raw region pool.
const atlasResp = await fetch(BASE + '/api/play/world');
const atlas = await atlasResp.json();
const atlas100 = (atlas.maps || []).find(m => m.id === 100);
const atlas400 = (atlas.maps || []).find(m => m.id === 400);
const atlas200 = (atlas.maps || []).find(m => m.id === 200);
console.log('world atlas:', JSON.stringify({maps:(atlas.maps || []).length, regions:(atlas.regions || []).length, summary:atlas.summary,
  m100: atlas100 && {name:atlas100.name, region:atlas100.region, wild:atlas100.wild.length, first:atlas100.wild.slice(0,5).map(w=>w.name)},
  m400: atlas400 && {name:atlas400.name, region:atlas400.region, wild:atlas400.wild.length, first:atlas400.wild.slice(0,5).map(w=>w.name)},
  m200: atlas200 && {name:atlas200.name, region:atlas200.region, wild:atlas200.wild.length, first:atlas200.wild.slice(0,5).map(w=>w.name)}}));
const fullWorld = (atlas.maps || []).length > 100;
const atlasBad = !atlasResp.ok || !atlas100 || atlas100.wild.length < 10 || !atlas100.wild.some(w => w.name === '修宝');
const secondRegionBad = fullWorld && (!atlas400 || atlas400.wild.length < 1 || JSON.stringify(atlas100.wild.map(w=>w.name)) === JSON.stringify(atlas400.wild.map(w=>w.name)));
if (atlasBad || secondRegionBad) {
  console.log('FAIL: world atlas or regional wild-pet pools missing'); process.exit(1);
}
const gameEncounterResponse = await fetch(BASE + '/api/play/encounter/100/250/160?lv=1');
const gameEncounter = await gameEncounterResponse.json();
if (!gameEncounterResponse.ok || !gameEncounter.enemies || !gameEncounter.enemies.length ||
    gameEncounter.zone.id !== 49 || gameEncounter.enemies.length > gameEncounter.zone.max_enemies ||
    gameEncounter.wildRule.group_id !== 6001 ||
    !gameEncounter.enemies.every(e => e.level_min === 1 && e.level_max === 2 &&
      e.level >= e.level_min && e.level <= e.level_max && e.anim)) {
  console.log('FAIL: zone49 must roll the all-monster pool at player level ±1'); process.exit(1);
}
for (const [e,s,label,zoneId] of [
  [706,488,'Samgir east gate',21],
  [565,482,'Samgir west',24],
  [606,561,'Samgir farm',65],
]) {
  const r = await fetch(BASE + '/api/play/encounter/100/' + e + '/' + s + '?lv=1');
  const d = r.ok ? await r.json() : null;
  if (!r.ok || !d || !d.enemies || !d.enemies.length || d.zone.id !== zoneId ||
      d.wildRule.group_id !== 6001 ||
      !d.enemies.every(e => e.level_min === 1 && e.level_max === 2 &&
        e.level >= e.level_min && e.level <= e.level_max && e.anim)) {
    console.log('FAIL: Samgir outskirts encounter missing or wrong: ' + label); process.exit(1);
  }
}
const noWildVillage = await fetch(BASE + '/api/play/encounter/1000/50/116?lv=1');
if (noWildVillage.status !== 404) { console.log('FAIL: village map1000 must have no wild encounter zone'); process.exit(1); }
const outsideTestEncounter = await fetch(BASE + '/api/play/test-encounter/126,128?lv=1');
if (outsideTestEncounter.status !== 404) {
  console.log('FAIL: animals outside the game-content DB still accepted by test encounter'); process.exit(1);
}
const gameTestEncounter = await fetch(BASE + '/api/play/test-encounter/251,261?lv=1');
if (!gameTestEncounter.ok) { console.log('FAIL: fixed test encounter missing'); process.exit(1); }
const noWildInn = await fetch(BASE + '/api/play/encounter/1000/50/116?lv=1');
if (noWildInn.status !== 404) { console.log('FAIL: original village map1000 has no wild encounter zone'); process.exit(1); }
// Static NPC numbers below 100000 are map-image ids.  They must resolve through
// the map-id index, not through the colliding animation-frame record index.
const npcPictureIds = [];
for (const gid of [16017, 16065, 16209, 16027, 16039]) {
  const gr = await fetch(BASE + '/api/play/graphic/' + gid);
  const gj = gr.ok ? await gr.json() : null;
  if (!gj || !gj.image) { console.log('FAIL: legacy NPC graphic unresolved', gid); process.exit(1); }
  npcPictureIds.push(gj.image);
}
console.log('legacy NPC pictures:', JSON.stringify(npcPictureIds));
if (new Set(npcPictureIds).size < 5 || npcPictureIds.includes(16289)) {
  console.log('FAIL: legacy NPCs collapsed onto the same player frame'); process.exit(1);
}
const meatMap = await (await fetch(BASE + '/api/play/map/1004')).json();
const meatNpc = (meatMap.npcs || []).find(n => n.e === 17 && n.s === 13);
console.log('Samgir meat shop:', JSON.stringify({mapName:meatMap.name, npc:meatNpc}));
if (!meatNpc || !String(meatNpc.name || '').includes('肉店') || meatNpc.kind !== 'shop' || meatNpc.graphic !== 16054) {
  console.log('FAIL: Samgir meat-shop NPC missing from multi-block create script'); process.exit(1);
}
const meatTrade = await (await fetch(BASE + '/api/play/npc/1004/17/13')).json();
if (!meatTrade.trade || meatTrade.shop.length !== 4 || meatTrade.trade.special_ranges.length !== 1) {
  console.log('FAIL: meat merchant did not include trade rates / full goods'); process.exit(1);
}
vm.runInContext('globalThis.__meatTrade = ' + JSON.stringify(meatTrade) + ';', context);
const menuProbe = JSON.parse(vm.runInContext(`(() => {
  globalThis.__npcMenuButtons = [];
  const bar = document.getElementById('dlgActions');
  bar.appendChild = function(node) { __npcMenuButtons.push(node); };
  showDialog(__meatTrade);
  globalThis.__savedTrade = NPC_TRADE;
  const labels = __npcMenuButtons.map(b => b.textContent);
  const pricing = {
    meat: npcMerchantPrice({id:2344, price:12}, __meatTrade.trade),
    herb: npcMerchantPrice({id:2080, price:15}, __meatTrade.trade),
    zeroCostQuest: npcMerchantPrice({id:18538, price:0}, __meatTrade.trade),
    ordinaryShopRate: npcMerchantPrice({id:0, price:65}, {sell_rate:0.2})
  };
  return JSON.stringify({labels, pricing, mode:__savedTrade.mode, shopEmpty:document.getElementById('dlgShop').innerHTML === ''});
})()`, context));
console.log('NPC trade menu:', JSON.stringify(menuProbe));
if (JSON.stringify(menuProbe.labels) !== JSON.stringify(['买东西','卖东西','离开']) || menuProbe.mode !== 'menu' ||
    menuProbe.pricing.meat !== 6 || menuProbe.pricing.herb !== 15 || menuProbe.pricing.zeroCostQuest !== 0 || menuProbe.pricing.ordinaryShopRate !== 13) {
  console.log('FAIL: merchant must greet first, offer buy/sell/leave and quote per-merchant rates'); process.exit(1);
}
vm.runInContext('closeDialog();', context);
const sellProbe = JSON.parse(vm.runInContext(`(() => {
  globalThis.__savedForTrade = {gold:P.gold, inventory:P.inventory, items:M.items, equip:P.equip, potions:P.potions};
  P.gold = 100; P.equip = {}; P.potions = 2;
  P.inventory = [{id:2080,count:2},{id:2344,count:1},{id:18538,count:1},{id:1254,count:1},{id:0,count:1}];
  M.items = {
    2080:{id:2080,name:'药草1',price:15},
    2344:{id:2344,name:'小的肉',price:12},
    18538:{id:18538,name:'萨姆吉尔的勾玉',price:0},
    1254:{id:1254,name:'哈梅拉斯石笛',price:300},
    0:{id:0,name:'小斧头',price:65}
  };
  NPC_TRADE = {data:__meatTrade, mode:'sell', msg:''};
  sellToNpc(2080);   // herb 15
  sellToNpc(18538);  // zero-cost quest item must not be sold
  sellToNpc(2344);   // raw meat: special_rate 0.5 => 6
  sellToNpc(1254);   // flute merchant type is not restricted => 300
  sellToNpc(0);      // weapon type is not restricted => 65
  return JSON.stringify({gold:P.gold, inventory:P.inventory, msg:NPC_TRADE.msg, mode:NPC_TRADE.mode});
})()`, context));
console.log('NPC sell flow:', JSON.stringify(sellProbe));
if (sellProbe.gold !== 486 || sellProbe.mode !== 'sell' ||
    JSON.stringify(sellProbe.inventory) !== JSON.stringify([{id:2080,count:1},{id:18538,count:1}])) {
  console.log('FAIL: merchant must buy every sellable item type and refuse zero-cost quest items'); process.exit(1);
}
vm.runInContext(`closeDialog(); P.gold=__savedForTrade.gold; P.inventory=__savedForTrade.inventory; M.items=__savedForTrade.items; P.equip=__savedForTrade.equip; P.potions=__savedForTrade.potions;`, context);
const petGrowthProbe = JSON.parse(vm.runInContext(`(() => {
  const fam = familyForAnim(100250);
  const mean = petGrowthFor(fam, 1) || fam.growth;
  const growth = rollPetGrowth(mean, 12345, PET_GROWTH_VARIATION.normal);
  const p = makePet('随机成长测试', 100250, 10, 1, {
    growth, initial:{hp:29,attack:5,defence:4,agility:3}, growthSeed:12345,
    growthVersion:PET_GROWTH_VERSION, growthSource:'family'
  });
  const frozen = JSON.stringify(p.growth);
  for (let i = 0; i < 8; i++) applyFamilyStats(p, true);
  const q = makePet('捕获保留测试', 100250, 10, 1, {growth:p.growth, initial:p.initial, growthSeed:p.growthSeed,
    growthVersion:p.growthVersion, growthSource:p.growthSource});
  return JSON.stringify({growth, stats:{max_hp:p.max_hp,attack:p.attack,defence:p.defence,agility:p.agility},
    uid:!!p.uid, uidDistinct:p.uid !== q.uid, stable:frozen === JSON.stringify(p.growth),
    captureKeepsGrowth:JSON.stringify(q.growth) === JSON.stringify(p.growth), captureKeepsSeed:q.growthSeed === 12345,
    differentSeed:JSON.stringify(rollPetGrowth(mean, 12346, PET_GROWTH_VARIATION.normal)) !== JSON.stringify(growth)});
})()`, context));
console.log('random pet growth:', JSON.stringify(petGrowthProbe));
if (petGrowthProbe.growth.hp !== 9.066 || petGrowthProbe.growth.attack !== 1.4594 || petGrowthProbe.growth.defence !== 1.5981 || petGrowthProbe.growth.agility !== 1.3874 ||
    JSON.stringify(petGrowthProbe.stats) !== JSON.stringify({max_hp:111,attack:18,defence:18,agility:15}) ||
    !petGrowthProbe.uid || !petGrowthProbe.uidDistinct || !petGrowthProbe.stable || !petGrowthProbe.captureKeepsGrowth || !petGrowthProbe.captureKeepsSeed || !petGrowthProbe.differentSeed) {
  console.log('FAIL: per-pet growth roll is not deterministic/stable or capture rerolled it'); process.exit(1);
}
const legacyPetProbe = JSON.parse(vm.runInContext(`(() => {
  const fam = familyForAnim(100250), mean = petGrowthFor(fam, 1);
  const legacy = {name:'旧存档乌力', anim:100250, monsterId:1, level:7, hp:22};
  ensurePetGrowth(legacy); applyFamilyStats(legacy, false);
  const locked = JSON.stringify(legacy.growth), uid = legacy.uid;
  ensurePetGrowth(legacy); applyFamilyStats(legacy, false);
  return JSON.stringify({sameMean: PET_GROWTH_KEYS.every(k => legacy.growth[k] === mean[k]),
    source:legacy.growthSource, seed:legacy.growthSeed, uidStable:!!uid && uid === legacy.uid,
    locked:locked === JSON.stringify(legacy.growth), attack:legacy.attack,
    expected:petStatsAtLevel(legacy.initial, legacy.growth, 7).attack});
})()`, context));
console.log('legacy pet growth lock:', JSON.stringify(legacyPetProbe));
if (!legacyPetProbe.sameMean || legacyPetProbe.source !== 'legacy-mean' || legacyPetProbe.seed !== 0 || !legacyPetProbe.uidStable ||
    !legacyPetProbe.locked || legacyPetProbe.attack !== legacyPetProbe.expected) {
  console.log('FAIL: old-save pets must lock their mean growth without rerolling'); process.exit(1);
}

// Weapon appearance: equipping a different weapon type must swap the player's
// world sprite to its matching retail 2.5 animation set and invalidate caches.
async function equipAndCheckAppearance(type, expected) {
  vm.runInContext(`equipItem(${910000 + type}, ${JSON.stringify({ name: '测试武器', type: type, attack: 1, defence: 0, agility: 0, hp: 0, mp: 0, price: 1 })})`, context);
  const deadline = Date.now() + 8000;
  let state = null;
  while (Date.now() < deadline) {
    state = JSON.parse(vm.runInContext("JSON.stringify({id:playerAnimId(),cached:!!(S.anims[S.dir]&&S.anims[S.dir].idle&&S.anims[S.dir].walk&&S.anims[S.dir].walk.length),battleSetCleared:!B.playerSet})", context));
    if (state.id === expected && state.cached) break;
    await new Promise(r => setTimeout(r, 100));
  }
  console.log('weapon appearance', type, '->', JSON.stringify(state));
  if (!state || state.id !== expected || !state.cached || !state.battleSetCleared) {
    console.log('FAIL: weapon appearance did not change/load for weapon type ' + type); process.exit(1);
  }
  return vm.runInContext("((S.anims[S.dir]||{}).walk||[]).map(f=>f.im.src).slice(0,4).join('|')", context);
}
const startArmAnim = vm.runInContext('playerAnimId()', context);
if (startArmAnim !== 100021) { console.log('FAIL: starter axe should use player anim 100021, got ' + startArmAnim); process.exit(1); }
const axeFrames = await equipAndCheckAppearance(1, 100021);
const clubFrames = await equipAndCheckAppearance(2, 100022);
const rangedFrames = await equipAndCheckAppearance(4, 100024);
if (clubFrames === axeFrames || rangedFrames === clubFrames) { console.log('FAIL: equipped weapon appearance frames did not change'); process.exit(1); }
await equipAndCheckAppearance(3, 100023);
await equipAndCheckAppearance(0, 100020);
await equipAndCheckAppearance(17, 100024); // boomerang aliases the only retail ranged pose (bow)
await equipAndCheckAppearance(18, 100021); // thrown axe aliases retail axe pose
vm.runInContext("unequipPlayerSlot('arm')", context);
for (let i = 0; i < 80 && vm.runInContext("!(playerAnimId()===100020 && S.anims[S.dir] && S.anims[S.dir].idle)", context); i++) await new Promise(r => setTimeout(r, 100));
if (vm.runInContext('playerAnimId()', context) !== 100020) { console.log('FAIL: unequipping weapon did not switch to unarmed appearance'); process.exit(1); }
vm.runInContext("P.equip.arm=Object.assign({},STARTER_ARM); recalcPlayerStats({fullHeal:true}); refreshPlayerAppearance();", context);
for (let i = 0; i < 80 && vm.runInContext("!(playerAnimId()===100021 && S.anims[S.dir] && S.anims[S.dir].idle)", context); i++) await new Promise(r => setTimeout(r, 100));
if (vm.runInContext('playerAnimId()', context) !== 100021) { console.log('FAIL: re-equipping starter axe did not restore appearance'); process.exit(1); }
await waitPlayerDirs();

// walk right for ~1.2s of ticks
const start = vm.runInContext('[S.player.e,S.player.s]', context);
vm.runInContext("S.keys['d']=true", context);
let t = Date.now();
for (let i = 0; i < 30; i++) { t += 50; rafCb(t); await new Promise(r => setTimeout(r, 5)); }
vm.runInContext("S.keys['d']=false", context);
const moved = vm.runInContext('[S.player.e,S.player.s]', context);
console.log('player', start, '->', moved);
if (moved[0] === start[0] && moved[1] === start[1]) { console.log('FAIL: player did not move'); process.exit(1); }

// warp: stand on a known portal cell and trigger the transition
vm.runInContext("globalThis.__playerAnimBeforeWarp = S.anims[0];", context);
vm.runInContext("S.player.e=67; S.player.s=108; S.player.moving=null; checkWarp();", context);
const ok2 = await waitReady();
const mapAfter = vm.runInContext('S.mapId', context);
console.log('warp ->', mapAfter, 'ready', ok2);
if (!ok2 || mapAfter !== 1002) { console.log('FAIL: warp did not change map'); process.exit(1); }
const keptPlayerAnim = vm.runInContext("S.anims[0] === globalThis.__playerAnimBeforeWarp", context);
console.log('player anim cache across warp:', keptPlayerAnim);
if (!keptPlayerAnim) { console.log('FAIL: player facing animation cache was cleared on map change'); process.exit(1); }
vm.runInContext("delete globalThis.__playerAnimBeforeWarp;", context);
rafCb(Date.now());
console.log('draw calls after warp:', drawCalls);

// battle: load the island map at game-content zone49 and fight
await vm.runInContext('loadMap(100,{e:250,s:160})', context);
await waitReady();
// v8.94: upright overworld objects that cover the player fade to a ghost alpha
// and recover once the player stands in front. Use a real tree on map100.
const maskGeometryProbe = JSON.parse(vm.runInContext(`(() => {
  const make = (size, points) => {
    const mask = new Uint8Array(size * size);
    let left = size, top = size, right = -1, bottom = -1, count = 0;
    for (const [x, y] of points) {
      mask[y * size + x] = 1; count++;
      if (x < left) left = x; if (x > right) right = x;
      if (y < top) top = y; if (y > bottom) bottom = y;
    }
    return {mask:mask, width:size, height:size, left:left, top:top,
      right:right + 1, bottom:bottom + 1, count:count};
  };
  const L = make(5, [[0,0],[1,0],[2,0],[3,0],[4,0],[0,1],[0,2],[0,3],[0,4]]);
  const inner = make(5, [[2,2],[3,2],[4,2],[2,3],[3,3],[4,3],[2,4],[3,4],[4,4]]);
  const all = [];
  for (let y = 0; y < 5; y++) for (let x = 0; x < 5; x++) all.push([x,y]);
  const full = make(5, all);
  const actor = {e:1, s:-1, fx:0, fy:-48, x:0, y:0, w:5, h:5};
  const part = {e:0, s:0, sx:0, sy:0, ax:1, ay:1, prio:0, hit:0,
    x:0, y:0, w:5, h:5, img:{src:'test-occluder-mask'}};
  OCCLUDER_MASK_CACHE.set('test-occluder-mask|5x5', inner);
  const depthOnly = partCoversChar(part, actor);
  const disjoint = partOverlapsPlayer(part, actor, L);
  const overlapping = partOverlapsPlayer(part, actor, full);
  OCCLUDER_MASK_CACHE.delete('test-occluder-mask|5x5');
  return JSON.stringify({bboxOverlaps:L.left < inner.right && L.right > inner.left &&
    L.top < inner.bottom && L.bottom > inner.top, disjointOpaque:opaqueMasksOverlap(L,0,0,inner,0,0),
    overlappingOpaque:opaqueMasksOverlap(full,0,0,inner,0,0), depthOnly:depthOnly,
    predicateRejectsDisjoint:disjoint, predicateAcceptsOverlap:overlapping,
    minPixels:OCCLUDER_MIN_PIXELS});
})()`, context));
console.log('occluder mask geometry:', JSON.stringify(maskGeometryProbe));
if (!maskGeometryProbe.bboxOverlaps || maskGeometryProbe.disjointOpaque ||
    !maskGeometryProbe.overlappingOpaque || !maskGeometryProbe.depthOnly ||
    maskGeometryProbe.predicateRejectsDisjoint || !maskGeometryProbe.predicateAcceptsOverlap) {
  console.log('FAIL: occluder fade must require real opaque pixel overlap, not only depth bounds');
  process.exit(1);
}
const worldOcclusionProbe = JSON.parse(await vm.runInContext(`(async () => {
  const old = {e:S.player.e, s:S.player.s, moving:S.player.moving};
  const treeE = 634, treeS = 149, treeTid = 11026;
  const behind = {e:636, s:147}, front = {e:633, s:149};
  const meta = S.tileMeta[String(treeTid)];
  if (!meta) return JSON.stringify({meta:false});
  const part = {e:treeE, s:treeS, sx:(treeE + treeS) * HALF_W, sy:(treeS - treeE) * HALF_H,
    ax:Math.max(1, meta[6] || 1), ay:Math.max(1, meta[7] || 1), prio:meta[8] || 0, hit:meta[5]};
  const actorFor = cell => ({e:cell.e, s:cell.s, fx:(cell.e + cell.s) * HALF_W, fy:(cell.s - cell.e) * HALF_H});
  const coversBehind = partCoversChar(part, actorFor(behind));
  const coversFront = partCoversChar(part, actorFor(front));
  const walkBehind = walkable(behind.e, behind.s);
  const walkFront = walkable(front.e, front.s);
  await ensureTile(String(treeTid));
  const measure = cell => {
    S.player.moving = null; S.player.e = cell.e; S.player.s = cell.s; placePlayer();
    for (let i = 0; i < 8; i++) { S.dt = 50; draw(); }
    ctx.trace.draws.length = 0;
    S.dt = 50; draw();
    const x = Math.round((treeE + treeS) * HALF_W - S.camX + (meta[0] || 0));
    const y = Math.round((treeS - treeE) * HALF_H - S.camY + (meta[1] || 0));
    const hits = ctx.trace.draws.filter(d => d.src === '/api/play/tile/' + treeTid + '.png?v=877' &&
      d.x === x && d.y === y);
    return {x:x, y:y, count:hits.length, alphas:hits.map(d => Math.round(d.alpha * 1000) / 1000),
      alpha:hits.length ? Math.min.apply(null, hits.map(d => d.alpha)) : null};
  };
  let behindResult = null, frontResult = null, error = '';
  try {
    behindResult = measure(behind);
    frontResult = measure(front);
  } catch (e) { error = String(e && e.stack || e); }
  finally {
    Object.assign(S.player, old);
    placePlayer();
    S.occluderFade = new Map();
    S.dt = 16.7;
  }
  return JSON.stringify({treeTid:treeTid, treeAt:[treeE,treeS], coversBehind:coversBehind,
    coversFront:coversFront, walkBehind:walkBehind, walkFront:walkFront,
    behind:behindResult, front:frontResult, error:error,
    fadeAlpha:OCCLUDER_FADE_ALPHA, fadeMs:OCCLUDER_FADE_MS});
})()`, context));
console.log('world occluder fade:', JSON.stringify(worldOcclusionProbe));
if (worldOcclusionProbe.error || !worldOcclusionProbe.coversBehind || worldOcclusionProbe.coversFront ||
    !worldOcclusionProbe.walkBehind || !worldOcclusionProbe.walkFront ||
    !worldOcclusionProbe.behind || worldOcclusionProbe.behind.count !== 1 ||
    worldOcclusionProbe.behind.alpha > worldOcclusionProbe.fadeAlpha + 0.02 ||
    !worldOcclusionProbe.front || worldOcclusionProbe.front.count !== 1 ||
    worldOcclusionProbe.front.alpha < 0.999) {
  console.log('FAIL: upright overworld objects must fade when covering the player and recover in front');
  process.exit(1);
}
console.log('OK: overworld trees, mountains and walls fade while covering the player and restore afterward');
// v8.49: use the new out-of-battle auto switch, verify its label and saved value.
vm.runInContext('toggleAutoBattle();', context);
const autoOffState = vm.runInContext("JSON.stringify({auto:AUTO_BATTLE,label:document.getElementById('autoSysBtn').textContent,ls:localStorage.getItem('sa_auto_battle')})", context);
console.log('auto toggle (outside battle)', autoOffState);
if (!autoOffState.includes('"auto":false') || !autoOffState.includes('自动战斗：关') || !autoOffState.includes('"ls":"0"')) {
  console.log('FAIL: out-of-battle auto toggle did not persist its no-battle state'); process.exit(1);
}
for (let attempt = 0; attempt < 6; attempt++) {
  if (vm.runInContext('B.active', context)) break;
  vm.runInContext('beginEncounter()', context);
  for (let i = 0; i < 40; i++) {
    if (vm.runInContext('B.active', context)) break;
    await new Promise(r => setTimeout(r, 100));
  }
}
if (!vm.runInContext('B.active', context)) {
  console.log('FAIL: battle did not start');
  process.exit(1);
}
// That was the high-level zone49 database roll; use the fixed
// visual-test roster for the deterministic mechanics probes below.
for (let i = 0; i < 300; i++) {
  if (vm.runInContext("!!B.tac || !B.active", context)) break;
  await new Promise(r => setTimeout(r, 100));
}
console.log('database random encounter:', vm.runInContext(
  "JSON.stringify({enemies:B.enemies.map(e=>e.name),levels:B.enemies.map(e=>e.level)})", context));
vm.runInContext("if (B.tac) B.tac.phase='over'; endBattle();", context);
for (let i = 0; i < 80 && vm.runInContext('B.active', context); i++) await new Promise(r => setTimeout(r, 50));
await vm.runInContext("beginTestBattle('251,261')", context);
for (let i = 0; i < 300; i++) {
  if (vm.runInContext("B.active && !!B.tac", context)) break;
  await new Promise(r => setTimeout(r, 100));
}
if (!vm.runInContext('B.active', context)) {
  console.log('FAIL: fixed test battle did not start'); process.exit(1);
}
// Battle art loads in the background; wait until tactical state exists.
for (let i = 0; i < 300; i++) {
  if (vm.runInContext("!!B.tac || !B.active", context)) break;
  await new Promise(r => setTimeout(r, 100));
}
if (!vm.runInContext("!!B.tac", context)) { console.log('FAIL: tactics did not start'); process.exit(1); }
console.log('battle', vm.runInContext("JSON.stringify({enemies:B.enemies.map(e=>[e.name,e.level,e.hp]),phase:B.phase,tac:!!B.tac,round:B.tac.round})", context));
const introProbe = JSON.parse(vm.runInContext("JSON.stringify({active:!!B.intro,ready:!!(B.intro&&B.intro.ready),dur:B.intro&&B.intro.dur,theme:B.terrainTheme,board:!!TAC_BOARD,title:B.terrainTheme})", context));
console.log('battle intro:', JSON.stringify(introProbe));
if (!introProbe.active || !introProbe.ready || introProbe.dur !== 1100 || !introProbe.board || !introProbe.theme) { console.log('FAIL: battle-entry transition or board was not prepared before tactics'); process.exit(1); }
console.log('sprites', vm.runInContext("JSON.stringify({player:!!B.playerSprite,pet:!!B.petSprite,enemies:B.enemies.map(e=>!!e.sprite),petAnim:P.pets[0]&&P.pets[0].anim,enemyAnims:B.enemies.map(e=>e.anim)})", context));
console.log('sets', vm.runInContext("JSON.stringify({player:B.playerSet&&[B.playerSet.attack.length,B.playerSet.walk.length],pet:B.petSet&&[B.petSet.attack.length,B.petSet.walk.length],enemies:B.enemies.map(e=>e.set&&[e.set.attack.length,e.set.walk.length]),hits:B.enemies.map(e=>e.set&&e.set.hit)})", context));
console.log('idle', vm.runInContext("JSON.stringify({pet:B.petSet&&[B.petSet.idleFrames.length,B.petSet.idleMs],player:B.playerSet&&[B.playerSet.idleFrames.length,B.playerSet.idleMs],enemies:B.enemies.map(e=>e.set&&[e.set.idleFrames.length,e.set.idleMs])})", context));
const styledUnits = JSON.parse(vm.runInContext(`(() => {
  const s = S.anims[S.dir] || S.anims[0];
  const wf = s && (s.idleFrames[0] || s.idle);
  return JSON.stringify({
    world: !!(wf && wf.soft4x), worldLogical: wf && unitFrameW(wf), worldMeta: wf && wf.w,
    player: !!(B.playerSet && B.playerSet.idle.soft4x),
    pet: !!(B.petSet && B.petSet.idle.soft4x),
    enemies: B.enemies.map(e => !!(e.set && e.set.idle.soft4x))
  });
})()`, context));
console.log('styled unit frames:', JSON.stringify(styledUnits));
if (styledUnits.world && styledUnits.worldLogical !== styledUnits.worldMeta) {
  console.log('FAIL: styled unit frame does not keep original logical dimensions'); process.exit(1);
}
const styledUiProbe = JSON.parse(vm.runInContext(`JSON.stringify({player:playerPreviewUrl(P.appearance), alt:playerPreviewUrl(100040),
  pet:unitFrameSrc({image:16313, unitStyle:'soft-focus'}, '/fallback')})`, context));
const altLookMeta = await fetch(BASE + '/api/play/anim/100041/3/3.json').then(r => r.json());
console.log('styled player UI paths:', JSON.stringify(styledUiProbe), 'alt look5 styled frames:', (altLookMeta.frames || []).filter(f => f.unitStyle === 'soft-focus').length + '/' + (altLookMeta.frames || []).length);
if (!styledUiProbe.player.startsWith('/api/play/unit-image/') || !styledUiProbe.alt.startsWith('/api/play/unit-image/') ||
    styledUiProbe.pet !== '/api/play/unit-image/16313.png?v=856' || !altLookMeta.frames || !altLookMeta.frames.length ||
    !altLookMeta.frames.every(f => f.unitStyle === 'soft-focus')) {
  console.log('FAIL: player portraits, pet panel or alternate selectable looks are not using styled unit frames'); process.exit(1);
}
console.log('extraAnim', vm.runInContext("JSON.stringify({pet:B.petSet&&[B.petSet.hurt&&B.petSet.hurt.length,B.petSet.down&&B.petSet.down.length,B.petSet.fail&&B.petSet.fail.length,B.petSet.guard&&B.petSet.guard.length], player:B.playerSet&&[B.playerSet.hurt&&B.playerSet.hurt.length,B.playerSet.down&&B.playerSet.down.length], enemy:B.enemies.map(e=>e.set&&[e.set.hurt&&e.set.hurt.length,e.set.down&&e.set.down.length])})", context));
if (MOTION_MODE !== 'full') {
  const originalProbe = JSON.parse(await vm.runInContext(`(async () => {
    const e = B.enemies.find(x => !x.dead);
    const saved = {hp:e.hp, dead:e.dead, downAt:e.downAt, react:e.react, status:e.status};
    const hp0 = P.hp;
    P.set = B.playerSet;
    const setInfo = {mode:BATTLE_MOTION_FULL, attackN:P.set.attack.length, throwN:P.set.throw.length, idleScale:IDLE_FREQUENCY_SCALE};
    const t0 = performance.now();
    await hitEnemy(P, e, '原逻辑试跑', 0.01, {noWeaponEffect:true, noCounter:true});
    const elapsed = performance.now() - t0;
    const animTotal = P.atkAnim && P.atkAnim.total;
    const targetDeadImmediate = !!e.dead;
    e.hp = saved.hp; if (saved.dead) e.dead = true; else delete e.dead;
    e.downAt = saved.downAt; e.react = saved.react; e.status = saved.status; delete e.falling;
    P.hp = hp0; P.atkAnim = null; B.axeThrows = [];
    return JSON.stringify({setInfo, elapsed, animTotal, targetDeadImmediate});
  })()`, context));
  console.log('original battle motion trial:', JSON.stringify(originalProbe));
  if (originalProbe.setInfo.mode || originalProbe.setInfo.attackN !== 8 || originalProbe.setInfo.throwN !== 14 || originalProbe.setInfo.idleScale !== 1 ||
      originalProbe.animTotal !== 560 || originalProbe.elapsed < 650 || originalProbe.elapsed > 1050) {
    console.log('FAIL: default original-motion mode must restore the compact 560ms attack and original idle speed'); process.exit(1);
  }
  console.log('OK: original battle motion trial (compact 560ms attack prefix, original idle speed, original textures fallback disabled only by complete cache)');
  process.exit(0);
}
const downedProbe = JSON.parse(vm.runInContext(`(() => {
  const e = B.enemies.find(x => x.set && x.set.down && x.set.down.length);
  if (!e) return JSON.stringify({skip:true});
  const saved = {hp:e.hp, dead:e.dead, downAt:e.downAt, react:e.react, atkAnim:e.atkAnim, status:e.status};
  const savedIntro = B.intro; B.intro = null; // isolate alpha trace from battle-entry overlay
  e.hp = 0; e.dead = true; setDown(e);
  ctx.trace.draws.length = 0; // ring trace would otherwise drop old entries mid-probe
  drawBattle();
  const immediateDownDraws = ctx.trace.draws.slice();
  // After the short full-opacity hold, fade to the stronger translucent state.
  e.downAt = performance.now() - (DOWNED_FADE_DELAY_MS + DOWNED_FADE_MS + 20);
  ctx.trace.draws.length = 0;
  drawBattle();
  const downDraws = ctx.trace.draws.slice();
  const downPose = unitPose(e).fr;
  // Mirror the revive-spirit transition: hp>0, clear dead, downAt=0, react/status null.
  e.hp = Math.max(1, Math.floor(e.max_hp / 2)); delete e.dead; e.downAt = 0; e.react = null; e.status = null;
  ctx.trace.draws.length = 0;
  drawBattle();
  const revivedDraws = ctx.trace.draws.slice();
  const revivedPose = unitPose(e).fr;
  e.hp = saved.hp; if (saved.dead) e.dead = true; else delete e.dead;
  e.downAt = saved.downAt; e.react = saved.react; e.atkAnim = saved.atkAnim; e.status = saved.status;
  B.intro = savedIntro;
  drawBattle();
  const order = [{name:'far',down:false,base:10},{name:'down',down:true,base:50},{name:'near',down:false,base:90}]
    .sort(battleUnitDrawOrder).map(x => x.name);
  const unitAlphaDraws = arr => arr.filter(x => x.alpha < 0.99 && !String(x.src || '').includes('/tile/'));
  return JSON.stringify({name:e.name, immediateDownAlpha:unitAlphaDraws(immediateDownDraws).map(x => x.alpha),
    downAlpha:unitAlphaDraws(downDraws).map(x => x.alpha), finalAlpha:DOWNED_FINAL_ALPHA,
    delayMs:DOWNED_FADE_DELAY_MS, fadeMs:DOWNED_FADE_MS,
    downIsDown:e.set.down.includes(downPose), revivedAlpha:unitAlphaDraws(revivedDraws).map(x => x.alpha),
    revivedNormal:revivedPose !== undefined && !e.set.down.includes(revivedPose), order});
})()`, context));
console.log('downed visual:', JSON.stringify(downedProbe));
if (!downedProbe.skip && (downedProbe.immediateDownAlpha.length || downedProbe.downAlpha.length !== 1 ||
    Math.abs(downedProbe.downAlpha[0] - 0.28) > 0.0001 || downedProbe.delayMs !== 500 || downedProbe.fadeMs !== 280 || !downedProbe.downIsDown ||
    downedProbe.revivedAlpha.length || !downedProbe.revivedNormal || downedProbe.order.join(',') !== 'far,near,down')) {
  console.log('FAIL: downed unit must draw after standing shadows, stay translucent in down pose, and be normal after revive'); process.exit(1);
}

// v8.59: thrown axe uses original action 12 THROW (not action 0 ATTACK) and
// launches the original flying-axe effect on the clip's hit/release frame.
const throwAxeProbe = JSON.parse(await vm.runInContext(`(async () => {
  const oldArm = P.equip && P.equip.arm ? Object.assign({}, P.equip.arm) : null;
  const e = B.enemies.find(x => !x.dead);
  const saved = {hp:e.hp, dead:e.dead, downAt:e.downAt, react:e.react, status:e.status};
  const savedHp = P.hp;
  P.equip.arm = Object.assign({}, oldArm, {type:18});
  P.set = B.playerSet;
  const setInfo = {throwN:Array.isArray(P.set.throw)?P.set.throw.length:0, attackN:P.set.attack.length, attackMs:P.set.attackMs,
    throwMs:P.set.throwMs, throwHit:P.set.throwHit, distinct:!!(P.set.throw && P.set.attack && P.set.throw[0].im !== P.set.attack[0].im)};
  const normalTiming = basicAttackTiming(P.set);
  S.dt = 0.0001;
  const normalFake = {set:P.set, downAt:0, react:null, walk:null, atkAnim:{elapsed:0,total:normalTiming.total,strike:true,clip:'attack'}};
  const normalFirst = unitPose(normalFake).fr;
  normalFake.atkAnim.elapsed = normalTiming.hitDelay;
  const normalHit = unitPose(normalFake).fr;
  normalFake.atkAnim.elapsed = normalTiming.total - 1;
  const normalLast = unitPose(normalFake).fr;
  const petHurtHold = hurtReactionMs({total:1904}, 1000, 1784); // pet hit at 784ms, 1120ms attacker tail left
  const timing = throwAxeAttackTiming(P.set);
  S.dt = 0;
  const fake = {set:P.set, downAt:0, react:null, walk:null, atkAnim:{elapsed:1,total:timing.total,strike:true,clip:'throw'}};
  const firstFr = unitPose(fake).fr;
  fake.atkAnim.elapsed = timing.releaseDelay + 1;
  const hitFr = unitPose(fake).fr;
  S.dt = 16.7;
  const promise = hitEnemy(P, e, '投斧测试', 1, {throwAxe:true, noWeaponEffect:true, noCounter:true});
  await new Promise(r => setTimeout(r, 40));
  const activeThrow = P.atkAnim && P.atkAnim.clip === 'throw';
  const activeThrowMs = P.atkAnim && P.atkAnim.total;
  const dir = B.lastStrike && B.lastStrike.dir;
  const pending = B.axeThrows.length;
  const ahead = pending ? B.axeThrows[0].start - performance.now() : -1;
  let projectileDrawn = 0;
  if (pending) {
    const fx = await throwAxeEffectFrames(dir);
    B.axeThrows[0].frames = fx;
    B.axeThrows[0].start = performance.now() - 20;
    ctx.trace.draws.length = 0; // capped ring trace: isolate this projectile draw
    const dc = ctx.trace.draws.length;
    drawThrownAxes();
    projectileDrawn = ctx.trace.draws.length - dc;
  }
  await promise;
  e.hp = saved.hp; if (saved.dead) e.dead = true; else delete e.dead;
  e.downAt = saved.downAt; e.react = saved.react; e.status = saved.status;
  P.hp = savedHp; P.equip.arm = oldArm; P.atkAnim = null; B.axeThrows = [];
  const fx = await throwAxeEffectFrames(dir);
  return JSON.stringify({setInfo, normalTiming, petHurtHold, normalFirst:normalFirst === P.set.attack[0], normalHit:normalHit === P.set.attack[normalTiming.hitIndex],
    normalLast:normalLast === P.set.attack[P.set.attack.length - 1], timing, firstIsThrow:firstFr === P.set.throw[0], hitIsThrow:hitFr === P.set.throw[timing.hitIndex],
    activeThrow, activeThrowMs, pending, ahead, projectileDrawn, fxN:fx ? fx.length : 0});
})()`, context));
console.log('thrown axe animation:', JSON.stringify(throwAxeProbe));
if (throwAxeProbe.setInfo.throwN !== 14 || throwAxeProbe.setInfo.attackN !== 10 || throwAxeProbe.setInfo.attackMs !== 1000 ||
    throwAxeProbe.normalTiming.total !== 960 || throwAxeProbe.normalTiming.frameMs !== 96 || throwAxeProbe.normalTiming.frames !== 10 || throwAxeProbe.normalTiming.hitIndex !== 6 || throwAxeProbe.normalTiming.hitDelay !== 576 ||
    !throwAxeProbe.normalFirst || !throwAxeProbe.normalHit || !throwAxeProbe.normalLast || throwAxeProbe.petHurtHold !== 1200 ||
    throwAxeProbe.setInfo.throwMs !== 1500 || throwAxeProbe.setInfo.throwHit !== 12 || !throwAxeProbe.setInfo.distinct ||
    throwAxeProbe.timing.total !== 1344 || throwAxeProbe.timing.frameMs !== 96 || throwAxeProbe.timing.hitIndex !== 12 || throwAxeProbe.timing.releaseDelay !== 1152 ||
    !throwAxeProbe.firstIsThrow || !throwAxeProbe.hitIsThrow || !throwAxeProbe.activeThrow || throwAxeProbe.activeThrowMs !== 1344 ||
    throwAxeProbe.pending !== 1 || throwAxeProbe.ahead < 800 || throwAxeProbe.projectileDrawn < 1 || throwAxeProbe.fxN !== 3) {
  console.log('FAIL: thrown axe did not use original THROW action 12 with hit-frame flying axe'); process.exit(1);
}
const deathDelayProbe = JSON.parse(await vm.runInContext(`(async () => {
  const e = B.enemies.find(x => !x.dead);
  const saved = {hp:e.hp, dead:e.dead, downAt:e.downAt, react:e.react, status:e.status};
  const hp0 = P.hp;
  const t0 = performance.now();
  const origRandom = Math.random;
  Math.random = () => 0; // high-level game-content encounter: force the probe hit
  const promise = hitEnemy(P, e, '致命延迟测试', 999, {noWeaponEffect:true, noCounter:true});
  await new Promise(r => setTimeout(r, 650));
  const mid = {elapsed:performance.now()-t0, hp:e.hp, dead:!!e.dead, falling:!!e.falling, downAt:!!e.downAt,
    react:e.react && e.react.key, poseDown:!!(unitPose(e).fr && e.set.down && e.set.down.includes(unitPose(e).fr))};
  await promise;
  Math.random = origRandom;
  const end = {elapsed:performance.now()-t0, dead:!!e.dead, falling:!!e.falling, downAt:!!e.downAt,
    poseDown:!!(unitPose(e).fr && e.set.down && e.set.down.includes(unitPose(e).fr))};
  e.hp = saved.hp; if (saved.dead) e.dead = true; else delete e.dead;
  e.downAt = saved.downAt; e.react = saved.react; e.status = saved.status; delete e.falling;
  P.hp = hp0; P.atkAnim = null;
  return JSON.stringify({mid, end});
})()`, context));
console.log('killing-blow fall timing:', JSON.stringify(deathDelayProbe));
if (deathDelayProbe.mid.hp !== 0 || deathDelayProbe.mid.dead || !deathDelayProbe.mid.falling || deathDelayProbe.mid.downAt ||
    deathDelayProbe.mid.react !== 'hurt' || deathDelayProbe.mid.poseDown || !deathDelayProbe.end.dead || deathDelayProbe.end.falling ||
    !deathDelayProbe.end.downAt || !deathDelayProbe.end.poseDown || deathDelayProbe.end.elapsed < 900) {
  console.log('FAIL: killing blow started the fall before the attacker clip finished'); process.exit(1);
}
rafCb(Date.now());
console.log('tactics order', vm.runInContext("JSON.stringify(B.tac.order.map(u=>({name:tacName(u),spd:u.agility,ally:tacIsAlly(u),e:u.ge,s:u.gs})))", context));
console.log('tactics state', vm.runInContext("JSON.stringify({round:B.tac.round,at:B.tac.at,phase:B.tac.phase,unit:B.tac.unit&&tacName(B.tac.unit),moves:B.tac.moveCells.length,mov:B.tac.unit&&B.tac.unit.mov})", context));
const battleBoardProbe = JSON.parse(vm.runInContext(`(() => {
  const b = TAC_BOARD; if (!b) return JSON.stringify({missing:true});
  const xs = b.cells.map(c => battleGridAnchor(c.e,c.s).x), ys = b.cells.map(c => battleGridAnchor(c.e,c.s).y);
  const sx = HALF_W * BATTLE_GRID_SCALE, sy = HALF_H * BATTLE_GRID_SCALE;
  const artMissing = b.obstacles.filter(o => !o.art || !BATTLE_PROP_CACHE.get(battlePropArtKey(o.art))).length;
  const artUsesUnit = b.obstacles.filter(o => o.art && o.art.ix != null).length;
  const artUsesTile = b.obstacles.filter(o => o.art && o.art.tile != null).length;
  const artKeys = [...new Set(b.obstacles.map(o => o.art ? battlePropArtKey(o.art) : ''))].sort();
  ctx.trace.draws.length = 0; drawBattleGroundGrid();
  const textureDraws = ctx.trace.draws.length;
  const textureHeights = ctx.trace.draws.map(d => Math.round(d.h));
  const artPools = {}; let artPoolsOk = true;
  for (const th of Object.keys(BATTLE_PROP_ART)) for (const kind of ['tree','rock','pond']) {
    const pool = BATTLE_PROP_ART[th] && BATTLE_PROP_ART[th][kind];
    if (!pool || !pool.length) artPoolsOk = false; else for (const a of pool) if (!a || a.length !== 3 || a[0] <= 0) artPoolsOk = false;
    artPools[th + ':' + kind] = pool ? pool.length : 0;
  }
  const themes = Object.keys(TAC_THEME_INFO); const variants = {}; let allGood = true;
  const BFS = 'BFS_INLINE';
  for (const th of themes) {
    const arr = tacBoardsFor(th), sigs = [];
    for (const bd of arr) {
      const blocked = new Set(bd.obstacles.map(o => o.e + ',' + o.s));
      const allowed = TAC_BOARD_CELLS.filter(c => !blocked.has(c.key));
      const seen = new Set([allowed[0].key]); const q = [allowed[0]];
      while (q.length) {
        const c = q.pop();
        for (const d of [[1,0],[-1,0],[0,1],[0,-1]]) {
          const ne = c.e + d[0], ns = c.s + d[1], k = ne + ',' + ns;
          if (blocked.has(k) || seen.has(k) || !tacBoardHas(ne,ns)) continue;
          seen.add(k); q.push({e:ne,s:ns,key:k});
        }
      }
      const reserved = battleEnemySlots(5).concat(OUR_PARTY_SLOTS.people, OUR_PARTY_SLOTS.pets);
      const spawnFree = reserved.every(p => !blocked.has(p.e + ',' + p.s));
      if (seen.size !== allowed.length || !spawnFree) allGood = false;
      sigs.push(JSON.stringify(bd.obstacles.map(o => [o.e,o.s,o.type])));
    }
    variants[th] = {n:arr.length, unique:new Set(sigs).size, obstacles:arr.map(x => x.obstacles.length), decor:arr.map(x => x.decor.length), types:[...new Set(arr.flatMap(x => x.obstacles.map(o => o.type)))].sort()};
  }
  return JSON.stringify({theme:b.theme, variant:b.variant, cells:b.cells.length,
    uMin:Math.min(...b.cells.map(c => c.u)), uMax:Math.max(...b.cells.map(c => c.u)),
    vMin:Math.min(...b.cells.map(c => c.v)), vMax:Math.max(...b.cells.map(c => c.v)),
    width:(Math.max(...xs)-Math.min(...xs))+2*sx, height:(Math.max(...ys)-Math.min(...ys))+2*sy,
    obstacles:b.obstacles.length, decor:b.decor.length, obstacleTypes:[...new Set(b.obstacles.map(o => o.type))].sort(),
    artMissing,artUsesUnit,artUsesTile,artKeys,textureDraws,artPools,artPoolsOk,
    textureHeights,
    spawnFree:[OUR_PARTY_SLOTS.people[0],OUR_PARTY_SLOTS.pets[0]].concat(battleEnemySlots(5)).every(p => !tacObstacleAt(p.e,p.s)),
    variants:variants, allGood:allGood, scale:BATTLE_GRID_SCALE, realPatch:!!b.realPatch});
})()`, context));
console.log('battle boards:', JSON.stringify(battleBoardProbe));
const battleCellScaleProbe = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const fit = Math.max(1.05, Math.min(1.85,
    S.vw * 0.94 / ((2 * TAC_U + 2) * HALF_W), S.vh * 0.76 / ((2 * TAC_V + 2) * HALF_H)));
  return { boost: BATTLE_CELL_SIZE_BOOST, fit: fit, actual: BATTLE_GRID_SCALE };
})())`, context));
console.log('battle cell scale:', JSON.stringify(battleCellScaleProbe));
if (battleCellScaleProbe.boost !== 1.21 ||
    Math.abs(battleCellScaleProbe.actual - battleCellScaleProbe.fit * 1.21) > 0.000001) {
  console.log('FAIL: battle cells must be uniformly enlarged by two stacked 10% steps after viewport fitting'); process.exit(1);
}
if (!battleBoardProbe.realPatch && (battleBoardProbe.missing || battleBoardProbe.cells !== 257 || battleBoardProbe.uMin !== -13 || battleBoardProbe.uMax !== 13 || battleBoardProbe.vMin !== -9 || battleBoardProbe.vMax !== 9 ||
    !battleBoardProbe.variants[battleBoardProbe.theme] || battleBoardProbe.obstacles < 11 || battleBoardProbe.obstacles > 17 || battleBoardProbe.decor < 8 || battleBoardProbe.decor > 12 || !battleBoardProbe.spawnFree || !battleBoardProbe.allGood ||
    battleBoardProbe.obstacleTypes.some(t => ['tree','rock','pond'].indexOf(t) < 0) || battleBoardProbe.width / battleBoardProbe.height < 1.8 || battleBoardProbe.width / battleBoardProbe.height > 1.95 ||
    Object.keys(battleBoardProbe.variants).length !== 6 || Object.values(battleBoardProbe.variants).some(v => v.n !== 5 || v.unique !== 5 || v.obstacles.some(n => n < 11) || v.decor.some(n => n < 8)))) {
  console.log('FAIL: rectangular terrain boards / five layouts per biome / connected obstacles check failed'); process.exit(1);
}
if (!battleBoardProbe.realPatch && (battleBoardProbe.artMissing !== 0 || battleBoardProbe.textureDraws !== battleBoardProbe.obstacles ||
    battleBoardProbe.artUsesUnit < 5 || battleBoardProbe.artUsesTile < 1 || !battleBoardProbe.artPoolsOk ||
    Object.values(battleBoardProbe.artPools).some(n => n < 1))) {
  console.log('FAIL: battle obstacles must draw loaded original game textures (unit sprites / water-lava tiles)'); process.exit(1);
}
const blockCheckRaw = vm.runInContext("(function(){ const t=B.tac,u=t.unit,pet=P.pets[0]; if(u!==P||!pet||pet.ge!==u.ge||pet.gs!==u.gs-2) return 'skip'; const cells=t.moveCells; return JSON.stringify({throughAllyLine:cells.some(c=>c.e===pet.ge&&c.s===pet.gs-2), cells:cells.length}); })()", context);
console.log('tactics block check ->', blockCheckRaw);
if (blockCheckRaw !== 'skip') { const bc = JSON.parse(blockCheckRaw); if (bc.throughAllyLine) { console.log('FAIL: a unit can pass through an allied unit'); process.exit(1); } }
console.log('tactics dir check', vm.runInContext("JSON.stringify([[1,0],[ -1,0],[0,1],[0,-1],[1,1],[-1,-1],[1,-1],[-1,1]].map(([de,ds])=>tacDirBetween({ge:0,gs:0},{ge:de,gs:ds})))", context));

// speed up only the battle's internal sleeps for this smoke test
vm.runInContext("globalThis.__realSleep = sleep; sleep = ms => new Promise(r => setTimeout(r, Math.min(ms, 15)));", context);
async function waitTacAlly(maxMs = 60000) {
  const t0 = Date.now();
  while (Date.now() - t0 < maxMs) {
    if (!vm.runInContext('B.active', context)) return null;
    const raw = vm.runInContext("B.tac && B.tac.unit && tacIsAlly(B.tac.unit) && (B.tac.phase === 'move' || B.tac.phase === 'action') ? JSON.stringify({phase:B.tac.phase,name:tacName(B.tac.unit),defending:!!B.tac.unit.defending}) : ''", context);
    if (raw) return JSON.parse(raw);
    await new Promise(r => setTimeout(r, 80));
  }
  return null;
}

// First ally turn: use 防御 and verify the guard reaction is the HD guard frame.
let defendedName = null;
let guardExpired = false;
const firstTurn = await waitTacAlly(60000);
if (firstTurn) {
  if (firstTurn.phase === 'move') {
    const gh = JSON.parse(await vm.runInContext("(async()=>{ const u=B.tac.unit; const oldhp=u.hp; u.defending=true; setReact(u,'guard',null); await hitEnemy(B.enemies[0],u,'测试',1); const out={def:u.defending,react:u.react&&u.react.key,guard:!!(u.set&&u.set.guard&&unitPose(u).fr===u.set.guard[0]),hp:u.hp,oldhp}; u.defending=false; if(u.react)u.react=null; u.hp=oldhp; if(B.enemies[0].atkAnim)B.enemies[0].atkAnim=null; return JSON.stringify(out); })()", context));
    console.log('tactics guarded hit ->', JSON.stringify(gh));
    if (gh.react !== 'guard' || !gh.guard) { console.log('FAIL: guarded hit replaced guard pose'); process.exit(1); }
    const r = JSON.parse(vm.runInContext("(function(){ const u = B.tac.unit; tacPlayerCommand('defend'); return JSON.stringify({name:tacName(u),def:u.defending,react:u.react&&u.react.key,guard:!!(u.set&&u.set.guard&&unitPose(u).fr===u.set.guard[0]),phase:B.tac.phase}); })()", context));
    console.log('tactics defend ->', JSON.stringify(r));
    defendedName = r.name;
    await new Promise(r => setTimeout(r, 500));
  } else console.log('first ally turn started in action phase', firstTurn);
} else console.log('no ally turn at defence test (battle ended?)');

// Greedy player driver: move toward the nearest enemy, attack if adjacent, otherwise wait.
let tacticsRounds = 0, tacticsMoves = 0, tacticsAttacks = 0, tacticsWaits = 0;
const deadline = Date.now() + 120000;
while (Date.now() < deadline && vm.runInContext('B.active', context)) {
  const raw = vm.runInContext("B.tac && B.tac.unit && tacIsAlly(B.tac.unit) && (B.tac.phase === 'move' || B.tac.phase === 'action') ? JSON.stringify({phase:B.tac.phase,name:tacName(B.tac.unit),defending:!!B.tac.unit.defending}) : ''", context);
  if (!raw) { await new Promise(r => setTimeout(r, 40)); continue; }
  const st = JSON.parse(raw);
  if (st.name === defendedName && !guardExpired && st.defending === false) {
    guardExpired = true;
    console.log('tactics guard expired at next own turn:', st.name);
  }
  if (st.phase === 'move') {
    const r = JSON.parse(vm.runInContext("(function(){ const t=B.tac,u=t.unit; let best=null,bd=1e9; for(const c of t.moveCells){ let d=1e9; for(const e of B.enemies){ if(e.dead) continue; d=Math.min(d,Math.abs(e.ge-c.e)+Math.abs(e.gs-c.s)); } if(d<bd||(d===bd&&(!best||c.cost<best.cost))){bd=d;best=c;} } const from=[u.ge,u.gs]; if(best) tacCellClick(best.e,best.s); return JSON.stringify({name:tacName(u),from,best:best&&[best.e,best.s,best.cost],after:[u.ge,u.gs],phase:t.phase,walk:!!u.walk,remaining:t.moveCells.length}); })()", context));
    if (r.best) { tacticsMoves++; console.log('tactics move ->', JSON.stringify(r)); }
  }
  const ph = vm.runInContext("B.tac ? B.tac.phase : ''", context);
  if (ph === 'action' || ph === 'move') {
    const n = Number(vm.runInContext("tacAttackTargets(B.tac.unit).length", context));
    if (n > 0) {
      const r = vm.runInContext("(function(){ const tg=tacAttackTargets(B.tac.unit); tacPlayerCommand('attack'); const g=B.tac.targets[0]||tg[0]; tacCellClick(g.ge,g.gs); const au=B.tac.unit; return JSON.stringify({name:tacName(au),target:g.name,strike:!!(au.atkAnim&&au.atkAnim.strike)}); })()", context);
      tacticsAttacks++; console.log('tactics attack ->', r);
    } else {
      const r = await vm.runInContext("(async()=>{ const nm=tacName(B.tac.unit); tacPlayerCommand('wait'); return nm; })()", context);
      tacticsWaits++; console.log('tactics wait ->', r);
    }
  }
  await new Promise(r => setTimeout(r, 250));
  tacticsRounds++;
}
console.log('tactics actions', JSON.stringify({attacks:tacticsAttacks, moves:tacticsMoves, waits:tacticsWaits, polls:tacticsRounds, guardExpired}));
console.log('tactics lastStrike', vm.runInContext('JSON.stringify(B.lastStrike||null)', context));
if (vm.runInContext('B.active', context)) { console.log('FAIL: tactical battle did not finish'); process.exit(1); }
console.log('after battle', vm.runInContext('JSON.stringify({active:B.active,phase:B.phase,level:P.level,gold:P.gold,hp:P.hp,pets:P.pets.length})', context));
if (tacticsAttacks < 1) { console.log('FAIL: tactical driver made no attacks'); process.exit(1); }
// A defeat sends the player back to Samjil asynchronously after B.active turns
// false; wait for that load to finish before testing pathfinding again.
for (let i = 0; i < 100; i++) {
  if (vm.runInContext('S.ready && !B.active', context)) break;
  await new Promise(r => setTimeout(r, 100));
}
// ---- tactical capture / flee / battle-item actions ----
async function waitForPlayerTurn(maxMs = 45000) {
  const t0 = Date.now();
  while (Date.now() - t0 < maxMs) {
    const raw = vm.runInContext("B.active && B.tac && B.tac.unit && tacIsAlly(B.tac.unit) && (B.tac.phase === 'move' || B.tac.phase === 'action') ? JSON.stringify({player:B.tac.unit===P,name:tacName(B.tac.unit),phase:B.tac.phase}) : ''", context);
    if (raw) {
      const st = JSON.parse(raw);
      if (st.player) return true;
      vm.runInContext("tacPlayerCommand('wait')", context);
    }
    await new Promise(r => setTimeout(r, 35));
  }
  return false;
}
await vm.runInContext("beginTestBattle('1')", context);
if (!await waitForPlayerTurn()) { console.log('FAIL: no player turn for battle-item test'); process.exit(1); }
const itemProbe = JSON.parse(vm.runInContext(`(()=>{
  const before = Math.max(1, P.maxhp - 50);
  P.hp = before; P.mp = P.maxmp;
  P.inventory = [{id:2080,count:2},{id:0,count:1}];
  M.items[2080] = {id:2080,name:'药草1',description:'药草1',price:15};
  tacUseBattleItem(2080);
  return JSON.stringify({before, after:P.hp, want:Math.min(P.maxhp,before+25), herbCount:P.inventory.find(e=>e.id===2080).count,
    phase:B.tac&&B.tac.phase, log:B.log.slice(-3)});
})()`, context));
console.log('battle item use:', JSON.stringify(itemProbe));
if (itemProbe.after !== itemProbe.want || itemProbe.herbCount !== 1) {
  console.log('FAIL: battle item did not consume one herb and restore HP'); process.exit(1);
}
const itemEffectProbe = JSON.parse(vm.runInContext(`JSON.stringify({
  herb:battleItemEffect({name:'药草1',description:'药草1'}),
  meat:battleItemEffect({name:'小块肉',description:'耐久力20前後回复'}),
  potion:battleItemEffect({name:'耐久力回复药',description:'耐久力100前後回复'}),
  mana:battleItemEffect({name:'气力回复药',description:'气力20前後回复'}),
  weapon:battleItemEffect({name:'小斧头',description:'攻 +9 防 -3 敏 -3'})
})`, context));
console.log('battle item effects:', JSON.stringify(itemEffectProbe));
if (itemEffectProbe.herb.amount !== 25 || itemEffectProbe.meat.amount !== 20 || itemEffectProbe.potion.amount !== 100 ||
    itemEffectProbe.mana.kind !== 'mp' || itemEffectProbe.mana.amount !== 20 || itemEffectProbe.weapon !== null) {
  console.log('FAIL: battle recovery item parser wrong'); process.exit(1);
}
if (!await waitForPlayerTurn()) { console.log('FAIL: no player turn for capture test'); process.exit(1); }
const captureRangeProbe = JSON.parse(vm.runInContext(`(() => {
  const t = B.tac, oldE = P.ge, oldS = P.gs;
  const e = B.enemies.find(x => !x.dead);
  P.ge = e.ge + 4; P.gs = e.gs;
  tacPlayerCommand('capture');
  const farRejected = t.phase !== 'target' && (t.targets || []).length === 0;
  P.ge = oldE; P.gs = oldS;
  return JSON.stringify({farRejected, phaseAfter:t.phase, hint:document.getElementById('bHint').textContent});
})()`, context));
console.log('capture range:', JSON.stringify(captureRangeProbe));
if (!captureRangeProbe.farRejected) { console.log('FAIL: capture started while not adjacent'); process.exit(1); }
const adjacentProbe = JSON.parse(vm.runInContext(`(() => {
  const t = B.tac;
  const e = B.enemies.find(x => !x.dead);
  const dirs = [[1,0],[-1,0],[0,1],[0,-1]];
  for (const [de,ds] of dirs) {
    const ne = e.ge + de, ns = e.gs + ds;
    const occupiedEnemy = B.enemies.some(x => !x.dead && x.ge === ne && x.gs === ns);
    const pet = P.pets[0], occupiedPet = pet && pet.ge === ne && pet.gs === ns;
    if (!occupiedEnemy && !occupiedPet) { P.ge = ne; P.gs = ns; break; }
  }
  globalThis.__capEnemy = e;
  return JSON.stringify({name:e.name, distance:Math.abs(e.ge-P.ge)+Math.abs(e.gs-P.gs), growth:e.growth, seed:e.growthSeed});
})()`, context));
console.log('capture adjacent:', JSON.stringify(adjacentProbe));
if (adjacentProbe.distance !== 1) { console.log('FAIL: could not place player adjacent for capture test'); process.exit(1); }
const beforeCapture = vm.runInContext("JSON.stringify({pets:P.pets.length})", context);
const capStart = JSON.parse(vm.runInContext("(function(){ globalThis.__origRandom=Math.random; Math.random=()=>0; tacPlayerCommand('capture'); return JSON.stringify({phase:B.tac.phase, mode:B.tac.actionMode, targets:(B.tac.targets||[]).length}); })()", context));
console.log('capture targeting:', JSON.stringify(capStart));
if (capStart.phase !== 'target' || capStart.mode !== 'capture' || capStart.targets !== 1) {
  console.log('FAIL: capture command did not enter target selection'); process.exit(1);
}
vm.runInContext("(function(){ const t=B.tac.targets[0]; globalThis.__capTarget={name:t.name,growth:JSON.parse(JSON.stringify(t.growth)),seed:t.growthSeed}; tacCellClick(t.ge,t.gs); Math.random=__origRandom; })()", context);
let capPolled = 0;
for (let i = 0; i < 200; i++) {
  if (vm.runInContext('P.pets.length > ' + JSON.parse(beforeCapture).pets, context)) break;
  await new Promise(r => setTimeout(r, 30));
  capPolled++;
}
const capResult = JSON.parse(vm.runInContext("JSON.stringify({pets:P.pets.length, last:P.pets.length>1?{name:P.pets[P.pets.length-1].name,growth:P.pets[P.pets.length-1].growth,seed:P.pets[P.pets.length-1].growthSeed,uid:P.pets[P.pets.length-1].uid}:null, target:globalThis.__capTarget})", context));
console.log('capture result:', JSON.stringify(capResult));
if (capResult.pets !== JSON.parse(beforeCapture).pets + 1 || !capResult.last || capResult.last.name !== capResult.target.name ||
    JSON.stringify(capResult.last.growth) !== JSON.stringify(capResult.target.growth) || capResult.last.seed !== capResult.target.seed || !capResult.last.uid) {
  console.log('FAIL: capture did not add the wild individual with its rolled growth'); process.exit(1);
}
for (let i = 0; i < 150; i++) {
  if (vm.runInContext('!B.active', context)) break;
  await new Promise(r => setTimeout(r, 50));
}
// The portable static test encounter is a deterministic two-enemy roster, so
// one capture need not end the battle.  Clean up the remaining encounter before
// the independent flee test.
if (vm.runInContext('B.active', context)) {
  vm.runInContext("if (B.tac) B.tac.phase='over'; endBattle();", context);
  for (let i = 0; i < 50 && vm.runInContext('B.active', context); i++) await new Promise(r => setTimeout(r, 30));
}
// Flee with a forced successful roll: must leave battle without granting victory rewards.
await vm.runInContext("beginTestBattle('1')", context);
if (!await waitForPlayerTurn()) { console.log('FAIL: no player turn for flee test'); process.exit(1); }
const beforeFlee = JSON.parse(vm.runInContext("JSON.stringify({gold:P.gold,pets:P.pets.length,exp:P.exp})", context));
vm.runInContext("(function(){ globalThis.__origRandom=Math.random; Math.random=()=>0; tacPlayerCommand('flee'); Math.random=__origRandom; })()", context);
for (let i = 0; i < 150 && vm.runInContext('B.active', context); i++) await new Promise(r => setTimeout(r, 40));
const afterFlee = JSON.parse(vm.runInContext("JSON.stringify({active:B.active,gold:P.gold,pets:P.pets.length,exp:P.exp})", context));
console.log('flee result:', JSON.stringify({beforeFlee,afterFlee}));
if (afterFlee.active || afterFlee.gold !== beforeFlee.gold || afterFlee.pets !== beforeFlee.pets || afterFlee.exp !== beforeFlee.exp) {
  console.log('FAIL: successful flee must end battle without victory rewards'); process.exit(1);
}
vm.runInContext("sleep = globalThis.__realSleep;", context);

// The encounter tests force zone49's blocked cell (250,160); start the
// pathfinding checks from the map's legal spawn instead of an illegal cell.
vm.runInContext("S.player.e=S.map.spawn.e; S.player.s=S.map.spawn.s; S.player.moving=null; placePlayer(); S.map.has_encounters=false;", context);

// pathfinding: find a nearby reachable cell, then walk toward it
const pathLen = vm.runInContext(`(function(){
  for (let r = 1; r <= 6; r++) {
    for (let de = -r; de <= r; de++) {
      for (let ds = -r; ds <= r; ds++) {
        if (!de && !ds) continue;
        const p = findPath(S.player.e + de, S.player.s + ds);
        if (p && p.length > 1) return p.length;
      }
    }
  }
  return 0;
})()`, context);
console.log('path length', pathLen);
if (!pathLen) {
  const dbg = vm.runInContext(`JSON.stringify({
    map:S.mapId, e:S.player.e, s:S.player.s, ready:S.ready, battle:B.active,
    blockLen:S.block ? S.block.length : 0,
    stepable:[[1,0],[-1,0],[0,1],[0,-1]].map(d => [d, S.block ? walkable(S.player.e + d[0], S.player.s + d[1]) : null]),
    nearbyNpcs:S.npcs.filter(n => Math.abs(n.e - S.player.e) <= 2 && Math.abs(n.s - S.player.s) <= 2)
      .map(n => [n.e, n.s, n.name, !!n.portal])
  })`, context);
  console.log('FAIL: A* found no path', dbg); process.exit(1);
}
const pos2 = vm.runInContext('[S.player.e,S.player.s]', context);
vm.runInContext(`(function(){
  for (let r = 1; r <= 6; r++) {
    for (let de = -r; de <= r; de++) {
      for (let ds = -r; ds <= r; ds++) {
        if (!de && !ds) continue;
        const p = findPath(S.player.e + de, S.player.s + ds);
        if (p && p.length > 1) { S.path = p; continuePath(); return; }
      }
    }
  }
})()`, context);
let t2 = Date.now();
for (let i = 0; i < 12; i++) { t2 += 60; rafCb(t2); await new Promise(r => setTimeout(r, 10)); }
const pos3 = vm.runInContext('[S.player.e,S.player.s]', context);
console.log('path walk', pos2, '->', pos3);
if (pos3[0] === pos2[0] && pos3[1] === pos2[1]) { console.log('FAIL: click-path did not move'); process.exit(1); }

// Continuous walk must never jump backwards in screen X
vm.runInContext('S.map.has_encounters = false', context);
const px0 = vm.runInContext('S.player.px', context);
vm.runInContext("S.keys['d']=true", context);
let prevPx = px0, backJumps = 0, tt = Date.now();
for (let i = 0; i < 16; i++) {
  tt += 50; rafCb(tt);
  const px = vm.runInContext('S.player.px', context);
  if (px < prevPx - 2) backJumps++;
  prevPx = px;
}
vm.runInContext("S.keys['d']=false", context);
console.log('walk dx', Math.round(prevPx - px0), 'backward jumps', backJumps);
if (backJumps > 0) { console.log('FAIL: backward jump during walk'); process.exit(1); }

// NPC dialog (first NPC on the current map) and save
let dialogTitle = '';
for (let attempt = 0; attempt < 3 && !dialogTitle; attempt++) {
  vm.runInContext('openNpc(S.npcs[0])', context);
  for (let i = 0; i < 30; i++) {
    dialogTitle = vm.runInContext("document.getElementById('dlgTitle').textContent", context);
    if (dialogTitle) break;
    await new Promise(r => setTimeout(r, 100));
  }
}
console.log('dialog title:', dialogTitle);
if (!dialogTitle) { console.log('FAIL: NPC dialog did not open'); process.exit(1); }
vm.runInContext('closeDialog()', context);
vm.runInContext('saveGame()', context);
const saved = vm.runInContext("localStorage.getItem('sa_save') ? 'yes' : 'no'", context);
console.log('save persisted:', saved);
if (saved !== 'yes') { console.log('FAIL: saveGame did not persist'); process.exit(1); }

// Shop purchase must enter the inventory as a stackable entry.
vm.runInContext("P.gold = 100; P.inventory = []; M.items = { 2080: { name: '药草1' } }; buyItem({ id: 2080, name: '药草1', price: 15 });", context);
const bought = vm.runInContext('JSON.stringify(P.inventory)', context);
console.log('buy', bought, 'gold', vm.runInContext('P.gold', context));
if (!bought.includes('"id":2080') || vm.runInContext('P.gold', context) !== 85) {
  console.log('FAIL: shop purchase did not update inventory/gold');
  process.exit(1);
}

// Weapon shop: bottom-bar 商店 / B opens the fixed 7-type x 20-tier stock.
vm.runInContext("openMenu('shop')", context);
for (let i = 0; i < 50; i++) {
  if (vm.runInContext('!!M.shopStock', context)) break;
  await new Promise(r => setTimeout(r, 100));
}
const shopCount = vm.runInContext('M.shopStock ? M.shopStock.length : 0', context);
console.log('weapon shop stock:', shopCount);
if (shopCount !== 140) { console.log('FAIL: weapon shop did not load 140 items'); process.exit(1); }
vm.runInContext("closeMenu('shop')", context);

// v8.50: the character/pet panels show original-style 地水火风 bars and the
// pet detail has a computed 三围/成长 block based on actual stats (not the
// internal growth table).
const elementParse = vm.runInContext("JSON.stringify(elementProfileValues('地90/水10'))", context);
console.log('element parse', elementParse);
if (!elementParse.includes('"earth":90') || !elementParse.includes('"water":10')) {
  console.log('FAIL: pet element profile was not parsed for bar display');
  process.exit(1);
}
vm.runInContext("openMenu('pets'); CM.petView='detail'; CM.petIdx=0; renderMenu(true, 'pets');", context);
const petPanelCheck = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const host = panelHost('pets');
  const html = host.innerHTML;
  const pet = P.pets[0];
  const fam = familyForAnim(pet.anim);
  const profile = fam && fam.pet_profiles ? fam.pet_profiles[String(pet.monsterId)] : '';
  const initial = fam ? familyStatsAtLevel(fam, 1, pet.monsterId) : null;
  const rows = [...html.matchAll(/data-triple="([^"]+)" data-initial="([^"]*)" data-current="([^"]*)" data-growth="([^"]*)"/g)]
    .map(m => ({ key: m[1], initial: Number(m[2]), current: Number(m[3]), growth: m[4] }));
  const elements = [...html.matchAll(/data-element="([^"]+)" data-value="([^"]*)"/g)]
    .map(m => ({ key: m[1], value: Number(m[2]) }));
  return { html, level: pet.level, stats: { attack: pet.attack, defence: pet.defence, agility: pet.agility },
    initial, rows, elements, elementValues: elementProfileValues(profile), profile,
    hasFormula: html.includes('三围与成长') && html.includes('(当前 − 初始) ÷ (Lv − 1)'),
    hasGrowthSheet: html.includes('ui2-growth-sheet'),
    hasBarFill: html.includes('class="ui2-elem-fill"'),
    barMaxes: [...html.matchAll(/data-element="([^"]+)" data-value="([^"]*)" data-max="([^"]*)"/g)].map(m => Number(m[3])),
    statRows: [...html.matchAll(/data-stat="([^"]+)" data-stat-side="([^"]+)"/g)].map(m => ({ label: m[1], side: m[2] })),
    petBars: [...html.matchAll(/data-pet-bar="([^"]+)"/g)].map(m => m[1]),
    hpText: (/data-pet-bar="hp"[^]*?<span class="v">([^<]*)</.exec(html) || [])[1] || '',
    xpText: (/data-pet-bar="exp"[^]*?<span class="v">([^<]*)</.exec(html) || [])[1] || '',
    growthValues: (html.match(/ui2-growth-val/g) || []).length };
})())`, context));
console.log('pet panel v8.50', JSON.stringify({ level: petPanelCheck.level, initial: petPanelCheck.initial,
  rows: petPanelCheck.rows, elements: petPanelCheck.elements, profile: petPanelCheck.profile }));
const tripleKeys = ['attack', 'defence', 'agility'];
if (!petPanelCheck.hasGrowthSheet || !petPanelCheck.hasFormula || !petPanelCheck.hasBarFill) {
  console.log('FAIL: pet panel is missing the growth sheet, formula, or element bar fill');
  process.exit(1);
}
if (petPanelCheck.elements.length !== 4 || petPanelCheck.elements.map(x => x.key).join(',') !== 'earth,water,fire,wind') {
  console.log('FAIL: pet element bars are not the four original-style 地水火风 rows');
  process.exit(1);
}
if (petPanelCheck.barMaxes.length !== 4 || petPanelCheck.barMaxes.some(x => x !== 10)) {
  console.log('FAIL: pet element bars should use the unified 10-point scale');
  process.exit(1);
}
for (const e of petPanelCheck.elements) {
  if (e.value !== Number(petPanelCheck.elementValues[e.key] || 0)) {
    console.log('FAIL: pet element bar value mismatch for ' + e.key);
    process.exit(1);
  }
}
if (petPanelCheck.rows.length !== 3 || petPanelCheck.rows.map(x => x.key).join(',') !== tripleKeys.join(',')) {
  console.log('FAIL: pet growth table does not contain 攻击力/防御力/敏捷力 rows');
  process.exit(1);
}
for (const row of petPanelCheck.rows) {
  if (!petPanelCheck.initial || row.initial !== Number(petPanelCheck.initial[row.key]) || row.current !== Number(petPanelCheck.stats[row.key])) {
    console.log('FAIL: pet 三围 initial/current mismatch for ' + row.key);
    process.exit(1);
  }
  const expectedGrowth = petPanelCheck.level > 1 ? ((row.current - row.initial) / (petPanelCheck.level - 1)).toFixed(2) : '';
  if (row.growth !== expectedGrowth) {
    console.log('FAIL: pet growth was not computed from current actual stats for ' + row.key + ' (got ' + row.growth + ', want ' + expectedGrowth + ')');
    process.exit(1);
  }
}

// v8.57: pet panel mirrors the character's compact stat layout; HP/EXP are
// bars, the repeated current-stat column and 忠诚度 are gone.
const petLeftStats = petPanelCheck.statRows.filter(r => r.side === 'left').map(r => r.label);
const petRightStats = petPanelCheck.statRows.filter(r => r.side === 'right').map(r => r.label);
const petExp = Number(vm.runInContext('P.pets[0].exp || 0', context));
const petNext = Number(vm.runInContext('P.pets[0].next || Math.round((P.pets[0].level || 1) * 10)', context));
console.log('pet panel v8.57', JSON.stringify({ petBars: petPanelCheck.petBars, statRows: petPanelCheck.statRows, growthValues: petPanelCheck.growthValues }));
if (petLeftStats.join(',') !== '攻击力,防御力,敏捷力' || petRightStats.join(',') !== '命中加成,闪避率,暴击率,反击率') {
  console.log('FAIL: pet combat stats are not in left=攻防敏 / right=命中闪避暴击反击 columns'); process.exit(1);
}
if (petPanelCheck.petBars.join(',') !== 'hp,exp' || petPanelCheck.hpText !== (vm.runInContext('P.pets[0].hp + " / " + P.pets[0].max_hp', context)) ||
    petPanelCheck.xpText !== (petExp + ' / ' + petNext)) {
  console.log('FAIL: pet HP/EXP bars do not match character-style values'); process.exit(1);
}
if (petPanelCheck.html.includes('忠诚度') || petPanelCheck.html.includes('经验值') || petPanelCheck.html.includes('NEXT') ||
    petPanelCheck.html.includes('>HP<')) {
  console.log('FAIL: pet panel still contains loyalty or duplicated HP/EXP rows'); process.exit(1);
}
if (petPanelCheck.growthValues !== 6) { console.log('FAIL: pet growth table should only show initial + growth per stat (no duplicate current column)'); process.exit(1); }
// v8.58: the stage has a fixed frame, and different facing images keep one
// shared pixel scale instead of each fitting its own silhouette into the box.
if (!petPanelCheck.html.includes('data-pet-stage') || !html.includes('id="ui2dhd-pet-stage-fixed-v858"') ||
    !html.includes('width:150px; height:172px; min-height:172px; max-width:150px')) {
  console.log('FAIL: pet portrait stage is missing its fixed 150x172 frame / late CSS override'); process.exit(1);
}
const petPortraitCheck = JSON.parse(await vm.runInContext(`(async () => {
  const data = await loadPetPortraitMeta(100373);
  const firsts = data.metas.map(m => (m && m.frames && m.frames[0]) || null);
  const boxes = firsts.map(f => f ? petPortraitFrameBox(data, f) : null);
  return JSON.stringify({ dirs: data.metas.map(m => m && m.dir), maxW: data.maxW, maxH: data.maxH,
    dims: firsts.map(f => f ? [f.w, f.h] : null),
    boxes: boxes.map(b => b ? [Number(b.w.toFixed(3)), Number(b.h.toFixed(3))] : null) });
})()`, context));
console.log('pet portrait scale v8.58', JSON.stringify(petPortraitCheck));
if (petPortraitCheck.dirs.join(',') !== '0,1,2,3,4,5,6,7' || petPortraitCheck.boxes.length !== 8 || petPortraitCheck.boxes.some(b => !b)) {
  console.log('FAIL: pet portrait bounds do not cover all 8 facing directions'); process.exit(1);
}
const portraitScales = petPortraitCheck.boxes.map((b, i) => b[0] / petPortraitCheck.dims[i][0]);
if (portraitScales.some(k => Math.abs(k - portraitScales[0]) > 0.0001) ||
    petPortraitCheck.boxes.some((b, i) => Math.abs(b[1] / petPortraitCheck.dims[i][1] - portraitScales[0]) > 0.0001)) {
  console.log('FAIL: pet facing images do not share one uniform portrait scale'); process.exit(1);
}
if (Math.max(...petPortraitCheck.boxes.map(b => b[0])) > 142.001 || Math.max(...petPortraitCheck.boxes.map(b => b[1])) > 154.001) {
  console.log('FAIL: pet portrait frame exceeds its fixed stage'); process.exit(1);
}
vm.runInContext("closeMenu('pets'); openMenu('char');", context);
const previousElements = vm.runInContext('JSON.stringify(P.elements)', context);
// v8.53 regression: a 5-point character element must draw a HALF bar
// (5/10), not a 5/100 sliver. Pet bars also use the 10-point scale above.
vm.runInContext("P.elements={earth:0,water:5,fire:5,wind:0}; renderMenu(true, 'char')", context);
const charPanelCheck = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const html = panelHost('char').innerHTML;
  const elements = [...html.matchAll(/data-element="([^"]+)" data-value="([^"]*)"/g)]
    .map(m => ({ key: m[1], value: Number(m[2]) }));
  const bars = [...html.matchAll(/<div class="ui2-elem-row" data-element="([^"]+)" data-value="([^"]*)" data-max="([^"]*)"[^>]*>[\\s\\S]*?ui2-elem-fill" style="width:([0-9.]+)%/g)]
    .map(m => ({ key: m[1], value: Number(m[2]), max: Number(m[3]), pct: Number(m[4]) }));
  const statRows = [...html.matchAll(/data-stat="([^"]+)" data-stat-side="([^"]+)"/g)].map(m => ({ label: m[1], side: m[2] }));
  const statCols = [...html.matchAll(/data-stat-col="([^"]+)"/g)].map(m => m[1]);
  return { html, elements, pElements: P.elements, bars, statRows, statCols };
})())`, context));
console.log('char panel v8.50 elements', JSON.stringify(charPanelCheck.elements), 'bars', JSON.stringify(charPanelCheck.bars));
if (charPanelCheck.elements.length !== 4 || charPanelCheck.elements.map(x => x.key).join(',') !== 'earth,water,fire,wind') {
  console.log('FAIL: character panel is missing the four original-style element bars');
  process.exit(1);
}
for (const e of charPanelCheck.elements) {
  if (e.value !== Number(charPanelCheck.pElements[e.key] || 0)) {
    console.log('FAIL: character element bar value mismatch for ' + e.key);
    process.exit(1);
  }
}
const charBars = Object.fromEntries(charPanelCheck.bars.map(b => [b.key, b]));
if (charPanelCheck.bars.length !== 4 || charPanelCheck.bars.some(b => b.max !== 10)) {
  console.log('FAIL: character element bars are not using the 10-point max'); process.exit(1);
}
if (charBars.water.pct !== 50 || charBars.fire.pct !== 50 || charBars.earth.pct !== 0 || charBars.wind.pct !== 0) {
  console.log('FAIL: character element 5/10 is not drawn as a 50% bar (got ' + JSON.stringify(charPanelCheck.bars) + ')'); process.exit(1);
}
const charLeftStats = charPanelCheck.statRows.filter(r => r.side === 'left').map(r => r.label);
const charRightStats = charPanelCheck.statRows.filter(r => r.side === 'right').map(r => r.label);
console.log('character panel v8.57 stats', JSON.stringify({ cols: charPanelCheck.statCols, left: charLeftStats, right: charRightStats }));
if (charPanelCheck.statCols.join(',') !== 'left,right' || charLeftStats.join(',') !== '攻击力,防御力,敏捷力' ||
    charRightStats.join(',') !== '命中加成,闪避率,暴击率,反击率') {
  console.log('FAIL: character combat stats are not left=攻防敏 / right=命中闪避暴击反击'); process.exit(1);
}
if (charPanelCheck.html.includes('石币')) { console.log('FAIL: 石币 should be removed from the character combat sheet'); process.exit(1); }
vm.runInContext('P.elements=' + previousElements + '; renderMenu(true, \'char\'); closeMenu(\'char\')', context);

// v8.57: compact 30-slot backpack — equipped copies disappear from the item
// grid, spirit metadata is visible, and a double click on a bag item equips it.
vm.runInContext(`(() => {
  globalThis.__v857Bag = { inv: P.inventory, eq: P.equip, items: M.items, sel: CM.sel, bagClick: CM.bagClick };
  P.inventory = [{ id: 910100, count: 1 }, { id: 2080, count: 2 }, { id: 910101, count: 2 }];
  P.equip = { head: null, body: null, arm: null, decoration1: null, decoration2: null };
  M.items = M.items || {};
  M.items[910100] = { id: 910100, name: '猛毒测试斧', description: '测试装备', type: 1, attack: 15, defence: 0, agility: 0, hp: 0, mp: 0, price: 100, spiritName: '猛毒', spiritLevel: 4 };
  M.items[910101] = { id: 910101, name: '测试护甲', description: '测试装备', type: 7, attack: 0, defence: 6, agility: 0, hp: 0, mp: 0, price: 100, spiritName: '', spiritLevel: 0 };
  if (!M.items[2080]) M.items[2080] = { id: 2080, name: '药草1', description: '药草1', type: 16 };
  CM.bagClick = null;
  recalcPlayerStats({ fullHeal: true });
  openMenu('items');
})()`, context);
await vm.runInContext("renderMenu(true, 'items')", context);
const bagBefore = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const html = panelHost('items').innerHTML;
  const ids = [...html.matchAll(/<button class="ui2-slot[^"]*" data-id="(\\d+)"/g)].map(m => Number(m[1]));
  return { html, ids, slots: (html.match(/class="ui2-slot/g) || []).length,
    slotsAttr: (html.match(/data-bag-slots="(\\d+)"/) || [])[1] || '',
    hasSpiritDetail: html.includes('data-detail-spirit') && html.includes('猛毒') };
})())`, context));
console.log('bag before equip v8.57', JSON.stringify({ ids: bagBefore.ids, slots: bagBefore.slots, slotsAttr: bagBefore.slotsAttr, hasSpiritDetail: bagBefore.hasSpiritDetail }));
if (bagBefore.slots !== 30 || bagBefore.slotsAttr !== '30' || bagBefore.ids.join(',') !== '910100,2080,910101') {
  console.log('FAIL: backpack should render 30 small slots with the unequipped stacks only'); process.exit(1);
}
if (!bagBefore.hasSpiritDetail) { console.log('FAIL: equipment detail does not visibly show its spirit'); process.exit(1); }
vm.runInContext('bagItemClick(910100)', context);
await new Promise(r => setTimeout(r, 30));
if (vm.runInContext('!!(P.equip.arm && P.equip.arm.id === 910100)', context)) {
  console.log('FAIL: a single click on a bag item should only select it, not equip it'); process.exit(1);
}
vm.runInContext('bagItemClick(910100)', context);
await new Promise(r => setTimeout(r, 80));
const bagAfter = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const html = panelHost('items').innerHTML;
  const ids = [...html.matchAll(/<button class="ui2-slot[^"]*" data-id="(\\d+)"/g)].map(m => Number(m[1]));
  const arm = html.match(/<div class="ui2-equip-slot filled" data-equip-slot="arm"[\\s\\S]*?<\\/div>/);
  return { html, ids, slots: (html.match(/class="ui2-slot/g) || []).length, armEqId: P.equip.arm && P.equip.arm.id,
    armHasSpirit: !!arm && arm[0].includes('data-equip-spirit') && arm[0].includes('猛毒') };
})())`, context));
console.log('bag after double-click equip', JSON.stringify({ ids: bagAfter.ids, slots: bagAfter.slots, armEqId: bagAfter.armEqId, armHasSpirit: bagAfter.armHasSpirit }));
if (bagAfter.armEqId !== 910100 || bagAfter.ids.includes(910100) || bagAfter.slots !== 30 || !bagAfter.armHasSpirit) {
  console.log('FAIL: double-click did not equip the item / hide it from bag / show its spirit on the equipment slot'); process.exit(1);
}
// With two owned copies and one equipped, the remaining copy stays in the bag.
vm.runInContext('P.inventory.find(e => e.id === 910100).count = 2; renderMenu(true, "items")', context);
await new Promise(r => setTimeout(r, 60));
const bagExtra = JSON.parse(vm.runInContext(`JSON.stringify((() => { const s = bagStockEntries().find(e => e.id === 910100); return { count: s && s.count, invCount: P.inventory.find(e => e.id === 910100).count }; })())`, context));
console.log('bag extra-copy accounting', JSON.stringify(bagExtra));
if (bagExtra.count !== 1 || bagExtra.invCount !== 2) { console.log('FAIL: equipped copy must be subtracted without losing extra bag copies'); process.exit(1); }
vm.runInContext(`(() => {
  const b = globalThis.__v857Bag;
  P.inventory = b.inv; P.equip = b.eq; M.items = b.items; CM.sel = b.sel; CM.bagClick = b.bagClick;
  recalcPlayerStats({ fullHeal: true }); refreshPlayerAppearance(); closeMenu('items');
})()`, context);


// v8.50: a deterministic Lv.2 probe makes sure the growth column is not just
// blank (Lv.1) and is truly derived from current stats minus initial stats.
const growthProbe = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const pet = P.pets[0];
  const savedPet = JSON.parse(JSON.stringify(pet));
  pet.level = 2;
  applyFamilyStats(pet, true);
  openMenu('pets'); CM.petView = 'detail'; CM.petIdx = 0; renderMenu(true, 'pets');
  const html = panelHost('pets').innerHTML;
  const rows = [...html.matchAll(/data-triple="([^"]+)" data-initial="([^"]*)" data-current="([^"]*)" data-growth="([^"]*)"/g)]
    .map(m => ({ key: m[1], initial: Number(m[2]), current: Number(m[3]), growth: m[4] }));
  Object.assign(pet, savedPet);
  closeMenu('pets');
  return rows;
})())`, context));
console.log('pet growth probe Lv.2', JSON.stringify(growthProbe));
if (growthProbe.length !== 3) { console.log('FAIL: Lv.2 growth probe has no three rows'); process.exit(1); }
for (const row of growthProbe) {
  const expected = ((row.current - row.initial) / 1).toFixed(2);
  if (!row.growth || row.growth !== expected || row.growth === '0.00') {
    console.log('FAIL: Lv.2 growth probe did not compute +growth from actual 三围 for ' + row.key);
    process.exit(1);
  }
}

// v8.40: forced visual-test encounter using real data IDs (雷龙布洛多斯 + 大象玛恩摩)
vm.runInContext("beginTestBattle('251,261')", context);
const tbDeadline = Date.now() + 20000;
while (Date.now() < tbDeadline && !vm.runInContext('B.active && !!B.tac && B.tac.order.length > 0', context)) await new Promise(r => setTimeout(r, 80));
const tbCheck = vm.runInContext("JSON.stringify({active:B.active,names:B.enemies&&B.enemies.map(e=>e.name),anims:B.enemies&&B.enemies.map(e=>e.anim),families:B.enemies&&B.enemies.map(e=>e.family&&e.family.name),levels:B.enemies&&B.enemies.map(e=>e.level)})", context);
console.log('testbattle', tbCheck);
if (!tbCheck.includes('布洛多斯') || !tbCheck.includes('玛恩摩') || !tbCheck.includes('100351') || !tbCheck.includes('100355')) { console.log('FAIL: forced 雷龙/大象 test battle did not start'); process.exit(1); }
// v8.44/49: turn auto-battle back ON via the shared toggle during the waiting player turn.
const autoBefore = vm.runInContext("JSON.stringify({hp:P.hp,petHp:P.pets[0]&&P.pets[0].hp,enemyHp:B.enemies.map(e=>e.hp)})", context);
vm.runInContext('toggleAutoBattle();', context);
const autoDeadline = Date.now() + 90000;
while (Date.now() < autoDeadline && vm.runInContext('B.active', context)) await new Promise(r => setTimeout(r, 100));
const autoAfter = vm.runInContext("JSON.stringify({active:B.active,round:B.tac&&B.tac.round,phase:B.tac&&B.tac.phase,enemyHp:B.enemies.map(e=>e.hp),struck:!!B.lastStrike,allyHp:P.hp,petHp:P.pets[0]&&P.pets[0].hp})", context);
console.log('autobattle before', autoBefore, 'after', autoAfter);
if (vm.runInContext('B.active', context)) { console.log('FAIL: auto-battle did not finish'); process.exit(1); }
for (let i = 0; i < 100 && !vm.runInContext('S.ready && !B.active', context); i++) await new Promise(r => setTimeout(r, 100));
if (!vm.runInContext('S.ready && !B.active', context)) { console.log('FAIL: map did not finish reloading after auto-battle'); process.exit(1); }

// Bow: a visible arrow must spawn during the shot and be rendered mid-flight.
await equipAndCheckAppearance(4, 100024);
vm.runInContext('AUTO_BATTLE = false; B.arrowDrawCount = 0; beginTestBattle("251,261");', context);
for (let i = 0; i < 250 && !vm.runInContext('B.active && !!B.tac && B.tac.order.length > 0', context); i++) await new Promise(r => setTimeout(r, 80));
if (!vm.runInContext('B.active && !!B.tac', context)) { console.log('FAIL: bow arrow test battle did not start'); process.exit(1); }
rafCb(Date.now());
if (!vm.runInContext('isPlayerBow()', context)) { console.log('FAIL: bow was not equipped for arrow test'); process.exit(1); }
vm.runInContext("globalThis.__arrowHit = hitEnemy(P, B.enemies[0], '你·弓测试', 0.2, { noCounter: true });", context);
let arrowInfo = null;
for (let i = 0; i < 120 && !arrowInfo; i++) {
  await new Promise(r => setTimeout(r, 20));
  const raw = vm.runInContext("B.arrows && B.arrows.length ? JSON.stringify({n:B.arrows.length,kind:B.arrows[0].kind,sx:Math.round(B.arrows[0].sx),sy:Math.round(B.arrows[0].sy),ex:Math.round(B.arrows[0].ex),ey:Math.round(B.arrows[0].ey)}) : ''", context);
  if (raw) arrowInfo = JSON.parse(raw);
}
console.log('bow arrow', JSON.stringify(arrowInfo));
if (!arrowInfo || arrowInfo.kind !== 'bow' || arrowInfo.n < 1) { console.log('FAIL: bow attack did not spawn a visible arrow projectile'); process.exit(1); }
if (!Number.isFinite(arrowInfo.sx) || !Number.isFinite(arrowInfo.sy)) { console.log('FAIL: arrow has no screen position'); process.exit(1); }
await new Promise(r => setTimeout(r, 230)); // after the bow-release delay, while the arrow is mid-flight
rafCb(performance.now());
const arrowDrawn = vm.runInContext('B.arrowDrawCount || 0', context);
console.log('bow arrow draw frames:', arrowDrawn);
if (arrowDrawn < 1) { console.log('FAIL: arrow projectile was not drawn'); process.exit(1); }
await vm.runInContext('globalThis.__arrowHit', context);
vm.runInContext('B.arrows = []; endBattle();', context);
console.log('OK: world loaded, player moved, warp works, battle ran, pathfinding works, NPC dialog + save work, bow arrow drawn');

// v8.68: original mammoth bus routes/fares, on-map ride and a round trip
// between the two parked stop sprites (including the synthetic return stop).
const mammothBusProbe = JSON.parse(await vm.runInContext(`(async () => {
  const oldGold = P.gold, oldMap = S.mapId;
  P.gold = 200; updateHudState();
  await loadMap(100);
  const route = S.buses.find(r => r.id === 'bus');
  const orig = S.npcs.find(n => n.busKey === 'bus:forward');
  const rev = S.npcs.find(n => n.busKey === 'bus:reverse');
  const d1 = mammothDialogData(orig);
  const dlg = mammothDialogData(rev);
  // Original refusal rules: insufficient fare and delivery luggage.
  P.gold = route.fare - 1; const goldBeforeRefusal = P.gold;
  boardMammothBus(d1.bus);
  const poor = {still:!S.busRide, gold:P.gold === goldBeforeRefusal, text:document.getElementById('dlgBody').textContent};
  P.gold = 200; const inv = P.inventory || []; inv.push({id:2402, count:1}); P.inventory = inv;
  boardMammothBus(d1.bus);
  const denied = {still:!S.busRide, gold:P.gold === 200, text:document.getElementById('dlgBody').textContent};
  P.inventory = inv.filter((it, i) => i !== inv.length - 1);
  const goldBefore = P.gold;
  boardMammothBus(d1.bus);
  const ride = {active:!!S.busRide, gold:P.gold, paid:goldBefore - P.gold, key:S.busRide && S.busRide.key,
    n:S.busRide && S.busRide.points.length, dir:S.busRide && S.busRide.dir,
    riderDir:S.busRide && S.busRide.riderDir, playerDir:S.player.dir,
    x:S.player.px, y:S.player.py, hud:S.mapName};
  const baseStart = S.busRide.started;
  S.busRide.started -= 1000;
  const probeNow = performance.now();
  const moved = mammothRidePosition(S.busRide, probeNow - MAMMOTH_FOLLOWER_LAG_MS);
  const busPos = mammothRidePosition(S.busRide, probeNow);
  draw();
  const walks = await Promise.all(Array.from({length:8},(_,d) => ensureMammothWalk(d)));
  const walk = walks[7];
  ride.moved = Math.round(moved.fx - ride.x); ride.movedY = Math.round(moved.fy - ride.y);
  ride.busGapX = Math.round(busPos.fx - moved.fx); ride.busGapY = Math.round(busPos.fy - moved.fy); ride.followerLagMs = MAMMOTH_FOLLOWER_LAG_MS;
  ride.followerMovingDir = moved.dir; ride.busMovingDir = busPos.dir;
  ride.walkWhileFollowing = draw.toString().includes('(p.moving || S.busRide)');
  ride.gridSteps = S.busRide.cum[S.busRide.cum.length - 1]; ride.msPerStep = S.busRide.stepMs;
  ride.walkFrames = walk.frames.length; ride.walkMs = walk.ms; ride.drawn = true;
  ride.walkFramesAll = walks.map(w => w.frames.length).join(',');
  ride.routeDirs = [];
  for (let st = 0; st < ride.gridSteps; st++) {
    const q = mammothRidePosition(S.busRide, S.busRide.started + st * ride.msPerStep);
    if (q.dir != null && !ride.routeDirs.includes(q.dir)) ride.routeDirs.push(q.dir);
  }
  S.busRide.started = performance.now() - (S.busRide.cum[S.busRide.cum.length - 1] * S.busRide.stepMs + 20);
  finishMammothRide(S.busRide);
  const arrived = {ready:S.ready, map:S.mapId, e:S.player.e, s:S.player.s, wantE:117, wantS:653,
    reverseParked:!!S.npcs.find(n => n.busKey === 'bus:reverse' && n.virtual), rideOver:!S.busRide};
  const rev2 = S.npcs.find(n => n.busKey === 'bus:reverse');
  const d2 = mammothDialogData(rev2);
  boardMammothBus(d2.bus);
  const revRide = {active:!!S.busRide, reversed:S.busRide && S.busRide.reversed, key:S.busRide && S.busRide.key,
    dir:S.busRide && S.busRide.dir, firstE:S.busRide && S.busRide.points[0].e, firstS:S.busRide && S.busRide.points[0].s,
    riderDir:S.busRide && S.busRide.riderDir, playerDir:S.player.dir,
    paid:150 - P.gold};
  const walkBack = await ensureMammothWalk(S.busRide.dir); revRide.walkFrames = walkBack.frames.length; // first reverse segment heads up-left dir3
  S.busRide.started = performance.now() - (S.busRide.cum[S.busRide.cum.length - 1] * S.busRide.stepMs + 20);
  finishMammothRide(S.busRide);
  const back = {ready:S.ready, map:S.mapId, e:S.player.e, s:S.player.s, wantE:628, wantS:485, rideOver:!S.busRide};
  P.gold = oldGold; updateHudState(); saveGame(true);
  return JSON.stringify({route:{name:route.name,fare:route.fare,n:route.points.length,walkN:route.walkForward.length,arrival:route.arrivalForward,back:route.arrivalReverse},
    orig:!!orig, rev:!!rev, d1:{kind:d1.kind,name:d1.name,text:d1.text,fwd:!d1.bus.reverse}, dlg:{reverse:dlg.bus.reverse},
    origDir:orig.dir, revDir:rev.dir, origSprite:!!orig.sprite, revSprite:!!rev.sprite, origPos:[orig.e,orig.s], revPos:[rev.e,rev.s],
    origHD:!!(orig.sprite && orig.sprite.soft4x && orig.sprite.w === 96), revHD:!!(rev.sprite && rev.sprite.soft4x && rev.sprite.w === 96),
    origImg:orig.sprite && orig.sprite.im.src,
    bridgeWalk:walkable(585,363), waterWalk:walkable(0,0), blockLength:S.block && S.block.length, cells:S.W * S.H,
    poor, denied, ride, arrived, revRide, back});
})()`, context));
console.log('mammoth bus:', JSON.stringify(mammothBusProbe));
if (!mammothBusProbe.orig || !mammothBusProbe.rev || !mammothBusProbe.origSprite || !mammothBusProbe.revSprite || !mammothBusProbe.origHD || !mammothBusProbe.revHD || !String(mammothBusProbe.origImg || '').includes('/api/play/unit-image/119172.png') ||
    mammothBusProbe.route.name !== '萨姆吉尔～玛丽那丝' || mammothBusProbe.route.fare !== 50 || mammothBusProbe.route.n !== 66 || mammothBusProbe.route.walkN !== 700 ||
    !mammothBusProbe.bridgeWalk || mammothBusProbe.waterWalk || mammothBusProbe.blockLength !== mammothBusProbe.cells ||
    mammothBusProbe.origPos.join(',') !== '627,485' || mammothBusProbe.revPos.join(',') !== '117,654' || mammothBusProbe.origDir !== 7 || mammothBusProbe.revDir !== 7 ||
    mammothBusProbe.d1.kind !== 'bus' || mammothBusProbe.d1.name !== '长毛象公交' || !mammothBusProbe.d1.text.includes('票价 50 G') || !mammothBusProbe.d1.fwd || !mammothBusProbe.dlg.reverse ||
    !mammothBusProbe.poor.still || !mammothBusProbe.poor.text || !mammothBusProbe.denied.still || !mammothBusProbe.denied.text ||
    !mammothBusProbe.ride.active || mammothBusProbe.ride.paid !== 50 || mammothBusProbe.ride.key !== 'bus:forward' || mammothBusProbe.ride.n !== 700 || mammothBusProbe.ride.dir !== 5 || mammothBusProbe.ride.riderDir !== 5 || mammothBusProbe.ride.playerDir !== 5 ||
    mammothBusProbe.ride.gridSteps !== 699 || mammothBusProbe.ride.msPerStep !== 200 || mammothBusProbe.ride.moved < 76 || mammothBusProbe.ride.moved > 84 || mammothBusProbe.ride.movedY < 56 || mammothBusProbe.ride.movedY > 64 || mammothBusProbe.ride.busGapX !== 16 || mammothBusProbe.ride.busGapY !== 60 || mammothBusProbe.ride.followerLagMs !== 300 || mammothBusProbe.ride.followerMovingDir !== 7 || mammothBusProbe.ride.busMovingDir !== 6 || !mammothBusProbe.ride.walkWhileFollowing || !(mammothBusProbe.ride.walkFrames > 1) || !mammothBusProbe.ride.drawn ||
    mammothBusProbe.ride.walkFramesAll !== '6,6,6,6,6,6,6,6' || mammothBusProbe.ride.routeDirs.length !== 8 ||
    !mammothBusProbe.arrived.ready || mammothBusProbe.arrived.map !== 100 || mammothBusProbe.arrived.e !== mammothBusProbe.arrived.wantE || mammothBusProbe.arrived.s !== mammothBusProbe.arrived.wantS ||
    !mammothBusProbe.arrived.reverseParked || !mammothBusProbe.arrived.rideOver ||
    !mammothBusProbe.revRide.active || !mammothBusProbe.revRide.reversed || mammothBusProbe.revRide.key !== 'bus:reverse' || mammothBusProbe.revRide.dir !== 3 || mammothBusProbe.revRide.riderDir !== 3 || mammothBusProbe.revRide.playerDir !== 3 ||
    mammothBusProbe.revRide.firstE !== 117 || mammothBusProbe.revRide.firstS !== 654 || mammothBusProbe.revRide.paid !== 50 || !(mammothBusProbe.revRide.walkFrames > 1) ||
    !mammothBusProbe.back.ready || mammothBusProbe.back.map !== 100 || mammothBusProbe.back.e !== mammothBusProbe.back.wantE || mammothBusProbe.back.s !== mammothBusProbe.back.wantS || !mammothBusProbe.back.rideOver) {
  console.log('FAIL: mammoth bus did not complete original fare/route/ride/return-stop flow'); process.exit(1);
}
console.log('OK: mammoth bus six original routes available; forward/reverse ride, fare, luggage refusal, walking frames and arrival passed');

// v8.78: clicking a door/warp portal walks there first; map switch happens
// only when the player reaches its cell.
const portalApproachProbe = JSON.parse(await vm.runInContext(`(async () => {
  const p = S.player, old = {e:p.e, s:p.s, dir:p.dir, map:S.mapId};
  const cands = S.npcs.filter(n => n.portal && S.warps.some(w => w.src_x === n.e && w.src_y === n.s))
    .map(n => ({n, d:Math.abs(n.e - old.e) + Math.abs(n.s - old.s)})).sort((a,b) => a.d - b.d);
  let picked = null, path = null;
  for (const cand of cands) { const pp = findPath(cand.n.e, cand.n.s, old.e, old.s); if (pp) { picked = cand.n; path = pp; break; } }
  if (!picked) return JSON.stringify({skip:true});
  const w = S.warps.find(x => x.src_x === picked.e && x.src_y === picked.s);
  S.path = []; S.pendingWarp = null;
  approachNpcWarp(picked);
  const pending = S.pendingWarp;
  const start = {mapBefore:S.mapId, target:picked.name || 'door', from:[old.e,old.s], to:[picked.e,picked.s],
    pendingE:pending && pending.e, pendingS:pending && pending.s, portal:pending && pending.portal, pathN:S.path.length,
    walkedNotTeleported: S.mapId === old.map && S.ready && !!pending};
  // Simulate finishing the final step at the portal cell, then the normal
  // tick arrival hook checkWarp() must be what switches maps.
  S.player.moving = null;
  S.player.e = pending.e; S.player.s = pending.s; placePlayer();
  const fired = checkWarp();
  let arrived = false;
  for (let i = 0; i < 300; i++) {
    await new Promise(r => setTimeout(r, 30));
    if (S.ready && S.mapId !== old.map) { arrived = true; break; }
  }
  const end = {arrived, map:S.mapId, wantMap:w.dst_map, e:S.player.e, s:S.player.s, fired};
  await loadMap(old.map, {e:old.e, s:old.s, dir:old.dir});
  return JSON.stringify({skip:false, start, end});
})()`, context));
console.log('portal approach:', JSON.stringify(portalApproachProbe));
if (!portalApproachProbe.skip && (!portalApproachProbe.start.walkedNotTeleported || portalApproachProbe.start.portal !== true ||
    portalApproachProbe.start.pathN < 1 || portalApproachProbe.start.pendingE !== portalApproachProbe.start.to[0] ||
    portalApproachProbe.start.pendingS !== portalApproachProbe.start.to[1] || !portalApproachProbe.end.fired ||
    !portalApproachProbe.end.arrived || portalApproachProbe.end.map !== portalApproachProbe.end.wantMap)) {
  console.log('FAIL: clicking a door must walk to it and switch only on arrival'); process.exit(1);
}
console.log('OK: portal click routes approach; map switch fires only at arrival');

// v8.85: each Samgir battle variant must be a literal board-shaped crop of
// real map1000: same ground texture ids/positions, same object ids/positions
// and the same block cells. The five layouts are actual places in that map.
const samgirPatchProbe = JSON.parse(await vm.runInContext(`(async () => {
  await loadMap(1000);
  const out = [];
  for (let vi = 0; vi < 5; vi++) {
    prepareBattleBoard('grass', vi); await preloadBattlePropArt();
    const b = TAC_BOARD, rp = b.realPatch;
    const sameGround = b.realGround.length === 257 && b.realGround.every(g => {
      const idx = (rp.s + g.s) * S.W + (rp.e + g.e);
      return S.layers[0][idx] === g.tid && !!S.tiles[g.tid] && !!S.tiles[g.tid].img;
    });
    const sameObjects = b.realObjects.every(o => {
      const idx = (rp.s + o.s) * S.W + (rp.e + o.e);
      return S.layers[1][idx] === o.tid && !!S.tiles[o.tid] && !!S.tiles[o.tid].img;
    });
    let expectedBlocked = 0, blockExact = true;
    for (const c of TAC_BOARD_CELLS) {
      const idx = (rp.s + c.s) * S.W + (rp.e + c.e);
      if (S.block[idx]) expectedBlocked++;
      if (!!S.block[idx] !== tacObstacleAt(c.e, c.s)) blockExact = false;
    }
    const blocked = new Set(b.obstacles.map(o => o.e + ',' + o.s));
    const seen = new Set(['0,6']); const q = [{e:0,s:6}];
    while (q.length) {
      const c = q.pop();
      for (const d of [[1,0],[-1,0],[0,1],[0,-1]]) {
        const ne = c.e + d[0], ns = c.s + d[1], k = ne + ',' + ns;
        if (blocked.has(k) || seen.has(k) || !tacBoardHas(ne,ns)) continue;
        seen.add(k); q.push({e:ne,s:ns});
      }
    }
    const slotsReachable = battleEnemySlots(5).concat(OUR_PARTY_SLOTS.people, OUR_PARTY_SLOTS.pets)
      .every(p => seen.has(p.e + ',' + p.s));
    const counts = {}; for (const o of b.obstacles) counts[o.type] = (counts[o.type] || 0) + 1;
    const coveredByObjects = new Set(); const multi = [];
    for (const o of b.realObjects) {
      const mt = S.tileMeta[String(o.tid)];
      if (!mt || Number(mt[4]) !== 1) continue;
      const fw = Math.max(1, Number(mt[6]) || 1), fd = Math.max(1, Number(mt[7]) || 1);
      const localCells = [];
      for (let yy = o.s; yy >= o.s - fd + 1; yy--) for (let xx = o.e; xx <= o.e + fw - 1; xx++) {
        if (!tacBoardHas(xx, yy)) continue;
        const k = xx + ',' + yy; coveredByObjects.add(k); localCells.push(k);
      }
      if (fw > 1 || fd > 1) {
        const blockedCells = localCells.filter(k => blocked.has(k));
        multi.push({tid:o.tid, anchor:[o.e,o.s], fw:fw, fd:fd, cells:localCells, blockedCells:blockedCells,
          source:o.source || 'inside', covered:blockedCells.every(k => coveredByObjects.has(k))});
      }
    }
    const uncoveredBlocked = [];
    for (const c of TAC_BOARD_CELLS) {
      const idx = (rp.s + c.s) * S.W + (rp.e + c.e);
      if (!S.block[idx]) continue;
      const gm = S.tileMeta[String(S.layers[0][idx])];
      if (gm && Number(gm[4]) === 1) continue; // blocked by ground texture itself
      if (!coveredByObjects.has(c.key)) uncoveredBlocked.push(c.key);
    }
    out.push({vi:vi, origin:[rp.e,rp.s], name:rp.name, groundN:b.realGround.length, objectN:b.realObjects.length,
      groundDistinct:new Set(b.realGround.map(g => g.tid)).size, obstacles:b.obstacles.length, expectedBlocked:expectedBlocked,
      sameGround:sameGround, sameObjects:sameObjects, blockExact:blockExact, slotsReachable:slotsReachable, counts:counts,
      reachable:seen.size, uncoveredBlocked:uncoveredBlocked, multi:multi});
  }
  prepareBattleBoard('grass', 2); await preloadBattlePropArt();
  ctx.trace.draws.length = 0; drawBattleGroundGrid();
  drawRealBattleObjectLayer(realBattleObjectLayers().parts);
  const heights = ctx.trace.draws.map(d => Math.round(d.h));
  return JSON.stringify({map:S.mapId, label:TAC_BOARD.propSource, variants:out, drawCount:ctx.trace.draws.length,
    drawExpected:TAC_BOARD.realGround.length + TAC_BOARD.realObjects.length, maxDrawH:Math.max(...heights), scale:BATTLE_GRID_SCALE,
    objectDraws:TAC_BOARD.realObjects.length, groundDraws:TAC_BOARD.realGround.length});
})()`, context));
console.log('Samgir real-map battle patches:', JSON.stringify(samgirPatchProbe));
if (samgirPatchProbe.map !== 1000 || samgirPatchProbe.label.indexOf('萨姆吉尔村外·') !== 0 ||
    samgirPatchProbe.variants.length !== 5 || samgirPatchProbe.drawCount !== samgirPatchProbe.drawExpected ||
    samgirPatchProbe.groundDraws !== 257 || samgirPatchProbe.objectDraws !== 18 || samgirPatchProbe.maxDrawH < 100 ||
    samgirPatchProbe.variants.some(v => !v.sameGround || !v.sameObjects || !v.blockExact || !v.slotsReachable ||
      v.groundN !== 257 || v.groundDistinct < 3 || v.obstacles !== v.expectedBlocked || v.counts.tree < 1 || v.counts.rock < 1 || v.counts.pond < 1 ||
      v.uncoveredBlocked.length !== 0 || v.multi.some(m => !m.covered)) ||
    !samgirPatchProbe.variants.some(v => v.multi.some(m => (m.fw > 1 || m.fd > 1) && m.blockedCells.length > 0 && m.source === 'outside-footprint')) ||
    !samgirPatchProbe.variants.some(v => v.multi.some(m => (m.fw > 1 || m.fd > 1) && m.blockedCells.length > 1 && m.source === 'inside'))) {
  console.log('FAIL: Samgir variants must copy ground, object layout and block cells from their real map1000 patches'); process.exit(1);
}
console.log('OK: all five Samgir layouts match real map1000 ground/object textures, relative positions and passability');

// v8.97: wild battles on map100 use ten distant natural-only terrain patches
// (five grass, five sand), far from all villages and free of buildings/walls.
const samgirExteriorProbe = JSON.parse(await vm.runInContext(`(async () => {
  await loadMap(100);
  const groups = {};
  for (const theme of ['grass', 'sand']) {
    const list = [];
    for (let vi = 0; vi < 5; vi++) {
      prepareBattleBoard(theme, vi); await preloadBattlePropArt();
      const b = TAC_BOARD, rp = b.realPatch;
      const sameGround = b.realGround.length === 257 && b.realGround.every(g => {
        const idx = (rp.s + g.s) * S.W + (rp.e + g.e);
        return S.layers[0][idx] === g.tid && !!S.tiles[g.tid] && !!S.tiles[g.tid].img;
      });
      const sameObjects = b.realObjects.every(o => {
        const idx = (rp.s + o.s) * S.W + (rp.e + o.e);
        return S.layers[1][idx] === o.tid && !!S.tiles[o.tid] && !!S.tiles[o.tid].img;
      });
      let blockExact = true, expected = 0;
      for (const c of TAC_BOARD_CELLS) {
        const idx = (rp.s + c.s) * S.W + (rp.e + c.e);
        if (S.block[idx]) expected++;
        if (!!S.block[idx] !== tacObstacleAt(c.e, c.s)) blockExact = false;
      }
      const blocked = new Set(b.obstacles.map(o => o.e + ',' + o.s));
      const seen = new Set(['0,6']); const q = [{e:0,s:6}];
      while (q.length) {
        const c = q.pop();
        for (const d of [[1,0],[-1,0],[0,1],[0,-1]]) {
          const ne = c.e + d[0], ns = c.s + d[1], k = ne + ',' + ns;
          if (blocked.has(k) || seen.has(k) || !tacBoardHas(ne,ns)) continue;
          seen.add(k); q.push({e:ne,s:ns});
        }
      }
      const slotsReachable = battleEnemySlots(5).concat(OUR_PARTY_SLOTS.people, OUR_PARTY_SLOTS.pets)
        .every(p => seen.has(p.e + ',' + p.s));
      const counts = {}; for (const o of b.obstacles) counts[o.type] = (counts[o.type] || 0) + 1;
      list.push({origin:[rp.e,rp.s],name:rp.name,groundN:b.realGround.length,objectN:b.realObjects.length,
        obstacles:b.obstacles.length,expected:expected,sameGround:sameGround,sameObjects:sameObjects,
        blockExact:blockExact,slotsReachable:slotsReachable,counts:counts});
    }
    groups[theme] = list;
  }
  prepareBattleBoard('sand', 0); await preloadBattlePropArt();
  ctx.trace.draws.length = 0; drawBattleGroundGrid();
  drawRealBattleObjectLayer(realBattleObjectLayers().parts);
  return JSON.stringify({map:S.mapId, label:TAC_BOARD.propSource, groups:groups, drawCount:ctx.trace.draws.length,
    drawExpected:TAC_BOARD.realGround.length + TAC_BOARD.realObjects.length, selected:TAC_BOARD.realPatch,
    sandObjectDraws:TAC_BOARD.realObjects.length});
})()`, context));
console.log('map100 wild battle patches:', JSON.stringify(samgirExteriorProbe));
const expectedMap100Origins = {
  grass:['415,414','370,453','585,345','432,517','81,516'],
  sand:['300,456','448,248','544,492','432,460','664,588']
};
if (samgirExteriorProbe.map !== 100 || samgirExteriorProbe.label.indexOf('大岛荒野·') !== 0 ||
    samgirExteriorProbe.drawCount !== samgirExteriorProbe.drawExpected ||
    !samgirExteriorProbe.selected || samgirExteriorProbe.sandObjectDraws < 1 ||
    ['grass','sand'].some(theme => samgirExteriorProbe.groups[theme].length !== 5 ||
      samgirExteriorProbe.groups[theme].map(v => v.origin.join(',')).join('|') !== expectedMap100Origins[theme].join('|') ||
      samgirExteriorProbe.groups[theme].some(v => !v.sameGround || !v.sameObjects || !v.blockExact || !v.slotsReachable ||
        v.groundN !== 257 || v.obstacles !== v.expected ||
        v.counts.tree + v.counts.rock + v.counts.pond < 1 ||
        (theme === 'grass' && v.counts.pond < 1)))) {
  console.log('FAIL: map100 wild battles must use distant natural-only ground/object/block patches'); process.exit(1);
}
console.log('OK: map100 wild battles use five grass and five sand natural patches far from every village');

// v8.89: real-map upright objects are interleaved with actors using the same
// original checkPrioPartsVsChar rule as the overworld. A treed tree must be
// attached after an actor standing behind it, while an actor in front stays
// unoccluded.
const battleOcclusionProbe = JSON.parse(vm.runInContext(`(() => {
  const layers = realBattleObjectLayers();
  const trees = layers.parts.filter(p => BATTLE_REAL_TREE_IDS.has(p.tid));
  let found = null;
  for (const part of trees) {
    for (const c of TAC_BOARD_CELLS) {
      if (tacObstacleAt(c.e,c.s)) continue;
      const pa = battleGridAnchor(c.e,c.s);
      const actor = {gridE:c.e, gridS:c.s, ax:pa.x, ay:pa.y};
      if (!battlePartCoversUnit(part,actor)) continue;
      const order = battleAttachmentForUnits([actor]);
      found = {tree:part.tid, anchor:[part.e,part.s], actor:[c.e,c.s],
        attached:order.attached[0].some(q => q.tid === part.tid && q.e === part.e && q.s === part.s),
        inBehind:order.behind.some(q => q.tid === part.tid && q.e === part.e && q.s === part.s),
        attachedCount:order.attached[0].length, behindCount:order.behind.length};
      break;
    }
    if (found) break;
  }
  let frontVisible = false;
  if (found) {
    const part = trees.find(p => p.tid === found.tree && p.e === found.anchor[0] && p.s === found.anchor[1]);
    for (const c of TAC_BOARD_CELLS) {
      if (tacObstacleAt(c.e,c.s)) continue;
      const pa = battleGridAnchor(c.e,c.s);
      if (!battlePartCoversUnit(part,{gridE:c.e,gridS:c.s,ax:pa.x,ay:pa.y})) { frontVisible = true; break; }
    }
  }
  return JSON.stringify({treeParts:trees.length, objectParts:layers.parts.length, found:found, frontVisible:frontVisible});
})()`, context));
console.log('battle tree occlusion:', JSON.stringify(battleOcclusionProbe));
if (!battleOcclusionProbe.treeParts || !battleOcclusionProbe.found || !battleOcclusionProbe.found.attached ||
    battleOcclusionProbe.found.inBehind || battleOcclusionProbe.found.attachedCount < 1 || !battleOcclusionProbe.frontVisible) {
  console.log('FAIL: battle trees must occlude actors behind them but not actors in front'); process.exit(1);
}
console.log('OK: real-map battle trees use overworld depth occlusion for actors behind/in front');

// v8.95: battle objects use the same real-pixel occlusion fade as the world.
const battleFadeProbe = JSON.parse(vm.runInContext(`(() => {
  const layers = realBattleObjectLayers();
  const trees = layers.parts.filter(p => BATTLE_REAL_TREE_IDS.has(p.tid));
  const makeMask = (size, points) => {
    const mask = new Uint8Array(size * size);
    let left = size, top = size, right = -1, bottom = -1, count = 0;
    for (const [x, y] of points) {
      mask[y * size + x] = 1; count++;
      if (x < left) left = x; if (x > right) right = x;
      if (y < top) top = y; if (y > bottom) bottom = y;
    }
    return {mask:mask, width:size, height:size, left:left, top:top,
      right:right + 1, bottom:bottom + 1, count:count};
  };
  const L = makeMask(5, [[0,0],[1,0],[2,0],[3,0],[4,0],[0,1],[0,2],[0,3],[0,4]]);
  const inner = makeMask(5, [[2,2],[3,2],[4,2],[2,3],[3,3],[4,3],[2,4],[3,4],[4,4]]);
  const fullPoints = [];
  for (let y = 0; y < 5; y++) for (let x = 0; x < 5; x++) fullPoints.push([x,y]);
  const full = makeMask(5, fullPoints);
  const maskUnit = {kind:'enemy', fr:{im:{src:'test-battle-mask-unit'}, w:5, h:5},
    sc:1, dx:0, dy:0};
  const maskPart = {x:0, y:0, w:5, h:5, img:{src:'test-battle-mask-part'}};
  OCCLUDER_MASK_CACHE.set('test-battle-mask-part|5x5', inner);
  const maskDisjoint = battlePartOverlapsUnit(maskPart, maskUnit, L);
  const maskOverlap = battlePartOverlapsUnit(maskPart, maskUnit, full);
  OCCLUDER_MASK_CACHE.delete('test-battle-mask-part|5x5');

  const frame = {im:{src:'test-battle-unit', width:32, height:32}, w:32, h:32, ox:-16, oy:-32};
  const unitAt = c => {
    const pa = battleGridAnchor(c.e, c.s);
    return {kind:'enemy', fr:frame, sc:1, dx:Math.round(pa.x + frame.ox), dy:Math.round(pa.y + frame.oy),
      gridE:c.e, gridS:c.s, ax:pa.x, ay:pa.y, down:false};
  };
  let target = null, behindCell = null, frontCell = null;
  for (const p of trees) {
    for (const c of TAC_BOARD_CELLS) {
      if (tacObstacleAt(c.e, c.s)) continue;
      const pa = battleGridAnchor(c.e, c.s);
      const actor = {gridE:c.e, gridS:c.s, ax:pa.x, ay:pa.y};
      if (!battlePartCoversUnit(p, actor)) continue;
      if (!battlePartOverlapsUnit(p, unitAt(c), null)) continue;
      target = {tid:p.tid, e:p.e, s:p.s}; behindCell = {e:c.e, s:c.s};
      break;
    }
    if (target) break;
  }
  if (target) {
    const p = layers.parts.find(q => q.tid === target.tid && q.e === target.e && q.s === target.s);
    for (const c of TAC_BOARD_CELLS) {
      if (tacObstacleAt(c.e, c.s)) continue;
      const pa = battleGridAnchor(c.e, c.s);
      if (!battlePartCoversUnit(p, {gridE:c.e, gridS:c.s, ax:pa.x, ay:pa.y})) {
        frontCell = {e:c.e, s:c.s}; break;
      }
    }
  }
  const findTarget = order => {
    const all = order.behind.concat(...order.attached);
    return all.find(q => target && q.tid === target.tid && q.e === target.e && q.s === target.s);
  };
  let behindAlpha = null, frontAlpha = null, behindOccludes = null, frontOccludes = null;
  if (target && frontCell) {
    B.occluderFade = new Map(); S.dt = 50;
    let order = null;
    for (let i = 0; i < 8; i++) order = battleOccluderState([unitAt(behindCell)]);
    const backPart = findTarget(order);
    if (backPart) { behindAlpha = backPart.fadeAlpha; behindOccludes = backPart.occludesUnit; }
    for (let i = 0; i < 8; i++) order = battleOccluderState([unitAt(frontCell)]);
    const frontPart = findTarget(order);
    if (frontPart) { frontAlpha = frontPart.fadeAlpha; frontOccludes = frontPart.occludesUnit; }
  }
  B.occluderFade = new Map(); S.dt = 16.7;
  return JSON.stringify({target:target, behindCell:behindCell, frontCell:frontCell,
    behindAlpha:behindAlpha, behindOccludes:behindOccludes, frontAlpha:frontAlpha,
    frontOccludes:frontOccludes, maskDisjoint:maskDisjoint, maskOverlap:maskOverlap,
    fadeAlpha:OCCLUDER_FADE_ALPHA});
})()`, context));
console.log('battle occluder fade:', JSON.stringify(battleFadeProbe));
if (!battleFadeProbe.target || !battleFadeProbe.frontCell || battleFadeProbe.maskDisjoint ||
    !battleFadeProbe.maskOverlap || battleFadeProbe.behindOccludes !== true ||
    Math.abs(battleFadeProbe.behindAlpha - battleFadeProbe.fadeAlpha) > 0.001 ||
    battleFadeProbe.frontOccludes !== false || battleFadeProbe.frontAlpha < 0.999) {
  console.log('FAIL: battle upright objects must fade only over covered units and recover otherwise');
  process.exit(1);
}
console.log('OK: battle trees/objects fade over covered units and restore when behind/in front');

// ---- two active pets and tactical opportunity attacks ----
for (let i = 0; i < 100 && vm.runInContext('B.active', context); i++) await new Promise(r => setTimeout(r, 50));
if (vm.runInContext('B.active', context)) { console.log('FAIL: battle still active before two-pet probe'); process.exit(1); }
const petsBeforeTwoPet = vm.runInContext('JSON.stringify(P.pets)', context);
vm.runInContext(`(() => {
  const base = P.pets[0] || makePet('巴朵兰恩', 100373, 1, 106);
  P.pets = [JSON.parse(JSON.stringify(base)), makePet('借机测试宠', 100373, 1, 106)];
  AUTO_BATTLE = false;
})()`, context);
vm.runInContext("globalThis.__realSleepTwoPet = sleep; sleep = ms => new Promise(r => setTimeout(r, Math.min(ms, 10)));", context);
await vm.runInContext("beginTestBattle('251,261')", context);
const twoPetDeadline = Date.now() + 20000;
while (Date.now() < twoPetDeadline && !vm.runInContext('B.active && !!B.tac && B.tac.order.length > 0', context)) {
  await new Promise(r => setTimeout(r, 80));
}
if (!vm.runInContext('B.active && !!B.tac', context)) { console.log('FAIL: two-pet test battle did not start'); process.exit(1); }
const twoPetProbe = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const ps = activeBattlePets();
  const allies = tacUnits().filter(tacIsAlly);
  return {
    activePets: ps.length,
    allyUnits: allies.length,
    petsInUnits: ps.every(p => allies.includes(p)),
    petsInOrder: ps.every(p => (B.tac.order || []).includes(p)),
    sets: B.petSets.filter(Boolean).length,
    scales: ps.map(p => p.scale),
    distinct: new Set(ps.map(p => p.ge + ',' + p.gs).concat([P.ge + ',' + P.gs])).size === 3
  };
})())`, context));
console.log('two pet battle:', JSON.stringify(twoPetProbe));
if (twoPetProbe.activePets !== 2 || twoPetProbe.allyUnits !== 3 || !twoPetProbe.petsInUnits || !twoPetProbe.petsInOrder ||
    twoPetProbe.sets !== 2 || !twoPetProbe.distinct || twoPetProbe.scales.some(s => !(s > 0 && s <= 1))) {
  console.log('FAIL: two active pets must both load sprites and join the tactical unit list'); process.exit(1);
}
const twoPetAutoBefore = JSON.parse(vm.runInContext("JSON.stringify({hp:P.hp,petHp:activeBattlePets().map(p=>p.hp),enemies:B.enemies.map(e=>e.hp)})", context));
vm.runInContext("AUTO_BATTLE = true; tacAutoStartCurrent();", context);
const twoPetAutoDeadline = Date.now() + 60000;
while (Date.now() < twoPetAutoDeadline && vm.runInContext('B.active', context)) await new Promise(r => setTimeout(r, 80));
if (vm.runInContext('B.active', context)) { console.log('FAIL: two-pet auto battle did not finish'); process.exit(1); }
for (let i = 0; i < 100 && !vm.runInContext('S.ready && !B.active', context); i++) await new Promise(r => setTimeout(r, 100));
if (!vm.runInContext('S.ready && !B.active', context)) { console.log('FAIL: map did not finish reloading after two-pet auto battle'); process.exit(1); }
const twoPetAutoAfter = JSON.parse(vm.runInContext("JSON.stringify({enemies:B.enemies.map(e=>({hp:e.hp,dead:!!e.dead})),pets:activeBattlePets().map(p=>({hp:p.hp,downAt:!!p.downAt}))})", context));
console.log('two pet auto battle:', JSON.stringify({before:twoPetAutoBefore,after:twoPetAutoAfter}));
if (twoPetAutoAfter.pets.length !== 2) {
  console.log('FAIL: two-pet auto battle ended without keeping both pets in the roster'); process.exit(1);
}
vm.runInContext("AUTO_BATTLE = false;", context);
await vm.runInContext("beginTestBattle('251,261')", context);
const twoPetRestartDeadline = Date.now() + 20000;
while (Date.now() < twoPetRestartDeadline && !vm.runInContext('B.active && !!B.tac && B.tac.order.length > 0', context)) {
  await new Promise(r => setTimeout(r, 80));
}
if (!vm.runInContext('B.active && !!B.tac', context)) { console.log('FAIL: second two-pet test battle did not start'); process.exit(1); }
vm.runInContext("if (B.tac) B.tac.phase = 'over';", context);
await new Promise(r => setTimeout(r, 500));
const opportunityProbe = JSON.parse(await vm.runInContext(`(async () => {
  const dirs = [[1,0],[-1,0],[0,1],[0,-1]];
  const free = TAC_BOARD_CELLS.filter(c => !tacObstacleAt(c.e, c.s));
  const freeKeys = new Set(free.map(c => c.e + ',' + c.s));
  const has = (e, s) => freeKeys.has(e + ',' + s);
  const man = (a, b) => Math.abs(a.e - b.e) + Math.abs(a.s - b.s);
  let start = null, enemyCells = null, dest = null;
  for (const c of free) {
    const ns = dirs.map(([de, ds]) => ({ e: c.e + de, s: c.s + ds })).filter(n => has(n.e, n.s));
    if (ns.length >= 4) { start = c; enemyCells = ns.slice(0, 2); dest = ns[2]; break; }
  }
  if (!start) return JSON.stringify({ error: 'no open combat cell' });
  const used = new Set([start, ...enemyCells, dest].map(c => c.e + ',' + c.s));
  const far = free.filter(c => !used.has(c.e + ',' + c.s) && man(c, start) > 1 && man(c, dest) > 1);
  if (far.length < 3) return JSON.stringify({ error: 'not enough far cells' });
  const e0 = B.enemies[0], e1 = B.enemies[1];
  const ps = activeBattlePets();
  const setPos = (u, e, s) => {
    u.ge = e; u.gs = s; u.walk = null; u.dead = false; u.falling = false;
    delete u.downAt; u.react = null; u.atkAnim = null;
  };
  for (const pet of ps) { pet.hp = 9999; delete pet.dead; }
  e0.hp = 9999; e1.hp = 9999; P.hp = 9999;
  B.tac = { round: 1, order: [P, ...ps, ...B.enemies], at: 0, unit: P, phase: 'busy',
    moved: false, moveCells: [], targets: [], boomPlans: null, field: null };

  setPos(P, start.e, start.s);
  setPos(e0, enemyCells[0].e, enemyCells[0].s);
  setPos(e1, enemyCells[1].e, enemyCells[1].s);
  setPos(ps[0], far[0].e, far[0].s);
  setPos(ps[1], far[1].e, far[1].s);
  const beforePlayerMove = B.log.length;
  const playerMoved = await tacWalkPath(P, [{ e: dest.e, s: dest.s }]);
  const playerAttacks = B.log.slice(beforePlayerMove).filter(x => x.includes('·借机攻击'));
  const playerResult = {
    moved: playerMoved, pos: [P.ge, P.gs], attacks: playerAttacks.length,
    dest: [dest.e, dest.s],
    allAdjacentEnemies: playerAttacks.every(x => x.includes(e0.name) || x.includes(e1.name))
  };

  setPos(e0, start.e, start.s);
  setPos(ps[0], enemyCells[0].e, enemyCells[0].s);
  setPos(P, far[0].e, far[0].s);
  setPos(ps[1], far[1].e, far[1].s);
  setPos(e1, far[2].e, far[2].s);
  e0.hp = 9999; ps[0].hp = 9999;
  B.tac.unit = e0; B.tac.phase = 'busy';
  const beforeEnemyMove = B.log.length;
  const enemyMoved = await tacWalkPath(e0, [{ e: dest.e, s: dest.s }]);
  const enemyAttacks = B.log.slice(beforeEnemyMove).filter(x => x.includes(ps[0].name + '·借机攻击'));
  const enemyResult = {
    moved: enemyMoved, pos: [e0.ge, e0.gs], attacks: enemyAttacks.length, dest: [dest.e, dest.s]
  };

  setPos(P, start.e, start.s); P.hp = 0;
  B.tac.phase = 'busy';
  const beforeDeadMove = B.log.length;
  const deadMoved = await tacWalkPath(P, [{ e: dest.e, s: dest.s }]);
  const deadResult = {
    moved: deadMoved, pos: [P.ge, P.gs], logs: B.log.length - beforeDeadMove, start: [start.e, start.s]
  };
  return JSON.stringify({ playerResult, enemyResult, deadResult });
})()`, context));
console.log('opportunity attacks:', JSON.stringify(opportunityProbe));
if (opportunityProbe.error ||
    opportunityProbe.playerResult.attacks !== 2 || !opportunityProbe.playerResult.moved ||
    opportunityProbe.playerResult.pos[0] !== opportunityProbe.playerResult.dest[0] ||
    opportunityProbe.playerResult.pos[1] !== opportunityProbe.playerResult.dest[1] ||
    !opportunityProbe.playerResult.allAdjacentEnemies ||
    opportunityProbe.enemyResult.attacks !== 1 || !opportunityProbe.enemyResult.moved ||
    opportunityProbe.enemyResult.pos[0] !== opportunityProbe.enemyResult.dest[0] ||
    opportunityProbe.enemyResult.pos[1] !== opportunityProbe.enemyResult.dest[1] ||
    opportunityProbe.deadResult.moved || opportunityProbe.deadResult.logs !== 0 ||
    opportunityProbe.deadResult.pos[0] !== opportunityProbe.deadResult.start[0] ||
    opportunityProbe.deadResult.pos[1] !== opportunityProbe.deadResult.start[1]) {
  console.log('FAIL: adjacent enemies must each opportunity-attack a mover, and a dead unit must not move'); process.exit(1);
}
vm.runInContext(`if (B.tac) B.tac.phase = 'over';
  P.pets = JSON.parse(${JSON.stringify(petsBeforeTwoPet)});
  if (B.active) endBattle();
  sleep = globalThis.__realSleepTwoPet; delete globalThis.__realSleepTwoPet;`, context);
await new Promise(r => setTimeout(r, 100));
console.log('OK: two active pets join battle and adjacent enemies make one opportunity attack each');

// A monster added to map100's all-species pool must also have its battle
// animation set available; otherwise drawBattle falls back to a brown box.
vm.runInContext("AUTO_BATTLE = false; globalThis.__realSleepMissingAnim = sleep; sleep = ms => new Promise(r => setTimeout(r, Math.min(ms, 10)));", context);
await vm.runInContext("beginTestBattle('323')", context);
const missingAnimDeadline = Date.now() + 20000;
while (Date.now() < missingAnimDeadline && !vm.runInContext('B.active && !!B.tac && B.enemies.length > 0', context)) {
  await new Promise(r => setTimeout(r, 80));
}
const missingAnimProbe = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const e = B.enemies[0];
  return {
    name: e.name, anim: e.anim, hasSet: !!e.set,
    hasIdle: !!(e.set && e.set.idle && e.set.idle.im), scale: e.scale || 0
  };
})())`, context));
console.log('missing-animation regression:', JSON.stringify(missingAnimProbe));
if (missingAnimProbe.name !== '阿利给洛斯' || missingAnimProbe.anim !== 100381 ||
    !missingAnimProbe.hasSet || !missingAnimProbe.hasIdle || !(missingAnimProbe.scale > 0)) {
  console.log('FAIL: 阿利给洛斯 (anim 100381) must load a real battle animation set instead of a placeholder'); process.exit(1);
}
vm.runInContext("if (B.tac) B.tac.phase = 'over'; if (B.active) endBattle(); sleep = globalThis.__realSleepMissingAnim; delete globalThis.__realSleepMissingAnim;", context);
await new Promise(r => setTimeout(r, 100));
console.log('OK: previously missing monster animation now loads in battle');

// v8.59: battle feedback — floating damage/heal/crit/poison are classified and
// get tone-specific typography, while poison/confusion/etc. stay visible on
// the unit itself as ambient effects without adding overhead status text.
const hexLum = hex => {
  const m = /^#([0-9a-f]{6})$/i.exec(hex || '');
  if (!m) return NaN;
  const v = parseInt(m[1], 16);
  return 0.2126 * ((v >> 16) & 255) + 0.7152 * ((v >> 8) & 255) + 0.0722 * (v & 255);
};
const fxProbe = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const normal = floatToneInfo('-12'), crit = floatToneInfo('-34 暴击'), heal = floatToneInfo('+18');
  const poison = floatToneInfo('-7 毒'), confusion = floatToneInfo('混乱'), paralysis = floatToneInfo('麻痹!');
  const miss = floatToneInfo('MISS'), wake = floatToneInfo('醒来');
  const n = combatFloatLook('damage'), c = combatFloatLook('crit'), h = combatFloatLook('heal');
  return { normal, crit, heal, poison, confusion, paralysis, miss, wake,
    nSize: n.size, cSize: c.size, hSize: h.size, nWeight: n.weight, cWeight: c.weight,
    nInk: n.ink, cInk: c.ink, hInk: h.ink, cFont: c.font, cLine: c.line, nLine: n.line,
    fxType: typeof drawCombatStatusFx, statusTypeFn: typeof battleStatusTypeOf };
})())`, context));
console.log('battle feedback v8.59', JSON.stringify(fxProbe));
if (fxProbe.normal.tone !== 'damage' || fxProbe.normal.main !== '-12' || fxProbe.crit.tone !== 'crit' ||
    fxProbe.crit.main !== '-34' || fxProbe.crit.tag !== '暴击' || fxProbe.heal.tone !== 'heal' ||
    fxProbe.heal.main !== '+18' || fxProbe.poison.tone !== 'poison' || fxProbe.poison.tag !== '毒' ||
    fxProbe.confusion.tone !== 'confusion' || fxProbe.paralysis.tone !== 'paralysis' ||
    fxProbe.miss.tone !== 'miss' || fxProbe.wake.tone !== 'wake' ||
    fxProbe.fxType !== 'function' || fxProbe.statusTypeFn !== 'function') {
  console.log('FAIL: v8.59 floating feedback does not classify damage/crit/heal/status texts'); process.exit(1);
}
if (!(fxProbe.cSize === 30 && fxProbe.nSize === 21 && fxProbe.cSize > fxProbe.nSize && fxProbe.cWeight >= 900 &&
      fxProbe.cLine > fxProbe.nLine)) {
  console.log('FAIL: critical damage must be larger, heavier and more outlined than normal damage'); process.exit(1);
}
if (!(hexLum(fxProbe.cInk) < hexLum(fxProbe.nInk) && hexLum(fxProbe.cInk) < 80)) {
  console.log('FAIL: critical damage ink is not darker than normal damage'); process.exit(1);
}
const healRgb = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(fxProbe.hInk || '');
if (!(fxProbe.hSize >= fxProbe.nSize && healRgb && parseInt(healRgb[2], 16) > parseInt(healRgb[1], 16) &&
      parseInt(healRgb[2], 16) > parseInt(healRgb[3], 16))) {
  console.log('FAIL: heal numbers are no longer green or no larger than normal damage'); process.exit(1);
}
if (!/drawCombatStatusFx\(view, unit\)/.test(script)) {
  console.log('FAIL: drawBattle no longer invokes the persistent status effects'); process.exit(1);
}
const floatProbe = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const savedFloats = B.floats, savedSeq = B.floatSeq;
  B.floats = [];
  addFloat(200, 200, '-34 暴击');
  const crit = B.floats[0];
  addFloat(200, 200, '+18');
  const heal = B.floats[1];
  addFloat(200, 200, '-7 毒');
  const poison = B.floats[2];
  const before = ctx.trace.texts.length, radialBefore = ctx.trace.radialCalls, gradBefore = ctx.trace.gradientCalls;
  drawCombatFloat(crit);
  const critTexts = ctx.trace.texts.slice(before);
  const critRadial = ctx.trace.radialCalls - radialBefore, critGrad = ctx.trace.gradientCalls - gradBefore;
  const before2 = ctx.trace.texts.length, radial2 = ctx.trace.radialCalls;
  drawCombatFloat(heal);
  const healTexts = ctx.trace.texts.slice(before2), healRadial = ctx.trace.radialCalls - radial2;
  const before3 = ctx.trace.texts.length;
  drawCombatFloat(poison);
  const poisonTexts = ctx.trace.texts.slice(before3);
  B.floats = savedFloats; B.floatSeq = savedSeq;
  return { critLife: crit.life, critTotal: crit.totalLife, critOx: crit.ox, critSeed: crit.seed,
    healLife: heal.life, healTotal: heal.totalLife, healOx: heal.ox, healSeed: heal.seed,
    poisonLife: poison.life, poisonTotal: poison.totalLife, poisonOx: poison.ox, poisonSeed: poison.seed,
    critTexts, critRadial, critGrad, healTexts, healRadial, poisonTexts };
})())`, context));
console.log('floating feedback lanes v8.59', JSON.stringify({ ...floatProbe, critTexts: floatProbe.critTexts.length, healTexts: floatProbe.healTexts.length, poisonTexts: floatProbe.poisonTexts.length }));
if (!(floatProbe.critLife === 1.45 && floatProbe.critTotal === 1.45 && floatProbe.healTotal === 1.15 &&
      floatProbe.poisonTotal === 1.28 && floatProbe.critOx === 0 && floatProbe.healOx === 80 &&
      floatProbe.poisonOx === -80 && floatProbe.critSeed < floatProbe.healSeed && floatProbe.healSeed < floatProbe.poisonSeed)) {
  console.log('FAIL: floating feedback lifetime / same-frame lane offset / seed is wrong'); process.exit(1);
}
if (!(floatProbe.critTexts.includes('-34') && floatProbe.critTexts.includes('暴击') &&
      floatProbe.healTexts.includes('+18') && floatProbe.poisonTexts.includes('-7') &&
      floatProbe.poisonTexts.includes('毒') && floatProbe.critRadial >= 1 && floatProbe.healRadial === 0)) {
  console.log('FAIL: floating feedback did not draw its main number/tag or crit vs heal layers'); process.exit(1);
}
const statusProbe = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  let ok = true, err = '';
  try {
    const view = { kind: 'enemy', i: 0, cx: 260, dy: 120, base: 240, down: false };
    const cases = [
      ['poison', { status: { type: 'poison', remaining: 2 } }],
      ['confusion', { status: { type: 'confusion', remaining: 2 } }],
      ['paralysis', { paralysis: 2 }],
      ['sleep', { status: { type: 'sleep', remaining: 2 } }],
      ['stone', { status: { type: 'stone', remaining: 2 } }],
      ['drunk', { status: { type: 'drunk', remaining: 2 } }]
    ];
    for (const [type, unit] of cases) {
      if (battleStatusTypeOf(unit) !== type) ok = false;
      drawCombatStatusFx(view, unit);
    }
    if (battleStatusTypeOf({}) !== '' || battleStatusTypeOf({ status: { type: 'poison', remaining: 0 } }) !== '') ok = false;
    const before = ctx.trace.texts.length;
    drawCombatStatusFx(view, { status: { type: 'sleep', remaining: 2 } });
    if (!ctx.trace.texts.slice(before).includes('Z')) ok = false;
  } catch (e) { ok = false; err = String(e); }
  return { ok, err };
})())`, context));
console.log('status effects v8.59', JSON.stringify(statusProbe));
if (!statusProbe.ok) {
  console.log('FAIL: poison/confusion/paralysis/sleep/stone/drunk status effects failed to draw: ' + statusProbe.err); process.exit(1);
}
console.log('OK: battle floating feedback, crit emphasis and status effects (v8.59)');

// v8.51/82: title screen -> new character (48 looks incl. 24 female, name, element, four attrs,
// village) -> roster -> select existing character / exit view.
const beforeTitleSave = JSON.parse(vm.runInContext("localStorage.getItem('sa_save')", context));
const originalName = (beforeTitleSave && beforeTitleSave.P && beforeTitleSave.P.name) || '你';
const originalId = beforeTitleSave && beforeTitleSave.charId;
if (!originalId) { console.log('FAIL: autostart save has no charId for the roster'); process.exit(1); }
vm.runInContext("showTitleScreen('home')", context);
const titleHome = vm.runInContext("document.getElementById('titlePane').innerHTML", context);
if (!titleHome.includes('新建人物') || !titleHome.includes('选择已有人物') || !titleHome.includes('离开游戏')) {
  console.log('FAIL: title home is missing one of the three main options'); process.exit(1);
}
if (!titleHome.includes('48 种原版人物形象') || !titleHome.includes('男、女各 24 种')) { console.log('FAIL: title home does not advertise the full male/female appearance catalogue'); process.exit(1); }
vm.runInContext("resetNewCharDraft(); showTitleScreen('create')", context);
const createHtml = vm.runInContext("document.getElementById('titlePane').innerHTML", context);
const lookCount = (createHtml.match(/data-taction="look"/g) || []).length;
const elementCount = (createHtml.match(/data-taction="elemPlus"/g) || []).length;
const elementMinusCount = (createHtml.match(/data-taction="elemMinus"/g) || []).length;
const villageCount = (createHtml.match(/data-taction="village"/g) || []).length;
const attrsCount = (createHtml.match(/data-taction="attrPlus"/g) || []).length;
console.log('title create', JSON.stringify({ looks: lookCount, elementsPlus: elementCount, elementsMinus: elementMinusCount, villages: villageCount, attrs: attrsCount }));
if (!titleHome.includes('四维') && !createHtml.includes('四维')) { console.log('FAIL: title/create flow does not mention 四维'); process.exit(1); }
if (lookCount !== 48 || elementCount !== 4 || elementMinusCount !== 4 || villageCount !== 4 || attrsCount !== 4) {
  console.log('FAIL: new-character options are incomplete'); process.exit(1);
}
const lookCatalogue = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const femaleHtml = (() => { NEW_CHAR.lookTab = 'female'; renderTitle('create'); return document.getElementById('titlePane').innerHTML; })();
  const maleHtml = (() => { NEW_CHAR.lookTab = 'male'; renderTitle('create'); return document.getElementById('titlePane').innerHTML; })();
  NEW_CHAR.lookTab = 'all'; renderTitle('create');
  return { total:PLAYER_APPEARANCES.length, male:PLAYER_APPEARANCES.filter(a => a.gender === 'male').length,
    female:PLAYER_APPEARANCES.filter(a => a.gender === 'female').length,
    maleTypes:[...new Set(PLAYER_APPEARANCES.filter(a => a.gender === 'male').map(a => a.shortName))],
    femaleTypes:[...new Set(PLAYER_APPEARANCES.filter(a => a.gender === 'female').map(a => a.shortName))],
    femaleBases:PLAYER_APPEARANCES.filter(a => a.gender === 'female').map(a => a.base),
    uniqueBases:new Set(PLAYER_APPEARANCES.map(a => a.base)).size,
    femaleButtons:(femaleHtml.match(/data-taction="look"/g) || []).length,
    maleButtons:(maleHtml.match(/data-taction="look"/g) || []).length,
    femaleTabShown:femaleHtml.includes('豆丁妹') && femaleHtml.includes('辣妹'),
    maleTabShown:maleHtml.includes('豆丁') && maleHtml.includes('大个')
  };
})())`, context));
console.log('look catalogue:', JSON.stringify(lookCatalogue));
if (lookCatalogue.total !== 48 || lookCatalogue.male !== 24 || lookCatalogue.female !== 24 || lookCatalogue.uniqueBases !== 48 ||
    lookCatalogue.maleTypes.join(',') !== '豆丁,赛亚人,辫子男孩,酷哥,熊皮男,大个' ||
    lookCatalogue.femaleTypes.join(',') !== '豆丁妹,熊皮妹,帽子妹,短发妹,手套女,辣妹' ||
    lookCatalogue.femaleBases[0] !== 100120 || lookCatalogue.femaleBases[23] !== 100235 ||
    lookCatalogue.femaleButtons !== 24 || lookCatalogue.maleButtons !== 24 || !lookCatalogue.femaleTabShown || !lookCatalogue.maleTabShown) {
  console.log('FAIL: original 12-character x4-colour catalogue / female and male selector tabs are incomplete'); process.exit(1);
}
if (!createHtml.includes('思维属性') || !createHtml.includes('newCharName')) { console.log('FAIL: name / 思维属性 field missing'); process.exit(1); }
if (!createHtml.includes('共 10 点') || !createHtml.includes('地元素与火元素冲突') || !createHtml.includes('水元素与风元素冲突')) { console.log('FAIL: the element allocator does not explain its 10 points / conflict pairs'); process.exit(1); }
// Edit the draft exactly through the same globals the title buttons write to.
vm.runInContext("NEW_CHAR.name='测试新人物'; NEW_CHAR.appearance=100125; NEW_CHAR.lookTab='female'; NEW_CHAR.elements={earth:0,water:3,fire:7,wind:0}; NEW_CHAR.attrs={vital:3,str:7,tough:1,dex:9}; NEW_CHAR.village=3000; renderTitle('create'); document.getElementById('newCharName').value='测试新人物'", context);
const chosenHtml = vm.runInContext("document.getElementById('titlePane').innerHTML", context);
if (!chosenHtml.includes('data-value="100125"') || !chosenHtml.includes('data-element="water" data-value="3"') || !chosenHtml.includes('data-element="fire" data-value="7"')) {
  console.log('FAIL: selected appearance/element allocation is not reflected in the creator markup'); process.exit(1);
}
// v8.52: element allocation follows the pet rule — 10 points total, but
// opposing pairs (地+火 / 水+风) cannot coexist.
vm.runInContext("NEW_CHAR.elements={earth:5,water:0,fire:5,wind:0}", context);
const earthFireError = await vm.runInContext("validateNewCharacter()", context);
if (!String(earthFireError).includes('地元素和火元素冲突')) { console.log('FAIL: conflicting 地+火 elements were not rejected'); process.exit(1); }
vm.runInContext("NEW_CHAR.elements={earth:0,water:5,fire:0,wind:5}", context);
const waterWindError = await vm.runInContext("validateNewCharacter()", context);
if (!String(waterWindError).includes('水元素和风元素冲突')) { console.log('FAIL: conflicting 水+风 elements were not rejected'); process.exit(1); }
vm.runInContext("NEW_CHAR.elements={earth:0,water:0,fire:0,wind:0}", context);
const elementTotalError = await vm.runInContext("validateNewCharacter()", context);
if (!String(elementTotalError).includes('元素需要正好分配 10 点')) { console.log('FAIL: element allocation with fewer than 10 points was not rejected'); process.exit(1); }
const conflictGate = JSON.parse(vm.runInContext("JSON.stringify({earthFire:newCharElementCanAdd('fire',{earth:1,water:0,fire:0,wind:0}), waterWind:newCharElementCanAdd('water',{earth:0,water:0,fire:0,wind:1}), fresh:newCharElementCanAdd('earth',{earth:0,water:0,fire:0,wind:0}), full:newCharElementCanAdd('fire',{earth:0,water:10,fire:0,wind:0})})", context));
if (conflictGate.earthFire || conflictGate.waterWind || !conflictGate.fresh || conflictGate.full) { console.log('FAIL: element + buttons did not respect remaining points / conflict pairs'); process.exit(1); }
vm.runInContext("NEW_CHAR.elements={earth:0,water:3,fire:7,wind:0}", context);

// The creator must reject an incomplete four-stat allocation.
vm.runInContext("NEW_CHAR.attrs={vital:5,str:5,tough:5,dex:4}", context);
const badDraftError = await vm.runInContext("validateNewCharacter()", context);
if (!String(badDraftError).includes('四维')) { console.log('FAIL: incomplete 四维 allocation was not rejected'); process.exit(1); }
vm.runInContext("NEW_CHAR.attrs={vital:3,str:7,tough:1,dex:9}", context);
await vm.runInContext("submitNewCharacter()", context);
await waitReady(30000);
const createdInfo = JSON.parse(vm.runInContext(`JSON.stringify({
  name: P.name, appearance: P.appearance, village: P.village, map: S.mapId, anim: playerAnimId(),
  elements: P.elements, vital: P.vital, str: P.str, tough: P.tough, dex: P.dex, points: P.points, charId: P.charId,
  rosterCount: JSON.parse(localStorage.getItem('sa_roster') || '{"characters":[]}').characters.length,
  savedName: (JSON.parse(localStorage.getItem('sa_save') || '{}').P || {}).name,
  savedMap: JSON.parse(localStorage.getItem('sa_save') || '{}').map,
  savedAppearance: (JSON.parse(localStorage.getItem('sa_save') || '{}').P || {}).appearance,
  savedElements: (JSON.parse(localStorage.getItem('sa_save') || '{}').P || {}).elements
})`, context));
console.log('new character:', JSON.stringify({ name: createdInfo.name, appearance: createdInfo.appearance, village: createdInfo.village,
  map: createdInfo.map, anim: createdInfo.anim, elements: createdInfo.elements, attrs: [createdInfo.vital, createdInfo.str, createdInfo.tough, createdInfo.dex],
  points: createdInfo.points, rosterCount: createdInfo.rosterCount }));
if (createdInfo.name !== '测试新人物' || createdInfo.appearance !== 100125 || createdInfo.village !== 3000 || createdInfo.map !== 3000 ||
    createdInfo.anim !== 100126 || createdInfo.elements.water !== 3 || createdInfo.elements.fire !== 7 || createdInfo.elements.earth !== 0 || createdInfo.elements.wind !== 0 ||
    createdInfo.vital !== 3 || createdInfo.str !== 7 || createdInfo.tough !== 1 || createdInfo.dex !== 9 || createdInfo.points !== 0) {
  console.log('FAIL: new character was not built with the chosen name/appearance/element/attrs/village'); process.exit(1);
}
if (createdInfo.rosterCount !== 2 || createdInfo.savedName !== '测试新人物' || createdInfo.savedMap !== 3000 || createdInfo.savedAppearance !== 100125 || (createdInfo.savedElements || {}).water !== 3 || (createdInfo.savedElements || {}).fire !== 7) {
  console.log('FAIL: new character was not saved as a second roster entry'); process.exit(1);
}
vm.runInContext("showTitleScreen('select')", context);
const selectAfter = vm.runInContext("document.getElementById('titlePane').innerHTML", context);
if (!selectAfter.includes('测试新人物') || !selectAfter.includes(originalName) || !selectAfter.includes('开始游玩') && !selectAfter.includes('读取存档')) {
  console.log('FAIL: 选择已有人物 does not list both roster characters'); process.exit(1);
}
vm.runInContext("showTitleScreen('home')", context);
const homeAfter = vm.runInContext("document.getElementById('titlePane').innerHTML", context);
if (!homeAfter.includes('已有 2 位人物')) { console.log('FAIL: title count did not update to two characters'); process.exit(1); }
vm.runInContext('startExistingCharacter(' + JSON.stringify(originalId) + ')', context);
await waitReady(30000);
const loadedBack = JSON.parse(vm.runInContext("JSON.stringify({charId:P.charId,name:P.name,map:S.mapId})", context));
console.log('loaded back:', JSON.stringify(loadedBack));
if (loadedBack.charId !== originalId || loadedBack.name !== originalName || loadedBack.map !== beforeTitleSave.map) {
  console.log('FAIL: selecting the existing character did not restore its save'); process.exit(1);
}
vm.runInContext("showTitleScreen('home'); leaveGameFromTitle()", context);
await new Promise(r => setTimeout(r, 150));
if (vm.runInContext("TITLE_VIEW", context) !== 'exit' || !vm.runInContext("document.getElementById('titlePane').innerHTML", context).includes('你已离开游戏')) {
  console.log('FAIL: 离开游戏 did not reach the exit view'); process.exit(1);
}
console.log('OK: title menu, new-character choices, roster save/load, existing-character restore, exit view');
process.exit(0);
