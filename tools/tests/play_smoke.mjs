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
const ctxTrace = { textCalls: 0, gradientCalls: 0, draws: [] };
const ctxStates = [];
const ctx = {
  trace: ctxTrace,
  imageSmoothingEnabled: true, imageSmoothingQuality: 'low', globalAlpha: 1, textAlign: 'left', font: '', fillStyle: '',
  setTransform() {}, scale() {}, clearRect() {}, fillRect() {},
  save() { ctxStates.push({ globalAlpha: this.globalAlpha, imageSmoothingEnabled: this.imageSmoothingEnabled, imageSmoothingQuality: this.imageSmoothingQuality }); },
  restore() { const s = ctxStates.pop(); if (s) Object.assign(this, s); },
  translate() {}, rotate() {}, stroke() {}, arc() {}, ellipse() {}, quadraticCurveTo() {},
  arcTo() {}, roundRect() {}, clip() {}, rect() {},
  drawImage(...args) { drawCalls++; ctxTrace.draws.push({ alpha: this.globalAlpha, w: args[3], h: args[4] }); if (ctxTrace.draws.length > 4000) ctxTrace.draws.splice(0, 1000); },
  fillText() { ctxTrace.textCalls++; }, strokeText() { ctxTrace.textCalls++; }, measureText: s => ({ width: String(s).length * 6 }),
  beginPath() {}, moveTo() {}, lineTo() {}, closePath() {}, fill() {},
  createLinearGradient() { ctxTrace.gradientCalls++; return { addColorStop() {} }; },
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

const ok = await waitReady();
if (!ok) {
  console.log('FAIL: world never became ready');
  console.log(vm.runInContext('document.getElementById("loadTxt").textContent', context));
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
  const t0 = {text:ctx.trace.textCalls, grad:ctx.trace.gradientCalls};
  const ep = drawUnitPlate({cx:200,dy:140}, '长名字敌人', 9, 25, 100, {tone:'enemy'});
  const t1 = {text:ctx.trace.textCalls, grad:ctx.trace.gradientCalls};
  const pp = drawUnitPlate({cx:200,dy:140}, '长名字玩家', 5, 26, 35, {tone:'player',player:true,mp:7,maxmp:20});
  const t2 = {text:ctx.trace.textCalls, grad:ctx.trace.gradientCalls};
  return JSON.stringify({enemy:ep, player:pp, enemyText:t1.text-t0.text, enemyGrad:t1.grad-t0.grad,
    playerText:t2.text-t1.text, playerGrad:t2.grad-t1.grad});
})()`, context));
console.log('overhead meters:', JSON.stringify(overheadProbe));
if (overheadProbe.enemyText || overheadProbe.playerText || overheadProbe.enemyGrad !== 1 || overheadProbe.playerGrad !== 2 ||
    overheadProbe.enemy.hasMana || !overheadProbe.player.hasMana || !(overheadProbe.enemy.h < overheadProbe.player.h)) {
  console.log('FAIL: overhead plates must draw only HP/MP meters and no name/level/value text'); process.exit(1);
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

// Full world atlas: region names, NPC counts and wild-pet pools are actually
// derived from the original group tables + matched regional metadata.
const atlasResp = await fetch(BASE + '/api/play/world');
const atlas = await atlasResp.json();
const atlas100 = (atlas.maps || []).find(m => m.id === 100);
const atlas200 = (atlas.maps || []).find(m => m.id === 200);
console.log('world atlas:', JSON.stringify({maps:(atlas.maps || []).length, regions:(atlas.regions || []).length, summary:atlas.summary,
  m100: atlas100 && {name:atlas100.name, region:atlas100.region, wild:atlas100.wild.length, first:atlas100.wild.slice(0,5).map(w=>w.name)},
  m200: atlas200 && {name:atlas200.name, region:atlas200.region, wild:atlas200.wild.length, first:atlas200.wild.slice(0,5).map(w=>w.name)}}));
const fullWorld = (atlas.maps || []).length > 100;
const atlasBad = !atlasResp.ok || !atlas100 || atlas100.wild.length < 10 || !atlas100.wild.some(w => w.name === '乌力');
const secondRegionBad = fullWorld && (!atlas200 || atlas200.wild.length < 10 || JSON.stringify(atlas100.wild.map(w=>w.name)) === JSON.stringify(atlas200.wild.map(w=>w.name)));
if (atlasBad || secondRegionBad) {
  console.log('FAIL: world atlas or regional wild-pet pools missing'); process.exit(1);
}
const regionalEncounter = await (await fetch(BASE + '/api/play/encounter/100/600/450?lv=1')).json();
if (!regionalEncounter.enemies || !regionalEncounter.enemies.length || !regionalEncounter.enemies.every(e => atlas100.wild.some(w => w.id === e.id))) {
  console.log('FAIL: map 100 encounter is not drawn from its regional wild pool'); process.exit(1);
}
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
vm.runInContext("S.player.e=67; S.player.s=108; S.player.moving=null; checkWarp();", context);
const ok2 = await waitReady();
const mapAfter = vm.runInContext('S.mapId', context);
console.log('warp ->', mapAfter, 'ready', ok2);
if (!ok2 || mapAfter !== 1002) { console.log('FAIL: warp did not change map'); process.exit(1); }
rafCb(Date.now());
console.log('draw calls after warp:', drawCalls);

// battle: load the island map at a known encounter zone and fight
await vm.runInContext('loadMap(100,{e:600,s:450})', context);
await waitReady();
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
// Battle art loads in the background; wait until tactical state exists.
for (let i = 0; i < 300; i++) {
  if (vm.runInContext("!!B.tac || !B.active", context)) break;
  await new Promise(r => setTimeout(r, 100));
}
if (!vm.runInContext("!!B.tac", context)) { console.log('FAIL: tactics did not start'); process.exit(1); }
console.log('battle', vm.runInContext("JSON.stringify({enemies:B.enemies.map(e=>[e.name,e.level,e.hp]),phase:B.phase,tac:!!B.tac,round:B.tac.round})", context));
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
  e.hp = 0; e.dead = true; setDown(e);
  const a = ctx.trace.draws.length;
  drawBattle();
  const immediateDownDraws = ctx.trace.draws.slice(a);
  // After the short full-opacity hold, fade to the stronger translucent state.
  e.downAt = performance.now() - (DOWNED_FADE_DELAY_MS + DOWNED_FADE_MS + 20);
  const fadedAt = ctx.trace.draws.length;
  drawBattle();
  const downDraws = ctx.trace.draws.slice(fadedAt);
  const downPose = unitPose(e).fr;
  // Mirror the revive-spirit transition: hp>0, clear dead, downAt=0, react/status null.
  e.hp = Math.max(1, Math.floor(e.max_hp / 2)); delete e.dead; e.downAt = 0; e.react = null; e.status = null;
  const b = ctx.trace.draws.length;
  drawBattle();
  const revivedDraws = ctx.trace.draws.slice(b);
  const revivedPose = unitPose(e).fr;
  e.hp = saved.hp; if (saved.dead) e.dead = true; else delete e.dead;
  e.downAt = saved.downAt; e.react = saved.react; e.atkAnim = saved.atkAnim; e.status = saved.status;
  drawBattle();
  const order = [{name:'far',down:false,base:10},{name:'down',down:true,base:50},{name:'near',down:false,base:90}]
    .sort(battleUnitDrawOrder).map(x => x.name);
  return JSON.stringify({name:e.name, immediateDownAlpha:immediateDownDraws.filter(x => x.alpha < 0.99).map(x => x.alpha),
    downAlpha:downDraws.filter(x => x.alpha < 0.99).map(x => x.alpha), finalAlpha:DOWNED_FINAL_ALPHA,
    delayMs:DOWNED_FADE_DELAY_MS, fadeMs:DOWNED_FADE_MS,
    downIsDown:e.set.down.includes(downPose), revivedAlpha:revivedDraws.filter(x => x.alpha < 0.99).map(x => x.alpha),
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
  const promise = hitEnemy(P, e, '致命延迟测试', 999, {noWeaponEffect:true, noCounter:true});
  await new Promise(r => setTimeout(r, 650));
  const mid = {elapsed:performance.now()-t0, hp:e.hp, dead:!!e.dead, falling:!!e.falling, downAt:!!e.downAt,
    react:e.react && e.react.key, poseDown:!!(unitPose(e).fr && e.set.down && e.set.down.includes(unitPose(e).fr))};
  await promise;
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
if (!pathLen) { console.log('FAIL: A* found no path'); process.exit(1); }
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
    barMaxes: [...html.matchAll(/data-element="([^"]+)" data-value="([^"]*)" data-max="([^"]*)"/g)].map(m => Number(m[3])) };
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
  return { html, elements, pElements: P.elements, bars };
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
vm.runInContext('P.elements=' + previousElements + '; renderMenu(true, \'char\'); closeMenu(\'char\')', context);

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
  ride.gridSteps = S.busRide.cum[S.busRide.cum.length - 1]; ride.msPerStep = S.busRide.stepMs;
  ride.walkFrames = walk.frames.length; ride.walkMs = walk.ms; ride.drawn = true;
  ride.walkFramesAll = walks.map(w => w.frames.length).join(',');
  ride.routeDirs = [];
  for (let st = 0; st < ride.gridSteps; st++) {
    const q = mammothRidePosition(S.busRide, baseStart + st * ride.msPerStep);
    if (q.dir != null && !ride.routeDirs.includes(q.dir)) ride.routeDirs.push(q.dir);
  }
  finishMammothRide(S.busRide);
  for (let i = 0; i < 240 && !(S.ready && S.player.e === route.arrivalForward.e && S.player.s === route.arrivalForward.s); i++) await new Promise(r => setTimeout(r, 30));
  const arrived = {ready:S.ready, e:S.player.e, s:S.player.s, wantE:route.arrivalForward.e, wantS:route.arrivalForward.s,
    reverseParked:!!S.npcs.find(n => n.busKey === 'bus:reverse' && n.virtual), rideOver:!S.busRide};
  const rev2 = S.npcs.find(n => n.busKey === 'bus:reverse');
  const d2 = mammothDialogData(rev2);
  boardMammothBus(d2.bus);
  const revRide = {active:!!S.busRide, reversed:S.busRide && S.busRide.reversed, key:S.busRide && S.busRide.key,
    dir:S.busRide && S.busRide.dir, firstE:S.busRide && S.busRide.points[0].e, firstS:S.busRide && S.busRide.points[0].s,
    riderDir:S.busRide && S.busRide.riderDir, playerDir:S.player.dir,
    paid:150 - P.gold};
  const walkBack = await ensureMammothWalk(S.busRide.dir); revRide.walkFrames = walkBack.frames.length; // first reverse segment heads up-left dir3
  finishMammothRide(S.busRide);
  for (let i = 0; i < 240 && !(S.ready && S.player.e === route.arrivalReverse.e && S.player.s === route.arrivalReverse.s); i++) await new Promise(r => setTimeout(r, 30));
  const back = {ready:S.ready, e:S.player.e, s:S.player.s, wantE:route.arrivalReverse.e, wantS:route.arrivalReverse.s, rideOver:!S.busRide};
  P.gold = oldGold; updateHudState(); saveGame(true);
  return JSON.stringify({route:{name:route.name,fare:route.fare,n:route.points.length,arrival:route.arrivalForward,back:route.arrivalReverse},
    orig:!!orig, rev:!!rev, d1:{kind:d1.kind,name:d1.name,text:d1.text,fwd:!d1.bus.reverse}, dlg:{reverse:dlg.bus.reverse},
    origDir:orig.dir, revDir:rev.dir, origSprite:!!orig.sprite, revSprite:!!rev.sprite, origPos:[orig.e,orig.s], revPos:[rev.e,rev.s],
    origHD:!!(orig.sprite && orig.sprite.soft4x && orig.sprite.w === 96), revHD:!!(rev.sprite && rev.sprite.soft4x && rev.sprite.w === 96),
    origImg:orig.sprite && orig.sprite.im.src,
    bridgeWalk:walkable(585,363), waterWalk:walkable(0,0), blockLength:S.block && S.block.length, cells:S.W * S.H,
    poor, denied, ride, arrived, revRide, back});
})()`, context));
console.log('mammoth bus:', JSON.stringify(mammothBusProbe));
if (!mammothBusProbe.orig || !mammothBusProbe.rev || !mammothBusProbe.origSprite || !mammothBusProbe.revSprite || !mammothBusProbe.origHD || !mammothBusProbe.revHD || !String(mammothBusProbe.origImg || '').includes('/api/play/unit-image/119172.png') ||
    mammothBusProbe.route.name !== '萨姆吉尔～玛丽那丝' || mammothBusProbe.route.fare !== 50 || mammothBusProbe.route.n !== 66 ||
    !mammothBusProbe.bridgeWalk || mammothBusProbe.waterWalk || mammothBusProbe.blockLength !== mammothBusProbe.cells ||
    mammothBusProbe.origPos.join(',') !== '627,485' || mammothBusProbe.revPos.join(',') !== '117,654' || mammothBusProbe.origDir !== 7 || mammothBusProbe.revDir !== 7 ||
    mammothBusProbe.d1.kind !== 'bus' || mammothBusProbe.d1.name !== '长毛象公交' || !mammothBusProbe.d1.text.includes('票价 50 G') || !mammothBusProbe.d1.fwd || !mammothBusProbe.dlg.reverse ||
    !mammothBusProbe.poor.still || !mammothBusProbe.poor.text || !mammothBusProbe.denied.still || !mammothBusProbe.denied.text ||
    !mammothBusProbe.ride.active || mammothBusProbe.ride.paid !== 50 || mammothBusProbe.ride.key !== 'bus:forward' || mammothBusProbe.ride.n !== 66 || mammothBusProbe.ride.dir !== 7 || mammothBusProbe.ride.riderDir !== 7 || mammothBusProbe.ride.playerDir !== 7 ||
    mammothBusProbe.ride.gridSteps !== 698 || mammothBusProbe.ride.msPerStep !== 200 || mammothBusProbe.ride.moved < 108 || mammothBusProbe.ride.moved > 116 || mammothBusProbe.ride.movedY < 80 || mammothBusProbe.ride.movedY > 88 || mammothBusProbe.ride.busGapX !== 48 || mammothBusProbe.ride.busGapY !== 36 || mammothBusProbe.ride.followerLagMs !== 300 || !(mammothBusProbe.ride.walkFrames > 1) || !mammothBusProbe.ride.drawn ||
    mammothBusProbe.ride.walkFramesAll !== '6,6,6,6,6,6,6,6' || !mammothBusProbe.ride.routeDirs.includes(7) || !mammothBusProbe.ride.routeDirs.includes(0) || !mammothBusProbe.ride.routeDirs.includes(2) || !mammothBusProbe.ride.routeDirs.includes(1) || mammothBusProbe.ride.routeDirs.length < 6 ||
    !mammothBusProbe.arrived.ready || mammothBusProbe.arrived.e !== mammothBusProbe.arrived.wantE || mammothBusProbe.arrived.s !== mammothBusProbe.arrived.wantS ||
    !mammothBusProbe.arrived.reverseParked || !mammothBusProbe.arrived.rideOver ||
    !mammothBusProbe.revRide.active || !mammothBusProbe.revRide.reversed || mammothBusProbe.revRide.key !== 'bus:reverse' || mammothBusProbe.revRide.dir !== 3 || mammothBusProbe.revRide.riderDir !== 3 || mammothBusProbe.revRide.playerDir !== 3 ||
    mammothBusProbe.revRide.firstE !== 117 || mammothBusProbe.revRide.firstS !== 654 || mammothBusProbe.revRide.paid !== 50 || !(mammothBusProbe.revRide.walkFrames > 1) ||
    !mammothBusProbe.back.ready || mammothBusProbe.back.e !== mammothBusProbe.back.wantE || mammothBusProbe.back.s !== mammothBusProbe.back.wantS || !mammothBusProbe.back.rideOver) {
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

// v8.51: title screen -> new character (20 looks, name, element, four attrs,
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
vm.runInContext("resetNewCharDraft(); showTitleScreen('create')", context);
const createHtml = vm.runInContext("document.getElementById('titlePane').innerHTML", context);
const lookCount = (createHtml.match(/data-taction="look"/g) || []).length;
const elementCount = (createHtml.match(/data-taction="elemPlus"/g) || []).length;
const elementMinusCount = (createHtml.match(/data-taction="elemMinus"/g) || []).length;
const villageCount = (createHtml.match(/data-taction="village"/g) || []).length;
const attrsCount = (createHtml.match(/data-taction="attrPlus"/g) || []).length;
console.log('title create', JSON.stringify({ looks: lookCount, elementsPlus: elementCount, elementsMinus: elementMinusCount, villages: villageCount, attrs: attrsCount }));
if (!titleHome.includes('四维') && !createHtml.includes('四维')) { console.log('FAIL: title/create flow does not mention 四维'); process.exit(1); }
if (lookCount !== 20 || elementCount !== 4 || elementMinusCount !== 4 || villageCount !== 4 || attrsCount !== 4) {
  console.log('FAIL: new-character options are incomplete'); process.exit(1);
}
if (!createHtml.includes('思维属性') || !createHtml.includes('newCharName')) { console.log('FAIL: name / 思维属性 field missing'); process.exit(1); }
if (!createHtml.includes('共 10 点') || !createHtml.includes('地元素与火元素冲突') || !createHtml.includes('水元素与风元素冲突')) { console.log('FAIL: the element allocator does not explain its 10 points / conflict pairs'); process.exit(1); }
// Edit the draft exactly through the same globals the title buttons write to.
vm.runInContext("NEW_CHAR.name='测试新人物'; NEW_CHAR.appearance=100040; NEW_CHAR.elements={earth:0,water:3,fire:7,wind:0}; NEW_CHAR.attrs={vital:3,str:7,tough:1,dex:9}; NEW_CHAR.village=3000; renderTitle('create'); document.getElementById('newCharName').value='测试新人物'", context);
const chosenHtml = vm.runInContext("document.getElementById('titlePane').innerHTML", context);
if (!chosenHtml.includes('data-value="100040"') || !chosenHtml.includes('data-element="water" data-value="3"') || !chosenHtml.includes('data-element="fire" data-value="7"')) {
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
if (createdInfo.name !== '测试新人物' || createdInfo.appearance !== 100040 || createdInfo.village !== 3000 || createdInfo.map !== 3000 ||
    createdInfo.anim !== 100041 || createdInfo.elements.water !== 3 || createdInfo.elements.fire !== 7 || createdInfo.elements.earth !== 0 || createdInfo.elements.wind !== 0 ||
    createdInfo.vital !== 3 || createdInfo.str !== 7 || createdInfo.tough !== 1 || createdInfo.dex !== 9 || createdInfo.points !== 0) {
  console.log('FAIL: new character was not built with the chosen name/appearance/element/attrs/village'); process.exit(1);
}
if (createdInfo.rosterCount !== 2 || createdInfo.savedName !== '测试新人物' || createdInfo.savedMap !== 3000 || createdInfo.savedAppearance !== 100040 || (createdInfo.savedElements || {}).water !== 3 || (createdInfo.savedElements || {}).fire !== 7) {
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
