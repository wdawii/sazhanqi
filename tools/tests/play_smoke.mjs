// Headless smoke test for /play: runs the page script in a vm with stubbed
// canvas/Image, then drives ticks and asserts the world loads and moves.
import vm from 'node:vm';

const BASE = process.env.SA_BASE || 'http://127.0.0.1:8777';

const html = await fetch(BASE + '/play').then(r => r.text());
const blocks = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
const script = blocks.sort((a, b) => b.length - a.length)[0];

const handlers = {};
const elements = new Map();
function el(id) {
  if (!elements.has(id)) {
    elements.set(id, {
      textContent: '', value: '', style: {}, hidden: false,
      classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
      appendChild() {},
      addEventListener() {},
      scrollTop: 0, scrollHeight: 0,
    });
  }
  return elements.get(id);
}

let drawCalls = 0;
const ctx = {
  imageSmoothingEnabled: true, textAlign: 'left', font: '', fillStyle: '',
  setTransform() {}, scale() {}, clearRect() {}, fillRect() {}, save() {}, restore() {},
  translate() {}, rotate() {}, stroke() {}, arc() {},
  drawImage() { drawCalls++; },
  fillText() {}, strokeText() {}, beginPath() {}, moveTo() {}, lineTo() {}, closePath() {}, fill() {},
  createLinearGradient() { return { addColorStop() {} }; },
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

const dims = vm.runInContext('[S.W,S.H,S.mapId,Object.keys(S.tiles).length,S.npcs.length,S.warps.length]', context);
console.log('map', dims);

// draw one frame
rafCb(Date.now());
console.log('drawCalls after one frame:', drawCalls);
if (drawCalls < 50) { console.log('FAIL: too few tiles drawn'); process.exit(1); }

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
// Battle art loads in the background; wait for the command phase.
for (let i = 0; i < 80; i++) {
  if (vm.runInContext("B.phase === 'command' || !B.active", context)) break;
  await new Promise(r => setTimeout(r, 100));
}
console.log('battle', vm.runInContext("JSON.stringify({enemies:B.enemies.map(e=>[e.name,e.level,e.hp]),phase:B.phase})", context));
console.log('sprites', vm.runInContext("JSON.stringify({player:!!B.playerSprite,pet:!!B.petSprite,enemies:B.enemies.map(e=>!!e.sprite),petAnim:P.pets[0]&&P.pets[0].anim,enemyAnims:B.enemies.map(e=>e.anim)})", context));
console.log('sets', vm.runInContext("JSON.stringify({player:B.playerSet&&[B.playerSet.attack.length,B.playerSet.walk.length],pet:B.petSet&&[B.petSet.attack.length,B.petSet.walk.length],enemies:B.enemies.map(e=>e.set&&[e.set.attack.length,e.set.walk.length]),hits:B.enemies.map(e=>e.set&&e.set.hit)})", context));
console.log('idle', vm.runInContext("JSON.stringify({pet:B.petSet&&[B.petSet.idleFrames.length,B.petSet.idleMs],player:B.playerSet&&[B.playerSet.idleFrames.length,B.playerSet.idleMs],enemies:B.enemies.map(e=>e.set&&[e.set.idleFrames.length,e.set.idleMs])})", context));
console.log('extraAnim', vm.runInContext("JSON.stringify({pet:B.petSet&&[B.petSet.hurt&&B.petSet.hurt.length,B.petSet.down&&B.petSet.down.length,B.petSet.fail&&B.petSet.fail.length,B.petSet.guard&&B.petSet.guard.length], player:B.playerSet&&[B.playerSet.hurt&&B.playerSet.hurt.length,B.playerSet.down&&B.playerSet.down.length], enemy:B.enemies.map(e=>e.set&&[e.set.hurt&&e.set.hurt.length,e.set.down&&e.set.down.length])})", context));
rafCb(Date.now());
console.log('heal before', vm.runInContext("(function(){ P.hp = P.maxhp - 30; P.mp = P.maxmp; window.__healSkill = {name:'治愈的精灵 Lv1',description:'耐久力回复 80 (自己)',power:80,mp:10,code:'MAGIC_Recovery'}; return JSON.stringify({hp:P.hp,mp:P.mp,maxhp:P.maxhp}); })()", context));
vm.runInContext("battleCommand('skill', window.__healSkill)", context);
console.log('heal phase', vm.runInContext('B.phase', context));
if (vm.runInContext("B.phase === 'pet'", context)) { try { await vm.runInContext("(async()=>{ await choosePetAction('standby'); await finishPetCommand('standby', null); })()", context); } catch(e) { console.log('ERR heal', e.stack); } }
console.log('heal result', vm.runInContext('JSON.stringify({hp:P.hp,mp:P.mp,maxhp:P.maxhp,phase:B.phase,log:B.log.slice(-4)})', context));
vm.runInContext("battleCommand('attack')", context);
console.log('phase after battleCommand', vm.runInContext("B.phase", context));
if (vm.runInContext("B.phase === 'target'", context)) vm.runInContext("confirmPlayerTarget(0)", context);
if (vm.runInContext("B.phase === 'pet'", context)) { try { await vm.runInContext("(async()=>{ await choosePetAction('attack'); await finishPetCommand('attack', 0); })()", context); } catch(e) { console.log('ERR petseq', e.stack); } } console.log('afterpet', vm.runInContext('B.phase + ":" + (!!B.pendingPlayer)', context));
{
  const busy = [];
  for (let i = 0; i < 10; i++) {
    rafCb(Date.now() + i * 50);
    busy.push(vm.runInContext("[Math.round(B.idlePhase), P.pets[0].atkAnim ? 1 : 0]", context));
  }
  console.log('busy', JSON.stringify(busy));
}
rafCb(Date.now());
console.log('draw calls in battle:', drawCalls);

for (let i = 0; i < 12; i++) {
  if (!vm.runInContext('B.active', context)) break;
  try { await vm.runInContext("(async()=>{ if (B.phase === 'command') await battleCommand('attack'); if (B.phase === 'target') confirmPlayerTarget(0); if (B.phase === 'pet') { await choosePetAction('attack'); await finishPetCommand('attack', 0); } })()", context); } catch(e) { console.log('ERR loop', e.stack); }
  await new Promise(r => setTimeout(r, 1000));
}
const after = vm.runInContext('JSON.stringify({active:B.active,phase:B.phase,level:P.level,gold:P.gold,hp:P.hp,pets:P.pets.length})', context);
console.log('after battle', after);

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

console.log('OK: world loaded, player moved, warp works, battle ran, pathfinding works, NPC dialog + save work');
process.exit(0);
