import html
import json

from . import config
from .game_content import GameContent

PLAY_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>石器时代 2.5 · 单机 Demo</title>
<style>

*{box-sizing:border-box}
html,body{margin:0;height:100%;overflow:hidden;background:#060504;color:#d8c7a1;
  font:13px/1.5 "Microsoft YaHei","PingFang SC",system-ui,sans-serif;user-select:none}
#game{display:block;width:100%;height:100%;image-rendering:pixelated}

#topbar{position:fixed;left:0;right:0;top:0;height:42px;display:flex;align-items:center;gap:14px;
  padding:0 16px;background:linear-gradient(#1c150d,#0a0806 72%,#00000000);
  border-bottom:1px solid #6b502a;box-shadow:0 3px 14px #000c;z-index:7;
  font-family:Georgia,"Times New Roman","Microsoft YaHei",serif}
#topbar .name{color:#e8c87a;letter-spacing:.16em;font-size:14px;text-shadow:0 0 10px #e8c87a55}
#topbar .ver{color:#7d6a4a;font-size:11px;letter-spacing:.12em}
#topbar .sep{color:#4d3d24}
#topbar .stat{color:#a9977a;font-size:12px}
#topbar b{color:#e3d2ab;font-weight:600}
#zoomBox{margin-left:auto;display:flex;align-items:center;gap:5px;color:#8f7c5c;font-size:12px}
#muteBtn{width:24px;height:22px;background:linear-gradient(#2d2314,#120d07);border:1px solid #6b502a;
  color:#e8c87a;border-radius:3px;cursor:pointer;font:700 12px/1 "Microsoft YaHei"}
#muteBtn.off{color:#5a4a2e;border-color:#3a2c18}
#zoomBox button{width:22px;height:22px;background:linear-gradient(#2d2314,#120d07);border:1px solid #6b502a;
  color:#e8c87a;border-radius:3px;cursor:pointer;font:700 12px/1 "Microsoft YaHei"}
#zoomBox button:hover{border-color:#c9a25a;color:#ffe9a8}

#orbs{z-index:6}
.orb{position:fixed;bottom:16px;width:106px;height:106px;border-radius:50%;
  background:radial-gradient(circle at 50% 38%,#1b1510,#040302 72%);
  border:3px solid #6b502a;box-shadow:0 0 0 2px #140f08,0 0 26px #000 inset,0 8px 20px #000d;
  overflow:hidden}
.orb .fill{position:absolute;left:6px;right:6px;bottom:6px;height:60%;
  border-radius:48% 48% 40% 40%/55% 55% 45% 45%;transition:height .25s ease,background .3s}
#hpOrb{left:16px}
#hpOrb .fill{background:radial-gradient(circle at 50% 18%,#ff9a72,#a02217 60%,#4a0a06 100%);
  box-shadow:0 0 22px #c0392b88,inset 0 0 12px #000a}
#mpOrb{right:16px}
#mpOrb .fill{background:radial-gradient(circle at 50% 18%,#8ee2ff,#1d5aa0 60%,#08213f 100%);
  box-shadow:0 0 22px #2b6fc088,inset 0 0 12px #000a}
.orb .val{position:absolute;inset:0;display:grid;place-items:center;font:700 11px/1 "Microsoft YaHei";
  color:#ffeccb;text-shadow:0 1px 4px #000,0 0 8px #000}
.orb .lbl{position:absolute;left:0;right:0;bottom:2px;text-align:center;font:600 10px/1 "Microsoft YaHei";
  color:#8f7c5c;letter-spacing:.18em}

#actionBar{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);display:flex;gap:8px;z-index:7}
#actionBar button{min-width:64px;padding:9px 12px;background:linear-gradient(#372917,#150f08 70%,#0b0703);
  border:1px solid #7a5a2c;border-radius:3px;color:#e0c184;font:600 12px/1 "Microsoft YaHei";
  letter-spacing:.1em;cursor:pointer;box-shadow:inset 0 0 0 1px #0009,0 3px 8px #000b}
#actionBar button:hover{background:linear-gradient(#4a3720,#20150a 70%,#0d0804);border-color:#c9a25a;color:#ffe9a8}
.inbattle #actionBar{display:none}

.hint{position:fixed;left:16px;bottom:136px;color:#8f7c5c;font-size:11px;letter-spacing:.03em;
  background:#0a0805cc;border:1px solid #3a2f21;border-left:2px solid #6b502a;border-radius:3px;
  padding:6px 10px;max-width:46vw}
.hint a{color:#c9a25a;text-decoration:none}
.hint a:hover{color:#ffe9a8}

#loading{position:fixed;inset:0;display:grid;place-items:center;background:#060504ee;z-index:40}
#loading .box{width:340px;text-align:center;font-family:Georgia,serif}
#loading .title{color:#e8c87a;letter-spacing:.2em}
#loading .bar{height:6px;background:#120d07;border:1px solid #6b502a;border-radius:99px;overflow:hidden;margin-top:12px}
#loading .fill{height:100%;width:0;background:linear-gradient(90deg,#5a4018,#e8c87a);transition:width .2s}
#loading .txt{color:#8f7c5c;font-size:12px;margin-top:9px}

#battle{position:fixed;inset:0;display:none;z-index:8;pointer-events:none}
#battle.on{display:block}
#battle .cmd{position:absolute;left:50%;bottom:24px;transform:translateX(-50%);display:flex;gap:8px;
  flex-wrap:wrap;justify-content:center;pointer-events:auto;z-index:9}
#battle .cmd button{background:linear-gradient(#372917,#150f08 70%,#0b0703);border:1px solid #7a5a2c;
  color:#e0c184;border-radius:3px;padding:10px 16px;font:700 13px/1 "Microsoft YaHei";letter-spacing:.08em;
  cursor:pointer;box-shadow:inset 0 0 0 1px #0009,0 3px 10px #000b}
#battle .cmd button:hover{border-color:#d8b06a;color:#ffe9a8;box-shadow:0 0 16px #c9a25a55,inset 0 0 0 1px #0009}
#battle .cmd button:active{transform:translateY(1px)}
#battle .cmd.busy button{opacity:.4;pointer-events:none}
#battle .hint2{position:absolute;left:50%;bottom:76px;transform:translateX(-50%);color:#e8c87a;
  font:12px/1.4 Georgia,"Microsoft YaHei";background:#0a0805cc;border:1px solid #5a4527;border-radius:3px;
  padding:4px 12px;letter-spacing:.06em}
#battle .badge{position:absolute;right:136px;top:12px;color:#e0c184;font:12px/1.4 Georgia,"Microsoft YaHei";
  background:#0a0805cc;border:1px solid #5a4527;border-radius:3px;padding:6px 10px;letter-spacing:.05em}

button.act2{background:linear-gradient(#372917,#150f08);border:1px solid #7a5a2c;color:#e0c184;border-radius:3px;
  padding:6px 10px;cursor:pointer;font-size:12px;margin-left:6px}

#npcDialog{position:fixed;inset:0;display:none;place-items:center;background:#000a;z-index:30}
#npcDialog.on{display:grid}
.dlg{width:min(560px,92vw);background:linear-gradient(#221a11,#0d0906);color:#dccba6;
  border:2px solid #7a5a2c;border-radius:4px;padding:16px 18px;
  box-shadow:0 0 0 2px #000a,0 18px 50px #000e,inset 0 0 40px #0008}
.dlg h3{margin:0 0 10px;font:700 16px/1.3 Georgia,"Microsoft YaHei",serif;color:#e8c87a;letter-spacing:.08em}
.dlg .body{white-space:pre-wrap;line-height:1.7;font-size:13px;max-height:260px;overflow:auto;color:#cdbb95}
.dlg .shop{display:flex;flex-direction:column;gap:5px;margin-top:12px;max-height:230px;overflow:auto}
.dlg .shop button{display:flex;justify-content:space-between;gap:12px;background:linear-gradient(#2a2114,#120d08);
  border:1px solid #5a4527;border-radius:3px;padding:8px 10px;font:600 13px/1.2 "Microsoft YaHei";cursor:pointer;
  color:#dccba6}
.dlg .shop button:hover{border-color:#c9a25a;color:#ffe9a8;background:#332714}
.dlg .shoptools{display:flex;gap:6px;position:sticky;top:0;z-index:1;padding:0 0 6px;background:linear-gradient(#1b140c,#1b140c)}
.dlg .shoptools select{flex:1;min-width:0;background:#19150f;color:#ffe6b1;border:1px solid #5a4527;border-radius:3px;padding:6px 8px;font:12px "Microsoft YaHei"}
.dlg .shop button.weapon{align-items:center}
.dlg .shop button.weapon .wname{display:flex;flex-direction:column;align-items:flex-start;gap:2px;text-align:left}
.dlg .shop button.weapon .wname small{color:#b9a888;font-size:11px;font-weight:400}
.dlg .shop button.trade-row{align-items:center}
.dlg .shop .trade-name{display:flex;flex-direction:column;align-items:flex-start;gap:2px;text-align:left;min-width:0}
.dlg .shop .trade-name small{color:#b9a888;font-size:11px;font-weight:400;white-space:normal;line-height:1.35}
.dlg .shop .trade-price{white-space:nowrap;color:#e7b856}
.dlg .shop button[disabled]{opacity:.42;cursor:not-allowed}
.dlg .trade-gold{font-size:12px;color:#e7b856;margin-top:6px;text-align:right}
.dlg .shop .shstat{padding:10px;color:#b9a888;font-size:12px;text-align:center}

.dlg .actions{display:flex;gap:8px;justify-content:flex-end;margin-top:14px}
.dlg .actions button{background:linear-gradient(#3a2c18,#171009);border:1px solid #7a5a2c;color:#e8c87a;
  border-radius:3px;padding:9px 16px;font:700 13px/1 "Microsoft YaHei";cursor:pointer;letter-spacing:.08em}
.dlg .actions button:hover{border-color:#d8b06a;color:#ffe9a8}
.dlg .actions button.ghost{background:transparent;color:#8f7c5c;border-color:#4a3823}
a{color:#c9a25a}

#menu{position:fixed;inset:0;background:rgba(3,2,1,.72);display:none;align-items:center;justify-content:center;z-index:50}
#menu.on{display:flex}
.mcard{width:min(780px,94vw);max-height:88vh;overflow:auto;background:linear-gradient(#1d160e,#070503);
  border:2px solid #7a5a2c;border-radius:4px;
  box-shadow:0 0 0 3px #000a,0 24px 70px #000e,inset 0 0 60px #0009;
  color:#d8c7a1;font:13px/1.55 "Microsoft YaHei",sans-serif}
.mtabs{display:flex;gap:6px;align-items:center;padding:10px 14px;
  border-bottom:1px solid #5a4527;background:linear-gradient(#241b10,#0e0a06)}
.mtabs button{background:transparent;border:1px solid transparent;border-bottom:2px solid transparent;
  padding:8px 18px;font:700 13px/1 Georgia,"Microsoft YaHei",serif;color:#8f7c5c;cursor:pointer;letter-spacing:.12em}
.mtabs button:hover{color:#e8c87a}
.mtabs button.on{color:#e8c87a;border-bottom-color:#c9a25a;text-shadow:0 0 10px #e8c87a66}
.mtabs .sp{flex:1}
.mtabs #mclose{background:linear-gradient(#3a2c18,#171009);border:1px solid #7a5a2c;color:#e0c184;
  padding:6px 12px;border-bottom:2px solid #7a5a2c;letter-spacing:.06em}
#mbody{padding:18px 20px 22px}
.mrow{display:flex;gap:20px}
.portrait{background:radial-gradient(circle at 50% 35%,#1a1410,#050403);border:1px solid #5a4527;border-radius:4px;
  padding:8px;box-shadow:inset 0 0 26px #000}
.stats{flex:1}
.stat{display:flex;justify-content:space-between;border-bottom:1px solid #2e2416;padding:4px 0;color:#a9977a}
.stat b{color:#e8c87a;font-weight:600;letter-spacing:.04em}
.bar{height:8px;background:#0a0704;border:1px solid #4a3823;border-radius:2px;overflow:hidden;margin:4px 0 9px}
.bar i{display:block;height:100%}
.mgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px}
.item{display:flex;gap:10px;align-items:center;background:linear-gradient(#221a11,#0c0805);
  border:1px solid #5a4527;border-radius:3px;padding:9px}
.item:hover{border-color:#8a6630}
.item img{width:40px;height:40px;object-fit:contain;image-rendering:auto;
  background:radial-gradient(circle,#1a1410,#050403);border:1px solid #3a2f21;border-radius:3px}
.item .nm{flex:1;min-width:0}
.item .nm div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#dccba6}
.item .nm small{color:#8f7c5c}
.item button{background:linear-gradient(#3a2c18,#171009);border:1px solid #7a5a2c;border-radius:3px;
  padding:6px 10px;font:700 12px/1 "Microsoft YaHei";color:#e0c184;cursor:pointer}
.item button:hover{border-color:#c9a25a;color:#ffe9a8}
.petcard{display:flex;gap:12px;align-items:center;background:linear-gradient(#221a11,#0c0805);
  border:1px solid #5a4527;border-radius:3px;padding:11px;margin-bottom:10px}
.petcard img{width:56px;height:56px;object-fit:contain;image-rendering:auto;
  background:radial-gradient(circle,#1a1410,#050403);border:1px solid #3a2f21;border-radius:3px}
.petcard .pinfo{flex:1}
.mhint{color:#8f7c5c;font-size:12px;margin-top:12px;border-top:1px solid #2e2416;padding-top:10px}

/* floating top plaque: no full-width band, framed like the other stone panels */
#topbar{left:50%;right:auto;transform:translateX(-50%);top:10px;height:auto;min-height:38px;
  padding:6px 16px 7px;border:1px solid #7a5a2c;border-radius:4px;
  background:linear-gradient(#241b10,#100b06 70%,#0a0704);
  box-shadow:0 0 0 2px #0009,0 8px 24px #000c,inset 0 0 0 1px #3a2c18,inset 0 1px 0 #4a3720;
  gap:12px;z-index:9}
#topbar .name{font-size:13px}
#topbar .stat{font-size:12px}
#zoomBox{padding-left:12px;border-left:1px solid #3a2c18}

#orbs{display:none!important}
.mhead{display:flex;align-items:center;gap:10px;padding:10px 16px;border-bottom:1px solid #5a4527;
  background:linear-gradient(#241b10,#0e0a06)}
.mhead #mtitle{flex:1;color:#e8c87a;font:700 14px/1 Georgia,"Microsoft YaHei",serif;letter-spacing:.18em}
.mhead #mclose{background:linear-gradient(#3a2c18,#171009);border:1px solid #7a5a2c;color:#e0c184;
  padding:6px 14px;border-radius:3px;font:700 12px/1 "Microsoft YaHei";cursor:pointer;letter-spacing:.06em}
.mhead #mclose:hover{border-color:#c9a25a;color:#ffe9a8}
#topbar{white-space:nowrap;width:max-content;max-width:calc(100vw - 20px)}
#topbar .stat{white-space:nowrap}
#hudState{max-width:34vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:inline-block;vertical-align:bottom}
.hint{bottom:68px!important}

#minimap{position:fixed;right:16px;top:58px;z-index:20;display:none;width:148px;
  background:linear-gradient(#1b140c,#070503);border:1px solid #7a5a2c;border-radius:4px;
  box-shadow:0 0 0 2px #000a,0 10px 26px #000c;padding:6px 8px 8px}
#minimap.on{display:block}
#minimap .mmt{color:#e8c87a;font:700 11px/1.6 Georgia,"Microsoft YaHei",serif;letter-spacing:.16em;
  text-align:center;border-bottom:1px solid #3a2c18;margin-bottom:5px;padding-bottom:4px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#minimap canvas{display:block;width:132px;height:132px;image-rendering:pixelated;
  border:1px solid #3a2c18;background:#0a0805}
#minimap .mmc{color:#8f7c5c;font-size:11px;text-align:center;margin-top:4px;letter-spacing:.08em}
#actionBar button.on{border-color:#e8c87a;color:#ffe9a8;box-shadow:0 0 12px #c9a25a55,inset 0 0 0 1px #0009}
.inbattle #minimap{display:none!important}

#bigmap{position:fixed;inset:0;display:none;align-items:center;justify-content:center;
  background:rgba(3,2,1,.74);z-index:60}
#bigmap.on{display:flex}
.bmcard{background:linear-gradient(#1b140c,#070503);border:2px solid #7a5a2c;border-radius:4px;
  box-shadow:0 0 0 3px #000a,0 26px 70px #000e;padding:10px}
.bmhead{display:flex;align-items:center;gap:10px;padding:2px 2px 9px}
.bmhead #bmTitle{flex:1;color:#e8c87a;font:700 14px/1 Georgia,"Microsoft YaHei",serif;letter-spacing:.18em}
.bmhead #bmClose{background:linear-gradient(#3a2c18,#171009);border:1px solid #7a5a2c;color:#e0c184;
  padding:6px 14px;border-radius:3px;font:700 12px/1 "Microsoft YaHei";cursor:pointer}
#bmCanvas{display:block;width:620px;height:620px;max-width:82vw;max-height:70vh;image-rendering:pixelated;
  border:1px solid #3a2c18;background:#0a0805}
.bmfoot{color:#8f7c5c;font-size:11px;text-align:center;margin-top:7px;letter-spacing:.08em}
#minimap canvas{cursor:pointer}

#skillPanel{position:fixed;inset:0;display:none;align-items:center;justify-content:center;
  background:rgba(3,2,1,.6);z-index:40}
#skillPanel.on{display:flex}
.skcard{width:min(420px,92vw);background:linear-gradient(#1d160e,#070503);border:2px solid #7a5a2c;
  border-radius:4px;box-shadow:0 0 0 3px #000a,0 20px 60px #000e;padding:14px 16px;color:#d8c7a1}
.skcard h3{margin:0 0 10px;color:#e8c87a;font:700 14px/1 Georgia,"Microsoft YaHei",serif;letter-spacing:.16em}
.skcard button{display:flex;justify-content:space-between;gap:10px;width:100%;margin:6px 0;
  background:linear-gradient(#2a2114,#120d08);border:1px solid #5a4527;border-radius:3px;padding:9px 11px;
  color:#dccba6;font:600 13px/1.3 "Microsoft YaHei";cursor:pointer;text-align:left}
.skcard button:hover{border-color:#c9a25a;color:#ffe9a8}
.skcard .mp{color:#7fb6d8}
.skcard .close{width:auto;margin:8px 0 0 auto;justify-content:center;padding:7px 16px}

#townPanel{position:fixed;inset:0;display:none;align-items:center;justify-content:center;
  background:rgba(3,2,1,.62);z-index:45}
#townPanel.on{display:flex}
#townPanel .skcard{max-height:80vh;overflow:auto}

/* ===== original 2.5 HUD (exported from the client adrn) ===== */
#topbar{display:none!important}
#hudLeftWidget{position:fixed;left:2px;top:2px;z-index:9;transform:scale(1.25);transform-origin:left top;line-height:0;pointer-events:none}
#hudLeftWidget img{display:block;image-rendering:auto;max-width:none}
#hudRightWidget{position:fixed;right:2px;top:2px;z-index:9;transform:scale(1.25);transform-origin:right top;line-height:0;pointer-events:none}
#hudRightWidget img{display:block;image-rendering:auto;max-width:none}
#statusLine{position:fixed;left:0;right:0;bottom:30px;z-index:14;display:flex;justify-content:center;align-items:center;height:22px;padding:0 10px;
  pointer-events:none;color:#fff;text-shadow:1px 1px 0 #000,-1px -1px 0 #000,1px -1px 0 #000,-1px 1px 0 #000;font:13px/1.2 "Microsoft YaHei","SimSun",sans-serif;letter-spacing:.02em}
#statusLine #hudState{font-weight:400;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#actionBar{position:fixed;left:0;right:0;top:auto;bottom:0;height:30px;transform:none;display:flex;justify-content:center;align-items:flex-end;gap:0;padding:0;
  background:#2a1a0a url('/api/play/uiart/bar.png?v=876') center/100% 100% no-repeat;z-index:15;image-rendering:auto}
#actionBar button.obtn{flex:0 0 115px;width:115px;height:30px;min-width:0;padding:0;margin:0;border:0;border-radius:0;box-shadow:none;background-color:transparent;
  background-position:center;background-repeat:no-repeat;background-size:100% 100%;image-rendering:auto;cursor:pointer;font-size:0;letter-spacing:0;color:transparent}
#actionBar #mapBtn{background-image:url('/api/play/uiart/btn-0.png?v=876')}
#actionBar #menuBtn{background-image:url('/api/play/uiart/btn-1.png?v=876')}
#actionBar #petsBtn{background-image:url('/api/play/uiart/btn-2.png?v=876')}
#actionBar #itemsBtn{background-image:url('/api/play/uiart/btn-3.png?v=876')}
#actionBar #mailBtn{background-image:url('/api/play/uiart/btn-4.png?v=876')}
#actionBar #albumBtn{background-image:url('/api/play/uiart/btn-5.png?v=876')}
#actionBar #sysBtn{background-image:url('/api/play/uiart/btn-6.png?v=876')}
#actionBar #mapBtn:hover,#actionBar #mapBtn.on{background-image:url('/api/play/uiart/btn-0-on.png?v=876')!important}
#actionBar #menuBtn:hover{background-image:url('/api/play/uiart/btn-1-on.png?v=876')!important}
#actionBar #petsBtn:hover{background-image:url('/api/play/uiart/btn-2-on.png?v=876')!important}
#actionBar #itemsBtn:hover{background-image:url('/api/play/uiart/btn-3-on.png?v=876')!important}
#actionBar #mailBtn:hover{background-image:url('/api/play/uiart/btn-4-on.png?v=876')!important}
#actionBar #albumBtn:hover{background-image:url('/api/play/uiart/btn-5-on.png?v=876')!important}
#actionBar #sysBtn:hover{background-image:url('/api/play/uiart/btn-6-on.png?v=876')!important}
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

#hudLeftWidget{width:172px;height:54px}
#hudRightWidget{width:164px;height:63px}
.uiHot{position:absolute;background:transparent;border:0;padding:0;margin:0;cursor:pointer;border-radius:4px;pointer-events:auto}
.uiHot:hover{box-shadow:0 0 0 1px #ffe9a8cc,inset 0 0 7px #ffe9a855}
.hint{display:none!important}



/* ===== original 2.5 status / item / pet panels ===== */
#classicMenu{position:fixed;inset:0;display:none;z-index:37;background:rgba(0,0,0,.22);pointer-events:none}
#classicMenu.on{pointer-events:none}
#cmPanel{pointer-events:auto}
#classicMenu.on{display:block}
#cmPanel{position:absolute;left:4px;top:4px;transform-origin:top left;image-rendering:auto;font-family:"SimSun","Microsoft YaHei",sans-serif;color:#fff;line-height:1}
.cm-bg{position:absolute;left:0;top:0;image-rendering:auto;pointer-events:none}
.cm-lbl{position:absolute;white-space:nowrap;text-shadow:1px 1px 0 #000,-1px -1px 0 #000,1px -1px 0 #000,-1px 1px 0 #000;line-height:1.1;font-weight:400;pointer-events:none}
.cm-imgbtn{position:absolute;background:transparent center/100% 100% no-repeat;border:0;padding:0;cursor:pointer;image-rendering:auto}
.cm-imgbtn:hover{filter:brightness(1.25)}
.cm-slot{position:absolute;background:transparent;border:0;padding:0;cursor:pointer;border-radius:2px}
.cm-slot:hover{outline:1px solid #fff8}
.cm-slot.sel{outline:1px solid #ffe37b;box-shadow:0 0 5px #ffda6a88}
.cm-act{position:absolute;display:flex;gap:4px;align-items:center}
.cm-act button{background:linear-gradient(#8a8379,#3f3a33);border:1px solid #c9c2b5;color:#fff;font:12px "Microsoft YaHei",sans-serif;padding:2px 7px;cursor:pointer}
.cm-act button:hover{background:linear-gradient(#a49c8c,#5f584d)}
.cm-detail{position:absolute;white-space:normal;text-shadow:1px 1px 0 #000,-1px -1px 0 #000;line-height:1.25;pointer-events:none;overflow:hidden}
.cm-icon{position:absolute;image-rendering:auto;pointer-events:none}


/* ===== v8.44 code-laid-out classic panels (CSS grid) ===== */
.cm-win{position:absolute;box-sizing:border-box;color:#fff;font-family:"SimSun","Microsoft YaHei",sans-serif;line-height:1.2;
  border-style:solid;border-width:22px 26px;border-image-source:url('/api/play/uiart/panel.png?v=876');
  border-image-slice:48 64;border-image-width:22px 26px;border-image-repeat:stretch;image-rendering:auto;
  background:#223023;box-shadow:0 0 0 1px #000,0 8px 26px #000a}
.cm-win .cwtitle{background:linear-gradient(#d3a46c,#a3662e 48%,#7e4a1c);border:1px solid #4a2b13;border-radius:12px;
  color:#2c1503;font:700 13px/1.3 Georgia,"Microsoft YaHei",serif;letter-spacing:.06em;text-align:center;padding:1px 12px;margin:0 auto 5px;width:max-content;max-width:100%}
.cm-win .crow{display:grid;grid-template-columns:56px 1fr;align-items:center;height:21px;column-gap:5px}
.cm-win .clabel{display:block;background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);border:1px solid #5c5852;border-radius:3px;
  color:#2538f0;font:700 12px/16px "Microsoft YaHei",sans-serif;text-align:center;letter-spacing:1px;text-shadow:0 1px 0 #fff8,0 -1px 0 #0004;
  box-shadow:inset 0 1px 0 #fff8,0 1px 0 #0007;white-space:nowrap}
.cm-win .cvalue{display:flex;align-items:center;font:400 13px/1.1 "SimSun","Microsoft YaHei",sans-serif;color:#fff;text-shadow:1px 1px 0 #000,-1px -1px 0 #000;white-space:nowrap}
.cm-win .split{display:flex;align-items:center;gap:3px}
.cm-win .split .cur{flex:0 0 27px;text-align:right}
.cm-win .split .sl{color:#a9c9ff;font-size:14px;line-height:1;margin:0 1px}
.cm-win .split .mx{min-width:27px;text-align:left}
.cm-win .cbtn{font:700 12px/1.4 "Microsoft YaHei",sans-serif;padding:2px 8px;border-radius:3px;border:1px solid #cfc9bc;
  background:linear-gradient(#aaa59a,#5c574e);color:#fff;text-shadow:1px 1px 0 #000;cursor:pointer;box-shadow:inset 0 1px 0 #fff7}
.cm-win .cbtn:hover{filter:brightness(1.18)}
.cm-win .cbtn:disabled{opacity:.55;cursor:default}
.cm-win .cbtn.small{padding:1px 5px;font-size:11px}
.cm-win .cbtn.blue{color:#9fd7ff}
.cm-win .cbtn.red{color:#ffb199}
.cm-win .cm-close-row{display:flex;justify-content:flex-end;margin-top:5px}

/* status */
.cm-status{width:272px;min-height:360px}
.cm-status .cs-name{display:flex;justify-content:space-between;align-items:center;background:#0b110c;border:1px solid #778;
  border-radius:8px;padding:2px 8px 2px 10px;font-size:14px}
.cm-status .cs-dp{color:#9bc6ff;font:700 13px/1.2 Georgia,serif;text-shadow:1px 1px 0 #000}
.cm-status .cs-main{display:grid;grid-template-columns:1fr 82px;gap:8px;margin-top:4px}
.cm-status .cs-face{height:106px;border:2px solid #c2bdb4;border-radius:4px;background:#3e4a3d;display:flex;align-items:center;justify-content:center;overflow:hidden;margin-top:4px;box-shadow:0 0 0 1px #000}
.cm-status .cs-face img{width:72px;height:80px;object-fit:contain;image-rendering:auto}
.cm-status .cs-basehead{width:max-content;margin:4px auto 3px;padding:1px 16px;background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);
  border:1px solid #5c5852;border-radius:3px;color:#2538f0;font:700 12px/16px "Microsoft YaHei";letter-spacing:.04em;text-shadow:0 1px #fff8}
.cm-status .cs-base{display:grid;grid-template-columns:1fr 1fr;column-gap:8px;row-gap:2px}
.cm-status .cs-base .crow{grid-template-columns:36px 1fr;height:20px}
.cm-status .cs-base .clabel{font-size:11px;line-height:15px}
.cm-status .cs-gold{font-size:13px;margin-top:2px;text-shadow:1px 1px 0 #000}

/* items */
.cm-items{width:272px}
.cm-items .ci-top{display:flex;gap:6px;margin-bottom:5px}
.cm-items .ci-equip{flex:1;display:flex;align-items:center;gap:6px;background:#141d16;border:1px solid #4f5a50;border-radius:4px;padding:3px 5px;min-height:46px}
.cm-items .ci-eqlabel{font-size:11px;color:#cfe0ff;text-shadow:1px 1px #000;background:#253027;border:1px solid #556358;border-radius:3px;padding:1px 4px}
.cm-items .ci-eqslot{width:40px;height:40px;border:1px solid #8c8880;border-radius:3px;background:#243024;display:flex;align-items:center;justify-content:center;flex:0 0 auto}
.cm-items .ci-eqslot img{width:32px;height:32px;object-fit:contain;image-rendering:auto}
.cm-items .ci-eqname{font-size:12px;color:#fff;text-shadow:1px 1px #000;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cm-items .ci-goldbox{flex:0 0 78px;display:flex;flex-direction:column;justify-content:center;align-items:center;background:#141d16;border:1px solid #4f5a50;border-radius:4px;padding:2px}
.cm-items .ci-stone{font:700 11px Georgia,serif;color:#ffd27a;letter-spacing:.03em;text-shadow:1px 1px #000}
.cm-items .ci-gold{font-size:15px;margin-top:1px;text-shadow:1px 1px #000}
.cm-items .ci-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:3px}
.cm-items .cslot{position:relative;aspect-ratio:1;display:flex;align-items:center;justify-content:center;background:#243024;border:1px solid #636f63;border-radius:3px;cursor:pointer;padding:0}
.cm-items .cslot:hover{border-color:#ffe9a8}
.cm-items .cslot.sel{border-color:#ffe37b;box-shadow:0 0 6px #ffda6a99}
.cm-items .cslot img{width:32px;height:32px;object-fit:contain;image-rendering:auto;pointer-events:none}
.cm-items .cslot .cnt{position:absolute;left:2px;top:0;font:11px/1.1 "SimSun",sans-serif;color:#fff;text-shadow:1px 1px #000}
.cm-items .ci-detail{margin-top:5px;border:1px solid #59645a;border-radius:3px;background:#17221a;padding:3px 5px;min-height:70px}
.cm-items .ci-name{font-size:13px;color:#fff;text-shadow:1px 1px #000;background:linear-gradient(#b58650,#8a5525);border-radius:2px;padding:1px 4px}
.cm-items .ci-desc{font-size:12px;line-height:1.3;color:#e8e8dc;padding:2px 1px 0;text-shadow:1px 1px #000;word-break:break-all}
.cm-items .ci-actions{display:flex;gap:5px;align-items:center;margin-top:5px;flex-wrap:wrap}
.cm-items .ci-actions .grow{flex:1}
.cm-items .ci-foot{display:flex;justify-content:flex-end;margin-top:4px}

/* pets */
.cm-pets{width:272px;min-height:320px;display:flex;flex-direction:column}
.cm-pets .cp-list{display:flex;flex-direction:column;gap:2px;flex:1}
.cm-pets .cp-row{display:grid;grid-template-columns:58px 1fr;align-items:center;height:50px;padding:0 2px;border-bottom:1px solid #3d4d3f;cursor:pointer}
.cm-pets .cp-row:hover{background:#2f4032}
.cm-pets .cp-state{font:700 12px/1.2 "Microsoft YaHei";color:#e8e8c9;background:linear-gradient(#969187,#5d584f);border:1px solid #c9c4b8;border-radius:4px;padding:4px 0;cursor:pointer;text-shadow:1px 1px 0 #000}
.cm-pets .cp-row.active .cp-state{color:#ffe86b}
.cm-pets .cp-info{display:flex;flex-direction:column;justify-content:center}
.cm-pets .cp-name{font-size:14px;color:#fff;text-shadow:1px 1px 0 #000;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cm-pets .cp-row.active .cp-name{color:#ffe86b}
.cm-pets .cp-meta{display:flex;gap:10px;font-size:12px;color:#fff;text-shadow:1px 1px 0 #000;margin-top:2px}
.cm-pets .cp-meta .lv{color:#b7ddff}
.cm-pets .cp-page{text-align:center;font-size:11px;color:#b9c7b5}
.cm-pets .cp-foot{display:flex;justify-content:center;gap:28px;margin-top:6px}
.cm-pets .cp-detail-name{font-size:14px;border-bottom:1px solid #6a786a;padding:2px 2px 3px;margin-bottom:3px;text-shadow:1px 1px #000}
.cm-pets .cp-detail-grid{display:grid;grid-template-columns:1fr 84px;gap:6px}
.cm-pets .cp-detail-rows{display:flex;flex-direction:column}
.cm-pets .cp-portrait{display:flex;align-items:center;justify-content:center;height:106px;border:1px solid #65750b;border-radius:4px;background:radial-gradient(circle at 50% 40%,#3f543f,#1a261c);margin-top:4px;overflow:hidden}
.cm-pets .cp-portrait img{display:block;object-fit:contain;image-rendering:auto;pointer-events:auto;cursor:pointer}
.cm-pets .cp-navline{display:flex;gap:8px;justify-content:center;margin-top:5px;align-items:center}
.cm-pets .cp-hint{font-size:10px;color:#a9b7a4;text-align:center;margin-top:2px}


.cm-pets .cp-state{padding:0;height:20px;font-size:12px;line-height:18px;letter-spacing:.08em;background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);border:1px solid #5c5852;color:#2538f0;text-shadow:0 1px 0 #fff8,0 -1px 0 #0004;box-shadow:inset 0 1px 0 #fff8,0 1px 0 #0007}
.cm-pets .cp-row.active .cp-state{color:#ffe86b}
.cm-pets .cp-meta{align-items:center;gap:3px;margin-top:2px}
.cm-pets .cp-chip{display:inline-block;background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);border:1px solid #5c5852;border-radius:3px;
  color:#2538f0;font:700 11px/15px "Microsoft YaHei",sans-serif;padding:0 3px;white-space:nowrap;letter-spacing:.02em;
  text-shadow:0 1px 0 #fff8,0 -1px 0 #0004;box-shadow:inset 0 1px 0 #fff8,0 1px 0 #0007}
.cm-pets .cp-meta .cvalue{font-size:12px}


.cm-pets .cp-row{height:auto;min-height:57px;padding:5px 2px 4px;column-gap:10px}
.cm-pets .cp-info{min-width:0}
.cm-pets .cp-name{margin-bottom:2px}
.cm-pets .cp-meta{display:flex;flex-wrap:wrap;align-items:center;gap:4px 12px;margin-top:3px}
.cm-pets .cp-field{display:inline-flex;align-items:center;gap:5px}
.cm-pets .cp-field .cvalue{font-size:12px}
.cm-pets .cp-foot{gap:44px;margin-top:8px}
.cm-pets .cp-list{gap:3px}


/* ===== battle command UI (code-laid-out, original flow) ===== */
#battle .cmd button{background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);border:1px solid #5c5852;color:#2538f0;
  border-radius:4px;padding:10px 18px;box-shadow:inset 0 1px 0 #fff8,0 3px 10px #000b;text-shadow:0 1px 0 #fff8,0 -1px 0 #0003}
#battle .cmd button:hover{border-color:#ffe37b;color:#1220c4;box-shadow:0 0 14px #ffe37b66,inset 0 1px 0 #fff8}
#battle .petcmd{display:none;position:absolute;left:50%;bottom:24px;transform:translateX(-50%);z-index:12;pointer-events:auto;
  min-width:420px;padding:8px 18px 9px;text-align:center;border:2px solid #a7a39b;border-radius:5px;
  background:linear-gradient(#263526,#1a271c);box-shadow:0 0 0 1px #000,0 8px 26px #000c;color:#fff}
#battle.petphase .petcmd{display:block}
#battle.petphase #bCmd{display:none}
#battle.petphase .hint2{display:none}
#battle .petcmd .pc-head{display:flex;justify-content:center;align-items:center;gap:10px;color:#ffe9a8;font:700 14px/1.5 "Microsoft YaHei";text-shadow:1px 1px 0 #000;margin-bottom:2px}
#battle .petcmd .pc-head #bPetName{color:#fff}
#battle .petcmd .pc-head #bPetHp{color:#bfe0b0;font:400 12px/1.2 "Microsoft YaHei"}
#battle .petcmd .pc-sub{font-size:12px;color:#cfd8c9;margin-bottom:7px}
#battle .petcmd .pc-btns{display:flex;gap:10px;justify-content:center;margin-bottom:6px}
#battle .petcmd .pc-btns button{font:700 13px/1.4 "Microsoft YaHei";padding:6px 18px;border-radius:4px;border:1px solid #5c5852;
  color:#2538f0;background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);cursor:pointer;text-shadow:0 1px 0 #fff8,0 -1px 0 #0003;
  box-shadow:inset 0 1px 0 #fff8,0 3px 8px #000a}
#battle .petcmd .pc-btns button:hover{filter:brightness(1.14)}
#battle .petcmd .pc-btns button.armed{border-color:#ffe37b;box-shadow:0 0 12px #ffda6a99,inset 0 1px 0 #fff8;background:linear-gradient(#fff1ba,#d9b26a 45%,#a07a3e);color:#3a2102}
#battle .petcmd .pc-btns button:disabled{opacity:.4;cursor:not-allowed;filter:none}
#battle .petcmd .pc-foot{margin-top:2px}
#battle .petcmd .pc-cancel{font:400 11px/1.4 "Microsoft YaHei";padding:1px 10px;border:1px solid #6f7f6f;border-radius:3px;
  background:#243426;color:#c5d3c0;cursor:pointer}
#battle .petcmd .pc-cancel:hover{color:#fff;border-color:#a7b8a7}

.inbattle #statusLine,.inbattle #hudLeftWidget,.inbattle #hudRightWidget{display:none!important}

#battle .targetbar{display:none;position:absolute;left:50%;bottom:24px;transform:translateX(-50%);z-index:12;pointer-events:auto;
  align-items:center;gap:14px;padding:8px 16px;border:2px solid #a7a39b;border-radius:5px;
  background:linear-gradient(#263526,#1a271c);box-shadow:0 0 0 1px #000,0 8px 26px #000c;color:#ffe9a8;font:700 13px/1.5 "Microsoft YaHei";text-shadow:1px 1px #000}
#battle.targeting .targetbar{display:flex}
#battle.targeting #bCmd{display:none}
#battle.targeting .hint2{display:none}
#battle .targetbar button{font:700 11px/1.4 "Microsoft YaHei";padding:2px 12px;border:1px solid #cfc9bc;border-radius:3px;
  background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);color:#2538f0;cursor:pointer;text-shadow:0 1px 0 #fff8}
#battle .targetbar button:hover{filter:brightness(1.15)}


#skillPanel{background:rgba(0,0,0,.35)}
#skillPanel .skcard{width:400px;background:#223023;border:2px solid #a7a39b;border-radius:5px;padding:12px 16px 12px;color:#fff;
  box-shadow:0 0 0 1px #000,0 12px 32px #000d}
#skillPanel .skcard h3{margin:0 0 8px;padding:2px 14px;border-radius:12px;background:linear-gradient(#d3a46c,#a3662e 48%,#7e4a1c);
  border:1px solid #4a2b13;color:#2c1503;font:700 14px/1.4 "Microsoft YaHei";letter-spacing:.06em;text-align:center}
#skillPanel .skcard h3 small{float:right;font:400 12px/1.7 "Microsoft YaHei";color:#3a1d06;letter-spacing:0}
#skillPanel .skcard button{display:flex;justify-content:space-between;align-items:center;gap:10px;width:100%;margin:5px 0;
  background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);border:1px solid #5c5852;border-radius:4px;padding:6px 10px;
  color:#222b25;font:600 13px/1.35 "Microsoft YaHei";cursor:pointer;text-align:left;box-shadow:inset 0 1px 0 #fff8,0 2px 5px #000a}
#skillPanel .skcard button b{color:#2538f0;text-shadow:0 1px 0 #fff8}
#skillPanel .skcard button small{color:#3e443f;font-size:11px}
#skillPanel .skcard button:hover:not(:disabled){border-color:#ffe37b;filter:brightness(1.08)}
#skillPanel .skcard button:disabled{opacity:.5;cursor:not-allowed}
#skillPanel .skcard .mp{color:#16385a;font:700 12px/1.2 "Microsoft YaHei";white-space:nowrap}
#skillPanel .skcard .mp.poor{color:#8e2d1d}
#skillPanel .skcard .close{display:block;width:auto;margin:8px 0 0 auto;padding:3px 14px;font-size:12px;color:#2538f0}
#skillPanel .sk-empty{color:#cfd8c9;padding:8px 2px}


/* v8.44: battle instruction UI moved from bottom centre to the top-right stack */
#battle .cmd{left:auto;right:16px;top:76px;bottom:auto;transform:none;display:grid;grid-template-columns:auto auto;
  gap:6px 8px;justify-content:end;z-index:9}
#battle .hint2{left:auto;right:16px;top:44px;bottom:auto;transform:none;max-width:320px;z-index:9}
#battle .badge{right:16px;top:12px}
#battle .petcmd{left:auto;right:16px;top:76px;bottom:auto;transform:none;min-width:340px;max-width:420px}
#battle .targetbar{left:auto;right:16px;top:76px;bottom:auto;transform:none}

/* v8.44: tactical battle core (speed order, move + one action) */
#battle .taccmd{display:none;position:absolute;right:16px;top:76px;z-index:11;gap:8px;justify-content:flex-end;pointer-events:auto}
#battle.tactics .taccmd{display:flex}
#battle.tactics #bCmd,#battle.tactics #bPet,#battle.tactics #bTargetBar{display:none!important}
#battle .taccmd button{font:700 13px/1.4 "Microsoft YaHei";min-width:64px;padding:9px 15px;border-radius:4px;border:1px solid #5c5852;
  color:#2538f0;background:linear-gradient(#e0dcd4,#b6b2aa 45%,#8d8981);cursor:pointer;text-shadow:0 1px 0 #fff8,0 -1px 0 #0003;
  box-shadow:inset 0 1px 0 #fff8,0 3px 10px #000b}
#battle .taccmd button:hover:not(:disabled){border-color:#ffe37b;color:#1220c4;box-shadow:0 0 14px #ffe37b66,inset 0 1px 0 #fff8}
#battle .taccmd button:active:not(:disabled){transform:translateY(1px)}
#battle .taccmd button:disabled{opacity:.4;cursor:not-allowed}
#battle .tacorder{display:none;position:absolute;left:50%;top:12px;transform:translateX(-50%);z-index:9;max-width:calc(100vw - 380px);
  padding:4px 12px;border:1px solid #6e5c3f;border-radius:3px;background:rgba(16,13,9,.78);color:#ccb68b;
  font:12px/1.5 "Microsoft YaHei",sans-serif;pointer-events:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#battle.tactics .tacorder{display:block}
#battle .tacorder .cur{color:#ffe08a;font-weight:700}

</style>
<style id="ui2dhd-base">
/* ============================================================
   UI-2DHD：干净世界画面 + 半透明暮色玻璃面板 + 古金泛光文字
   游戏画布只保留世界本身；常驻界面只有底部主功能 Dock。
   ============================================================ */
:root {
  --ui2-font:"Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif;
  --ui2-title:"STZhongsong","SimSun","Noto Serif SC",serif;
  --ui2-text:#f8edd8; --ui2-muted:#d7c8aa; --ui2-faint:#b2a185;
  --ui2-gold:#f2c66d; --ui2-gold-hi:#ffe4a0; --ui2-gold-line:rgba(250,222,166,.58);
  --ui2-hp:#79b85a; --ui2-mp:#59a7c1; --ui2-xp:#d5a43e;
}
/* 世界探索时隐藏所有常驻 HUD：unit frame、小地图、状态条全部不常驻 */
#hudLeftWidget, #hudRightWidget, #topbar, #statusLine, #minimap, .hint { display:none !important; }

/* ===== 底部主功能 Dock ===== */
#actionBar {
  position:fixed; left:50%; right:auto; bottom:16px; transform:translateX(-50%);
  width:auto; height:auto; min-width:0; display:flex; align-items:stretch; justify-content:center; gap:3px; padding:4px 8px;
  background:linear-gradient(180deg,rgba(29,28,35,.66),rgba(9,12,19,.82)), url("/api/play/uiart/bar.png?v=876") center/auto 100% repeat-x;
  border:1px solid rgba(250,222,166,.38); border-bottom-color:rgba(0,0,0,.82); border-radius:6px;
  box-shadow:0 15px 44px rgba(0,0,0,.58),0 0 28px rgba(238,180,86,.11),inset 0 1px 0 rgba(255,242,208,.17);
  backdrop-filter:blur(10px) saturate(1.1); z-index:15; image-rendering:auto;
}
#actionBar button.obtn {
  position:relative; flex:0 0 auto; width:auto; min-width:64px; height:auto; min-height:48px; padding:5px 14px 4px; margin:0;
  display:flex; flex-direction:column; align-items:center; justify-content:center; gap:3px;
  border:1px solid transparent; border-radius:4px; background-color:transparent; background-image:none; box-shadow:none;
  color:#d8c8aa; font-family:var(--ui2-font); font-size:11px; font-weight:700; line-height:1; letter-spacing:.1em; text-shadow:0 1px 0 #000;
  image-rendering:auto; cursor:pointer; transition:background .15s,border-color .15s,color .15s,transform .08s;
}
#actionBar #mapBtn, #actionBar #menuBtn, #actionBar #petsBtn, #actionBar #itemsBtn, #actionBar #sysBtn,
#actionBar #mapBtn:hover, #actionBar #menuBtn:hover, #actionBar #petsBtn:hover, #actionBar #itemsBtn:hover, #actionBar #sysBtn:hover,
#actionBar #mapBtn.on, #actionBar #menuBtn.on, #actionBar #petsBtn.on, #actionBar #itemsBtn.on, #actionBar #sysBtn.on { background-image:none !important; }
#actionBar button.obtn svg { width:21px; height:21px; stroke:currentColor; fill:none; stroke-width:1.65; stroke-linecap:round; stroke-linejoin:round; filter:drop-shadow(0 0 5px rgba(255,210,140,.18)) drop-shadow(0 1px 0 rgba(0,0,0,.7)); }
#actionBar button.obtn span { display:block; }
#actionBar button.obtn kbd { position:absolute; right:5px; top:3px; font:8px/1 Consolas,monospace; color:rgba(255,238,200,.42); letter-spacing:0; }
#actionBar button.obtn:hover { color:#fff0cc; background:rgba(255,224,152,.085); border-color:rgba(255,223,160,.28); text-shadow:0 0 11px rgba(255,201,114,.46),0 1px 0 #000; }
#actionBar button.obtn:hover svg { filter:drop-shadow(0 0 7px rgba(255,205,122,.52)) drop-shadow(0 1px 0 rgba(0,0,0,.7)); }
#actionBar button.obtn:active { transform:translateY(1px); }
#actionBar button.obtn.on { color:#291808; background:linear-gradient(180deg,#ffe4a2,#d7a144); border-color:#fff0c6; box-shadow:0 0 27px rgba(255,194,90,.4),inset 0 1px 0 #fff6cf; text-shadow:none; }
#actionBar button.obtn.on svg { filter:none; } #actionBar button.obtn.on kbd { color:rgba(50,31,12,.55); }
#actionBar .dock-sep { width:1px; margin:8px 4px; background:linear-gradient(180deg,transparent,rgba(255,225,170,.24),transparent); }

/* ===== 通用玻璃窗口（人物 / 背包 / 宠物） ===== */
#classicMenu {
  position:fixed; inset:0; z-index:37; display:none; align-items:center; justify-content:center; padding:24px;
  background:radial-gradient(ellipse at 50% 45%,rgba(5,7,12,.30),rgba(3,5,9,.58)); backdrop-filter:blur(2.5px) saturate(.94); pointer-events:auto;
}
#classicMenu.on { display:flex; pointer-events:auto; }
#cmPanel { position:relative; left:auto; top:auto; transform:none; pointer-events:auto; overflow:visible; image-rendering:auto; font-family:var(--ui2-font); color:var(--ui2-text); line-height:1.45; }
.ui2-win {
  --ui2-w:640px; width:var(--ui2-w); max-width:calc(100vw - 32px); max-height:calc(100vh - 48px); display:flex; flex-direction:column; padding:5px;
  background:radial-gradient(ellipse at 12% 0%,rgba(255,214,140,.15),transparent 38%),radial-gradient(ellipse at 100% 100%,rgba(92,154,186,.10),transparent 44%),linear-gradient(145deg,rgba(69,52,39,.64),rgba(23,24,33,.76) 52%,rgba(12,14,22,.84));
  border:1px solid var(--ui2-gold-line); border-radius:7px;
  box-shadow:0 26px 86px rgba(0,0,0,.68),0 0 46px rgba(238,180,86,.17),inset 0 1px 0 rgba(255,246,220,.28),inset 0 0 0 1px rgba(0,0,0,.62);
  backdrop-filter:blur(6px) saturate(1.08); animation:ui2WinIn .18s ease-out;
}
.ui2-win::before, .ui2-win::after { content:""; position:absolute; width:6px; height:6px; border-radius:50%; top:11px; background:radial-gradient(circle at 36% 30%,#fff4cb,#e4b35a 47%,#7f5522 73%,#2b1c0d); box-shadow:0 0 10px rgba(255,202,104,.6),0 1px 2px #000; pointer-events:none; }
.ui2-win::before { left:11px; } .ui2-win::after { right:11px; }
.ui2-paper {
  position:relative; flex:1; min-height:0; display:flex; flex-direction:column; overflow:hidden; color:var(--ui2-text);
  background:radial-gradient(ellipse at 18% 0%,rgba(255,221,158,.09),transparent 43%),linear-gradient(160deg,rgba(41,41,53,.60),rgba(15,18,27,.72));
  border:1px solid rgba(255,232,184,.22); border-radius:4px;
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.055),inset 0 0 64px rgba(3,5,10,.32);
  backdrop-filter:blur(11px) saturate(1.12); text-shadow:0 0 10px rgba(255,223,170,.13),0 1px 0 rgba(0,0,0,.75);
}
.ui2-paper::after { content:""; position:absolute; inset:0; pointer-events:none; opacity:.11; mix-blend-mode:screen; background-image:repeating-linear-gradient(0deg,rgba(255,226,172,.12) 0 1px,transparent 1px 4px); }
.ui2-head { position:relative; z-index:1; display:flex; align-items:center; gap:10px; padding:12px 16px 10px; border-bottom:1px solid rgba(255,225,170,.2); background:linear-gradient(180deg,rgba(255,225,170,.05),transparent); }
.ui2-title { display:inline-flex; align-items:center; padding:6px 30px 6px 26px; background:linear-gradient(180deg,rgba(94,69,46,.84),rgba(27,23,25,.92)); color:#ffe4a1; border:1px solid rgba(255,222,156,.62); border-radius:3px; box-shadow:0 0 22px rgba(240,180,84,.20),inset 0 1px 0 rgba(255,247,220,.30),0 2px 0 rgba(0,0,0,.55); font-family:var(--ui2-title); font-weight:700; font-size:17px; letter-spacing:.2em; text-shadow:0 0 14px rgba(255,190,80,.58),0 0 2px rgba(255,228,175,.45),0 1px 1px #000; }
.ui2-sub { font-size:11px; color:#d9c9aa; opacity:.9; letter-spacing:.04em; text-shadow:0 0 9px rgba(255,221,164,.16),0 1px 0 #000; }
.ui2-close { margin-left:auto; width:28px; height:28px; border:1px solid rgba(255,223,158,.48); border-radius:3px; background:linear-gradient(180deg,rgba(98,71,46,.78),rgba(30,24,25,.92)); color:#ffe6ae; font-size:17px; line-height:1; box-shadow:0 2px 0 rgba(0,0,0,.5),inset 0 1px 0 rgba(255,244,215,.2),0 0 15px rgba(238,180,86,.10); text-shadow:0 0 10px rgba(255,205,120,.48),0 1px 0 #000; cursor:pointer; }
.ui2-close:hover { filter:brightness(1.16); border-color:rgba(255,235,185,.8); box-shadow:0 0 20px rgba(246,190,95,.32),inset 0 1px 0 rgba(255,248,225,.3); }
.ui2-tabs { position:relative; z-index:1; display:flex; gap:4px; padding:8px 16px 0; border-bottom:1px solid rgba(255,225,170,.18); background:rgba(255,225,170,.025); }
.ui2-tab { border:1px solid transparent; border-bottom:0; background:transparent; color:#c4b395; font-size:12px; padding:7px 15px 8px; border-radius:3px 3px 0 0; letter-spacing:.08em; position:relative; top:1px; cursor:pointer; text-shadow:0 1px 0 #000; }
.ui2-tab:hover { color:#ffe7b1; background:rgba(255,220,150,.075); text-shadow:0 0 11px rgba(255,201,112,.42); }
.ui2-tab.on { color:#ffe8ad; border-color:rgba(255,225,165,.5); background:linear-gradient(180deg,rgba(255,216,138,.25),rgba(160,105,35,.15)); font-weight:700; text-shadow:0 0 13px rgba(255,196,96,.66),0 1px 0 #000; box-shadow:0 0 18px rgba(236,176,76,.18),inset 0 1px 0 rgba(255,245,220,.2); }
.ui2-body { position:relative; z-index:1; flex:1; min-height:0; overflow:auto; padding:16px; scrollbar-color:#bd9354 transparent; scrollbar-width:thin; }
.ui2-foot { position:relative; z-index:1; display:flex; align-items:center; gap:8px; padding:10px 16px 12px; border-top:1px solid rgba(255,225,170,.18); background:rgba(255,220,150,.03); }
.ui2-grow { flex:1; } .ui2-foot-note { font-size:11px; color:#bcaa8d; } .ui2-muted { color:#bfae8f; font-size:11px; }
.ui2-btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; min-height:32px; padding:6px 16px; border:1px solid rgba(255,222,158,.48); border-radius:3px; background:linear-gradient(180deg,rgba(82,62,44,.78),rgba(26,21,24,.9)); color:#ffe6b1; font-family:var(--ui2-font); font-size:12px; font-weight:700; letter-spacing:.08em; box-shadow:0 2px 0 rgba(0,0,0,.52),inset 0 1px 0 rgba(255,244,215,.18),0 0 17px rgba(236,176,76,.08); text-shadow:0 0 10px rgba(255,201,112,.32),0 1px 1px #000; cursor:pointer; transition:filter .12s,transform .08s; }
.ui2-btn:hover { filter:brightness(1.12); border-color:rgba(255,232,177,.78); box-shadow:0 0 23px rgba(242,183,88,.24),inset 0 1px 0 rgba(255,247,222,.26); }
.ui2-btn:active { transform:translateY(1px); }
.ui2-btn.primary { background:linear-gradient(180deg,#ffe2a0,#d9a445 72%,#a97024); color:#2b1908; border-color:#fff1c5; text-shadow:0 1px 0 rgba(255,249,224,.48); box-shadow:0 0 24px rgba(255,194,90,.34),0 2px 0 #6f4919,inset 0 1px 0 rgba(255,253,235,.8); }
.ui2-btn.danger { background:linear-gradient(180deg,rgba(181,80,59,.92),rgba(90,36,29,.95)); border-color:rgba(255,164,137,.62); color:#ffe8d7; text-shadow:0 0 10px rgba(255,126,96,.4),0 1px 1px #000; box-shadow:0 0 18px rgba(202,74,52,.21),inset 0 1px 0 rgba(255,222,202,.18); }
.ui2-btn.ghost { background:rgba(255,235,190,.035); color:#e3d3b3; border-color:rgba(255,225,170,.25); box-shadow:none; text-shadow:0 0 8px rgba(255,221,165,.16),0 1px 0 #000; }
.ui2-btn:disabled { opacity:.36; filter:grayscale(.35); box-shadow:none; cursor:default; }
.ui2-alloc-row { display:flex; align-items:center; justify-content:space-between; gap:8px; padding:5px 0; border-bottom:1px solid rgba(255,225,170,.08); color:#d0c0a2; font-size:12px; }
.ui2-alloc-row .v { display:flex; align-items:center; gap:6px; color:#fff0d0; font-weight:700; }
.ui2-alloc-btn { min-height:22px !important; padding:1px 9px !important; font-size:11px !important; }
.ui2-equip-row { display:flex; align-items:center; gap:7px; padding:5px 0; border-bottom:1px solid rgba(255,225,170,.08); min-height:34px; font-size:12px; }
.ui2-equip-row .name { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:#fff0d0; }
.ui2-equip-row .ui2-equip-icon { width:26px; height:26px; }
.ui2-equip-row .ui2-equip-icon img { width:24px; height:24px; }
.ui2-shop-bar { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-bottom:8px; }
.ui2-shop-bar select { background:#19150f; color:#ffe6b1; border:1px solid rgba(255,225,170,.32); border-radius:3px; padding:5px 8px; font:12px var(--ui2-font); }
.ui2-shop-bar .ui2-gold { color:#e7b856; font-size:12px; }
.ui2-shop-msg { color:#ffd76a; font-size:12px; margin:4px 0 8px; }
.ui2-shop-list { display:flex; flex-direction:column; gap:5px; max-height:390px; overflow:auto; padding-right:4px; }
.ui2-shop-row { display:grid; grid-template-columns:36px minmax(0,1fr) 150px 90px 66px; align-items:center; gap:8px; padding:6px 8px; border:1px solid rgba(255,225,170,.12); background:rgba(0,0,0,.16); border-radius:4px; }
.ui2-shop-row img { width:32px; height:32px; object-fit:contain; }
.ui2-shop-info .name { color:#fff0d0; font-weight:700; font-size:12px; }
.ui2-shop-info .trait { color:#b9a888; font-size:11px; margin-top:2px; }
.ui2-shop-stats { color:#d9c9aa; font-size:11px; text-align:right; white-space:nowrap; }
.ui2-shop-price { color:#e7b856; font-size:12px; text-align:right; white-space:nowrap; }
.ui2-shop-row .ui2-btn { min-height:24px; padding:2px 10px; font-size:11px; }
.ui2-shop-empty { padding:24px; text-align:center; color:#b9a888; }


.ui2-chip { display:inline-flex; align-items:center; padding:1px 7px; border:1px solid rgba(255,225,170,.28); border-radius:2px; background:rgba(255,230,180,.065); color:#e0d1b2; font-size:10px; font-weight:700; letter-spacing:.06em; text-shadow:0 1px 0 rgba(0,0,0,.62); }
.ui2-chip.gold { color:#ffe19c; background:rgba(235,175,75,.16); border-color:rgba(255,217,140,.5); text-shadow:0 0 9px rgba(255,191,82,.38); }
.ui2-chip.green { color:#bce7a3; background:rgba(95,155,80,.16); border-color:rgba(152,207,132,.42); text-shadow:0 0 9px rgba(124,204,102,.32); }
.ui2-sheet { background:rgba(7,9,15,.2); border:1px solid rgba(255,225,170,.16); border-radius:3px; box-shadow:inset 0 0 24px rgba(0,0,0,.18); overflow:hidden; }
.ui2-sheet-title { padding:7px 10px; font-family:var(--ui2-title); font-size:13px; font-weight:700; letter-spacing:.12em; color:#ffe1a1; background:linear-gradient(90deg,rgba(255,210,130,.13),rgba(255,210,130,0)); border-bottom:1px solid rgba(255,225,170,.18); text-shadow:0 0 11px rgba(255,191,82,.38),0 1px 0 #000; }
.ui2-stat { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:6px 10px; border-bottom:1px dashed rgba(255,225,170,.13); font-size:12px; } .ui2-stat:last-child { border-bottom:0; }
.ui2-stat .k { color:#d3c4a6; } .ui2-stat .v { color:#fff1d3; font-weight:700; font-variant-numeric:tabular-nums; text-shadow:0 0 9px rgba(255,221,154,.2),0 1px 0 #000; }
.ui2-empty { padding:24px; text-align:center; color:#cbb998; font-size:12px; }
@keyframes ui2WinIn { from { opacity:0; transform:translateY(8px) scale(.985); } to { opacity:1; transform:none; } }

/* 人物面板 */
.ui2-hero { display:grid; grid-template-columns:138px 1fr; gap:16px; align-items:stretch; }
.ui2-portrait { position:relative; min-height:150px; display:grid; place-items:center; background:radial-gradient(circle at 50% 70%,rgba(108,132,80,.9),rgba(23,31,30,.94) 72%); border:1px solid rgba(255,222,158,.38); border-radius:3px; overflow:hidden; box-shadow:inset 0 0 30px rgba(0,0,0,.5),0 0 26px rgba(255,202,112,.10); }
.ui2-portrait img { width:96px; height:108px; object-fit:cover; object-position:center top; image-rendering:auto; filter:drop-shadow(0 5px 2px rgba(0,0,0,.35)); }
.ui2-hero-main { min-width:0; }
.ui2-name-row { display:flex; align-items:center; gap:7px; flex-wrap:wrap; margin:1px 0 2px; }
.ui2-name { font-family:var(--ui2-title); font-size:24px; font-weight:700; letter-spacing:.08em; color:#fff0d0; text-shadow:0 0 17px rgba(255,199,104,.4),0 0 3px rgba(255,230,180,.32),0 2px 1px #000; }
.ui2-subline { font-size:12px; color:#d4c4a5; margin-bottom:12px; }
.ui2-bars { display:grid; gap:8px; }
.ui2-bar-row { display:grid; grid-template-columns:44px 1fr 72px; gap:8px; align-items:center; font-size:11px; color:#d3c4a6; }
.ui2-bar-row .k { color:#cfc0a2; } .ui2-bar-row .v { text-align:right; font-weight:700; color:#fff0d2; font-variant-numeric:tabular-nums; text-shadow:0 0 8px rgba(255,218,150,.18),0 1px 0 #000; }
.ui2-bar { height:10px; border:1px solid rgba(255,225,170,.24); border-radius:2px; background:#070a10; overflow:hidden; box-shadow:inset 0 2px 4px rgba(0,0,0,.7),0 0 10px rgba(255,210,130,.04); }
.ui2-bar > i { display:block; height:100%; box-shadow:inset 0 1px 0 rgba(255,255,255,.28); }
.ui2-bar.hp > i { background:linear-gradient(180deg,#9ad079,#5e9b42); } .ui2-bar.mp > i { background:linear-gradient(180deg,#7bc9df,#3f86a2); } .ui2-bar.xp > i { background:linear-gradient(180deg,#edc76c,#bd8b31); }
.ui2-cols { display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-top:14px; }

/* 背包 */
.ui2-bag { display:grid; grid-template-columns:1fr 222px; gap:14px; min-height:380px; }
.ui2-bag-main { min-width:0; } .ui2-bag-top { display:flex; gap:8px; margin-bottom:10px; }
.ui2-equip { flex:1; display:flex; align-items:center; gap:7px; min-width:0; padding:6px 9px; background:rgba(7,9,15,.22); border:1px solid rgba(255,225,170,.16); border-radius:3px; }
.ui2-equip-icon { width:32px; height:32px; display:grid; place-items:center; background:rgba(255,230,180,.05); border:1px solid rgba(255,225,170,.2); border-radius:3px; flex:none; } .ui2-equip-icon img { width:28px; height:28px; object-fit:contain; image-rendering:auto; }
.ui2-equip-name { font-size:12px; color:#fff0d1; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; text-shadow:0 0 9px rgba(255,205,120,.24),0 1px 0 #000; }
.ui2-gold { flex:none; min-width:88px; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:4px 10px; background:rgba(7,9,15,.22); border:1px solid rgba(255,225,170,.16); border-radius:3px; } .ui2-gold b { color:#ffe09b; font-size:15px; text-shadow:0 0 10px rgba(255,190,82,.38),0 1px 0 #000; }
.ui2-grid { display:grid; grid-template-columns:repeat(5,1fr); gap:7px; align-content:start; }
.ui2-slot { position:relative; aspect-ratio:1; display:grid; place-items:center; border:1px solid rgba(255,225,170,.18); border-radius:3px; background:linear-gradient(145deg,rgba(255,230,180,.07),rgba(7,10,16,.25)); box-shadow:inset 0 1px 5px rgba(0,0,0,.3); transition:.12s; }
.ui2-slot.empty { border-color:rgba(255,225,170,.075); background:rgba(255,255,255,.016); box-shadow:inset 0 1px 4px rgba(0,0,0,.22); }
button.ui2-slot { cursor:pointer; } button.ui2-slot:hover { border-color:rgba(255,226,168,.68); background:rgba(255,215,140,.1); box-shadow:0 0 19px rgba(240,180,84,.2),inset 0 0 12px rgba(255,220,150,.08); transform:translateY(-1px); }
.ui2-slot.sel { border-color:#ffda8c; background:rgba(255,220,150,.125); box-shadow:0 0 0 1px rgba(255,226,168,.5),0 0 23px rgba(245,181,82,.36),inset 0 0 16px rgba(255,210,132,.12); }
.ui2-slot img { width:38px; height:38px; object-fit:contain; image-rendering:auto; pointer-events:none; filter:drop-shadow(0 2px 3px rgba(0,0,0,.5)); }
.ui2-qty { position:absolute; right:4px; bottom:3px; min-width:16px; text-align:center; padding:0 3px; border-radius:2px; background:rgba(7,10,15,.86); color:#ffe8b0; border:1px solid rgba(255,221,155,.22); font-size:9px; line-height:15px; font-variant-numeric:tabular-nums; text-shadow:none; }
.ui2-bag-note { margin-top:10px; font-size:10px; color:#bcaa8e; }
.ui2-detail { display:flex; flex-direction:column; padding:12px; background:rgba(7,9,15,.22); border:1px solid rgba(255,225,170,.16); border-radius:3px; box-shadow:inset 0 0 24px rgba(0,0,0,.2); min-height:100%; }
.ui2-detail-head { display:flex; align-items:center; gap:10px; } .ui2-detail-icon { width:54px; height:54px; flex:none; display:grid; place-items:center; background:rgba(255,230,180,.06); border:1px solid rgba(255,225,170,.24); border-radius:3px; } .ui2-detail-icon img { width:46px; height:46px; object-fit:contain; image-rendering:auto; }
.ui2-detail-name { font-family:var(--ui2-title); font-size:17px; font-weight:700; color:#fff0d1; line-height:1.3; text-shadow:0 0 15px rgba(255,198,105,.37),0 1px 0 #000; }
.ui2-detail-tags { display:flex; gap:4px; flex-wrap:wrap; margin-top:4px; } .ui2-detail-desc { font-size:11px; line-height:1.75; color:#d3c4a6; margin:12px 0; white-space:pre-wrap; }
.ui2-detail-stats { margin-bottom:10px; } .ui2-detail-actions { display:flex; gap:6px; flex-wrap:wrap; padding-top:10px; border-top:1px dashed rgba(255,225,170,.17); }

/* 宠物 */
.ui2-pet-list { display:flex; flex-direction:column; gap:6px; }
.ui2-pet-row { display:grid; grid-template-columns:auto 1fr auto; align-items:center; gap:11px; padding:8px 10px; background:rgba(255,230,180,.035); border:1px solid rgba(255,225,170,.14); border-radius:3px; cursor:pointer; transition:.12s; }
.ui2-pet-row:hover { background:rgba(255,220,150,.08); border-color:rgba(255,225,170,.32); }
.ui2-pet-row.active { border-color:rgba(255,223,158,.62); background:linear-gradient(180deg,rgba(255,216,138,.16),rgba(160,105,35,.08)); box-shadow:0 0 19px rgba(240,181,86,.18),inset 0 0 0 1px rgba(255,238,190,.12); }
.ui2-pet-state { border:1px solid rgba(255,225,170,.3); border-radius:3px; background:rgba(7,10,15,.26); color:#d7c8aa; font:700 11px/1.3 var(--ui2-font); padding:5px 10px; cursor:pointer; letter-spacing:.06em; }
.ui2-pet-row.active .ui2-pet-state { color:#ffe39a; border-color:rgba(255,223,158,.6); background:rgba(235,175,75,.14); text-shadow:0 0 9px rgba(255,190,82,.4); }
.ui2-pet-name { font-size:14px; font-weight:700; color:#fff0d0; text-shadow:0 0 10px rgba(255,200,112,.26),0 1px 0 #000; }
.ui2-pet-meta { display:flex; gap:12px; flex-wrap:wrap; margin-top:3px; font-size:11px; color:#cdbd9f; font-variant-numeric:tabular-nums; }
.ui2-arrow { color:#ffd587; font-size:18px; text-shadow:0 0 9px rgba(255,190,80,.46); }
.ui2-pager { display:flex; align-items:center; justify-content:center; gap:10px; margin-top:10px; color:#d0c0a2; font-size:11px; } .ui2-pager .ui2-btn { min-height:24px; padding:2px 11px; }
.ui2-pet-detail { display:grid; grid-template-columns:190px 1fr; gap:17px; align-items:stretch; }
.ui2-pet-stage { min-height:220px; display:grid; place-items:center; background:radial-gradient(ellipse at 50% 78%,rgba(123,147,78,.95),rgba(76,99,52,.94) 42%,rgba(40,54,31,.95) 100%); border:1px solid rgba(255,222,158,.34); border-radius:3px; overflow:hidden; box-shadow:inset 0 0 34px rgba(0,0,0,.4),0 0 26px rgba(255,199,106,.1); }
.ui2-pet-stage img { width:auto; height:auto; max-width:84%; max-height:84%; object-fit:contain; image-rendering:auto; transform:scale(1.15); transform-origin:center center; filter:drop-shadow(0 5px 2px rgba(0,0,0,.4)); }
.ui2-pet-detail-main { min-width:0; }
.ui2-stat-grid { display:grid; grid-template-columns:1fr 1fr; gap:0 10px; margin-top:10px; } .ui2-stat-grid .ui2-stat { padding:6px 8px; border-bottom:1px dashed rgba(255,225,170,.12); }

/* ===== 其它面板统一成暮色玻璃 ===== */
#bigmap, #skillPanel, #townPanel, #sysMenu, #npcDialog { background:radial-gradient(ellipse at 50% 45%,rgba(5,7,12,.32),rgba(3,5,9,.60)); backdrop-filter:blur(2.5px) saturate(.94); }
.bmcard, .skcard, #sysMenu .syscard, .dlg {
  color:var(--ui2-text); font-family:var(--ui2-font);
  background:radial-gradient(ellipse at 12% 0%,rgba(255,214,140,.15),transparent 38%),linear-gradient(145deg,rgba(69,52,39,.66),rgba(16,19,28,.84));
  border:1px solid var(--ui2-gold-line); border-radius:6px;
  box-shadow:0 26px 86px rgba(0,0,0,.68),0 0 46px rgba(238,180,86,.17),inset 0 1px 0 rgba(255,246,220,.25);
  backdrop-filter:blur(14px) saturate(1.1); text-shadow:0 0 10px rgba(255,223,170,.13),0 1px 0 rgba(0,0,0,.75);
}
.bmhead #bmTitle, .skcard h3, .dlg h3 { color:#ffe4a1; font-family:var(--ui2-title); letter-spacing:.14em; text-shadow:0 0 14px rgba(255,190,80,.55),0 1px 1px #000; }
#bmCanvas { border:1px solid rgba(255,222,158,.32); border-radius:3px; box-shadow:inset 0 0 28px rgba(0,0,0,.55),0 0 24px rgba(255,199,106,.08); background:#0b1016; }
.bmfoot { color:#cbb998; }
.bmhead #bmClose, .skcard .close, .skcard button {
  background:linear-gradient(180deg,rgba(82,62,44,.78),rgba(26,21,24,.9)); border-color:rgba(255,222,158,.44); color:#ffe6b1;
  box-shadow:0 2px 0 rgba(0,0,0,.52),inset 0 1px 0 rgba(255,244,215,.18),0 0 17px rgba(236,176,76,.08); text-shadow:0 0 10px rgba(255,201,112,.3),0 1px 1px #000;
}
.bmhead #bmClose:hover, .skcard .close:hover, .skcard button:hover:not(:disabled) { filter:brightness(1.12); border-color:rgba(255,232,177,.78); color:#fff2d0; box-shadow:0 0 23px rgba(242,183,88,.24),inset 0 1px 0 rgba(255,247,222,.26); }
.skcard button:disabled { opacity:.38; filter:grayscale(.35); }
#skillPanel .skcard { width:min(460px,92vw); background:radial-gradient(ellipse at 12% 0%,rgba(255,214,140,.15),transparent 38%),linear-gradient(145deg,rgba(69,52,39,.68),rgba(16,19,28,.86)); border:1px solid var(--ui2-gold-line); border-radius:6px; color:var(--ui2-text); box-shadow:0 26px 86px rgba(0,0,0,.68),0 0 46px rgba(238,180,86,.17),inset 0 1px 0 rgba(255,246,220,.25); }
#skillPanel .skcard h3 { background:linear-gradient(180deg,rgba(94,69,46,.84),rgba(27,23,25,.92)); border:1px solid rgba(255,222,156,.58); border-radius:3px; color:#ffe4a1; text-align:center; text-shadow:0 0 14px rgba(255,190,80,.55),0 1px 1px #000; }
#skillPanel .skcard h3 small { color:#e3cda6; text-shadow:0 1px 0 #000; }
#skillPanel .skcard button { background:linear-gradient(180deg,rgba(82,62,44,.72),rgba(20,19,25,.9)); border:1px solid rgba(255,222,158,.34); border-radius:3px; color:#f6e6c8; text-shadow:0 0 8px rgba(255,220,160,.12),0 1px 0 #000; }
#skillPanel .skcard button b { color:#ffe19c; text-shadow:0 0 9px rgba(255,190,82,.34); } #skillPanel .skcard button small { color:#cdbd9f; } #skillPanel .skcard .mp { color:#93d7ea; } #skillPanel .skcard .mp.poor { color:#ef8f78; } #skillPanel .skcard .close { color:#ffe6b1; }
#townPanel .skcard { width:min(460px,92vw); background:radial-gradient(ellipse at 12% 0%,rgba(255,214,140,.15),transparent 38%),linear-gradient(145deg,rgba(69,52,39,.68),rgba(16,19,28,.86)); border:1px solid var(--ui2-gold-line); border-radius:6px; }
#townPanel .skcard button { color:#f6e6c8; }
#sysMenu .syscard { width:min(440px,92vw); }
#sysMenu .sysgrid button { margin:0; justify-content:center; text-align:center; }
#sysMenu #zoomBox { color:#d9c9aa; }
.dlg { width:min(620px,92vw); padding:20px 22px 18px; }
.dlg h3 { font-size:17px; margin-bottom:10px; } .dlg .body { color:#f6ead2; line-height:1.8; font-size:13px; text-shadow:0 0 10px rgba(255,223,170,.13),0 1px 0 #000; }
.dlg .shop button { background:rgba(255,230,180,.045); border:1px solid rgba(255,225,170,.16); color:#f2e3c6; text-shadow:0 1px 0 #000; } .dlg .shop button:hover { border-color:rgba(255,225,165,.58); background:rgba(255,215,135,.12); color:#fff2cf; box-shadow:0 0 18px rgba(240,180,84,.16); }
.dlg .actions button { background:linear-gradient(180deg,rgba(82,62,44,.78),rgba(26,21,24,.9)); border-color:rgba(255,222,158,.48); color:#ffe6b1; text-shadow:0 0 10px rgba(255,201,112,.3),0 1px 0 #000; } .dlg .actions button:hover { border-color:rgba(255,232,177,.78); box-shadow:0 0 20px rgba(242,183,88,.22); } .dlg .actions button.ghost { background:transparent; color:#d3c3a4; border-color:rgba(255,225,170,.24); }
</style>
<style id="ui2dhd-battle">
/* ===== 战斗界面：只保留回合/行动顺序与指令，不再显示 unit frame ===== */
#battle .badge { display:none !important; }
#battle .hint2 { color:#ffe8b8; font:700 12px/1.55 var(--ui2-font); text-shadow:0 0 11px rgba(255,191,82,.38),0 1px 2px #000; max-width:360px; }
#battle #bCmd, #battle #tacCmd { padding:6px; gap:6px; background:linear-gradient(180deg,rgba(39,35,43,.68),rgba(11,14,21,.82)); border:1px solid rgba(250,221,164,.36); border-radius:6px; box-shadow:0 12px 34px rgba(0,0,0,.48),0 0 28px rgba(238,180,86,.09),inset 0 1px 0 rgba(255,244,216,.12); backdrop-filter:blur(11px) saturate(1.12); }
#battle #tacCmd { right:16px; top:76px; display:none; } #battle.tactics #tacCmd { display:flex; }
#battle .cmd button, #battle .taccmd button {
  border:1px solid rgba(255,223,158,.46); border-radius:4px; padding:9px 16px;
  background:linear-gradient(180deg,rgba(84,64,47,.82),rgba(20,17,21,.94)); color:#ffe7b4;
  font:700 13px/1.4 var(--ui2-font); letter-spacing:.06em; text-shadow:0 0 10px rgba(255,202,114,.3),0 1px 0 #000;
  box-shadow:0 2px 0 rgba(0,0,0,.56),inset 0 1px 0 rgba(255,244,215,.16),0 0 18px rgba(236,176,76,.07); transition:.12s;
}
#battle .cmd button:hover, #battle .taccmd button:hover:not(:disabled) { filter:brightness(1.13); border-color:rgba(255,232,177,.78); color:#fff2d0; box-shadow:0 0 23px rgba(242,183,88,.24),inset 0 1px 0 rgba(255,247,222,.26); text-shadow:0 0 13px rgba(255,205,118,.5),0 1px 0 #000; }
#battle .cmd button[data-a="attack"], #battle .taccmd button[data-t="attack"] { background:linear-gradient(180deg,#ffe2a0,#d9a445 72%,#a86f24); color:#291708; border-color:#fff1c5; text-shadow:0 1px 0 rgba(255,249,224,.45); box-shadow:0 0 24px rgba(255,194,90,.33),0 2px 0 #6f4919,inset 0 1px 0 rgba(255,253,235,.8); }
#battle .cmd button[data-a="flee"] { color:#dcb89a; } #battle .cmd button:disabled, #battle .taccmd button:disabled { opacity:.38; filter:grayscale(.35); box-shadow:none; }
#battle .petcmd, #battle .targetbar { border:1px solid rgba(250,221,164,.4); border-radius:6px; background:linear-gradient(180deg,rgba(39,35,43,.70),rgba(11,14,21,.84)); box-shadow:0 14px 38px rgba(0,0,0,.52),0 0 28px rgba(238,180,86,.1),inset 0 1px 0 rgba(255,244,216,.12); color:#f6e6c8; backdrop-filter:blur(12px) saturate(1.1); }
#battle .petcmd .pc-head { color:#ffe4a1; text-shadow:0 0 11px rgba(255,190,80,.42),0 1px 0 #000; } #battle .petcmd .pc-head #bPetName { color:#fff2d2; } #battle .petcmd .pc-head #bPetHp { color:#b8e2a3; text-shadow:0 0 8px rgba(130,210,100,.3); }
#battle .petcmd .pc-sub { color:#d3c4a6; } #battle .petcmd .pc-btns button { background:linear-gradient(180deg,rgba(84,64,47,.82),rgba(20,17,21,.94)); border-color:rgba(255,223,158,.46); color:#ffe7b4; text-shadow:0 0 10px rgba(255,202,114,.3),0 1px 0 #000; box-shadow:0 2px 0 rgba(0,0,0,.56),inset 0 1px 0 rgba(255,244,215,.16); }
#battle .petcmd .pc-btns button:hover { filter:brightness(1.14); border-color:rgba(255,232,177,.78); } #battle .petcmd .pc-btns button.armed { background:linear-gradient(180deg,#ffe2a0,#d9a445); color:#291708; border-color:#fff1c5; box-shadow:0 0 22px rgba(255,194,90,.36); text-shadow:none; }
#battle .petcmd .pc-cancel, #battle .targetbar button { background:rgba(255,235,190,.045); border-color:rgba(255,225,170,.3); color:#e5d5b6; text-shadow:0 0 8px rgba(255,221,165,.15),0 1px 0 #000; } #battle .petcmd .pc-cancel:hover, #battle .targetbar button:hover { color:#fff2d0; border-color:rgba(255,232,177,.72); box-shadow:0 0 18px rgba(242,183,88,.2); }
#battle .tacorder { background:rgba(11,14,21,.72); border:1px solid rgba(255,223,158,.3); border-radius:4px; color:#d8c8a9; box-shadow:0 8px 24px rgba(0,0,0,.36),0 0 20px rgba(238,180,86,.07); backdrop-filter:blur(11px); text-shadow:0 1px 0 #000; } #battle .tacorder .cur { color:#ffe4a1; text-shadow:0 0 10px rgba(255,190,80,.42); }

/* ===== 加载层 / Toast ===== */
#loading { background:radial-gradient(ellipse at center,rgba(8,10,16,.93),rgba(4,6,10,.98)); }
#loading .box { width:360px; padding:20px 24px; background:radial-gradient(ellipse at 12% 0%,rgba(255,214,140,.12),transparent 42%),linear-gradient(145deg,rgba(48,39,37,.82),rgba(13,16,24,.92)); border:1px solid var(--ui2-gold-line); border-radius:6px; box-shadow:0 20px 64px rgba(0,0,0,.62),0 0 38px rgba(238,180,86,.13); backdrop-filter:blur(12px); }
#loading .title { color:#ffe1a1 !important; font-family:var(--ui2-title); letter-spacing:.2em; text-shadow:0 0 13px rgba(255,190,80,.5),0 1px 1px #000; }
#loading .bar { background:#070a10; border-color:rgba(255,225,170,.28); border-radius:2px; } #loading .fill { background:linear-gradient(90deg,#b47d2b,#ffe19a); box-shadow:0 0 13px rgba(255,190,82,.5); } #loading .txt { color:#d2c2a4; }
#ui2-toasts { position:fixed; left:50%; top:26px; transform:translateX(-50%); z-index:96; display:flex; flex-direction:column; align-items:center; gap:6px; pointer-events:none; }
.ui2-toast { padding:7px 19px; background:linear-gradient(180deg,rgba(43,38,42,.94),rgba(13,16,23,.96)); border:1px solid rgba(255,223,158,.56); border-radius:3px; color:#ffe8b4; font:600 12px/1.5 var(--ui2-font); letter-spacing:.05em; text-shadow:0 0 11px rgba(255,195,92,.38),0 1px 0 #000; box-shadow:0 8px 28px rgba(0,0,0,.5),0 0 24px rgba(238,180,86,.15); backdrop-filter:blur(11px); animation:ui2Toast 2.7s ease forwards; }
@keyframes ui2Toast { 0% { opacity:0; transform:translateY(-6px); } 10%,80% { opacity:1; transform:none; } 100% { opacity:0; transform:translateY(-4px); } }

/* ===== 响应式 ===== */
@media (max-width: 820px) {
  #actionBar { padding:3px 6px; bottom:10px; } #actionBar button.obtn { min-width:52px; padding:4px 10px 3px; font-size:10px; } #actionBar button.obtn kbd { display:none; }
  .ui2-hero { grid-template-columns:110px 1fr; } .ui2-cols, .ui2-bag, .ui2-pet-detail { grid-template-columns:1fr; }
  .ui2-pet-stage { min-height:160px; } .ui2-stat-grid { grid-template-columns:1fr; } .ui2-bag { min-height:0; }
}
@media (max-width: 560px) {
  #actionBar button.obtn { min-width:44px; padding:4px 7px 3px; } #actionBar button.obtn span { display:none; }
}
</style>
<style id="ui2dhd-fixes">
.ui2-win { position:relative; }
#sysMenu .syscard button {
  display:inline-flex; align-items:center; justify-content:center; gap:6px; width:auto; margin:0; padding:7px 14px;
  background:linear-gradient(180deg,rgba(82,62,44,.78),rgba(26,21,24,.9)); border:1px solid rgba(255,222,158,.44); border-radius:3px;
  color:#ffe6b1; font:700 12px/1.4 var(--ui2-font); letter-spacing:.06em; box-shadow:0 2px 0 rgba(0,0,0,.52),inset 0 1px 0 rgba(255,244,215,.18),0 0 17px rgba(236,176,76,.08);
  text-shadow:0 0 10px rgba(255,201,112,.3),0 1px 1px #000; cursor:pointer;
}
#sysMenu .syscard button:hover { filter:brightness(1.12); border-color:rgba(255,232,177,.78); color:#fff2d0; box-shadow:0 0 23px rgba(242,183,88,.24),inset 0 1px 0 rgba(255,247,222,.26); }
#sysMenu .syscard #muteBtn { width:auto; height:auto; border-radius:3px; }
#sysMenu .syscard #zoomBox button { width:26px; height:26px; padding:0; min-height:0; }
#sysMenu .syscard #zoomBox { margin-left:0; padding:8px 2px 4px; color:#e1d0b1; font-size:12px; }
#townPanel .skcard button, #skillPanel .skcard button { width:100%; display:flex; justify-content:space-between; text-align:left; padding:8px 11px; }
#townPanel .skcard button:hover { color:#fff2d0; }
</style>
<style id="ui2dhd-final-polish">
.ui2-stat .split { display:inline-flex; align-items:center; gap:3px; }
.ui2-stat .split .sl { color:#c9a365; opacity:.8; }
.ui2-stat .split .mx { color:#d8c8a9; }
#actionBar button.obtn:focus-visible, .ui2-btn:focus-visible, .ui2-tab:focus-visible, .ui2-close:focus-visible { outline:2px solid #ffe4a0; outline-offset:2px; box-shadow:0 0 18px rgba(255,200,100,.45); }
</style>
<style id="ui2dhd-panel-equip">
/* 面板重绘时不再重复播放入场动画；只在真正打开窗口时播放 */
.ui2-win { animation:none; }
.ui2-host.is-entering .ui2-win { animation:ui2WinIn .18s ease-out; }
.ui2-alloc-sheet { margin-top:14px; }

/* 道具面板中的装备栏 */
.ui2-equip-bar {
  grid-column:1 / -1; display:grid; grid-template-columns:auto minmax(0,1fr); align-items:center; gap:12px;
  padding:9px 11px; background:rgba(7,9,15,.22); border:1px solid rgba(255,225,170,.16); border-radius:3px;
  box-shadow:inset 0 0 24px rgba(0,0,0,.18);
}
.ui2-equip-bar-title {
  padding-right:12px; border-right:1px solid rgba(255,225,170,.16);
  font-family:var(--ui2-title); font-size:13px; font-weight:700; letter-spacing:.14em; color:#ffe1a1;
  text-shadow:0 0 11px rgba(255,191,82,.38),0 1px 0 #000; white-space:nowrap;
}
.ui2-equip-grid { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:7px; min-width:0; }
.ui2-equip-slot {
  position:relative; min-width:0; min-height:48px; display:grid; grid-template-columns:34px minmax(0,1fr); grid-template-rows:auto auto;
  align-items:center; column-gap:7px; padding:5px 7px;
  background:rgba(255,230,180,.03); border:1px solid rgba(255,225,170,.13); border-radius:3px;
}
.ui2-equip-slot.filled {
  border-color:rgba(255,223,158,.4); background:linear-gradient(180deg,rgba(255,216,138,.12),rgba(160,105,35,.045));
  box-shadow:0 0 14px rgba(240,180,84,.08),inset 0 1px 0 rgba(255,244,216,.08);
}
.ui2-equip-slot .ui2-equip-icon { grid-column:1; grid-row:1 / 3; width:34px; height:34px; margin:0; }
.ui2-equip-slot .ui2-equip-icon img { width:30px; height:30px; object-fit:contain; image-rendering:auto; }
.ui2-equip-slot:not(.filled) .ui2-equip-icon { opacity:.32; }
.ui2-equip-slot .slot-label { grid-column:2; align-self:end; font-size:9px; line-height:1; letter-spacing:.12em; color:#bfae90; white-space:nowrap; }
.ui2-equip-slot .slot-name { grid-column:2; align-self:start; margin-top:3px; font-size:11px; font-weight:700; color:#fff0d0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; text-shadow:0 0 8px rgba(255,205,120,.2),0 1px 0 #000; }
.ui2-equip-slot:not(.filled) .slot-name { color:#8e806b; font-weight:400; text-shadow:none; }
.ui2-equip-slot .ui2-unequip-btn {
  position:absolute; right:3px; top:3px; width:17px; height:17px; display:grid; place-items:center; padding:0;
  border:1px solid rgba(255,225,170,.24); border-radius:2px; background:rgba(7,10,15,.56); color:#d8c8aa;
  font:700 11px/1 var(--ui2-font); cursor:pointer;
}
.ui2-equip-slot .ui2-unequip-btn:hover { color:#ffd9c0; border-color:rgba(255,160,130,.68); background:rgba(160,70,50,.34); box-shadow:0 0 10px rgba(230,100,70,.26); }
.ui2-bag-top { align-items:center; justify-content:space-between; }
.ui2-bag-caption { font-family:var(--ui2-title); font-size:13px; font-weight:700; letter-spacing:.14em; color:#ffe1a1; text-shadow:0 0 11px rgba(255,191,82,.38),0 1px 0 #000; }
@media (max-width:820px) {
  .ui2-equip-bar { grid-template-columns:1fr; gap:8px; }
  .ui2-equip-bar-title { padding:0 0 6px; border-right:0; border-bottom:1px solid rgba(255,225,170,.16); }
  .ui2-equip-grid { grid-template-columns:repeat(5,minmax(108px,1fr)); overflow-x:auto; padding-bottom:3px; }
}
</style>
<style id="ui2dhd-independent-panels">
/* 人物/宠物/背包改为独立面板：去掉页签，可同时打开 */
#classicMenu { align-items:flex-start; justify-content:space-between; gap:14px; padding:14px; overflow:auto; }
#classicMenu.on { display:flex; }
.ui2-side { display:flex; flex-direction:column; gap:12px; align-items:flex-start; pointer-events:auto; min-width:0; max-width:calc(100vw - 28px); }
.ui2-side.ui2-right { margin-left:auto; align-items:flex-end; }
#cmPanel, #bagPanel, #petPanel, #shopPanel, #craftPanel { position:relative; left:auto; top:auto; margin:0; max-width:calc(100vw - 28px); pointer-events:auto; }
#cmPanel[hidden], #bagPanel[hidden], #petPanel[hidden], #shopPanel[hidden], #craftPanel[hidden] { display:none !important; }
@media (min-width:1001px) and (max-width:1360px) {
  .ui2-side .ui2-win { width:min(var(--ui2-w,640px), calc(50vw - 22px)); }
}
@media (max-width:1000px) {
  #classicMenu { flex-direction:column; gap:10px; overflow:auto; }
  .ui2-side.ui2-right { margin-left:0; align-items:flex-start; }
}
@media (max-width:820px) {
  #classicMenu { padding:10px; } .ui2-side { max-width:calc(100vw - 20px); }
  #cmPanel, #bagPanel, #petPanel, #shopPanel, #craftPanel { max-width:calc(100vw - 20px); }
}
</style>
<style id="ui2dhd-dock-clickthrough">
/* 面板外的空白区域不拦截点击：底部 Dock 始终可点；点击世界画布仍会关闭面板 */
#classicMenu, #classicMenu.on { pointer-events:none !important; }
.ui2-side { pointer-events:none !important; }
#cmPanel, #bagPanel, #petPanel, #shopPanel, #craftPanel { pointer-events:auto !important; }
</style>
<style id="ui2dhd-traits-tooltip">
/* 打开面板时 Dock 保持清晰，不再叠加模糊 */
#classicMenu, #classicMenu.on { backdrop-filter:none !important; -webkit-backdrop-filter:none !important; }
body.ui-panels-open #actionBar { backdrop-filter:none !important; -webkit-backdrop-filter:none !important; }

/* 特性标签：名称 + 效果同为一个 tag */
.ui2-trait-tags { display:flex; flex-wrap:wrap; align-items:center; gap:4px 6px; min-width:0; }
.ui2-trait-tag { display:inline-flex; align-items:baseline; flex-wrap:wrap; gap:3px 6px; max-width:100%; padding:2px 8px; border-radius:8px; background:rgba(255,255,255,.48); border:1px solid rgba(54,92,114,.20); color:#3f5e71; font-size:10px; line-height:1.45; box-shadow:inset 0 1px 0 rgba(255,255,255,.82); }
.ui2-trait-tag b { color:#1d657d; font-weight:700; white-space:nowrap; }
.ui2-trait-tag > span { color:#4f6b7c; overflow-wrap:anywhere; }
.ui2-trait-tag.weapon { background:rgba(255,239,207,.68); border-color:rgba(188,129,46,.36); }
.ui2-trait-tag.weapon b { color:#895115; }
.ui2-trait-tag.weapon > span { color:#6d5a3e; }
.ui2-trait-label { display:inline-block; flex:none; margin-right:2px; padding:1px 6px; border-radius:6px; background:rgba(255,255,255,.42); border:1px solid rgba(255,255,255,.54); color:#5d7889; font-size:9.5px; font-weight:700; letter-spacing:.08em; }
.ui2-trait-section { display:flex; align-items:flex-start; gap:5px; margin:0 0 6px; }
.ui2-trait-section .ui2-trait-tags { flex:1; min-width:0; }
.ui2-trait-none { font-size:10px; color:#7e919d; }
.ui2-detail-traits { margin:0 0 7px; padding:6px 7px; border-radius:8px; background:rgba(255,255,255,.25); border:1px solid rgba(255,255,255,.52); box-shadow:inset 0 1px 0 rgba(255,255,255,.55); }
.ui2-detail-section { margin-bottom:3px; font-size:10px; font-weight:700; letter-spacing:.07em; color:#28516a; }

/* 战斗单位悬停 Tooltip */
.ui2-unit-tooltip { position:fixed; z-index:96; width:max-content; max-width:300px; padding:8px 10px; border-radius:12px; background:radial-gradient(120% 95% at 10% 0%,rgba(255,255,255,.96),rgba(255,255,255,.26) 48%,rgba(255,255,255,0) 74%),linear-gradient(145deg,rgba(248,252,254,.93),rgba(219,235,245,.82)); border:1px solid rgba(255,255,255,.94); box-shadow:0 14px 36px rgba(8,28,42,.28),inset 0 1px 0 rgba(255,255,255,.97); backdrop-filter:blur(18px) saturate(1.32); color:#223846; font:11px/1.45 var(--ui2-font); text-shadow:none; pointer-events:none; }
.ui2-unit-tooltip[hidden] { display:none !important; }
.ui2-tip-title { font-size:13px; font-weight:700; color:#1f4054; line-height:1.3; }
.ui2-tip-sub { margin:2px 0 5px; font-size:10px; color:#5d7787; }
.ui2-tip-stats { display:flex; flex-direction:column; gap:2px; margin:5px 0 6px; padding:4px 6px; border-radius:7px; background:rgba(255,255,255,.36); border:1px solid rgba(255,255,255,.62); }
.ui2-tip-stat { display:flex; justify-content:space-between; align-items:baseline; gap:16px; font-size:11px; color:#456378; }
.ui2-tip-stat b { color:#183b50; font-weight:700; font-variant-numeric:tabular-nums; }
.ui2-tip-stat.hp b { color:#276248; } .ui2-tip-stat.mp b { color:#1f6481; } .ui2-tip-stat.status b { color:#98580e; }
.ui2-unit-tooltip .ui2-trait-tags { flex-direction:column; align-items:flex-start; gap:4px; }
.ui2-unit-tooltip .ui2-trait-tag { width:100%; box-sizing:border-box; }
</style>

<style id="world-atlas-ui">
#townPanel.world .skcard{width:min(900px,94vw);max-height:88vh;display:flex;flex-direction:column}
#townPanel .world-tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:6px 0 8px}
#townPanel #worldSearch{flex:1 1 240px;min-width:180px;padding:8px 10px;border-radius:6px;border:1px solid rgba(234,204,145,.35);background:rgba(8,12,20,.55);color:#f7e6c6;outline:none}
#townPanel #worldSearch:focus{border-color:rgba(255,215,145,.8)}
#townPanel .world-stats{font-size:12px;color:#bcae90;line-height:1.5}
#townPanel #townList{max-height:58vh;overflow:auto;padding-right:4px}
#townPanel .worldIsland{margin:7px 0;border:1px solid rgba(224,196,135,.2);border-radius:8px;background:rgba(9,13,20,.3)}
#townPanel .worldIsland>summary{cursor:pointer;padding:8px 10px;font-weight:700;color:#f4dca4;background:rgba(230,190,110,.08);border-radius:8px}
#townPanel .worldIsland>summary small{font-weight:400;color:#c2b393;margin-left:7px}
#townPanel .worldMap{display:block!important;width:100%;margin:5px 0;padding:8px 10px!important;border:1px solid rgba(215,190,140,.16);border-radius:6px;background:rgba(16,20,27,.48)!important;text-align:left!important;line-height:1.55;white-space:normal}
#townPanel .worldMap[hidden]{display:none!important}
#townPanel .worldMap:hover{border-color:rgba(255,215,145,.5);background:rgba(255,205,120,.09)!important}
#townPanel .worldMap:disabled{opacity:.56;cursor:not-allowed}
#townPanel .worldMap .wm-title{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
#townPanel .worldMap .wm-title b{color:#fff0ce;font-size:14px}
#townPanel .worldMap .wm-sub{color:#ab9e85;font-size:11px}
#townPanel .worldMap .wm-wild{display:block;color:#9dd5ad;font-size:12px}
#townPanel .worldMap .wm-empty{display:block;color:#8e8b80;font-size:12px}
#townPanel .worldHint{font-size:11px;color:#92938e;margin:5px 0}
#townPanel .worldNoResult{padding:16px;text-align:center;color:#c5b18e}
</style>

<style id="title-screen-ui">
#titleScreen { position:fixed; inset:0; z-index:200; overflow:auto; background:#0b1b1e; color:#f4e8ce; font-family:var(--ui2-font); }
#titleScreen[hidden] { display:none !important; }
#titleScreen::before { content:""; position:fixed; inset:0; pointer-events:none; background:linear-gradient(180deg,rgba(4,16,20,.25),rgba(4,13,17,.87)),url(__TITLE_BG_URL__) center/cover no-repeat; opacity:.58; filter:saturate(.8) blur(.7px); }
#titleScreen::after { content:""; position:fixed; inset:0; pointer-events:none; background:radial-gradient(ellipse at 50% 30%,rgba(255,214,135,.14),transparent 58%),radial-gradient(ellipse at 50% 100%,rgba(3,13,17,.84),transparent 65%); }
.title-wrap { position:relative; z-index:1; width:min(1180px,94vw); min-height:100%; margin:0 auto; padding:24px 0 16px; display:flex; flex-direction:column; justify-content:center; }
#titleScreen:not([data-view="home"]) .title-wrap { justify-content:flex-start; }
#titleScreen[data-view="exit"] .title-wrap { justify-content:center; }
#titleScreen:not([data-view="home"]) .title-brand { display:none; }
.title-brand { text-align:center; margin:0 0 24px; text-shadow:0 2px 14px rgba(0,0,0,.6); }
.title-kicker { font-size:12px; letter-spacing:.32em; color:#d7c39d; }
.title-logo { margin:4px 0 0; font:900 clamp(44px,6vw,86px)/1 "Microsoft YaHei","Noto Sans SC",sans-serif; letter-spacing:.12em; color:#ffe0a2; text-shadow:0 4px 0 #4c331c,0 0 42px rgba(238,167,75,.42); }
.title-logo span { font-size:.28em; letter-spacing:.12em; vertical-align:middle; margin-left:.22em; color:#bcd9d5; }
.title-sub { margin-top:7px; color:#dacbaa; letter-spacing:.09em; font-size:13px; }
.title-foot { margin-top:16px; text-align:center; font-size:10px; letter-spacing:.12em; color:#a8b9b0; }
.title-home { display:grid; grid-template-columns:minmax(0,1fr) minmax(330px,430px); gap:30px; align-items:center; }
.title-welcome { padding:4px 0 4px 24px; border-left:2px solid rgba(230,184,97,.55); }
.title-eyebrow { font-size:10px; letter-spacing:.25em; color:#d8bd87; }
.title-welcome h2 { margin:6px 0 8px; font-size:clamp(25px,3.2vw,42px); line-height:1.25; letter-spacing:.04em; color:#ffe3ae; font-weight:700; text-shadow:0 2px 14px rgba(0,0,0,.55); }
.title-welcome p { margin:0; max-width:520px; color:#c5d1c9; font-size:13px; line-height:1.8; }
.title-facts { display:flex; flex-wrap:wrap; gap:6px; margin:14px 0 0; padding:0; list-style:none; }
.title-facts li { padding:4px 9px; border-radius:99px; border:1px solid rgba(255,233,187,.24); background:rgba(20,38,40,.55); color:#e3d2ad; font-size:10px; }
.title-menu { display:grid; gap:10px; padding:16px; border-radius:18px; background:rgba(13,28,31,.68); border:1px solid rgba(255,232,172,.27); box-shadow:0 22px 60px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.13); backdrop-filter:blur(12px); }
.title-menu-btn { display:grid; grid-template-columns:32px 1fr auto; gap:12px; align-items:center; width:100%; padding:12px 15px; border-radius:12px; border:1px solid rgba(255,243,216,.55); background:linear-gradient(180deg,rgba(255,251,236,.96),rgba(238,223,198,.86)); color:#223c48; text-align:left; cursor:pointer; box-shadow:0 5px 12px rgba(0,0,0,.18),inset 0 1px 0 #fff; transition:transform .12s,box-shadow .12s,background .12s; }
.title-menu-btn:hover, .title-menu-btn:focus-visible { transform:translateY(-2px); background:linear-gradient(180deg,#fffdf5,#f2e2c0); box-shadow:0 11px 24px rgba(0,0,0,.26),inset 0 1px 0 #fff; outline:none; }
.title-menu-btn.primary { background:linear-gradient(180deg,#ffe8b3,#e8c27c); border-color:#ffe8bc; color:#432c12; }
.title-menu-btn .num { font-size:11px; font-weight:700; letter-spacing:.08em; color:#9c7c4e; }
.title-menu-btn b { display:block; font-size:18px; letter-spacing:.04em; }
.title-menu-btn small { display:block; margin-top:2px; font-size:10.5px; line-height:1.45; color:#587181; }
.title-menu-btn.primary small { color:#72522b; }
.title-menu-btn .go { font-size:19px; opacity:.6; }
.title-sheet { width:min(1040px,100%); margin:0 auto; padding:18px 22px 20px; border-radius:18px; border:1px solid rgba(255,255,255,.92); background:linear-gradient(145deg,rgba(248,252,252,.95),rgba(215,233,240,.87)); color:#1d3949; box-shadow:0 22px 60px rgba(0,0,0,.4),inset 0 1px 0 #fff; }
.title-sheet .title-panel-head { display:flex; gap:12px; align-items:flex-start; margin-bottom:9px; }
.title-sheet .title-panel-kicker { font-size:10px; letter-spacing:.2em; color:#658091; }
.title-sheet h2 { margin:1px 0 3px; font-size:24px; color:#163b4e; letter-spacing:.05em; }
.title-panel-lead { margin:0 0 10px; color:#557181; font-size:11.5px; line-height:1.7; }
.title-back { flex:none; padding:6px 10px; border-radius:9px; border:1px solid rgba(38,72,94,.22); background:rgba(255,255,255,.55); color:#2e5063; cursor:pointer; font-size:11px; }
.title-back:hover { background:#fff; color:#754711; border-color:rgba(190,132,48,.55); }
.title-char-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:9px; max-height:56vh; overflow:auto; padding:3px; }
.title-char-card { display:grid; grid-template-columns:80px 1fr 20px; gap:10px; align-items:center; width:100%; padding:8px 11px; border-radius:12px; border:1px solid rgba(45,82,104,.18); background:rgba(255,255,255,.42); color:#254557; text-align:left; cursor:pointer; box-shadow:inset 0 1px 0 rgba(255,255,255,.85); }
.title-char-card:hover { background:rgba(255,255,255,.85); border-color:rgba(181,125,47,.55); }
.title-char-card.is-active { border-color:rgba(181,125,47,.6); background:linear-gradient(145deg,rgba(255,248,226,.95),rgba(247,225,178,.82)); }
.title-char-avatar { width:80px; height:86px; display:grid; place-items:center; border-radius:9px; background:radial-gradient(ellipse at 50% 75%,rgba(170,201,144,.92),rgba(94,122,78,.94)); overflow:hidden; }
.title-char-avatar img { width:76px; height:80px; object-fit:contain; image-rendering:auto; }
.title-char-name { display:block; font-size:17px; font-weight:700; color:#1c3b4c; }
.title-char-meta { display:block; margin-top:3px; font-size:11px; color:#3f6173; }
.title-char-sub { display:block; margin-top:2px; font-size:10px; color:#69808d; }
.title-char-active { display:inline-block; margin-left:6px; padding:1px 5px; border-radius:6px; background:rgba(190,132,48,.18); color:#8a5415; font-size:9px; font-weight:700; vertical-align:middle; }
.title-char-go { font-size:18px; color:#9b6b2e; text-align:right; }
.title-empty { padding:30px 12px; text-align:center; border:1px dashed rgba(47,84,106,.25); border-radius:12px; color:#547181; background:rgba(255,255,255,.25); }
.title-empty .title-action { margin-top:12px; }
.title-action { padding:9px 16px; border-radius:10px; border:1px solid rgba(38,72,94,.25); background:rgba(255,255,255,.62); color:#2f5166; cursor:pointer; font-weight:700; font-size:12px; }
.title-action:hover { background:#fff; color:#754711; border-color:rgba(190,132,48,.55); }
.title-action.primary { background:linear-gradient(180deg,#ffe9b7,#e7bf77); border-color:rgba(185,128,46,.55); color:#482b0d; box-shadow:0 4px 12px rgba(159,108,35,.17),inset 0 1px 0 #fff4d2; }
.title-action.primary:hover { background:linear-gradient(180deg,#fff2cf,#f0ca84); color:#3e2409; }
.title-action:disabled { opacity:.55; cursor:wait; }
.title-create-grid { display:grid; grid-template-columns:minmax(0,1.02fr) minmax(0,.98fr); gap:12px 15px; align-items:start; }
.title-create-block { padding:9px 11px 10px; border-radius:12px; border:1px solid rgba(49,87,110,.13); background:rgba(255,255,255,.3); box-shadow:inset 0 1px 0 rgba(255,255,255,.55); }
.title-create-block h3 { margin:0 0 6px; color:#234a61; font-size:12.5px; letter-spacing:.05em; }
.title-create-block h3 small { margin-left:5px; color:#687f8e; font-size:10px; font-weight:400; letter-spacing:0; }
.title-look-tabs { display:flex; flex-wrap:wrap; gap:5px; margin-bottom:6px; }
.title-look-tab { padding:4px 9px; border:1px solid rgba(48,84,104,.18); border-radius:99px; background:rgba(255,255,255,.45); color:#486b80; cursor:pointer; font-size:10px; font-weight:700; }
.title-look-tab:hover { background:#fff; border-color:rgba(187,131,52,.5); }
.title-look-tab.on { background:linear-gradient(180deg,#fff2cf,#eacb8d); border-color:#b87d2b; color:#5e390f; }
.title-look-groups { max-height:350px; overflow:auto; padding-right:2px; }
.title-look-gender { display:flex; align-items:baseline; gap:6px; margin:3px 0 4px; color:#234a61; font-size:11px; font-weight:800; }
.title-look-gender small { color:#6a8492; font-size:9px; font-weight:400; }
.title-look-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(183px,1fr)); gap:4px; margin-bottom:7px; }
.title-look-type { display:grid; grid-template-columns:55px minmax(0,1fr); gap:3px; align-items:center; min-width:0; padding:3px 4px; border:1px solid rgba(48,84,104,.12); border-radius:9px; background:rgba(255,255,255,.26); }
.title-look-type-name { color:#345970; font-size:10px; font-weight:700; line-height:1.25; }
.title-look-type-name small { display:block; margin-top:1px; color:#78909d; font-size:8px; font-weight:400; }
.title-look-colors { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:3px; }
.title-look { display:flex; flex-direction:column; align-items:center; gap:1px; min-width:0; padding:3px 1px 2px; border:1px solid rgba(48,84,104,.15); border-radius:7px; background:rgba(255,255,255,.45); color:#49697c; cursor:pointer; }
.title-look:hover { background:#fff; border-color:rgba(187,131,52,.5); }
.title-look.on { background:linear-gradient(180deg,#fff5db,#f0d9a7); border-color:#b87d2b; box-shadow:0 0 0 2px rgba(207,157,77,.28); color:#6c4214; }
.title-look img { display:block; width:100%; height:38px; object-fit:contain; image-rendering:auto; pointer-events:none; }
.title-look span { display:block; font-size:8px; line-height:1.3; white-space:nowrap; }
#newCharName { display:block; width:100%; margin:0; padding:9px 10px; border:1px solid rgba(38,72,94,.25); border-radius:9px; outline:none; background:rgba(255,255,255,.73); color:#1e3a4b; font:700 15px var(--ui2-font); }
#newCharName:focus { border-color:#b67d32; box-shadow:0 0 0 3px rgba(211,163,83,.2); }
.title-field-note { margin:5px 0 0; color:#68808e; font-size:10px; }
.title-element-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:5px; }
.title-element-btn { --tone:#a98b52; padding:6px 2px 5px; border-radius:9px; border:1px solid rgba(48,84,104,.16); background:rgba(255,255,255,.4); color:#3e5e70; cursor:pointer; text-align:center; }
.title-element-btn b { display:block; font-size:16px; color:var(--tone); }
.title-element-btn small { display:block; font-size:9px; color:#607987; }
.title-element-btn:hover { background:#fff; }
.title-element-btn.on { border-color:var(--tone); background:rgba(255,255,255,.82); box-shadow:0 0 0 2px color-mix(in srgb,var(--tone) 30%,transparent); }
.title-elem-grid { display:grid; grid-template-columns:1fr 1fr; gap:5px; }
.title-elem-row { display:grid; grid-template-columns:minmax(0,1fr) 27px 24px 27px; gap:5px; align-items:center; padding:5px 7px; border:1px solid rgba(48,84,104,.15); border-radius:9px; background:rgba(255,255,255,.36); }
.title-elem-row.on { border-color:var(--tone); background:rgba(255,255,255,.70); box-shadow:inset 3px 0 0 var(--tone); }
.title-elem-label { color:var(--tone); font-size:12px; font-weight:700; }
.title-elem-label small { display:block; margin-top:1px; color:#6b8391; font-size:9px; font-weight:400; }
.title-elem-val { text-align:center; color:#1c3e52; font-weight:700; font-variant-numeric:tabular-nums; }
.title-field-note b { color:#8a5415; }
.title-attr-row { display:grid; grid-template-columns:minmax(0,1fr) 27px 27px 27px; gap:5px; align-items:center; padding:2px 0; }
.title-attr-name { color:#315368; font-size:12px; font-weight:700; }
.title-attr-name small { display:block; margin-top:1px; color:#6e8491; font-size:9px; font-weight:400; }
.title-step { width:27px; height:25px; padding:0; border:1px solid rgba(48,84,104,.22); border-radius:7px; background:rgba(255,255,255,.58); color:#2c5066; cursor:pointer; font-weight:700; }
.title-step:hover { background:#fff; border-color:rgba(187,131,52,.55); color:#754711; }
.title-step:disabled { opacity:.35; cursor:default; }
.title-attr-val { text-align:center; font-weight:700; color:#1c3e52; font-variant-numeric:tabular-nums; }
.title-points { display:flex; align-items:center; justify-content:space-between; gap:8px; margin:2px 0 4px; padding:4px 7px; border-radius:7px; background:rgba(255,255,255,.34); color:#547181; font-size:10px; }
.title-points b { color:#8a5415; font-size:12px; }
.title-village-grid { display:grid; grid-template-columns:1fr 1fr; gap:5px; }
.title-village-btn { display:block; width:100%; padding:7px 9px; text-align:left; border:1px solid rgba(48,84,104,.15); border-radius:9px; background:rgba(255,255,255,.4); color:#365a6e; cursor:pointer; }
.title-village-btn:hover { background:#fff; border-color:rgba(187,131,52,.5); }
.title-village-btn.on { background:linear-gradient(180deg,#fff5db,#f1dba9); border-color:#b87d2b; }
.title-village-btn b { display:block; font-size:12px; color:#21485f; }
.title-village-btn small { display:block; margin-top:2px; color:#6b8391; font-size:9px; }
.title-create-foot { display:flex; align-items:center; gap:10px; margin-top:12px; flex-wrap:wrap; }
.title-create-foot .title-grow { flex:1; }
.title-error { min-height:16px; margin:8px 0 0; color:#a44432; font-size:11px; font-weight:700; }
.title-exit { margin:auto; max-width:600px; text-align:center; }
.title-exit h2 { font-size:30px; margin:0 0 8px; }
.title-exit p { color:#4d6d7f; line-height:1.8; font-size:13px; }
#titleScreen .title-foot { text-shadow:0 1px 3px #000; }
@media (max-width:860px) {
  .title-home { grid-template-columns:1fr; gap:20px; }
  .title-welcome { padding-left:16px; }
  .title-create-grid { grid-template-columns:1fr; }
  .title-sheet { padding:14px 13px 16px; }
  .title-look img { height:34px; }
}
@media (max-width:520px) {
  .title-wrap { width:96vw; padding-top:16px; }
  .title-sheet h2 { font-size:20px; }
  .title-menu-btn b { font-size:16px; }
  .title-char-grid { grid-template-columns:1fr; }
  .title-element-grid { grid-template-columns:1fr 1fr; }
}
</style>


<style id="panel-fixed-corners-v854">
/* v8.54：人物/宠物固定在左上，背包固定在右上；窄屏也保持左右顶角两列。 */
#classicMenu, #classicMenu.on { flex-direction:row; align-items:flex-start; justify-content:space-between; }
.ui2-side.ui2-left { margin-left:0; margin-right:auto; align-items:flex-start; }
.ui2-side.ui2-right { margin-left:auto; margin-right:0; align-items:flex-end; }
@media (max-width:1000px) {
  #classicMenu, #classicMenu.on { flex-direction:row; gap:10px; }
  .ui2-side { max-width:calc(50vw - 10px); }
  .ui2-side.ui2-right { margin-left:auto; align-items:flex-end; }
  .ui2-side .ui2-win { width:min(var(--ui2-w,640px), calc(50vw - 20px)); max-width:calc(50vw - 20px); }
}
@media (max-width:600px) {
  #classicMenu { padding:8px; gap:8px; }
  .ui2-side .ui2-win { width:calc(50vw - 15px); max-width:calc(50vw - 15px); }
}
</style>
<style id="ui2dhd-panel-compact-v857">
/* v8.57: clearer character/pet stats, compact 30-slot bag and equipment-spirit info. */
.ui2-combat-sheet .ui2-stat-cols { display:grid; grid-template-columns:1fr 1fr; gap:0 12px; margin-top:0; }
.ui2-stat-col { min-width:0; display:flex; flex-direction:column; }
.ui2-combat-sheet .ui2-stat-col .ui2-stat { padding:4px 9px; }
.ui2-stat-col .ui2-stat:last-child { border-bottom:0; }
.ui2-pet-bars { margin-top:7px; gap:5px; }
.ui2-pet-combat-sheet { margin-top:9px; }
.ui2-growth-grid { grid-template-columns:minmax(46px,1fr) 52px 86px; }
.ui2-growth-sheet .ui2-growth-grid.ui2-growth-head { grid-template-columns:minmax(46px,1fr) 52px 86px; }
.ui2-detail-spirit { display:flex; flex-direction:column; gap:2px; margin:0 0 7px; padding:6px 7px; border-radius:8px; background:rgba(255,239,207,.55); border:1px solid rgba(188,129,46,.30); box-shadow:inset 0 1px 0 rgba(255,255,255,.8); }
.ui2-detail-spirit .ui2-detail-section { margin-bottom:0; color:#8a5a1c; }
.ui2-detail-spirit .ui2-spirit-name { color:#5d3510; font-size:11px; font-weight:700; line-height:1.5; }
.ui2-equip-slot { grid-template-rows:auto auto auto; }
.ui2-equip-slot .slot-spirit { grid-column:2; min-width:0; font-size:8.5px; line-height:1.25; color:#95601c; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.ui2-grid { grid-template-columns:repeat(6,minmax(0,1fr)); gap:5px; }
.ui2-slot img { width:28px; height:28px; }
.ui2-slot { border-radius:8px; }
.ui2-qty { right:2px; bottom:2px; min-width:13px; padding:0 2px; font-size:8px; line-height:13px; border-radius:4px; }
.ui2-bag-note { line-height:1.55; }
@media (max-width:560px) {
  .ui2-combat-sheet .ui2-stat-cols { gap:0 6px; }
}
</style>
<style id="ui2dhd-pet-stage-fixed-v858">
/* v8.58: fixed pet-stage frame; frame-by-frame inline width/height shares one scale. */
.ui2-pet-stage { width:150px; height:172px; min-height:172px; max-width:150px; box-sizing:border-box; align-self:start; justify-self:start; }
.ui2-pet-stage img { display:block; max-width:none; max-height:none; transform:none; object-fit:contain; }
</style>
<style id="stone-age-theme-v900">
/* ============================================================
   Stone Age 2.5 · Codex UI v900
   Warm leather / obsidian panels, antique gold and parchment.
   This layer replaces the pale web-glass skin while keeping the
   compact layouts introduced after the original dark UI.
   ============================================================ */

/* --- warmer, less glassy in-game panels --- */
.ui2-win {
  background:
    radial-gradient(ellipse at 12% 0%, rgba(255,214,140,.16), transparent 38%),
    radial-gradient(ellipse at 100% 100%, rgba(143,96,45,.13), transparent 44%),
    linear-gradient(145deg, rgba(62,43,28,.95), rgba(24,17,12,.96) 52%, rgba(9,7,5,.98));
  border-color: rgba(238,197,118,.58);
  box-shadow: 0 26px 86px rgba(0,0,0,.68), 0 0 46px rgba(238,180,86,.14), inset 0 1px 0 rgba(255,246,220,.22), inset 0 0 0 1px rgba(0,0,0,.65);
  backdrop-filter: none; -webkit-backdrop-filter: none;
}
.ui2-paper {
  background:
    radial-gradient(ellipse at 18% 0%, rgba(255,221,158,.075), transparent 43%),
    repeating-linear-gradient(0deg, rgba(255,226,172,.025) 0 1px, transparent 1px 5px),
    linear-gradient(160deg, rgba(48,36,25,.90), rgba(18,14,11,.94));
  border-color: rgba(255,232,184,.20);
  backdrop-filter: none; -webkit-backdrop-filter: none;
}
.ui2-win::before, .ui2-win::after {
  width: 7px; height: 7px;
  background: radial-gradient(circle at 36% 30%, #fff4cb, #e4b35a 44%, #7f5522 72%, #2b1c0d);
  box-shadow: 0 0 12px rgba(255,202,104,.55), 0 1px 2px #000;
}
.ui2-title { letter-spacing: .16em; }
.ui2-sheet { background: rgba(9,6,4,.26); border-color: rgba(255,225,170,.17); }

/* --- element bars (layout + dark palette) --- */
.ui2-elem-sheet { margin-top: 9px; }
.ui2-elem-sheet .ui2-sheet-title { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.ui2-elem-note { font-size: 10px; font-weight: 400; color: #c8b38d; letter-spacing: 0; }
.ui2-elements { display: grid; gap: 4px; padding: 8px 10px 10px; }
.ui2-elem-row {
  display: grid; grid-template-columns: 52px minmax(0,1fr) 30px; gap: 7px; align-items: center;
  font-size: 11px; color: #e4d3b0;
}
.ui2-elem-name { white-space: nowrap; color: #ecdab8; }
.ui2-elem-track {
  position: relative; display: block; height: 10px; border-radius: 2px;
  background: #07090e; border: 1px solid rgba(255,225,170,.22); overflow: hidden;
  box-shadow: inset 0 2px 4px rgba(0,0,0,.78);
}
.ui2-elem-fill {
  display: block; height: 100%; border-radius: 1px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.38), 0 0 8px rgba(255,200,100,.08);
}
.ui2-elem-track::after {
  content: ""; position: absolute; inset: 0; pointer-events: none;
  background: repeating-linear-gradient(90deg, transparent 0, transparent calc(10% - 1px), rgba(255,230,170,.16) calc(10% - 1px), rgba(255,230,170,.16) 10%);
}
.ui2-elem-val { text-align: right; font-weight: 700; color: #ffe1a0; font-variant-numeric: tabular-nums; }

/* --- pet growth table --- */
.ui2-growth-sheet { margin-top: 9px; }
.ui2-growth-sheet .ui2-sheet-title { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.ui2-growth-formula { font-size: 10px; font-weight: 400; color: #c8b38d; letter-spacing: 0; }
.ui2-growth-grid {
  display: grid; grid-template-columns: minmax(46px,1fr) 52px 86px; gap: 6px;
  align-items: center; padding: 4px 10px; font-size: 11px;
}
.ui2-growth-head {
  padding-top: 5px; padding-bottom: 3px; color: #c4ae86; font-size: 10px;
  border-bottom: 1px solid rgba(255,225,170,.15);
}
.ui2-growth-head span:nth-child(n+2), .ui2-growth-row span:nth-child(n+2) { text-align: right; }
.ui2-growth-row { padding-top: 4px; padding-bottom: 4px; border-bottom: 1px dashed rgba(255,225,170,.12); }
.ui2-growth-row .k { color: #d8c5a1; }
.ui2-growth-val { color: #fff0cf; font-weight: 700; font-variant-numeric: tabular-nums; }
.ui2-growth-rate { color: #e2b25f; }
.ui2-growth-foot { padding: 6px 10px 8px; border-top: 1px solid rgba(255,225,170,.12); color: #c4ae86; font-size: 10px; }
.ui2-growth-foot b { color: #ffdc93; font-size: 11px; }
.ui2-elem-fill, .ui2-bar > i { image-rendering: auto; }

/* --- trait chips, spirit box and hover tooltip --- */
.ui2-trait-tag {
  background: rgba(255,225,170,.065); border-color: rgba(255,225,170,.25);
  color: #e2d1ae; box-shadow: inset 0 1px 0 rgba(255,245,220,.10);
}
.ui2-trait-tag b { color: #ffd98f; }
.ui2-trait-tag > span { color: #d4c09b; }
.ui2-trait-tag.weapon { background: rgba(235,175,75,.13); border-color: rgba(255,219,140,.4); }
.ui2-trait-tag.weapon b { color: #ffe19c; }
.ui2-trait-tag.weapon > span { color: #d9c19a; }
.ui2-trait-label {
  background: rgba(255,225,170,.065); border-color: rgba(255,225,170,.22); color: #d6c097;
}
.ui2-trait-none { color: #bca98a; }
.ui2-detail-traits {
  background: rgba(7,10,16,.30); border: 1px solid rgba(255,225,170,.18);
  box-shadow: inset 0 1px 0 rgba(255,245,220,.07);
}
.ui2-detail-section { color: #ffe1a1; }
.ui2-detail-spirit {
  background: rgba(235,175,75,.10); border: 1px solid rgba(255,218,140,.30);
  box-shadow: inset 0 1px 0 rgba(255,245,220,.12);
}
.ui2-detail-spirit .ui2-detail-section { color: #ffd88e; }
.ui2-detail-spirit .ui2-spirit-name { color: #ffe6b0; }
.ui2-unit-tooltip {
  background:
    radial-gradient(ellipse at 12% 0%, rgba(255,214,140,.15), transparent 40%),
    linear-gradient(145deg, rgba(57,43,31,.97), rgba(12,14,20,.97));
  border: 1px solid rgba(250,222,166,.62); border-radius: 6px;
  box-shadow: 0 18px 48px rgba(0,0,0,.62), 0 0 28px rgba(238,180,86,.14), inset 0 1px 0 rgba(255,246,220,.18);
  color: #f8edd8; text-shadow: 0 1px 0 #000; backdrop-filter: blur(5px);
}
.ui2-tip-title { color: #ffe1a1; font-family: var(--ui2-title); letter-spacing: .07em; }
.ui2-tip-sub { color: #d3be96; }
.ui2-tip-stats { background: rgba(7,10,16,.28); border: 1px solid rgba(255,225,170,.16); }
.ui2-tip-stat { color: #d3c4a6; }
.ui2-tip-stat b { color: #fff0d0; }
.ui2-tip-stat.hp b { color: #b9e59e; }
.ui2-tip-stat.mp b { color: #9ad8ee; }
.ui2-tip-stat.status b { color: #ffd88e; }

/* --- battle HUD: carved plaques instead of transparent web text --- */
#battle::before {
  content: ""; position: absolute; inset: 0; pointer-events: none; z-index: 1;
  background:
    radial-gradient(ellipse at 50% 46%, transparent 42%, rgba(4,9,7,.20) 76%, rgba(3,6,5,.52) 100%),
    linear-gradient(180deg, rgba(3,6,5,.36), transparent 17%, transparent 82%, rgba(3,6,5,.30));
}
#battle::after {
  content: ""; position: absolute; inset: 9px; pointer-events: none; z-index: 2;
  border: 1px solid rgba(255,223,158,.17); border-radius: 8px;
  box-shadow: inset 0 0 0 1px rgba(0,0,0,.28);
}
#battle .hint2 {
  left: auto !important; right: 16px !important; top: 12px !important; bottom: auto !important; transform: none !important;
  max-width: 360px; color: #f8e9ca !important; text-shadow: 0 1px 0 #000, 0 0 10px rgba(255,190,80,.16) !important;
  font: 700 11px/1.5 var(--ui2-font) !important;
  background: linear-gradient(180deg, rgba(34,25,17,.94), rgba(10,9,7,.92)) !important;
  border: 1px solid rgba(238,197,118,.50) !important; border-radius: 4px !important;
  box-shadow: 0 6px 20px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,245,214,.14) !important;
  padding: 6px 14px !important; backdrop-filter: blur(4px) !important;
}
#battle .tacorder {
  display: none; left: 50% !important; top: 12px !important; transform: translateX(-50%) !important;
  padding: 5px 16px !important; color: #f5e6c7 !important;
  background: linear-gradient(180deg, rgba(34,25,17,.94), rgba(10,9,7,.92)) !important;
  border: 1px solid rgba(238,197,118,.48) !important; border-radius: 4px !important;
  box-shadow: 0 6px 20px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,245,214,.14) !important;
  text-shadow: 0 1px 0 #000 !important; backdrop-filter: blur(4px) !important;
  font-weight: 700;
}
#battle.tactics .tacorder { display: block !important; }
#battle .tacorder .cur { color: #ffdf95 !important; text-shadow: 0 0 10px rgba(255,190,80,.35), 0 1px 0 #000 !important; }
#battle #bCmd, #battle #tacCmd {
  background:
    linear-gradient(180deg, rgba(255,228,160,.055), transparent 30%),
    linear-gradient(180deg, rgba(47,35,23,.94), rgba(10,9,8,.96)) !important;
  border: 1px solid rgba(238,197,118,.55) !important; border-radius: 5px !important;
  box-shadow: 0 10px 28px rgba(0,0,0,.56), 0 0 24px rgba(238,180,86,.08), inset 0 1px 0 rgba(255,245,214,.16) !important;
}
#battle .taccmd button, #battle .cmd button {
  box-shadow: 0 2px 0 rgba(0,0,0,.56), inset 0 1px 0 rgba(255,244,215,.18), 0 0 16px rgba(236,176,76,.08);
}
#battle .taccmd button[data-t="auto"] { color: #ffe19c; }
#battle .taccmd button[data-t="auto"].on { background: linear-gradient(180deg, #ffe2a0, #d9a445); color: #291708; border-color: #fff1c5; text-shadow: none; }

/* --- world action dock: keep the carved wood bar, strengthen the active rune --- */
#actionBar {
  background:
    linear-gradient(180deg, rgba(47,35,23,.84), rgba(9,8,7,.94)),
    url("/api/play/uiart/bar.png?v=876") center/auto 100% repeat-x;
  border-color: rgba(238,197,118,.52);
  border-bottom-color: rgba(0,0,0,.86);
  box-shadow: 0 15px 44px rgba(0,0,0,.60), 0 0 28px rgba(238,180,86,.12), inset 0 1px 0 rgba(255,242,208,.18);
}
#actionBar button.obtn.on {
  color: #291808 !important; background: linear-gradient(180deg, #ffe4a2, #d7a144) !important;
  border-color: #fff0c6 !important; box-shadow: 0 0 27px rgba(255,194,90,.38), inset 0 1px 0 #fff6cf !important;
  text-shadow: none !important;
}
#actionBar button.obtn.on svg { filter: none !important; }
#actionBar button.obtn.on kbd { color: rgba(50,31,12,.55) !important; }
#actionBar #menuBtn.on, #actionBar #itemsBtn.on, #actionBar #petsBtn.on,
#actionBar #shopBtn.on, #actionBar #craftBtn.on, #actionBar #mapBtn.on,
#actionBar #sysBtn.on {
  background-image: linear-gradient(180deg, #ffe4a2, #d7a144) !important;
  background-color: transparent !important;
}

/* --- title sub-screens: parchment scrolls instead of blue-white web cards --- */
.title-sheet {
  position: relative; border: 2px solid #76502a; border-radius: 9px;
  background:
    radial-gradient(ellipse at 18% 0%, rgba(255,246,210,.78), transparent 46%),
    repeating-linear-gradient(0deg, rgba(111,77,34,.035) 0 1px, transparent 1px 4px),
    linear-gradient(145deg, #f6e8c4, #e7d09d 56%, #d7b97d);
  color: #332110;
  box-shadow: 0 24px 64px rgba(0,0,0,.56), 0 0 0 1px rgba(255,226,160,.34), inset 0 1px 0 rgba(255,248,220,.78), inset 0 0 44px rgba(92,56,20,.18);
}
.title-sheet::before, .title-sheet::after {
  content: ""; position: absolute; width: 26px; height: 26px; pointer-events: none;
  border: 2px solid rgba(119,78,32,.62);
}
.title-sheet::before { left: 8px; top: 8px; border-right: 0; border-bottom: 0; }
.title-sheet::after { right: 8px; bottom: 8px; border-left: 0; border-top: 0; }
.title-sheet .title-panel-kicker { color: #7d5a2c; }
.title-sheet h2 { color: #3b2310; font-family: var(--ui2-title); letter-spacing: .08em; }
.title-panel-lead { color: #5e4526; }
.title-back {
  border: 1px solid rgba(104,69,30,.32); border-radius: 4px;
  background: rgba(255,246,220,.42); color: #4e3013;
}
.title-back:hover { background: rgba(255,250,235,.82); color: #7c4c15; border-color: rgba(145,95,31,.62); }
.title-char-card {
  border: 1px solid rgba(104,69,30,.26); border-radius: 6px;
  background: rgba(255,247,224,.38); color: #4a2d12;
  box-shadow: inset 0 1px 0 rgba(255,250,230,.60);
}
.title-char-card:hover { background: rgba(255,250,238,.72); border-color: rgba(151,100,34,.55); }
.title-char-card.is-active { border-color: #b37c30; background: linear-gradient(145deg, rgba(255,247,220,.94), rgba(242,216,160,.80)); }
.title-char-avatar { border: 1px solid rgba(104,69,30,.28); border-radius: 6px; }
.title-char-name { color: #3a2410; }
.title-char-meta { color: #5e4220; }
.title-char-sub { color: #775a34; }
.title-char-active { background: rgba(181,125,47,.20); color: #7b4a14; }
.title-empty { border: 1px dashed rgba(104,69,30,.38); border-radius: 6px; color: #6a4a24; background: rgba(255,247,224,.26); }
.title-action {
  border: 1px solid rgba(104,69,30,.32); border-radius: 5px;
  background: rgba(255,247,224,.46); color: #4d2f12;
}
.title-action:hover { background: rgba(255,250,235,.82); color: #7c4c15; border-color: rgba(145,95,31,.62); }
.title-action.primary { border-color: #a8712a; }
.title-create-grid { gap: 12px 15px; }
.title-create-block {
  border: 1px solid rgba(104,69,30,.25); border-radius: 6px;
  background: rgba(109,72,31,.065); box-shadow: inset 0 1px 0 rgba(255,250,230,.42);
}
.title-create-block h3 { color: #492d12; }
.title-create-block h3 small { color: #7a5c35; }
.title-look-tab {
  border: 1px solid rgba(104,69,30,.28); border-radius: 4px;
  background: rgba(255,246,220,.42); color: #573818;
}
.title-look-tab:hover { background: rgba(255,250,235,.82); border-color: rgba(151,100,34,.55); }
.title-look-tab.on { background: linear-gradient(180deg, #fff2cf, #eacb8d); border-color: #a8712a; color: #5a350d; }
.title-look-gender { color: #492d12; }
.title-look-gender small { color: #7a5c35; }
.title-look-type { border: 1px solid rgba(104,69,30,.22); border-radius: 5px; background: rgba(255,247,224,.34); }
.title-look-type-name { color: #472b12; }
.title-look-type-name small { color: #7c603c; }
.title-look {
  border: 1px solid rgba(104,69,30,.25); border-radius: 4px;
  background: rgba(255,248,226,.42); color: #583a19;
}
.title-look:hover { background: rgba(255,251,238,.84); border-color: rgba(151,100,34,.55); }
.title-look.on { background: linear-gradient(180deg, #fff5db, #f0d9a7); border-color: #a8712a; color: #5a350d; }
#newCharName {
  border: 1px solid rgba(95,62,25,.36); border-radius: 4px;
  background: rgba(255,251,236,.72); color: #35210f;
}
#newCharName:focus { border-color: #a8712a; box-shadow: 0 0 0 3px rgba(178,121,46,.20); }
.title-field-note { color: #73552f; }
.title-field-note b { color: #8a5415; }
.title-element-btn {
  border: 1px solid rgba(104,69,30,.24); border-radius: 5px;
  background: rgba(255,247,224,.40); color: #573818;
}
.title-element-btn:hover { background: rgba(255,250,235,.84); }
.title-element-btn small { color: #7a5d38; }
.title-element-btn.on { background: rgba(255,249,230,.82); }
.title-elem-row {
  border: 1px solid rgba(104,69,30,.24); border-radius: 5px; background: rgba(255,247,224,.35);
}
.title-elem-row.on { background: rgba(255,248,226,.76); }
.title-elem-label small { color: #7a5d38; }
.title-elem-val { color: #3a2410; }
.title-attr-name { color: #492d12; }
.title-attr-name small { color: #7a5d38; }
.title-step {
  border: 1px solid rgba(104,69,30,.30); border-radius: 4px;
  background: rgba(255,247,224,.55); color: #492d12;
}
.title-step:hover { background: rgba(255,252,240,.90); border-color: #a8712a; color: #754711; }
.title-attr-val { color: #3a2410; }
.title-points { border: 1px solid rgba(104,69,30,.15); border-radius: 4px; background: rgba(107,70,30,.075); color: #624622; }
.title-points b { color: #8a5415; }
.title-village-btn {
  border: 1px solid rgba(104,69,30,.24); border-radius: 5px;
  background: rgba(255,247,224,.40); color: #4a2d12;
}
.title-village-btn:hover { background: rgba(255,250,235,.84); border-color: rgba(151,100,34,.55); }
.title-village-btn b { color: #3a2410; }
.title-village-btn small { color: #7a5d39; }
.title-error { color: #8b2c1a; }
.title-exit p { color: #5b3f1e; }
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <symbol id="ui2-i-user" viewBox="0 0 24 24"><circle cx="12" cy="8" r="3.2"/><path d="M5.5 20c.5-4.6 2.9-6.8 6.5-6.8s6 2.2 6.5 6.8"/></symbol>
  <symbol id="ui2-i-bag" viewBox="0 0 24 24"><path d="M6 8h12l1 12H5L6 8Z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/><path d="M9.5 12.5h5"/></symbol>
  <symbol id="ui2-i-shop" viewBox="0 0 24 24"><path d="M4 10h16v10H4z"/><path d="M3 10l2-5h14l2 5"/><path d="M9 20v-5h6v5"/><path d="M4 10c0 1.4 1.3 2.5 2.8 2.5s2.8-1.1 2.8-2.5M9.6 10c0 1.4 1.3 2.5 2.8 2.5s2.8-1.1 2.8-2.5M14.4 10c0 1.4 1.3 2.5 2.8 2.5s2.8-1.1 2.8-2.5"/></symbol>
  <symbol id="ui2-i-paw" viewBox="0 0 24 24"><circle cx="6.3" cy="12.5" r="1.8"/><circle cx="17.7" cy="12.5" r="1.8"/><circle cx="9.3" cy="8.2" r="1.9"/><circle cx="14.7" cy="8.2" r="1.9"/><path d="M12 12.4c-2.1 0-5 2.2-5 4.7 0 1.3 1 2.2 2.3 2.2.9 0 1.8-.5 2.7-.5s1.8.5 2.7.5c1.3 0 2.3-.9 2.3-2.2 0-2.5-2.9-4.7-5-4.7Z"/></symbol>
  <symbol id="ui2-i-map" viewBox="0 0 24 24"><path d="M3.5 6.3l5.5-2 6 2 5.5-2v13.4l-5.5 2-6-2-5.5 2V6.3Z"/><path d="M9 4.3v13.4M15 6.3v13.4"/></symbol>
  <symbol id="ui2-i-gear" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3.1"/><path d="M12 2.7v3M12 18.3v3M2.7 12h3M18.3 12h3M5.4 5.4l2.1 2.1M16.5 16.5l2.1 2.1M18.6 5.4l-2.1 2.1M7.5 16.5l-2.1 2.1"/></symbol>
  <symbol id="ui2-i-craft" viewBox="0 0 24 24"><path d="M14.6 3.4l6 6-2.4 2.4-6-6 2.4-2.4Z"/><path d="M4 20l8.1-8.1 2.2 2.2L6.2 22H4v-2Z"/></symbol>
</svg>
<canvas id="game"></canvas>
<div id="topbar" hidden><span id="hudMap"></span><span id="hudPos"></span></div>
<div id="statusLine"><span id="hudState">载入中…</span></div>
<div id="actionBar" aria-label="主功能栏">
  <button class="obtn dock-btn" id="menuBtn" title="人物 (E)"><svg viewBox="0 0 24 24"><use href="#ui2-i-user"/></svg><span>人物</span><kbd>E</kbd></button>
  <button class="obtn dock-btn" id="itemsBtn" title="背包 (I)"><svg viewBox="0 0 24 24"><use href="#ui2-i-bag"/></svg><span>背包</span><kbd>I</kbd></button>
  <button class="obtn dock-btn" id="petsBtn" title="宠物 (P)"><svg viewBox="0 0 24 24"><use href="#ui2-i-paw"/></svg><span>宠物</span><kbd>P</kbd></button>
  <button class="obtn dock-btn" id="shopBtn" title="武器商店 (B)"><svg viewBox="0 0 24 24"><use href="#ui2-i-shop"/></svg><span>商店</span><kbd>B</kbd></button>
  <button class="obtn dock-btn" id="craftBtn" title="合成工坊 (C)"><svg viewBox="0 0 24 24"><use href="#ui2-i-craft"/></svg><span>合成</span><kbd>C</kbd></button>
  <span class="dock-sep"></span>
  <button class="obtn dock-btn" id="mapBtn" title="地图 (M)"><svg viewBox="0 0 24 24"><use href="#ui2-i-map"/></svg><span>地图</span><kbd>M</kbd></button>
  <span class="dock-sep"></span>
  <button class="obtn dock-btn" id="sysBtn" title="系统 (Esc)"><svg viewBox="0 0 24 24"><use href="#ui2-i-gear"/></svg><span>系统</span><kbd>Esc</kbd></button>
</div>
<div id="minimap">
  <div class="mmt" id="mmTitle">地图</div>
  <canvas id="mmCanvas" width="132" height="132"></canvas>
  <div class="mmc" id="mmCoords"></div>
</div>
<div id="bigmap">
  <div class="bmcard">
    <div class="bmhead"><span id="bmTitle">大地图</span><button id="bmClose">关闭</button></div>
    <canvas id="bmCanvas" width="620" height="620"></canvas>
    <div class="bmfoot" id="bmFoot"></div>
  </div>
</div>
<div class="hint">WASD / 方向键移动 · 点击寻路 · 滚轮或 ± 缩放 · E 打开面板 · 走到传送点换图 · <a href="/">资产浏览器</a></div>
<div id="skillPanel"><div class="skcard">
  <h3><span id="skTitleText">选择技能</span> <small id="skMp"></small></h3>
  <div id="skList"></div>
  <button id="skClose" class="close">关闭</button>
</div></div>
<div id="townPanel"><div class="skcard">
  <h3>世界旅行 · 地图与野生宠物</h3>
  <div id="townList"></div>
  <button id="townClose" class="close">关闭</button>
</div></div>
<div id="sysMenu">
  <div class="skcard syscard">
<h3>系统 · 石器时代 2.5 v8.59</h3>
    <div class="sysgrid">
      <button id="saveBtn">保存</button>
      <button id="healBtn">治疗</button>
      <button id="travelBtn">旅行</button>
      <button id="goIsland">前往大岛</button>
      <button id="encTest" hidden>遇敌</button>
      <button id="muteBtn" title="声音开关">♪ 声音开关</button>
      <button id="enbBtn" title="屏幕后处理光影（不改素材，可开关）">光影：开</button>
      <button id="autoSysBtn" title="进入战斗后自动靠近敌人并攻击（与战斗内自动开关共用）">自动战斗：开</button>
    </div>
    <span id="zoomBox" title="画面缩放固定为 1.1×">缩放（固定） <button id="zoomOut" disabled>−</button><span id="zoomLabel">1.1×</span><button id="zoomIn" disabled>＋</button></span>
    <div id="saveStatus" style="font-size:11px;line-height:1.5;color:#8e836f;margin:5px 0">存档：准备中…</div>
    <button id="sysClose" class="close">关闭</button>
  </div>
</div>
<div id="classicMenu">
  <div class="ui2-side ui2-left"><div id="cmPanel" class="ui2-host" data-tab="char" hidden></div><div id="petPanel" class="ui2-host" data-tab="pets" hidden></div><div id="craftPanel" class="ui2-host" data-tab="craft" hidden></div></div>
  <div class="ui2-side ui2-right"><div id="bagPanel" class="ui2-host" data-tab="items" hidden></div><div id="shopPanel" class="ui2-host" data-tab="shop" hidden></div></div>
</div>
<div id="menu">
  <div class="mcard">
    <div class="mhead"><span id="mtitle">角色</span><button id="mclose">关闭</button></div>
    <div id="mbody"></div>
  </div>
</div>
<div id="battle">
  <div class="hint2" id="bHint"></div>
  <div class="cmd" id="bCmd">
    <button data-a="attack">攻击</button>
    <button data-a="skill">技能</button>
    <button data-a="capture">捕捉</button>
    <button data-a="defend">防御</button>
    <button data-a="item">道具</button>
    <button data-a="flee">逃跑</button>
  </div>
  <div class="taccmd" id="tacCmd">
    <button data-t="auto" id="tacAutoBtn" title="自动战斗：向最近的敌人靠近，相邻时攻击">自动：开</button>
    <button data-t="attack">攻击</button>
    <button data-t="spirit" title="发动装备上的精灵：施法距离 4">精灵</button>
    <button data-t="capture" title="仅可捕捉上下左右相邻的敌人；目标HP越低成功率越高">捕捉</button>
    <button data-t="item" title="使用背包里的药草、回复药、肉等恢复道具">道具</button>
    <button data-t="flee" title="尝试逃离战斗；失败会消耗本次行动">逃跑</button>
    <button data-t="defend">防御</button>
    <button data-t="wait">待机</button>
  </div>
  <div class="tacorder" id="tacOrder"></div>
  <div class="targetbar" id="bTargetBar"><span id="bTargetText">请选择目标：点击一个敌人</span><button id="bTargetCancel">取消</button></div>
  <div class="petcmd" id="bPet">
    <div class="pc-head"><span>宠物指令</span><span id="bPetName">宠物</span><span id="bPetHp"></span></div>
    <div class="pc-sub" id="bPetSub">选择本回合宠物的行动</div>
    <div class="pc-btns">
      <button data-p="attack">攻击</button>
      <button data-p="skill" disabled title="宠物尚未学习技能">技能</button>
      <button data-p="defend">防御</button>
      <button data-p="standby">待机</button>
    </div>
    <div class="pc-foot"><button class="pc-cancel" id="bPetCancel">回到人物指令</button></div>
  </div>
  <div class="badge" id="bBadge"></div>
</div>
<div id="npcDialog"><div class="dlg">
  <h3 id="dlgTitle"></h3>
  <div class="body" id="dlgBody"></div>
  <div class="shop" id="dlgShop"></div>
  <div class="actions" id="dlgActions"></div>
</div></div>
<div id="ui2-toasts" aria-live="polite"></div>
<div id="loading"><div class="box">
  <div class="title" style="color:#e7b856;font-size:15px">载入原版素材</div>
  <div class="bar"><div class="fill" id="fill"></div></div>
  <div class="txt" id="loadTxt">准备中…</div>
</div></div>
<div id="titleScreen" hidden aria-label="石器时代 2.5 开始界面"><div class="title-wrap">
  <header class="title-brand">
    <div class="title-kicker">__TITLE_KICKER__</div>
    <h1 class="title-logo">石器时代<span>2.5</span></h1>
    <div class="title-sub">从一片原始岛屿出发 · 写下你的名字</div>
  </header>
  <div id="titlePane"></div>
  <footer class="title-foot">本地浏览器存档 · 原版素材重制 · 无服务器</footer>
</div></div>

<script>
'use strict';
const cv = document.getElementById('game');
const ctx = cv.getContext('2d', { alpha: false });
const $ = s => document.querySelector(s);

const HALF_W = 32, HALF_H = 24;
const TILE_MS = 160; // v8.52: world-map walk speed +50% (was 240 ms/tile)
// v8.67: restored the original idle/breathing frame speed (the temporary 0.7x
// slowdown was only an experiment; battle presentation is back on the
// original simplified motion by default, with ?motion=full retaining the
// experimental complete-clip/tick-quantized playback for comparison).
const IDLE_FREQUENCY_SCALE = 1;
// Upright map parts that cover the player fade out so the character stays
// readable behind trees, mountains, walls and other tall objects.
const OCCLUDER_FADE_ALPHA = 0.32;
const OCCLUDER_FADE_MS = 120;
const OCCLUDER_ALPHA_CUTOFF = 64;
const OCCLUDER_MIN_PIXELS = 8;
const BATTLE_MOTION_FULL = typeof location !== 'undefined' && /[?&]motion=full(?:[&#]|$)/.test(location.search || '');
// v8.82: complete original character creator catalogue. The retail client
// offers 12 characters (6 male, 6 female), each with 4 colours:
//   animation = 100000 + who*20 + colour*5
//   portrait  = ADRN index 10201 + (who*4+colour)*1528
// Every base still has the five weapon poses unwrapped/axe/club/spear/bow.
const PLAYER_LOOK_TYPES = [
  { gender:'male', label:'男角色', styles:['豆丁','赛亚人','辫子男孩','酷哥','熊皮男','大个'] },
  { gender:'female', label:'女角色', styles:['豆丁妹','熊皮妹','帽子妹','短发妹','手套女','辣妹'] }
];
const PLAYER_COLOR_NAMES = ['配色一','配色二','配色三','配色四'];
const PLAYER_APPEARANCES = (() => {
  const out = []; let who = 0, index = 0;
  for (const group of PLAYER_LOOK_TYPES) for (const style of group.styles) {
    for (let color = 0; color < 4; color++, index++) {
      out.push({ base:100000 + who * 20 + color * 5, preview:10201 + index * 1528,
        name:style + '·' + PLAYER_COLOR_NAMES[color], shortName:style,
        who:who, color:color, colorName:PLAYER_COLOR_NAMES[color],
        gender:group.gender, genderLabel:group.label });
    }
    who++;
  }
  return out;
})();
const PLAYER_APPEARANCE_DEFAULT = 100020;
const STARTER_VILLAGES = __STARTER_VILLAGES__;
const PLAYER_WEAPON_OFFSET = { 0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 17: 4, 18: 1 };
function playerAppearanceInfo(appearance) {
  const id = Number(appearance);
  return PLAYER_APPEARANCES.find(a => a.base === id) || PLAYER_APPEARANCES.find(a => a.base === PLAYER_APPEARANCE_DEFAULT);
}
function playerAppearanceBase() { return playerAppearanceInfo(P && P.appearance).base; }
function playerPreviewUrl(appearance) { return '/api/play/unit-image/' + playerAppearanceInfo(appearance).preview + '.png?v=857'; }
function playerAnimId() {
  const arm = P && P.equip && P.equip.arm;
  const off = arm ? (PLAYER_WEAPON_OFFSET[Number(arm.type)] == null ? 1 : PLAYER_WEAPON_OFFSET[Number(arm.type)]) : 0;
  return playerAppearanceBase() + off;
}
const FAMILY_LIB = __FAMILY_LIB__;
const CRAFT_RECIPES = __CRAFT_RECIPES__;
const MATERIAL_CATALOG = __MATERIAL_CATALOG__;
const MONSTER_DROPS = __MONSTER_DROPS__;
const MATERIAL_DROP_CHANCE = 0.5;
const CRAFT = { tier: 1, msg: '' };

const S = {
  mapId: 0, map: null, layers: null, block: null, W: 0, H: 0,
  tiles: {}, npcs: [], warps: [],
  player: null, dir: 0, moving: null, playerAnimId: null,
  anims: {},
  zoom: 1.1, zoomLevel: 1.1, dpr: 1, vw: 0, vh: 0,
  keys: {}, last: 0, ready: false, mapName: '', encCooldown: 0, dt: 16.7,
  path: [], camX: 0, camY: 0, walkPhase: 0, idlePhase: 0,
  buses: [], busRide: null, busWalk: {}, occluderFade: new Map()
};

function resize() {
  S.dpr = window.devicePixelRatio || 1;
  S.zoom = S.zoomLevel;
  cv.width = Math.round(innerWidth * S.dpr);
  cv.height = Math.round(innerHeight * S.dpr);
  S.vw = innerWidth / S.zoom;
  S.vh = innerHeight / S.zoom;
}
window.addEventListener('resize', resize);

// v8.55: world map and battle share one fixed 1.1x view (+10% over the old 1x lock).
// Older saved sa_zoom values are ignored and overwritten; zoom UI/wheel stays locked.
const ZOOM_LEVELS = [1.1];
function setZoom(level) {
  S.zoomLevel = ZOOM_LEVELS[0];
  resize();
  const label = document.getElementById('zoomLabel');
  if (label) label.textContent = '1.1×';
  try { localStorage.setItem('sa_zoom', '1.1'); } catch (e) {}
}
function zoomStep(direction) {
  setZoom(ZOOM_LEVELS[0]);
}
resize();

// ===== v8.44: ENB-style screen-space post-processing (does not modify any sprite) =====
// bloom (bright-pass halo) + colour grade + soft highlight shoulder + vignette.
const ENB = { enabled: true, tried: false, ready: false, gl: null, canvas: null, prog: null, tex: null, vao: null, uRes: null, uTint: null, uExposure: null, uSat: null, uWarm: null, uNight: null, timeOverride: null };
try { if (localStorage.getItem('sa_enb') === '0') ENB.enabled = false; } catch (e) {}
// Optional time-of-day preview for QA: ?tod=18.5, or localStorage sa_tod.
try { const tv = localStorage.getItem('sa_tod'); if (tv != null && isFinite(parseFloat(tv))) ENB.timeOverride = parseFloat(tv); } catch (e) {}
try { if (typeof location !== 'undefined') { const m = /[?&]tod=([0-9.]+)/.exec(location.search); if (m) ENB.timeOverride = parseFloat(m[1]); } } catch (e) {}

const ENB_VS = `#version 300 es
in vec2 aPos;
out vec2 vUv;
void main() {
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}`;
const ENB_FS = `#version 300 es
precision highp float;
uniform sampler2D uTex;
uniform vec2 uRes;
uniform vec3 uTint;
uniform float uExposure;
uniform float uSat;
uniform float uWarm;
uniform float uNight;
in vec2 vUv;
out vec4 outColor;
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
void main() {
  vec2 uv = vUv;
  vec3 c = texture(uTex, uv).rgb;
  vec2 px = 1.0 / uRes;
  vec3 b = vec3(0.0);
  float wsum = 0.0;
  for (int i = 0; i < 8; i++) {
    float a = float(i) * 0.785398163;
    vec2 d = vec2(cos(a), sin(a));
    vec3 s1 = texture(uTex, uv + d * 7.0 * px).rgb;
    vec3 s2 = texture(uTex, uv + d * 18.0 * px).rgb;
    float l1 = max(max(s1.r, s1.g), s1.b);
    float l2 = max(max(s2.r, s2.g), s2.b);
    b += s1 * smoothstep(0.68, 1.0, l1) * 0.5;
    b += s2 * smoothstep(0.68, 1.0, l2) * 0.3;
    wsum += 1.0;
  }
  b /= wsum;
  float lum = luma(c);
  c = mix(vec3(lum), c, uSat);
  c = (c - 0.5) * 1.025 + 0.5;
  c += vec3(0.012, 0.006, -0.002) * smoothstep(0.50, 1.0, lum);
  c += vec3(-0.004, 0.000, 0.008) * (1.0 - smoothstep(0.0, 0.55, lum));
  c *= uTint;
  c += vec3(-0.020, 0.000, 0.038) * uNight * (1.0 - smoothstep(0.0, 0.55, lum));
  c += vec3(0.030, 0.014, -0.012) * uWarm * smoothstep(0.35, 0.9, lum);
  c *= uExposure;
  c += b * (0.20 + 0.035 * uNight);
  c = c / (1.0 + max(c - 0.90, 0.0) * 0.8);
  vec2 q = uv - 0.5;
  q.x *= uRes.x / uRes.y;
  float vig = 1.0 - smoothstep(0.35, 0.85, length(q));
  c *= mix(0.88, 1.0, vig);
  outColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}`;

// v8.44: continuous day/night colour-temperature curve.
// Each stop: hour, tint RGB (multiplicative), exposure, saturation, warm highlight, night cool-shadow, night factor.
const ENB_TOD_KEYS = [
  { h: 0.0,  tint: [0.80, 0.87, 1.10], exp: 0.96, sat: 0.95, warm: 0.00, night: 1.00 },
  { h: 4.6,  tint: [0.80, 0.87, 1.10], exp: 0.96, sat: 0.95, warm: 0.00, night: 0.98 },
  { h: 5.7,  tint: [1.035, 0.995, 0.94], exp: 1.02, sat: 1.04, warm: 0.55, night: 0.20 },
  { h: 7.3,  tint: [1.015, 1.005, 0.985], exp: 1.00, sat: 1.07, warm: 0.15, night: 0.00 },
  { h: 12.0, tint: [1.005, 1.008, 1.00], exp: 1.00, sat: 1.07, warm: 0.00, night: 0.00 },
  { h: 16.5, tint: [1.015, 1.005, 0.985], exp: 1.00, sat: 1.07, warm: 0.10, night: 0.00 },
  { h: 18.0, tint: [1.055, 1.005, 0.90], exp: 1.00, sat: 1.08, warm: 0.65, night: 0.05 },
  { h: 19.3, tint: [1.015, 0.935, 0.90], exp: 0.99, sat: 1.05, warm: 0.30, night: 0.35 },
  { h: 20.5, tint: [0.84, 0.875, 1.06], exp: 0.96, sat: 0.98, warm: 0.00, night: 0.90 },
  { h: 24.0, tint: [0.80, 0.87, 1.10], exp: 0.96, sat: 0.95, warm: 0.00, night: 1.00 }
];
function enbTimeGrade(hours) {
  let h = ((hours % 24) + 24) % 24;
  let a = ENB_TOD_KEYS[0], b = ENB_TOD_KEYS[ENB_TOD_KEYS.length - 1];
  for (let i = 0; i < ENB_TOD_KEYS.length - 1; i++) {
    if (h >= ENB_TOD_KEYS[i].h && h <= ENB_TOD_KEYS[i + 1].h) { a = ENB_TOD_KEYS[i]; b = ENB_TOD_KEYS[i + 1]; break; }
  }
  let t = (h - a.h) / Math.max(1e-6, b.h - a.h);
  t = Math.max(0, Math.min(1, t)); t = t * t * (3 - 2 * t);
  const lerp = (x, y) => x + (y - x) * t;
  return {
    tint: [lerp(a.tint[0], b.tint[0]), lerp(a.tint[1], b.tint[1]), lerp(a.tint[2], b.tint[2])],
    exp: lerp(a.exp, b.exp), sat: lerp(a.sat, b.sat), warm: lerp(a.warm, b.warm), night: lerp(a.night, b.night)
  };
}

function enbInit() {
  if (ENB.tried) return ENB.ready;
  ENB.tried = true;
  try {
    const gc = document.createElement('canvas');
    const gl = gc.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, preserveDrawingBuffer: false });
    if (!gl || typeof gl.createShader !== 'function') return false;
    const mk = (typ, src) => {
      const sh = gl.createShader(typ);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh) || 'shader compile failed');
      return sh;
    };
    const vs = mk(gl.VERTEX_SHADER, ENB_VS);
    const fs = mk(gl.FRAGMENT_SHADER, ENB_FS);
    const prog = gl.createProgram();
    gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog) || 'program link failed');
    gl.useProgram(prog);
    gl.bindVertexArray(gl.createVertexArray());
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'aPos');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.uniform1i(gl.getUniformLocation(prog, 'uTex'), 0);
    ENB.gl = gl; ENB.canvas = gc; ENB.prog = prog; ENB.tex = tex;
    ENB.uRes = gl.getUniformLocation(prog, 'uRes');
    ENB.uTint = gl.getUniformLocation(prog, 'uTint');
    ENB.uExposure = gl.getUniformLocation(prog, 'uExposure');
    ENB.uSat = gl.getUniformLocation(prog, 'uSat');
    ENB.uWarm = gl.getUniformLocation(prog, 'uWarm');
    ENB.uNight = gl.getUniformLocation(prog, 'uNight');
    ENB.ready = true;
  } catch (e) {
    if (window.console) console.warn('ENB disabled:', e && e.message ? e.message : e);
    ENB.ready = false;
  }
  return ENB.ready;
}
function applyENB() {
  if (!ENB.enabled) return;
  if (!enbInit()) return;
  const gl = ENB.gl, gc = ENB.canvas;
  if (gc.width !== cv.width || gc.height !== cv.height) {
    gc.width = cv.width; gc.height = cv.height;
  }
  gl.viewport(0, 0, gc.width, gc.height);
  gl.useProgram(ENB.prog);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, ENB.tex);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
  gl.uniform2f(ENB.uRes, gc.width, gc.height);
  const dh = new Date();
  const grade = enbTimeGrade(ENB.timeOverride != null ? ENB.timeOverride : (dh.getHours() + dh.getMinutes() / 60));
  gl.uniform3f(ENB.uTint, grade.tint[0], grade.tint[1], grade.tint[2]);
  gl.uniform1f(ENB.uExposure, grade.exp);
  gl.uniform1f(ENB.uSat, grade.sat);
  gl.uniform1f(ENB.uWarm, grade.warm);
  gl.uniform1f(ENB.uNight, grade.night);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalCompositeOperation = 'source-over';
  ctx.globalAlpha = 1;
  ctx.drawImage(gc, 0, 0);
  ctx.restore();
}
function toggleENB() {
  ENB.enabled = !ENB.enabled;
  try { localStorage.setItem('sa_enb', ENB.enabled ? '1' : '0'); } catch (e) {}
  const b = document.getElementById('enbBtn');
  if (b) b.textContent = ENB.enabled ? '光影：开' : '光影：关';
  if (ENB.enabled) enbInit();
}
try { const eb = document.getElementById('enbBtn'); if (eb) eb.textContent = ENB.enabled ? '光影：开' : '光影：关'; } catch (e) {}

function fail(msg) {
  document.getElementById('loadTxt').textContent = msg;
  document.getElementById('hudState').textContent = msg;
}
function progress(done, total, label) {
  document.getElementById('fill').style.width = (100 * done / Math.max(1, total)) + '%';
  document.getElementById('loadTxt').textContent = label + ' ' + done + '/' + total;
}
async function getJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ' ' + r.status);
  return r.json();
}
function loadImage(url) {
  return new Promise(resolve => {
    const im = new Image();
    im.onload = () => resolve(im);
    im.onerror = () => resolve(null);
    im.src = url;
  });
}
async function pool(items, limit, fn, onDone) {
  let i = 0, done = 0;
  const workers = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (i < items.length) {
      const k = i++;
      await fn(items[k]);
      done++;
      if (onDone && done % 20 === 0) onDone(done, items.length);
    }
  });
  await Promise.all(workers);
  if (onDone) onDone(items.length, items.length);
}

async function loadMap(id, spawn) {
  S.ready = false;
  document.getElementById('loading').style.display = 'grid';
  document.getElementById('loadTxt').textContent = '读取地图 ' + id;
  document.getElementById('fill').style.width = '0%';

  const info = await getJSON('/api/play/map/' + id);
  const buf = await fetch('/api/play/map/' + id + '/layers.bin').then(r => r.arrayBuffer());
  const dv = new DataView(buf);
  const magic = String.fromCharCode(dv.getUint8(0), dv.getUint8(1), dv.getUint8(2), dv.getUint8(3));
  if (magic !== 'SAML') throw new Error('bad layer file');
  const w = dv.getUint16(4, true), h = dv.getUint16(6, true);
  const n = dv.getUint8(8);
  const cells = w * h;
  const layers = [];
  for (let l = 0; l < n; l++) {
    layers.push(new Uint16Array(buf, 12 + l * cells * 2, cells));
  }
  S.mapId = id; S.W = w; S.H = h; S.layers = layers;
  S.map = info; S.npcs = info.npcs || []; S.warps = info.warps || [];
  S.block = info.block || null; S.pendingWarp = null;
  S.buses = info.buses || []; S.busRide = null; S.busWalk = {};
  S.occluderFade = new Map();
  S.mapName = info.name || ('地图 ' + id);
  document.getElementById('hudMap').textContent = S.mapName;
  document.getElementById('encTest').hidden = !info.has_encounters;
  S.encCooldown = 0;

  const start0 = spawn || info.spawn;
  S.tiles = {}; S.tileMeta = info.tiles; S.loading = new Map();
  const near = new Set();
  for (let s = Math.max(0, start0.s - 14); s <= Math.min(h - 1, start0.s + 14); s++) {
    for (let e = Math.max(0, start0.e - 14); e <= Math.min(w - 1, start0.e + 14); e++) {
      const i = s * w + e;
      const g = layers[0][i], o = layers[1][i];
      if (g) near.add(String(g));
      if (o) near.add(String(o));
    }
  }
  const nearIds = Array.from(near);
  await pool(nearIds, 24, tid => ensureTile(tid), (d, t) => progress(d, t, '图块'));

  // v8.68: the original server moves each mammoth between the two ends of its
  // route.  In this single-player world keep a parked bus at both terminal
  // cells: the original forward NPC plus a return-stop copy at the end point.
  for (const route of S.buses) {
    const parked = S.npcs.find(n => n.e === route.npcE && n.s === route.npcS && Number(n.graphic) === 100355);
    if (parked) { parked.busRoute = route.id; parked.busDir = 'forward'; parked.busKey = route.id + ':forward'; parked.dir = route.dir; }
    const end = route.points[route.points.length - 1];
    if (end && !S.npcs.some(n => n.e === end.e && n.s === end.s)) {
      S.npcs.push({e:end.e, s:end.s, graphic:100355, name:'长毛象公交', kind:'bus', dir:route.reverseDir,
        warp:false, portal:false, busRoute:route.id, busDir:'reverse', busKey:route.id + ':reverse', virtual:true});
    }
  }
  S.npcs = S.npcs.map(x => Object.assign({}, x, { sprite: null }));
  await pool(S.npcs.filter(x => x.graphic), 12, async x => {
    try {
      const facing = (Number.isInteger(Number(x.dir)) && Number(x.dir) >= 0 && Number(x.dir) <= 7) ? Number(x.dir) : 0;
      const g = await getJSON('/api/play/graphic/' + x.graphic + '?dir=' + facing + '&v=876');
      // v8.76: every original NPC/static map sprite now has a world Soft Focus
      // frame (no alpha erosion, so tile edges stay intact).
      const npcStyled = g.unitStyle === 'soft-focus';
      const im = await loadImage(npcStyled ? ('/api/play/unit-image/' + g.image + '.png?v=876') : ('/api/play/image/' + g.image + '.png'));
      if (im) x.sprite = { im, ox: g.ox, oy: g.oy, w:Number(g.w) || im.width, h:Number(g.h) || im.height, soft4x:npcStyled };
    } catch (e) { /* missing static graphic */ }
  }, (d, t) => progress(d, t, 'NPC'));

  const start = spawn || info.spawn;
  S.player = {
    e: start.e, s: start.s, dir: start.dir || 0, t: 0,
    from: null, to: null, px: 0, py: 0, moving: null
  };
  S.dir = S.player.dir;
  S.path = [];
  placePlayer();
  await ensureAnim(S.dir);
  S.ready = true;
  preloadPlayerAnims();
  AU.bgm(bgmForMap(S.mapId));
  mmImg = null; mmKey = '';
  if (document.getElementById('minimap') && document.getElementById('minimap').classList.contains('on')) { updateMinimap(); }
  document.getElementById('loading').style.display = 'none';
  document.getElementById('hudPos').textContent = S.player.e + ',' + S.player.s;
  updateHudState();
  S.last = performance.now();
  // Persist the mapped position immediately: this also freezes a newly rolled
  // starter pet on a first-ever launch instead of waiting for the first battle.
  scheduleAutoSave(250);
}

/* ---------------- v8.68 mammoth bus: original routes/fares, visible ride ---------------- */
const MAMMOTH_ANIM = 100355;
// Original npc_bus.c: NPC_BUS_LOOPTIME=200, NPC_Bus_walk advances one map
// grid step per loop.  Route waypoints are sparse checkpoints, so timing must
// be proportional to walked distance, not a fixed delay per waypoint.
const MAMMOTH_RIDE_STEP_MS = 200;
// v8.79: the player is a formation follower, not drawn on top of the mammoth.
// Trail by 1.5 map-grid steps (300ms at the original 200ms/step cadence).
const MAMMOTH_FOLLOWER_LAG_MS = 300;

function mammothRouteForNpc(npc) {
  if (!npc || npc.kind !== 'bus' || !npc.busRoute) return null;
  const route = (S.buses || []).find(r => r.id === npc.busRoute);
  return route ? {route, reversed: npc.busDir === 'reverse'} : null;
}
function mammothDialogData(npc) {
  const hit = mammothRouteForNpc(npc);
  if (!hit) return null;
  const r = hit.route, reversed = hit.reversed;
  return {
    name: '长毛象公交', kind: 'bus', graphic: MAMMOTH_ANIM,
    text: (r.msgGettingOn || '叭～（在途中乘车非常的危险请小心）') + '\n' +
      (reversed ? '返程：' : '去程：') + r.name + '｜票价 ' + r.fare + ' G\n' +
      '本作按需发车，购票后沿原版路线驶向终点。',
    bus: Object.assign({}, r, {reverse: reversed})
  };
}
async function ensureMammothWalk(dir) {
  const old = S.busWalk[dir];
  if (old && old.frames) return old;
  if (old && old.then) return old;
  const job = (async () => {
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        const meta = await getJSON('/api/play/anim/' + MAMMOTH_ANIM + '/' + dir + '/4.json');
        const frames = [];
        for (const f of (meta.frames || [])) {
          const im = await loadImage(unitFrameSrc(f, '/api/play/image/' + f.image + '.png'));
          if (im) frames.push({im, ox:f.ox, oy:f.oy, w:Number(f.w) || im.width, h:Number(f.h) || im.height, soft4x:f.unitStyle === 'soft-focus'});
        }
        if (frames.length) return {frames, ms:Math.max(40, Number(meta.time) / Math.max(1, frames.length))};
      } catch (e) { /* transient request failure: retry below */ }
      if (attempt < 2) await new Promise(r => setTimeout(r, 80));
    }
    return {frames:[], ms:166};
  })();
  S.busWalk[dir] = job;
  const out = await job;
  if (out.frames.length) S.busWalk[dir] = out;
  else if (S.busWalk[dir] === job) delete S.busWalk[dir];
  return out;
}
function mammothRidePosition(ride, now) {
  if (!ride.cum || !ride.cum.length) {
    ride.cum = [0];
    for (let i = 1; i < ride.points.length; i++) {
      const a = ride.points[i - 1], b = ride.points[i];
      ride.cum.push(ride.cum[i - 1] + Math.max(Math.abs(b.e - a.e), Math.abs(b.s - a.s)));
    }
  }
  const cum = ride.cum, total = Math.max(1, cum[cum.length - 1]);
  const u = Math.max(0, Math.min(total, (now - ride.started) / ride.stepMs));
  let i = 0;
  while (i < cum.length - 2 && u > cum[i + 1]) i++;
  const dist = Math.max(1, cum[i + 1] - cum[i]);
  const t = Math.max(0, Math.min(1, (u - cum[i]) / dist));
  const a = ride.points[i], b = ride.points[Math.min(ride.points.length - 1, i + 1)] || a;
  const e = a.e + (b.e - a.e) * t, s = a.s + (b.s - a.s) * t;
  const mdir = dirForDelta(Math.sign(b.e - a.e), Math.sign(b.s - a.s));
  return {e, s, fx:(e + s) * HALF_W, fy:(s - e) * HALF_H, u, total, dir:Number.isInteger(mdir) ? mdir : null};
}
function boardMammothBus(bus) {
  if (!bus || S.busRide || B.active) return;
  const route = (S.buses || []).find(r => r.id === bus.id);
  const body = document.getElementById('dlgBody');
  if (!route) return;
  if ((P.gold || 0) < route.fare) {
    if (body) body.textContent = route.msgStone || '叭叭～～（钱不够）';
    return;
  }
  const denied = (P.inventory || []).some(it => it && it.count > 0 && (route.deniedItems || []).indexOf(Number(it.id)) >= 0);
  if (denied) {
    if (body) body.textContent = route.msgDeniedItem || '叭叭叭叭叭！（请不要拿那个道具上车）';
    return;
  }
  P.gold -= route.fare;
  updateHudState();
  saveGame(true);
  closeDialog();
  const reversed = bus.reverse === true;
  // v8.80: dense real walkable cells (one cell per original 200ms step).
  const dense = reversed ? route.walkReverse : route.walkForward;
  const points = (dense || (reversed ? route.points.slice().reverse() : route.points)).map(p => ({e:p.e, s:p.s}));
  const dir = reversed ? route.reverseDir : route.dir;
  const key = route.id + ':' + (reversed ? 'reverse' : 'forward');
  S.path = []; S.keys = {};
  S.player.moving = null; S.player.t = 0;
  S.walkPhase = 0;
  const started = performance.now();
  const ride = {routeId:route.id, reversed, points, key, dir, riderDir:dir, started, stepMs:MAMMOTH_RIDE_STEP_MS};
  S.busRide = ride;
  const pos = mammothRidePosition(ride, started);
  const follower = mammothRidePosition(ride, started - MAMMOTH_FOLLOWER_LAG_MS);
  // v8.75: face the first segment's movement vector immediately, like the
  // battle/world movement logic; later tick() turns at each waypoint.
  if (pos.dir != null) ride.dir = pos.dir;
  if (follower.dir != null) ride.riderDir = follower.dir; else if (pos.dir != null) ride.riderDir = pos.dir;
  S.player.dir = ride.riderDir; S.dir = ride.riderDir;
  ensureAnim(ride.riderDir);
  // Prefetch the real walking cycles for all eight headings so a turn at a
  // waypoint never flashes a fallback pose while its frames download.
  for (let d = 0; d < 8; d++) ensureMammothWalk(d);
  S.player.e = Math.round(follower.e); S.player.s = Math.round(follower.s);
  S.player.px = follower.fx; S.player.py = follower.fy;
  const state = document.getElementById('hudState');
  if (state) state.textContent = route.msgStart || '叭叭叭～～～（出发～～～啰）';
}
function finishMammothRide(ride) {
  if (!ride || S.busRide !== ride) return;
  const route = (S.buses || []).find(r => r.id === ride.routeId);
  // v8.80: stay on the same real map. The bus stops on its endpoint and the
  // player remains 1.5 cells behind on the walked path; no map reload.
  const follower = mammothRidePosition(ride, performance.now() - MAMMOTH_FOLLOWER_LAG_MS);
  const p = S.player;
  p.moving = null; p.t = 0;
  p.e = Math.round(follower.e); p.s = Math.round(follower.s);
  p.px = follower.fx; p.py = follower.fy;
  p.dir = ride.riderDir; S.dir = ride.riderDir;
  placePlayer();
  S.busRide = null; S.path = []; S.keys = {};
  S.pendingWarp = null;
  S.encCooldown = Math.max(S.encCooldown || 0, 2);
  if (!route) return;
  updateHudState();
  const state = document.getElementById('hudState');
  if (state) state.textContent = route.msgEnd || '叭（到～～～～达了）';
  scheduleAutoSave(350);
  setTimeout(() => { if (S.ready && !S.busRide) updateHudState(); }, 1800);
}

function ensureTile(tid) {
  if (S.tiles[tid]) return Promise.resolve(S.tiles[tid]);
  if (S.loading.has(tid)) return S.loading.get(tid);
  const m = S.tileMeta[tid];
  const p = loadImage('/api/play/tile/' + tid + '.png?v=877').then(im => {
    S.loading.delete(tid);
    if (im && m) S.tiles[tid] = {
      img: im, ox: m[0], oy: m[1], w: m[2], h: m[3], solid: m[4], hit: m[5],
      occE: m[6] || 1, occS: m[7] || 1, prio: m[8] || 0, soft4x: m[9] === 'soft-focus'
    };
    return S.tiles[tid];
  });
  S.loading.set(tid, p);
  return p;
}
function tileAnchor(e, s) {
  return { x: (e + s) * HALF_W, y: (s - e) * HALF_H };
}
function placePlayer() {
  const p = S.player;
  if (p.moving) {
    const a = tileAnchor(p.moving.from.e, p.moving.from.s);
    const b = tileAnchor(p.moving.to.e, p.moving.to.s);
    p.px = a.x + (b.x - a.x) * p.t;
    p.py = a.y + (b.y - a.y) * p.t;
  } else {
    const a = tileAnchor(p.e, p.s);
    p.px = a.x; p.py = a.y;
  }
}

const DIRS = {
  up:        { de: 1,  ds: -1, dir: 4 },
  upright:   { de: 1,  ds: 0,  dir: 5 },
  right:     { de: 1,  ds: 1,  dir: 6 },
  downright: { de: 0,  ds: 1,  dir: 7 },
  down:      { de: -1, ds: 1,  dir: 0 },
  downleft:  { de: -1, ds: 0,  dir: 1 },
  left:      { de: -1, ds: -1, dir: 2 },
  upleft:    { de: 0,  ds: -1, dir: 3 }
};
function keyDir() {
  const k = S.keys;
  const dx = (k['d'] || k['arrowright'] ? 1 : 0) - (k['a'] || k['arrowleft'] ? 1 : 0);
  const dy = (k['s'] || k['arrowdown'] ? 1 : 0) - (k['w'] || k['arrowup'] ? 1 : 0);
  if (!dx && !dy) return null;
  const t = (dy < 0 ? 'up' : dy > 0 ? 'down' : '') + (dx < 0 ? 'left' : dx > 0 ? 'right' : '');
  return DIRS[t] || null;
}
const BLOCKED_TILES = { 0: 1, 1: 1, 2: 1, 5: 1, 6: 1, 9: 1, 10: 1 };
const BLOCKED_PROPS = { 1: 1, 2: 1, 5: 1, 6: 1, 9: 1, 10: 1 };
function walkable(e, s) {
  if (e < 0 || s < 0 || e >= S.W || s >= S.H) return false;
  const i = s * S.W + e;
  if (S.block) {
    // v8.78: original readHitMap block grid (hit2 forced-walk bridges,
    // multi-cell object footprints, block-overrides already applied).
    if (S.block[i]) return false;
  } else {
    // Compatibility fallback for an older static map JSON.
    if (!(S.layers[2][i] & 0x8000)) return false;
    const tile = S.layers[0][i], obj = S.layers[1][i];
    if (BLOCKED_TILES[tile] || BLOCKED_PROPS[obj]) return false;
    for (const v of [tile, obj]) {
      if (v <= 99) continue;
      const m = S.tileMeta && S.tileMeta[v];
      if (!m || m[4]) return false;
    }
  }
  for (let n = 0; n < S.npcs.length; n++) {
    // Walk-through portals can be entered; clicking one walks onto its cell.
    if (S.npcs[n].e === e && S.npcs[n].s === s && !S.npcs[n].portal) return false;
  }
  return true;
}
function stepTo(de, ds, dir) {
  const p = S.player;
  const ne = p.e + de, ns = p.s + ds;
  if (!walkable(ne, ns)) return false;
  if (!S.anims[dir]) { ensureAnim(dir); return false; }
  p.dir = dir; S.dir = dir;
  p.moving = { from: { e: p.e, s: p.s }, to: { e: ne, s: ns } };
  p.t = 0;
  return true;
}
function startMove(d) { return stepTo(d.de, d.ds, d.dir); }

const DELTA_DIR = { '1,1': 6, '1,0': 5, '1,-1': 4, '0,-1': 3, '-1,-1': 2, '-1,0': 1, '-1,1': 0, '0,1': 7 };
function dirForDelta(de, ds) { return DELTA_DIR[de + ',' + ds]; }

function findPath(te, ts, fromE, fromS) {
  if (!walkable(te, ts)) return null;
  const startE = fromE == null ? S.player.e : fromE;
  const startS = fromS == null ? S.player.s : fromS;
  if (startE === te && startS === ts) return [];
  const key = (e, s) => e + ',' + s;
  const open = [[startE, startS, 0, 0]];
  const best = new Map([[key(startE, startS), 0]]);
  const parent = new Map();
  const NEI = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
  let iter = 0;
  while (open.length && iter++ < 6000) {
    open.sort((a, b) => a[3] - b[3]);
    const cur = open.shift();
    const e = cur[0], s = cur[1], g = cur[2];
    if (e === te && s === ts) {
      const path = [];
      let node = [e, s];
      while (node) {
        path.push({ e: node[0], s: node[1] });
        node = parent.get(key(node[0], node[1]));
      }
      path.reverse();
      return path.slice(1);
    }
    if (best.get(key(e, s)) < g) continue;
    for (const n of NEI) {
      const ne = e + n[0], ns = s + n[1];
      if (!walkable(ne, ns)) continue;
      if (n[0] && n[1] && (!walkable(e + n[0], s) || !walkable(e, s + n[1]))) continue;
      const ng = g + (n[0] && n[1] ? 1.4 : 1);
      const k = key(ne, ns);
      if (best.has(k) && best.get(k) <= ng) continue;
      best.set(k, ng);
      parent.set(k, [e, s]);
      open.push([ne, ns, ng, ng + Math.max(Math.abs(ne - te), Math.abs(ns - ts))]);
    }
  }
  return null;
}
function continuePath() {
  if (!S.path || !S.path.length) return;
  // Never start a second step while one is still interpolating: the cell
  // coordinates only advance on arrival, so stepping now would snap back.
  if (S.player.moving) return;
  const next = S.path[0];
  if (next.e === S.player.e && next.s === S.player.s) { S.path.shift(); return continuePath(); }
  const de = next.e - S.player.e, ds = next.s - S.player.s;
  const dir = dirForDelta(de, ds);
  if (dir === undefined) { S.path = []; return; }
  if (!stepTo(de, ds, dir)) {
    // Keep a click-path while its next facing is still loading; the tick retries.
    if (!S.anims[dir]) return;
    S.path = [];
    return;
  }
}
function checkWarp() {
  const p = S.player;
  const pending = S.pendingWarp;
  if (pending) {
    if (pending.mapId !== S.mapId) { S.pendingWarp = null; }
    else if (p.e === pending.e && p.s === pending.s) {
      S.pendingWarp = null;
      if (pending.portal) {
        const ww = S.warps.find(x => x.src_x === p.e && x.src_y === p.s);
        if (ww) {
          loadMap(ww.dst_map, { e: ww.dst_x, s: ww.dst_y, dir: p.dir }).catch(e => fail('传送失败：' + e.message));
          return true;
        }
      }
      // Scripted (non-walk-through) warp NPC: talk only after reaching it.
      enterNpcWarp(pending.npc);
      return true;
    }
  }
  const w = S.warps.find(x => x.src_x === p.e && x.src_y === p.s);
  if (w) {
    S.pendingWarp = null;
    loadMap(w.dst_map, { e: w.dst_x, s: w.dst_y, dir: p.dir }).catch(e => fail('传送失败：' + e.message));
    return true;
  }
  return false;
}


/* HD-2D sprite overrides (front idle frame). key = anim:dir:action */
const HD_OVERRIDES = {};
const USE_HD_OVERRIDES = false;
async function applyHdOverride(anim, dir, action, frames) {
  if (!USE_HD_OVERRIDES) return 0;
  if (!frames || !frames.length) return 0;
  let n = 0;
  for (let i = 0; i < frames.length; i++) {
    const ov = HD_OVERRIDES[anim + ':' + dir + ':' + action + ':' + i];
    if (!ov) continue;
    try {
      const im = await loadImage(ov.src);
      if (im) { frames[i] = { im: im, ox: ov.ox, oy: ov.oy }; n++; }
    } catch (e) {}
  }
  return n;
}

const PLAYER_ANIM_LOADS = new Map();

async function loadPlayerAnimSet(animId, dir) {
  const set = { walk: [], idle: null, idleFrames: [], idleMs: 250 };
  try {
    for (const action of [4, 3]) {
      const data = await loadFrames(animId, dir, action);
      if (!data) throw new Error('animation missing: ' + animId + '/' + dir + '/' + action);
      const meta = data.meta;
      const frames = [];
      for (let i = 0; i < data.list.length; i++) {
        const f = data.list[i];
        const fr = await loadUnitFrame(f, '/api/play/image/' + f.image + '.png');
        if (fr) frames.push(fr);
      }
      if (action === 4) { await applyHdOverride(animId, dir, 4, frames); set.walk = frames; set.frameMs = Math.max(40, meta.time / Math.max(1, frames.length)); }
      else if (frames.length) {
        const hdn = await applyHdOverride(animId, dir, 3, frames);
        if (hdn > 0 && hdn < frames.length) frames.length = 1;
        set.idle = frames[0];
        set.idleFrames = frames;
        set.idleMs = Math.max(50, 1000 / Math.max(2, (frames.length - 1) * 2));
      }
    }
  } catch (e) { /* keep any partial frames */ }
  return (set.walk.length || set.idle) ? set : null;
}

async function ensureAnim(dir) {
  const animId = playerAnimId();
  if (S.playerAnimId !== animId) { S.playerAnimId = animId; S.anims = {}; }
  if (S.anims[dir]) return S.anims[dir];
  const key = animId + ':' + dir;
  let pending = PLAYER_ANIM_LOADS.get(key);
  if (!pending) {
    pending = loadPlayerAnimSet(animId, dir).catch(() => null).finally(() => {
      if (PLAYER_ANIM_LOADS.get(key) === pending) PLAYER_ANIM_LOADS.delete(key);
    });
    PLAYER_ANIM_LOADS.set(key, pending);
  }
  const set = await pending;
  // Drop a slow response for a previous weapon if the player swapped again.
  if (S.playerAnimId === animId && set) S.anims[dir] = set;
  return S.anims[dir] || null;
}

function preloadPlayerAnims() {
  // Warm all eight facings after the starting facing is ready. The shared
  // in-flight map keeps repeated steps and map changes from re-fetching a set.
  for (let d = 0; d < 8; d++) ensureAnim(d).catch(() => {});
}

// Original client rule (map.cpp checkPrioPartsVsChar, mirrored from OpenSA):
// returns true when an upright map part should be painted in front of this actor.
function partCoversChar(part, actor) {
  // Walkable flat decorations with sort type 3 never cover characters.
  if (part.hit !== 0 && part.prio === 3) return false;
  const behind = actor.e > part.e && actor.s < part.s;
  if (part.prio === 1) return behind;
  if (behind) return true;
  // Multi-tile objects: use the footprint edge on the actor's side of the anchor.
  if (actor.fx > part.sx) return part.sy - (part.ax - 1) * HALF_H > actor.fy;
  if (actor.fx < part.sx) return part.sy - (part.ay - 1) * HALF_H > actor.fy;
  return part.sy > actor.fy;
}

// v8.94: fade upright parts that currently paint in front of the player.
// State is keyed by the part's anchor cell and eased toward its target, so the
// character remains visible without the scene popping instantly.
function occluderFadeAlpha(part) {
  return occluderFadeStep(S.occluderFade, part.e + ',' + part.s, part.occludesPlayer);
}

function occluderFadeStep(fadeMap, key, occluding) {
  let state = fadeMap.get(key);
  if (!state) {
    state = { alpha: 1 };
    fadeMap.set(key, state);
  }
  const target = occluding ? OCCLUDER_FADE_ALPHA : 1;
  const step = Math.max(0, S.dt || 0) / OCCLUDER_FADE_MS;
  const delta = target - state.alpha;
  if (Math.abs(delta) <= step) state.alpha = target;
  else state.alpha += Math.sign(delta) * step;
  return state.alpha;
}

// Cache an alpha silhouette for each sprite/tile at its rendered logical size.
// A draw-time canvas read is done once per image; the bit mask then lets the
// renderer test real pixel overlap instead of treating the whole tile as solid.
const OCCLUDER_MASK_CACHE = new Map();
let occluderMaskCanvas = null;
function imageAlphaMask(img, w, h, crop) {
  if (!img || !w || !h) return null;
  const iw = Math.round(w), ih = Math.round(h);
  const hasCrop = !!(crop && crop.sw != null && crop.sh != null
    && Number(crop.sw) > 0 && Number(crop.sh) > 0);
  const csx = hasCrop ? (Number(crop.sx) || 0) : 0;
  const csy = hasCrop ? (Number(crop.sy) || 0) : 0;
  const csw = hasCrop ? Number(crop.sw) : 0;
  const csh = hasCrop ? Number(crop.sh) : 0;
  const src = img.currentSrc || img.src || img._src || 'image';
  const key = src + '|' + iw + 'x' + ih
    + (hasCrop ? ('|' + csx + ',' + csy + ',' + csw + ',' + csh) : '');
  if (OCCLUDER_MASK_CACHE.has(key)) return OCCLUDER_MASK_CACHE.get(key);
  let result = null;
  try {
    if (!occluderMaskCanvas) occluderMaskCanvas = document.createElement('canvas');
    const canvas = occluderMaskCanvas;
    canvas.width = iw; canvas.height = ih;
    const c = canvas.getContext('2d', { willReadFrequently: true });
    if (c && typeof c.getImageData === 'function') {
      c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high';
      if (hasCrop) c.drawImage(img, csx, csy, csw, csh, 0, 0, iw, ih);
      else c.drawImage(img, 0, 0, iw, ih);
      const data = c.getImageData(0, 0, iw, ih).data;
      const mask = new Uint8Array(iw * ih);
      let left = iw, top = ih, right = -1, bottom = -1, count = 0;
      for (let y = 0; y < ih; y++) {
        const row = y * iw;
        for (let x = 0; x < iw; x++) {
          if (data[(row + x) * 4 + 3] > OCCLUDER_ALPHA_CUTOFF) {
            mask[row + x] = 1;
            count++;
            if (x < left) left = x;
            if (x > right) right = x;
            if (y < top) top = y;
            if (y > bottom) bottom = y;
          }
        }
      }
      if (!count) left = top = right = bottom = 0;
      result = { mask, width: iw, height: ih, left: left, top: top,
        right: right + 1, bottom: bottom + 1, count: count };
    }
  } catch (e) { result = null; }
  OCCLUDER_MASK_CACHE.set(key, result);
  if (OCCLUDER_MASK_CACHE.size > 900) {
    const oldest = OCCLUDER_MASK_CACHE.keys().next().value;
    OCCLUDER_MASK_CACHE.delete(oldest);
  }
  return result;
}

function opaqueMasksOverlap(a, ax, ay, b, bx, by) {
  if (!a || !b || !a.count || !b.count) return false;
  const left = Math.max(ax + a.left, bx + b.left);
  const top = Math.max(ay + a.top, by + b.top);
  const right = Math.min(ax + a.right, bx + b.right);
  const bottom = Math.min(ay + a.bottom, by + b.bottom);
  if (right <= left || bottom <= top) return false;
  let hits = 0;
  for (let y = top; y < bottom; y++) {
    const ai = (y - ay) * a.width - ax;
    const bi = (y - by) * b.width - bx;
    for (let x = left; x < right; x++) {
      if (a.mask[ai + x] && b.mask[bi + x]) {
        if (++hits >= OCCLUDER_MIN_PIXELS) return true;
      }
    }
  }
  return false;
}

function partOverlapsPlayer(part, actor, actorMask) {
  if (!actor) return false;
  const ax = Math.round(actor.x), ay = Math.round(actor.y);
  const aw = Math.round(actor.w), ah = Math.round(actor.h);
  const px = Math.round(part.x), py = Math.round(part.y);
  const pw = Math.round(part.w), ph = Math.round(part.h);
  if (ax >= px + pw || ax + aw <= px || ay >= py + ph || ay + ah <= py) return false;
  const partMask = imageAlphaMask(part.img, pw, ph);
  if (!actorMask || !partMask) return true;
  return opaqueMasksOverlap(actorMask, ax, ay, partMask, px, py);
}

// Styled unit frames are 2x pixel density but keep original logical offsets
// and display size.  Every unit-frame draw goes through these two helpers so
// xBRZ2x/Soft Focus assets do not become twice as large on screen.
function unitFrameW(fr) { return (fr && fr.w) || (fr && fr.im && fr.im.width) || 0; }
function unitFrameH(fr) { return (fr && fr.h) || (fr && fr.im && fr.im.height) || 0; }
function unitFrameSrc(f, fallback) {
  return f.unitStyle === 'soft-focus' ? ('/api/play/unit-image/' + f.image + '.png?v=856') : fallback;
}
const ANIM_ATLAS_BASE = '/api/play/anim-atlas/';
let animAtlasIndexPromise = null;
const ANIM_ATLAS_CACHE = new Map();
function loadAnimAtlasIndex() {
  if (!animAtlasIndexPromise) {
    animAtlasIndexPromise = fetch(ANIM_ATLAS_BASE + 'index.json')
      .then(r => r.ok ? r.json() : null)
      .then(idx => (idx && Array.isArray(idx.anim_ids)) ? idx.anim_ids.map(Number) : [])
      .catch(() => []);
  }
  return animAtlasIndexPromise;
}
async function fetchAnimBundle(anim) {
  const ids = await loadAnimAtlasIndex();
  if (!ids.includes(Number(anim))) return null;
  try {
    const r = await fetch(ANIM_ATLAS_BASE + anim + '/index.json');
    if (!r.ok) return null;
    const manifest = await r.json();
    if (!manifest || manifest.format !== 'sazhanqi-anim-atlas-v1'
        || !Array.isArray(manifest.pages) || !manifest.animations) return null;
    return { manifest: manifest, pages: manifest.pages.map(() => null),
      pagePromises: manifest.pages.map(() => null) };
  } catch (e) { return null; }
}
function loadAnimBundle(anim) {
  const key = String(anim);
  if (!ANIM_ATLAS_CACHE.has(key)) ANIM_ATLAS_CACHE.set(key, fetchAnimBundle(anim));
  return ANIM_ATLAS_CACHE.get(key);
}
function atlasFrameRef(bundle, f) {
  const ref = Object.assign({}, f);
  ref._atlas = bundle;
  ref._atlasPage = Number(f.page) || 0;
  return ref;
}
function loadAtlasPage(bundle, pageIndex) {
  if (bundle.pages[pageIndex]) return Promise.resolve(bundle.pages[pageIndex]);
  if (!bundle.pagePromises[pageIndex]) {
    const page = bundle.manifest.pages[pageIndex];
    if (!page) return Promise.resolve(null);
    const url = ANIM_ATLAS_BASE + bundle.manifest.anim + '/' + page.file;
    bundle.pagePromises[pageIndex] = loadImage(url).then(async im => {
      if (!im) return null;
      if (im.decode) { try { await im.decode(); } catch (e) {} }
      bundle.pages[pageIndex] = im;
      return im;
    });
  }
  return bundle.pagePromises[pageIndex];
}
function unitFrameRecord(f, im, atlas) {
  const rec = { im: im, ox: f.ox, oy: f.oy,
    w: Number(f.w) || im.width, h: Number(f.h) || im.height,
    soft4x: f.unitStyle === 'soft-focus' };
  if (atlas) { rec.sx = f.sx; rec.sy = f.sy; rec.sw = f.sw; rec.sh = f.sh; }
  return rec;
}
async function loadUnitFrame(f, fallback) {
  let im = null;
  const hasBundle = !!(f && f._atlas);
  if (hasBundle) im = await loadAtlasPage(f._atlas, f._atlasPage | 0);
  const fromAtlas = hasBundle && !!im && im === f._atlas.pages[f._atlasPage | 0];
  if (!im) im = await loadImage(unitFrameSrc(f, fallback));
  if (!im) return null;
  if (!fromAtlas && im.decode) { try { await im.decode(); } catch (e) {} }
  return unitFrameRecord(f, im, fromAtlas);
}
function blitUnitFrame(fr, dx, dy, scale) {
  const sc = scale == null ? 1 : scale;
  const w = Math.round(unitFrameW(fr) * sc), h = Math.round(unitFrameH(fr) * sc);
  const cropped = !!(fr && fr.im && fr.sw != null && fr.sh != null
    && fr.sx != null && fr.sy != null);
  const draw = () => {
    if (cropped) blit(fr.im, fr.sx, fr.sy, fr.sw, fr.sh, dx, dy, w, h);
    else blit(fr.im, dx, dy, w, h);
  };
  if (!fr.soft4x) { draw(); return; }
  // Downsample the 2x source with bilinear/high-quality filtering so Soft
  // Focus edges survive instead of nearest-neighbour dropping pixels.
  const prevSmooth = ctx.imageSmoothingEnabled, prevQuality = ctx.imageSmoothingQuality;
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
  draw();
  ctx.imageSmoothingEnabled = prevSmooth; ctx.imageSmoothingQuality = prevQuality;
}

function draw() {
  if (!S.ready) return;
  const p = S.player;
  const camX = p.px - S.vw / 2;
  const camY = p.py - S.vh / 2;
  S.camX = camX; S.camY = camY;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = '#0c0b08';
  ctx.fillRect(0, 0, cv.width, cv.height);
  const sc = S.zoom * S.dpr;
  ctx.setTransform(sc, 0, 0, sc, 0, 0);
  ctx.globalAlpha = 1;
  ctx.imageSmoothingEnabled = false;

  const grounds = [];   // DAT ground layer: always underneath everything
  const decals = [];    // walkable flat object-layer tiles: under all actors
  const parts = [];     // upright map objects: interleaved with actors
  const actors = [];    // NPCs and the player: sorted by logical foot anchor
  let playerActor = null;
  const e0 = Math.max(0, Math.floor(p.e) - 26), e1 = Math.min(S.W - 1, Math.floor(p.e) + 26);
  const s0 = Math.max(0, Math.floor(p.s) - 26), s1 = Math.min(S.H - 1, Math.floor(p.s) + 26);
  for (let s = s0; s <= s1; s++) {
    for (let e = e0; e <= e1; e++) {
      const i = s * S.W + e;
      const depth = s - e;
      const rawX = (e + s) * HALF_W;
      const rawY = (s - e) * HALF_H;
      const g = S.layers[0][i];
      if (g > 99) {
        ensureTile(String(g));
        const t = S.tiles[g];
        if (t) {
          const x = rawX - camX + t.ox;
          const y = rawY - camY + t.oy;
          if (x < S.vw && y < S.vh && x + t.w > 0 && y + t.h > 0)
            grounds.push({ depth: depth, img: t.img, x: x, y: y, w: t.w, h: t.h });
        }
      }
      const o = S.layers[1][i];
      if (o > 99) {
        ensureTile(String(o));
        const t = S.tiles[o];
        if (t) {
          const x = rawX - camX + t.ox;
          const y = rawY - camY + t.oy;
          if (x < S.vw && y < S.vh && x + t.w > 0 && y + t.h > 0) {
            const part = {
              depth: depth, e: e, s: s, sx: rawX, sy: rawY,
              ax: Math.max(1, t.occE || 1), ay: Math.max(1, t.occS || 1),
              prio: t.prio || 0, hit: t.hit,
              img: t.img, x: x, y: y, w: t.w, h: t.h
            };
            if (t.hit !== 0 && (t.prio || 0) === 3) decals.push(part);
            else parts.push(part);
          }
        }
      }
    }
  }
  for (let i = 0; i < S.npcs.length; i++) {
    const n = S.npcs[i];
    if (S.busRide && n.busKey === S.busRide.key) continue; // this mammoth is on the road
    if (!n.sprite) continue;
    const fx = (n.e + n.s) * HALF_W, fy = (n.s - n.e) * HALF_H;
    const x = fx - camX + n.sprite.ox;
    // NPCs and signboards are static map units: draw at their exact foot
    // anchor, with no synthetic breathing/bobbing offset.
    const y = fy - camY + n.sprite.oy;
    const npcW = n.sprite.w || n.sprite.im.width, npcH = n.sprite.h || n.sprite.im.height;
    if (x < S.vw && y < S.vh && x + npcW > 0 && y + npcH > 0)
      actors.push({
        layer: 2, e: n.e, s: n.s, fx: fx, fy: fy, img: n.sprite.im,
        x: x, y: y, w: npcW, h: npcH, soft4x: !!n.sprite.soft4x
      });
  }
  if (S.busRide) {
    const ride = S.busRide;
    const pos = mammothRidePosition(ride, performance.now());
    const parked = S.npcs.find(n => n.busKey === ride.key);
    const wv = S.busWalk[ride.dir];
    let rideFrame = null;
    if (wv && wv.frames && wv.frames.length) {
      rideFrame = wv.frames[Math.floor(S.walkPhase / (wv.ms || 166)) % wv.frames.length];
    } else if (parked && parked.sprite) {
      const s = parked.sprite;
      rideFrame = {im:s.im, ox:s.ox, oy:s.oy, w:s.w || s.im.width, h:s.h || s.im.height, soft4x:!!s.soft4x};
    }
    if (rideFrame) {
      const fx = pos.fx, fy = pos.fy;
      actors.push({layer:2, e:pos.e, s:pos.s, fx:fx, fy:fy, img:rideFrame.im,
        x:fx - camX + rideFrame.ox, y:fy - camY + rideFrame.oy,
        w:unitFrameW(rideFrame), h:unitFrameH(rideFrame), soft4x:!!rideFrame.soft4x});
    }
  }
  const anim = S.anims[p.dir] || S.anims[0];
  if (anim && (anim.idle || anim.walk.length)) {
    let f = null;
    // v8.80: the bus follower is genuinely walking along the route too.
    if ((p.moving || S.busRide) && anim.walk.length) {
      const ms = anim.frameMs || 140;
      f = anim.walk[Math.floor(S.walkPhase / ms) % anim.walk.length];
    } else {
      const arr = (anim.idleFrames && anim.idleFrames.length) ? anim.idleFrames : (anim.walk.length ? anim.walk : [anim.idle]);
      const ms = anim.idleMs || 250;
      f = pingPong(arr, S.idlePhase * IDLE_FREQUENCY_SCALE / ms);
    }
    if (f) {
      const px2 = p.px - camX + f.ox, py2 = p.py - camY + f.oy;
      S.playerRect = { x: px2, y: py2, w: unitFrameW(f), h: unitFrameH(f) };
      let ge = p.e, gs = p.s;
      if (p.moving) {
        ge = p.moving.from.e + (p.moving.to.e - p.moving.from.e) * p.t;
        gs = p.moving.from.s + (p.moving.to.s - p.moving.from.s) * p.t;
      }
      playerActor = {
        layer: 3, e: ge, s: gs, fx: p.px, fy: p.py, img: f.im,
        x: px2, y: py2, w: unitFrameW(f), h: unitFrameH(f), soft4x: !!f.soft4x,
        sx: f.sx, sy: f.sy, sw: f.sw, sh: f.sh
      };
      actors.push(playerActor);
    }
  }

  grounds.sort((a, b) => a.depth - b.depth);
  decals.sort((a, b) => a.depth - b.depth);
  parts.sort((a, b) => a.depth - b.depth);
  // Actors are ordered by their logical foot anchor, never by sprite height.
  actors.sort((a, b) => (a.fy - b.fy) || (a.layer - b.layer));
  const playerIndex = playerActor ? actors.indexOf(playerActor) : -1;

  // Insert each upright part after the frontmost actor it should cover.
  // Parts covering none stay behind every actor.
  const attached = actors.map(() => []);
  const behindParts = [];
  for (let i = 0; i < parts.length; i++) {
    const part = parts[i];
    let front = -1;
    for (let j = 0; j < actors.length; j++) {
      if (partCoversChar(part, actors[j])) front = j;
    }
    if (front < 0) behindParts.push(part);
    else {
      attached[front].push(part);
      part.afterPlayer = playerIndex >= 0 && front >= playerIndex;
    }
  }

  // An object fades only when the final draw order puts it after the player
  // AND its opaque pixels actually overlap the character. Depth alone covers a
  // huge diamond behind a tree; masks keep the fade to the real silhouette.
  const playerMask = playerActor
    ? imageAlphaMask(playerActor.img, Math.round(playerActor.w), Math.round(playerActor.h), playerActor)
    : null;
  for (let i = 0; i < parts.length; i++) {
    const part = parts[i];
    part.occludesPlayer = !!(part.afterPlayer && partOverlapsPlayer(part, playerActor, playerMask));
    part.fadeAlpha = occluderFadeAlpha(part);
  }

  for (let i = 0; i < grounds.length; i++) {
    const d = grounds[i];
    blit(d.img, Math.round(d.x), Math.round(d.y));
  }
  for (let i = 0; i < decals.length; i++) {
    const d = decals[i];
    blit(d.img, Math.round(d.x), Math.round(d.y));
  }
  for (let i = 0; i < behindParts.length; i++) {
    const d = behindParts[i];
    ctx.globalAlpha = d.fadeAlpha;
    blit(d.img, Math.round(d.x), Math.round(d.y));
  }
  ctx.globalAlpha = 1;
  for (let i = 0; i < actors.length; i++) {
    const a = actors[i];
    ctx.globalAlpha = 1;
    const ax = Math.round(a.x), ay = Math.round(a.y);
    const aw = Math.round(a.w), ah = Math.round(a.h);
    const cropped = a.sw != null && a.sh != null && a.sx != null && a.sy != null;
    if (a.soft4x) {
      const prevSmooth = ctx.imageSmoothingEnabled, prevQuality = ctx.imageSmoothingQuality;
      ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
      if (cropped) blit(a.img, a.sx, a.sy, a.sw, a.sh, ax, ay, aw, ah);
      else blit(a.img, ax, ay, aw, ah);
      ctx.imageSmoothingEnabled = prevSmooth; ctx.imageSmoothingQuality = prevQuality;
    } else if (cropped) blit(a.img, a.sx, a.sy, a.sw, a.sh, ax, ay, aw, ah);
    else blit(a.img, ax, ay, aw, ah);
    const bucket = attached[i];
    for (let j = 0; j < bucket.length; j++) {
      const d = bucket[j];
      ctx.globalAlpha = d.fadeAlpha;
      blit(d.img, Math.round(d.x), Math.round(d.y));
    }
    ctx.globalAlpha = 1;
  }
  // Original no-graphic npcgen_warp markers used to be invisible.  Draw a
  // subtle pulsing ring at their foot anchor so cave mouths / gates can be found.
  for (let i = 0; i < S.npcs.length; i++) {
    const n = S.npcs[i];
    if (!n.portal) continue;
    const fx = (n.e + n.s) * HALF_W - camX, fy = (n.s - n.e) * HALF_H - camY;
    const pulse = 0.5 + 0.5 * Math.sin(S.idlePhase / 380 + i * 1.3);
    ctx.save();
    ctx.globalAlpha = 0.55 + 0.3 * pulse;
    ctx.fillStyle = 'rgba(255,205,105,.25)';
    ctx.strokeStyle = '#ffe2a0';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(fx, fy - 2, 18, 9, 0, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#fff4cc';
    ctx.beginPath();
    ctx.arc(fx, fy - 24, 4 + pulse * 2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  drawAmbient();
}
function drawAmbient() {
  // v8.44: while the ENB path is active, the shader owns the time-of-day colour temperature.
  // Keep the old flat tint only as a fallback (lighting off, or WebGL unavailable).
  if (ENB.enabled && ENB.ready) return;
  const now = new Date();
  const h = now.getHours() + now.getMinutes() / 60;
  let alpha = 0, colour = '22,32,76';
  if (h < 5.5 || h >= 20) { alpha = 0.26; }
  else if (h < 7) { alpha = 0.14; colour = '70,45,95'; }
  else if (h >= 17.5 && h < 19.5) { alpha = 0.12; colour = '130,80,35'; }
  if (alpha > 0) {
    ctx.fillStyle = 'rgba(' + colour + ',' + alpha + ')';
    ctx.fillRect(0, 0, S.vw, S.vh);
  }
}

function drawError(e) {
  if (B.drawErr) return;
  B.drawErr = String((e && e.message) || e);
  console.error('draw error', e);
  const el = document.getElementById('hudState');
  if (el) el.textContent = '绘制异常: ' + B.drawErr;
}
function blit() {
  try { ctx.drawImage.apply(ctx, arguments); }
  catch (e) { drawError(e); }
}

// Real weapon art: items.txt icon ids resolve through ADRN (0 = 小斧头).
let weaponImg = null;
function drawAxe(x, y, angle, sc) {
  if (weaponImg) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    const w = weaponImg.width * sc * 1.15, h = weaponImg.height * sc * 1.15;
    blit(weaponImg, -w * 0.35, -h * 0.85, w, h);
    ctx.restore();
    return;
  }
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.scale(sc, sc);
  ctx.fillStyle = '#6b4321';
  ctx.fillRect(-2, -30, 4, 32);
  ctx.fillStyle = '#9aa4ad';
  ctx.beginPath();
  ctx.moveTo(2, -30);
  ctx.lineTo(17, -23);
  ctx.lineTo(15, -7);
  ctx.lineTo(2, -13);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = '#4a5259';
  ctx.lineWidth = 1.5;
  ctx.stroke();
  ctx.restore();
}

/* ---------------- battle ---------------- */
/* ---------------- combat helpers ---------------- */
const NO_FAMILY_MODS = { outgoing: 0, incoming: 0, hit: 0, dodge: 0, crit: 0, regen: 0, lifesteal: 0, counter: 0, move: 0 };

function familyForAnim(anim) {
  if (anim == null) return null;
  const id = FAMILY_LIB.byAnim[String(anim)];
  return id ? FAMILY_LIB.byId[id] : null;
}
function unitFamily(unit) {
  if (!unit || unit === P) return null;
  return familyForAnim(unit.anim);
}
function familyCombatMods(fam) {
  if (!fam) return NO_FAMILY_MODS;
  if (fam._combatMods) return fam._combatMods;
  const m = Object.assign({}, NO_FAMILY_MODS);
  for (const t of (fam.traits || [])) {
    for (const e of (t.effects || [])) {
      const v = Number(e.value) || 0;
      if (e.type === 'outgoing_damage') m.outgoing += v;
      else if (e.type === 'incoming_damage') m.incoming += v;
      else if (e.type === 'hit') m.hit += v;
      else if (e.type === 'dodge') m.dodge += v;
      else if (e.type === 'crit_rate') m.crit += v;
      else if (e.type === 'regen') m.regen += v;
      else if (e.type === 'lifesteal') m.lifesteal += v;
      else if (e.type === 'counter_rate') m.counter += v;
      else if (e.type === 'move') m.move += v;
    }
  }
  fam._combatMods = m;
  return m;
}
function petGrowthFor(fam, monsterId) {
  if (!fam || monsterId == null || !fam.pet_growth) return null;
  return fam.pet_growth[String(monsterId)] || null;
}
const PET_GROWTH_VERSION = 1;
const PET_GROWTH_KEYS = ["hp", "attack", "defence", "agility"];
// Mirrored in assetforge/pet_growth.py (same seed => same vector).
const PET_GROWTH_VARIATION = {
  normal: { totalSigma: 0.06, statSigma: 0.04, totalMin: 0.82, totalMax: 1.18, statMin: 0.80, statMax: 1.20 },
  rare: { totalSigma: 0.05, statSigma: 0.032, totalMin: 0.82, totalMax: 1.18, statMin: 0.80, statMax: 1.20 }
};
function validPetGrowthObject(obj) {
  if (!obj || typeof obj !== "object") return false;
  let sum = 0;
  for (const k of PET_GROWTH_KEYS) {
    const v = Number(obj[k]);
    if (!Number.isFinite(v) || v < 0) return false;
    sum += v;
  }
  return sum > 0;
}
function petGrowthRng(seed) {
  let state = (Number(seed) >>> 0);
  return function () {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
function rollPetGrowth(mean, seed, variation) {
  const policy = variation || PET_GROWTH_VARIATION.normal;
  const rnd = petGrowthRng(seed);
  const zTotal = 2 * (rnd() + rnd() + rnd() - 1.5);
  const quality = Math.max(policy.totalMin, Math.min(policy.totalMax, 1 + policy.totalSigma * zTotal));
  const raw = {}, sumMean = {}, sumRaw = {};
  let sumM = 0, sumR = 0;
  for (const k of PET_GROWTH_KEYS) {
    const z = 2 * (rnd() + rnd() + rnd() - 1.5);
    const factor = Math.max(policy.statMin, Math.min(policy.statMax, 1 + policy.statSigma * z));
    sumMean[k] = Number(mean && mean[k]) || 0;
    raw[k] = sumMean[k] * factor;
    sumM += sumMean[k];
    sumR += raw[k];
  }
  if (!(sumR > 0 && sumM > 0)) return null;
  const scale = quality * sumM / sumR;
  const growth = {};
  for (const k of PET_GROWTH_KEYS) growth[k] = Math.round(raw[k] * scale * 10000) / 10000;
  return growth;
}
let PET_UID_SEQ = 0;
function nextPetUid() {
  PET_UID_SEQ += 1;
  return "pet-" + Date.now().toString(36) + "-" + PET_UID_SEQ.toString(36) + "-" + Math.floor(Math.random() * 0x100000000).toString(36);
}
function familyStatsAtLevel(fam, level, monsterId) {
  if (!fam) return null;
  const init = fam.initial || {}, growth = petGrowthFor(fam, monsterId) || fam.growth || {}, lv = Math.max(1, Number(level) || 1);
  return {
    hp: Math.round((init.hp || 0) + (lv - 1) * (growth.hp || 0)),
    attack: Math.round((init.attack || 0) + (lv - 1) * (growth.attack || 0)),
    defence: Math.round((init.defence || 0) + (lv - 1) * (growth.defence || 0)),
    agility: Math.round((init.agility || 0) + (lv - 1) * (growth.agility || 0))
  };
}
function petStatsAtLevel(initial, growth, level) {
  const lv = Math.max(1, Number(level) || 1);
  const out = {};
  for (const k of PET_GROWTH_KEYS) out[k] = Math.round((Number(initial && initial[k]) || 0) + (lv - 1) * (Number(growth && growth[k]) || 0));
  return out;
}
function applyFamilyStats(pet, fullHeal) {
  if (!pet) return pet;
  // Per-individual initial/growth is fixed at acquisition.  Never reroll here.
  if (!validPetGrowthObject(pet.growth) || !pet.initial) return pet;
  const s = petStatsAtLevel(pet.initial, pet.growth, pet.level || 1);
  pet.max_hp = s.hp;
  pet.attack = s.attack;
  pet.defence = s.defence;
  pet.agility = s.agility;
  if (fullHeal || pet.hp == null) pet.hp = pet.max_hp;
  else pet.hp = Math.max(0, Math.min(pet.hp, pet.max_hp));
  return pet;
}
/* v8.50: original-style element bars (地=金 / 水=蓝 / 火=赤 / 风=绿). */
const ELEMENT_BAR_DEFS = [
  ['earth', '地', '#a98b52'],
  ['water', '水', '#5d9db3'],
  ['fire', '火', '#c96c4c'],
  ['wind', '风', '#81a86c']
];
function elementProfileValues(profile) {
  const out = { earth: 0, water: 0, fire: 0, wind: 0 };
  if (!profile) return out;
  if (typeof profile === 'string') {
    for (const part of profile.split(/[\/、,，\s]+/)) {
      const m = /^([地水火风])\s*(\d+(?:\.\d+)?)$/.exec(part);
      if (!m) continue;
      const key = m[1] === '地' ? 'earth' : m[1] === '水' ? 'water' : m[1] === '火' ? 'fire' : 'wind';
      out[key] = Number(m[2]) || 0;
    }
  } else if (typeof profile === 'object') {
    for (const def of ELEMENT_BAR_DEFS) out[def[0]] = Number(profile[def[0]]) || 0;
  }
  return out;
}
function elementVector10(profile) {
  const vals = elementProfileValues(profile);
  const keys = ['earth', 'water', 'fire', 'wind'];
  let total = 0;
  for (const k of keys) total += Math.max(0, Number(vals[k]) || 0);
  if (total <= 0) return { earth: 10, water: 0, fire: 0, wind: 0 };
  const raw = {}, out = {};
  let used = 0;
  for (const k of keys) {
    raw[k] = Math.max(0, Number(vals[k]) || 0) * 10 / total;
    out[k] = Math.floor(raw[k]);
    used += out[k];
  }
  const order = keys.slice().sort((a, b) => {
    const ra = raw[a] - Math.floor(raw[a]), rb = raw[b] - Math.floor(raw[b]);
    return rb - ra || keys.indexOf(a) - keys.indexOf(b);
  });
  let left = Math.max(0, 10 - used);
  for (let i = 0; left > 0; i = (i + 1) % keys.length) { out[order[i]]++; left--; }
  return out;
}
function unitElementProfile(unit) {
  if (!unit) return '';
  if (unit === P) return P.elements;
  const fam = unitFamily(unit);
  if (fam) {
    const mid = unit.monsterId != null ? String(unit.monsterId) : (unit.id != null ? String(unit.id) : '');
    if (fam.pet_profiles && mid && fam.pet_profiles[mid]) return fam.pet_profiles[mid];
    if (fam.elements) return fam.elements;
  }
  return unit.elements || '';
}
function unitElementVector(unit) {
  const v = elementVector10(unitElementProfile(unit));
  if (unit && unit.reversed) {
    return { earth: v.fire, fire: v.earth, water: v.wind, wind: v.water };
  }
  return v;
}
const BATTLE_ELEMENT_ICON_BIG = 24;
const BATTLE_ELEMENT_ICON_SMALL = 20;
const BATTLE_ELEMENT_ICON_GAP = 3;
const BATTLE_ELEMENT_ICON_BAR_GAP = 4;
const BATTLE_ELEMENT_ICON_STYLES = {
  earth: { light: '#f0cd82', base: '#c18a3e', dark: '#613814', rim: '#ffe9b0', glow: 'rgba(255,188,78,.42)' },
  water: { light: '#b9efff', base: '#3fa3d4', dark: '#124e78', rim: '#e1fbff', glow: 'rgba(84,198,255,.42)' },
  fire:  { light: '#ffd08a', base: '#e95a2c', dark: '#7c1e0d', rim: '#ffe8ba', glow: 'rgba(255,91,44,.46)' },
  wind:  { light: '#dcffba', base: '#66bc6b', dark: '#1d5d3b', rim: '#efffe0', glow: 'rgba(136,235,168,.42)' }
};
function battlePlateElementSource(u, options) {
  if (options && options.player) return P;
  if (!u) return null;
  if (u.kind === 'player') return P;
  if (u.kind === 'pet') return u.pet || null;
  if (u.kind === 'enemy') return u.e || null;
  return u;
}
function battleElementIconLayout(unit) {
  const values = unitElementVector(unit);
  const active = ELEMENT_BAR_DEFS.map((def, index) => ({
    key: def[0], label: def[1], value: Number(values[def[0]]) || 0, index: index
  })).filter(item => item.value > 0)
    .sort((a, b) => (b.value - a.value) || (a.index - b.index))
    .slice(0, 2);
  const equal = active.length === 2 && active[0].value === active[1].value;
  return active.map((item, index) => ({
    key: item.key, label: item.label, value: item.value,
    size: (index === 0 || equal) ? BATTLE_ELEMENT_ICON_BIG : BATTLE_ELEMENT_ICON_SMALL
  }));
}
function drawBattleElementGlyph(key, cx, cy, r) {
  const outline = 'rgba(26,15,8,.92)';
  const light = '#fff5da';
  ctx.save();
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  if (key === 'earth') {
    // Faceted mountain gem: ochre shield with a pale stone silhouette.
    ctx.beginPath();
    ctx.moveTo(cx - r * 0.80, cy + r * 0.48);
    ctx.lineTo(cx - r * 0.30, cy - r * 0.30);
    ctx.lineTo(cx - r * 0.07, cy + r * 0.06);
    ctx.lineTo(cx + r * 0.20, cy - r * 0.50);
    ctx.lineTo(cx + r * 0.84, cy + r * 0.48);
    ctx.closePath();
    ctx.fillStyle = light; ctx.fill();
    ctx.lineWidth = Math.max(0.9, r * 0.18); ctx.strokeStyle = outline; ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx - r * 0.30, cy - r * 0.30); ctx.lineTo(cx - r * 0.07, cy + r * 0.06); ctx.lineTo(cx - r * 0.24, cy + r * 0.48);
    ctx.moveTo(cx + r * 0.20, cy - r * 0.50); ctx.lineTo(cx + r * 0.22, cy + r * 0.48);
    ctx.lineWidth = Math.max(0.6, r * 0.10); ctx.strokeStyle = 'rgba(126,78,30,.82)'; ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx + r * 0.20, cy - r * 0.50); ctx.lineTo(cx + r * 0.06, cy - r * 0.22); ctx.lineTo(cx + r * 0.31, cy - r * 0.28);
    ctx.closePath(); ctx.fillStyle = '#fffdf0'; ctx.fill();
  } else if (key === 'water') {
    // Rounded water drop with a bright crest and a curling wave.
    ctx.beginPath();
    ctx.moveTo(cx, cy - r * 0.84);
    ctx.quadraticCurveTo(cx + r * 0.22, cy - r * 0.42, cx + r * 0.58, cy - r * 0.02);
    ctx.quadraticCurveTo(cx + r * 0.78, cy + r * 0.44, cx + r * 0.38, cy + r * 0.68);
    ctx.quadraticCurveTo(cx, cy + r * 0.88, cx - r * 0.38, cy + r * 0.68);
    ctx.quadraticCurveTo(cx - r * 0.78, cy + r * 0.44, cx - r * 0.58, cy - r * 0.02);
    ctx.quadraticCurveTo(cx - r * 0.22, cy - r * 0.42, cx, cy - r * 0.84);
    ctx.closePath();
    ctx.fillStyle = light; ctx.fill();
    ctx.lineWidth = Math.max(0.9, r * 0.18); ctx.strokeStyle = outline; ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx - r * 0.35, cy + r * 0.10); ctx.quadraticCurveTo(cx - r * 0.46, cy + r * 0.36, cx - r * 0.22, cy + r * 0.50);
    ctx.lineWidth = Math.max(0.8, r * 0.14); ctx.strokeStyle = 'rgba(60,161,205,.86)'; ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx - r * 0.38, cy + r * 0.27); ctx.quadraticCurveTo(cx - r * 0.18, cy + r * 0.16, cx, cy + r * 0.28);
    ctx.quadraticCurveTo(cx + r * 0.18, cy + r * 0.40, cx + r * 0.38, cy + r * 0.28);
    ctx.lineWidth = Math.max(0.7, r * 0.11); ctx.strokeStyle = 'rgba(38,128,176,.78)'; ctx.stroke();
  } else if (key === 'fire') {
    // Layered flame with a hot amber core.
    ctx.beginPath();
    ctx.moveTo(cx + r * 0.08, cy - r * 0.86);
    ctx.quadraticCurveTo(cx + r * 0.34, cy - r * 0.40, cx + r * 0.64, cy - r * 0.06);
    ctx.quadraticCurveTo(cx + r * 0.82, cy + r * 0.28, cx + r * 0.52, cy + r * 0.58);
    ctx.quadraticCurveTo(cx + r * 0.26, cy + r * 0.86, cx, cy + r * 0.80);
    ctx.quadraticCurveTo(cx - r * 0.36, cy + r * 0.82, cx - r * 0.58, cy + r * 0.46);
    ctx.quadraticCurveTo(cx - r * 0.78, cy + r * 0.12, cx - r * 0.42, cy - r * 0.22);
    ctx.quadraticCurveTo(cx - r * 0.20, cy - r * 0.42, cx - r * 0.14, cy - r * 0.68);
    ctx.quadraticCurveTo(cx - r * 0.02, cy - r * 0.34, cx + r * 0.08, cy - r * 0.86);
    ctx.closePath();
    ctx.fillStyle = light; ctx.fill();
    ctx.lineWidth = Math.max(0.9, r * 0.18); ctx.strokeStyle = outline; ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx, cy + r * 0.58);
    ctx.quadraticCurveTo(cx - r * 0.30, cy + r * 0.36, cx - r * 0.18, cy + r * 0.06);
    ctx.quadraticCurveTo(cx - r * 0.06, cy + r * 0.20, cx + r * 0.02, cy + r * 0.02);
    ctx.quadraticCurveTo(cx + r * 0.24, cy + r * 0.28, cx, cy + r * 0.58);
    ctx.closePath(); ctx.fillStyle = '#ffb13b'; ctx.fill();
    ctx.lineWidth = Math.max(0.6, r * 0.09); ctx.strokeStyle = 'rgba(118,40,12,.72)'; ctx.stroke();
  } else {
    // Three-bladed pinwheel for wind.
    for (let k = 0; k < 3; k++) {
      ctx.save();
      ctx.translate(cx, cy); ctx.rotate(-Math.PI / 2 + k * Math.PI * 2 / 3);
      ctx.beginPath();
      ctx.moveTo(r * 0.04, r * 0.01);
      ctx.quadraticCurveTo(r * 0.22, -r * 0.58, r * 0.84, -r * 0.34);
      ctx.quadraticCurveTo(r * 0.58, -r * 0.24, r * 0.38, r * 0.16);
      ctx.closePath();
      ctx.fillStyle = light; ctx.fill();
      ctx.lineWidth = Math.max(0.8, r * 0.15); ctx.strokeStyle = outline; ctx.stroke();
      ctx.restore();
    }
    ctx.beginPath(); ctx.arc(cx, cy, r * 0.13, 0, Math.PI * 2); ctx.fillStyle = outline; ctx.fill();
    ctx.beginPath(); ctx.arc(cx - r * 0.03, cy - r * 0.03, r * 0.055, 0, Math.PI * 2); ctx.fillStyle = light; ctx.fill();
  }
  ctx.restore();
}
function drawBattleElementIcon(item, cx, cy) {
  const d = item.size || BATTLE_ELEMENT_ICON_BIG;
  const r = d / 2;
  const colors = BATTLE_ELEMENT_ICON_STYLES[item.key] || BATTLE_ELEMENT_ICON_STYLES.earth;
  ctx.save();
  // A small heraldic shield makes the element readable at 16-20 px without
  // relying on a tiny Chinese character stamped into a plain circle.
  ctx.beginPath();
  ctx.moveTo(cx, cy - r * 0.98);
  ctx.quadraticCurveTo(cx + r * 0.38, cy - r * 0.88, cx + r * 0.84, cy - r * 0.62);
  ctx.lineTo(cx + r * 0.76, cy + r * 0.26);
  ctx.quadraticCurveTo(cx + r * 0.55, cy + r * 0.72, cx, cy + r);
  ctx.quadraticCurveTo(cx - r * 0.55, cy + r * 0.72, cx - r * 0.76, cy + r * 0.26);
  ctx.lineTo(cx - r * 0.84, cy - r * 0.62);
  ctx.quadraticCurveTo(cx - r * 0.38, cy - r * 0.88, cx, cy - r * 0.98);
  ctx.closePath();
  ctx.shadowColor = colors.glow; ctx.shadowBlur = Math.max(3, d * 0.30); ctx.shadowOffsetY = 1;
  const g = ctx.createRadialGradient(cx - r * 0.36, cy - r * 0.44, r * 0.10, cx, cy, r * 1.06);
  g.addColorStop(0, colors.light); g.addColorStop(0.56, colors.base); g.addColorStop(1, colors.dark);
  ctx.fillStyle = g; ctx.fill();
  ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
  ctx.lineJoin = 'round';
  ctx.lineWidth = Math.max(1, d * 0.085); ctx.strokeStyle = 'rgba(18,11,6,.92)'; ctx.stroke();
  ctx.lineWidth = Math.max(0.7, d * 0.042); ctx.strokeStyle = colors.rim; ctx.stroke();
  ctx.beginPath();
  ctx.ellipse(cx - r * 0.20, cy - r * 0.49, r * 0.30, r * 0.095, -0.52, 0, Math.PI * 2);
  ctx.fillStyle = 'rgba(255,255,255,.30)'; ctx.fill();
  drawBattleElementGlyph(item.key, cx, cy + r * 0.03, r * 0.64);
  ctx.restore();
}
function elementRelation(att, def) {
  const beats = { earth: 'water', water: 'fire', fire: 'wind', wind: 'earth' };
  if (att === def) return 1;
  if (beats[att] === def) return 1.5;
  if (beats[def] === att) return 0.6;
  return 1;
}
function elementAffinityMultiplier(attacker, defender) {
  const a = unitElementVector(attacker), d = unitElementVector(defender);
  const keys = ['earth', 'water', 'fire', 'wind'];
  let total = 0;
  for (const i of keys) for (const j of keys) {
    total += (Number(a[i]) || 0) * (Number(d[j]) || 0) * elementRelation(i, j);
  }
  return total / 100;
}
function elementFieldFactor(vec) {
  const f = B.tac && B.tac.field;
  if (!f || !f.element || f.element === 'none') return 0.5;
  return 0.5 + (Number(vec[f.element]) || 0) / 10 * (Number(f.power) || 0) / 100 * 0.5;
}
function elementDamageMultiplier(attacker, defender) {
  let ratio = elementAffinityMultiplier(attacker, defender);
  if (B.tac && B.tac.field) {
    const a = unitElementVector(attacker), d = unitElementVector(defender);
    ratio *= elementFieldFactor(a) / elementFieldFactor(d);
  }
  return ratio;
}
function elementLabel(key) {
  return ({ earth: '地', water: '水', fire: '火', wind: '风' })[key] || '';
}
function elementBarsHtml(profile, maxValue) {
  const vals = elementProfileValues(profile);
  const max = Math.max(1, Number(maxValue) || 100);
  return '<div class="ui2-elements">' + ELEMENT_BAR_DEFS.map(([key, label, color]) => {
    const value = Math.max(0, Math.min(100, Number(vals[key]) || 0));
    const pct = Math.max(0, Math.min(100, value / max * 100));
    return `<div class="ui2-elem-row" data-element="${key}" data-value="${value}" data-max="${max}" title="${label}属性 ${value} / ${max}"><span class="ui2-elem-name">${label}属性</span>` +
      `<span class="ui2-elem-track"><i class="ui2-elem-fill" style="width:${pct}%;background:${color}"></i></span>` +
      `<span class="ui2-elem-val">${value}</span></div>`;
  }).join('') + '</div>';
}
function makePet(name, anim, level, monsterId, profile) {
  const fam = familyForAnim(anim);
  const source = profile || {};
  const seed = Number.isFinite(Number(source.growthSeed)) ? (Number(source.growthSeed) >>> 0) : ((Math.random() * 4294967296) >>> 0);
  let growth = source.growth, initial = source.initial, growthSource = source.growthSource || "family";
  if (!validPetGrowthObject(growth) || !initial) {
    if (fam) {
      const mean = petGrowthFor(fam, monsterId) || fam.growth || fam.initial || {};
      growth = rollPetGrowth(mean, seed, PET_GROWTH_VARIATION.normal);
      initial = Object.assign({}, fam.initial || {});
      growthSource = petGrowthFor(fam, monsterId) ? "family" : "family-fallback";
    } else {
      // Mostly for old/unknown event species.  Captures of wild no-family pets
      // arrive with a server-rolled profile derived from their raw enemy stats.
      growth = rollPetGrowth({ hp: 4, attack: 1, defence: 1, agility: 1 }, seed, PET_GROWTH_VARIATION.normal);
      initial = { hp: 20, attack: 10, defence: 10, agility: 10 };
      growthSource = "generic-fallback";
    }
  }
  const pet = {
    uid: profile && profile.uid ? profile.uid : nextPetUid(),
    name: name, anim: anim, level: level || 1,
    monsterId: monsterId == null ? null : monsterId,
    growth: Object.assign({}, growth),
    initial: Object.assign({}, initial),
    growthSeed: seed, growthVersion: PET_GROWTH_VERSION, growthSource: growthSource
  };
  applyFamilyStats(pet, true);
  return pet;
}
function ensurePetGrowth(pet) {
  // Migration: old saves predate individual rolls.  Lock their existing
  // species-mean curve (seed 0) so upgrading never rerolls an owned pet.
  if (!pet) return pet;
  if (!pet.uid) pet.uid = nextPetUid();
  if (!validPetGrowthObject(pet.growth) || !pet.initial) {
    const fam = familyForAnim(pet.anim);
    const lockSeed = Number.isFinite(Number(pet.growthSeed)) ? (Number(pet.growthSeed) >>> 0) : 0;
    if (fam) {
      pet.growth = Object.assign({}, petGrowthFor(fam, pet.monsterId) || fam.growth || {});
      pet.initial = Object.assign({}, fam.initial || {});
      pet.growthSource = 'legacy-mean';
    } else {
      pet.growth = rollPetGrowth({hp:4, attack:1, defence:1, agility:1}, lockSeed, PET_GROWTH_VARIATION.normal);
      pet.initial = {hp:20, attack:10, defence:10, agility:10};
      pet.growthSource = 'legacy-generic-mean';
    }
    pet.growthSeed = lockSeed;
    pet.growthVersion = pet.growthVersion || PET_GROWTH_VERSION;
  }
  return pet;
}
function clampValue(value, lo, hi) {
  return Math.max(lo, Math.min(hi, value));
}
function combatLevel(unit) {
  return Math.max(1, unit === P ? (P.level || 1) : (unit.level || 1));
}
function unitMaxHp(unit) {
  return unit === P ? (P.maxhp || 1) : (unit.max_hp || unit.maxhp || 1);
}
// v8.48: weapon type traits. Stone (type 19) is removed from this game.
const WEAPON_TYPE_FIST = 0;
const WEAPON_TYPE_AXE = 1;
const WEAPON_TYPE_CLUB = 2;
const WEAPON_TYPE_SPEAR = 3;
const WEAPON_TYPE_BOW = 4;
const WEAPON_TYPE_BOOMERANG = 17;
const WEAPON_TYPE_THROW_AXE = 18;
const BOW_CRIT_BONUS = 0.07;
const AXE_HIT_BONUS = 0.05;
const SPEAR_COUNTER_BONUS = 0.05;
const CLUB_ARMOR_PENETRATION = 0.10;
const FIST_COMBO_HITS = 3;
const FIST_COMBO_MULT = 0.4;
const COUNTER_ATTACK_COEF = 0.0003;
const COUNTER_AGILITY_COEF = 0.0005;
const THROW_AXE_PARALYSIS_CHANCE = 0.25;
const ADJACENT_RANGED_HIT_PENALTY = 0.20;
// v8.48: human-readable weapon type traits shown in the bag, player panel and battle tooltip.
const WEAPON_TRAIT_DEFS = {
  0: { name: "三段连击", desc: "每次攻击连续打出 3 段，每段 40% 伤害（合计 120%）" },
  1: { name: "斧 · 命中", desc: "命中率 +5%" },
  2: { name: "棒 · 破甲", desc: "无视目标 10% 防御" },
  3: { name: "枪 · 反击", desc: "反击率 +5%" },
  4: { name: "弓 · 远射", desc: "射程 1～5；暴击率 +7%；相邻目标命中 -20%；远程攻击不触发反击" },
  17: { name: "回旋镖 · 范围", desc: "战棋固定 3×2 范围 AOE，每个目标 50% 伤害；远程攻击不触发反击" },
  18: { name: "投掷斧 · 麻痹", desc: "射程 1～5；相邻目标命中 -20%；25% 概率麻痹 1 回合；远程攻击不触发反击" }
};
function weaponTraitForType(type) { const t = Number(type); return Number.isFinite(t) ? (WEAPON_TRAIT_DEFS[t] || null) : null; }
function weaponTraitForItem(item) { return item ? weaponTraitForType(item.type) : null; }
const TAC_CARDINAL_FACES = [
  { e: 0, s: -1 }, // north
  { e: 1, s: 0 },  // east
  { e: 0, s: 1 },  // south
  { e: -1, s: 0 }  // west
];
function playerWeaponType() {
  const arm = P && P.equip && P.equip.arm;
  return arm ? Number(arm.type) : null;
}
function isPlayerFist() { return playerWeaponType() === WEAPON_TYPE_FIST; }
function isPlayerAxe() { return playerWeaponType() === WEAPON_TYPE_AXE; }
function isPlayerClub() { return playerWeaponType() === WEAPON_TYPE_CLUB; }
function isPlayerSpear() { return playerWeaponType() === WEAPON_TYPE_SPEAR; }
function isPlayerBow() { return playerWeaponType() === WEAPON_TYPE_BOW; }
function isPlayerBoomerang() { return playerWeaponType() === WEAPON_TYPE_BOOMERANG; }
function isPlayerThrowAxe() { return playerWeaponType() === WEAPON_TYPE_THROW_AXE; }
function isPlayerRangedWeapon() {
  return isPlayerBow() || isPlayerBoomerang() || isPlayerThrowAxe();
}
function combatDerived(unit, options) {
  // 宠物面板需要显示“加特性前”的面板值；战斗计算默认仍包含家族特性。
  const includeFamilyTraits = !options || options.includeFamilyTraits !== false;
  const mods = includeFamilyTraits ? familyCombatMods(unitFamily(unit)) : Object.assign({}, NO_FAMILY_MODS);
  const agi = Math.max(0, Number(unit && unit.agility) || 0);
  const atk = Math.max(0, Number(unit && unit.attack) || 0);
  const weaponHit = unit === P && isPlayerAxe() ? AXE_HIT_BONUS : 0;
  const weaponCounter = unit === P && isPlayerSpear() ? SPEAR_COUNTER_BONUS : 0;
  return {
    hitBonus: agi * 0.0005 + mods.hit + weaponHit,
    dodge: clampValue(0.10 + agi * 0.0010 + mods.dodge, 0, 0.95),
    crit: clampValue(0.08 + agi * 0.0010 + mods.crit + (unit === P && isPlayerBow() ? BOW_CRIT_BONUS : 0), 0, 1),
    counter: clampValue(atk * COUNTER_ATTACK_COEF + agi * COUNTER_AGILITY_COEF + mods.counter + weaponCounter, 0, 1),
    mods: mods
  };
}
function attackChance(attacker, defender) {
  const a = combatDerived(attacker), d = combatDerived(defender);
  let penalty = 0;
  if (attacker === P && (isPlayerBow() || isPlayerThrowAxe()) &&
      attacker.ge != null && defender.ge != null &&
      Math.abs(attacker.ge - defender.ge) + Math.abs(attacker.gs - defender.gs) === 1) {
    penalty = ADJACENT_RANGED_HIT_PENALTY;
  }
  return clampValue(1 + a.hitBonus - d.dodge - penalty, 0.05, 0.99);
}
function damageOf(attacker, defender, mult) {
  const K = 2.5 * combatLevel(attacker);
  const atk = Math.max(1, Number(attacker.attack) || 1);
  let def = Math.max(0, Number(defender.defence) || 0);
  if (defender.status && defender.status.type === 'stone') def *= 2;
  if (attacker === P && isPlayerClub()) def *= (1 - CLUB_ARMOR_PENETRATION);
  const base = atk * K / (K + def);
  return Math.max(1, Math.round(base * (1 + combatDerived(attacker).mods.outgoing) * (1 + combatDerived(defender).mods.incoming) * (mult || 1) * elementDamageMultiplier(attacker, defender)));
}
function rollAttack(attacker, defender, mult) {
  if (Math.random() >= attackChance(attacker, defender)) return { miss: true, crit: false, damage: 0 };
  const crit = Math.random() < combatDerived(attacker).crit;
  let dmg = damageOf(attacker, defender, mult);
  if (crit) dmg *= 1.5;
  return { miss: false, crit: crit, damage: Math.max(1, Math.round(dmg)) };
}
function applyLifesteal(attacker, damage) {
  const mods = combatDerived(attacker).mods;
  if (!attacker || damage <= 0 || mods.lifesteal <= 0 || (attacker.hp || 0) <= 0) return 0;
  const before = attacker.hp;
  attacker.hp = Math.min(unitMaxHp(attacker), attacker.hp + Math.round(damage * mods.lifesteal));
  return Math.max(0, attacker.hp - before);
}
function combatMovement(unit) {
  return Math.max(1, TAC_MOV + (unit === P ? 0 : familyCombatMods(unitFamily(unit)).move));
}
function applyRoundRegen(units) {
  for (const u of units) {
    if (!u || (u.hp || 0) <= 0) continue;
    const mods = familyCombatMods(unitFamily(u));
    if (mods.regen <= 0) continue;
    const max = unitMaxHp(u);
    const before = u.hp;
    u.hp = Math.min(max, u.hp + Math.round(max * mods.regen));
    const healed = u.hp - before;
    if (healed > 0) {
      const name = u === P ? '你' : (u.name || '单位');
      blog(name + ' 自愈回复 ' + healed + ' 点 HP');
      if (u.ax != null && u.ay != null) addFloat(u.ax, u.ay - 40, '+' + healed);
    }
  }
}

const EQUIP_SLOTS = [["arm", "武器"], ["head", "头部"], ["body", "身体"], ["decoration1", "饰品1"], ["decoration2", "饰品2"]];
const STARTER_ARM = { id: 0, name: '小斧头一', type: 1, attack: 9, defence: -3, agility: -3, hp: 0, mp: 0, baseTier: 1, spiritName: '', spiritLevel: 0 };

function equipSlotLabel(slot) {
  const row = EQUIP_SLOTS.find(x => x[0] === slot);
  return row ? row[1] : slot;
}
function equipSlotForItem(meta) {
  if (!meta) return null;
  const t = Number(meta.type);
  if (Number.isFinite(t)) {
    if (t === 6) return 'head';
    if (t === 7) return 'body';
    if ([0, 1, 2, 3, 4, 17, 18].includes(t)) return 'arm';
    if (t >= 8 && t <= 15) return 'decoration';
  }
  if (/斧|剑|刀|棍|棒|弓|枪|矛|锤/.test(meta.name || '')) return 'arm';
  return null;
}
function chooseEquipSlot(meta) {
  const base = equipSlotForItem(meta);
  if (!base) return null;
  if (base !== 'decoration') return base;
  P.equip = P.equip || {};
  if ((P.equip.decoration1 && P.equip.decoration1.id === meta.id) ||
      (P.equip.decoration2 && P.equip.decoration2.id === meta.id)) return null;
  if (!P.equip.decoration1) return 'decoration1';
  if (!P.equip.decoration2) return 'decoration2';
  return 'decoration1';
}
function isEquipped(id) {
  return Object.values(P.equip || {}).some(it => it && Number(it.id) === Number(id));
}
// v8.57: inventory still keeps one stock count for the whole character (that is
// how equipping/unequipping has always worked).  The bag UI subtracts the
// copies currently sitting in the five equipment slots; unequip returns them
// to the bag automatically without losing a stack.
function equippedCountOfItem(id) {
  return Object.values(P.equip || {}).filter(it => it && Number(it.id) === Number(id)).length;
}
function bagStockEntries() {
  const counts = new Map();
  for (const e of P.inventory || []) {
    if (!e || typeof e.id !== "number") continue;
    const n = Math.max(0, Number(e.count) || 0);
    if (n > 0) counts.set(e.id, (counts.get(e.id) || 0) + n);
  }
  const out = [];
  for (const [id, n] of counts) {
    const left = n - equippedCountOfItem(id);
    if (left > 0) out.push({ id: id, count: left });
  }
  return out;
}
function equipItemFromBag(id) {
  const entry = bagStockEntries().find(e => e.id === id);
  const meta = M.items && M.items[id];
  if (!entry || !meta || !equipSlotForItem(meta)) return false;
  equipItem(id, meta);
  return true;
}
function bagItemClick(id) {
  id = Number(id);
  const now = Date.now();
  const last = CM.bagClick;
  if (last && last.id === id && now - last.at <= 450) {
    CM.bagClick = null;
    if (equipItemFromBag(id)) return;
    CM.sel = id;
    renderMenu();
    return;
  }
  CM.bagClick = { id: id, at: now };
  CM.sel = id;
  renderMenu();
}
function equipmentBonuses() {
  const out = { hp: 0, attack: 0, defence: 0, agility: 0 };
  for (const it of Object.values(P.equip || {})) {
    if (!it) continue;
    out.hp += Number(it.hp) || 0;
    out.attack += Number(it.attack) || 0;
    out.defence += Number(it.defence) || 0;
    out.agility += Number(it.agility) || 0;
  }
  return out;
}
function recalcPlayerStats(opts) {
  opts = opts || {};
  const oldMax = Math.max(1, Number(P.maxhp) || 1);
  const oldHp = P.hp == null ? oldMax : Number(P.hp);
  const v = Math.max(0, Number(P.vital) || 0), str = Math.max(0, Number(P.str) || 0);
  const t = Math.max(0, Number(P.tough) || 0), d = Math.max(0, Number(P.dex) || 0);
  const eq = equipmentBonuses();
  P.maxhp = Math.max(1, Math.floor(4 * v + str + t + d + eq.hp));
  P.attack = Math.max(1, Math.floor(0.1 * v + str + 0.1 * t + 0.05 * d + eq.attack));
  P.defence = Math.max(0, Math.floor(0.1 * v + 0.1 * str + t + 0.05 * d + eq.defence));
  P.agility = Math.max(0, Math.floor(d + eq.agility));
  if (opts.fullHeal || oldHp >= oldMax) P.hp = P.maxhp;
  else P.hp = Math.max(1, Math.min(oldHp, P.maxhp));
  P.maxmp = 100;
  if (P.mp == null) P.mp = 100;
  P.mp = Math.max(0, Math.min(P.mp, P.maxmp));
  // Compatibility aliases for the existing inventory UI and older saves.
  P.weaponItem = P.equip && P.equip.arm ? P.equip.arm.id : null;
  P.weapon = P.equip && P.equip.arm ? P.equip.arm.name : '无';
  P.weaponAttack = P.equip && P.equip.arm ? (Number(P.equip.arm.attack) || 0) : 0;
  return P;
}
function allocatePlayerPoint(stat) {
  if (!['vital', 'str', 'tough', 'dex'].includes(stat) || !(P.points > 0)) return;
  P[stat] = (Number(P[stat]) || 0) + 1;
  P.points -= 1;
  recalcPlayerStats();
  updateHudState();
  saveGame(true);
  renderMenu();
}
function unequipPlayerSlot(slot) {
  if (!P.equip || !P.equip[slot]) return;
  P.equip[slot] = null;
  recalcPlayerStats();
  refreshPlayerAppearance();
  updateHudState();
  saveGame(true);
  renderMenu();
}

const P = {
  name: '你', level: 1, exp: 0, next: 10, hp: 1, maxhp: 1, mp: 100, maxmp: 100,
  attack: 1, defence: 0, agility: 0, gold: __STARTING_GOLD__, potions: 3, inventory: [],
  vital: 0, str: 0, tough: 0, dex: 0, points: 20,
  elements: { earth: 10, water: 0, fire: 0, wind: 0 },
  appearance: PLAYER_APPEARANCE_DEFAULT, village: __START_MAP_ID__, charId: null, createdAt: 0,
  equip: { head: null, body: null, arm: STARTER_ARM, decoration1: null, decoration2: null },
  pets: [makePet('巴朵兰恩', 100373, 1, 106)]
};
recalcPlayerStats();
const B = {
  active: false, bg: null, enemies: [], target: 0, phase: 'idle',
  playerSprite: null, petSprite: null, petSprites: [], petSets: [], petScales: [], petAnims: [],
  floats: [], hits: [], slashes: [], arrows: [], axeThrows: [],
  log: [], defending: false, petDefending: false, pendingPlayer: null, petAiming: false, playerAiming: false,
  idlePhase: 0, occluderFade: new Map()
};

// Equip/unequip the arm slot: drop cached world + battle sprites and immediately
// reload the matching appearance for the current facing direction.
function refreshPlayerAppearance() {
  const animId = playerAnimId();
  if (S.playerAnimId === animId) return;
  S.playerAnimId = animId;
  S.anims = {};
  B.playerSet = null; B.playerSprite = null; B.playerAnim = 0;
  if (P) P.set = null;
  if (S.ready) { ensureAnim(S.dir || 0); preloadPlayerAnims(); }
}

function blog(text) {
  B.log.push(text);
  if (B.log.length > 60) B.log.shift();
}
function setHint(text) { document.getElementById('bHint').textContent = text || ''; }
function setBusy(busy) {
  document.getElementById('bCmd').classList.toggle('busy', !!busy);
  B.phase = busy ? 'busy' : 'command';
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }
function rand(n) { return Math.floor(Math.random() * n); }
function aliveEnemies() { return B.enemies.filter(e => !e.dead); }
function currentTarget() {
  const t = B.enemies[B.target];
  if (t && !t.dead) return t;
  return aliveEnemies()[0] || null;
}
async function loadFrames(anim, dir, action) {
  const bundle = await loadAnimBundle(anim);
  if (bundle) {
    let meta = bundle.manifest.animations[dir + ':' + action];
    if (!meta) meta = bundle.manifest.animations['0:' + action];
    if (!meta || !meta.frames || !meta.frames.length) return null;
    return { meta: meta, list: meta.frames.map(f => atlasFrameRef(bundle, f)) };
  }
  const url = d => '/api/play/anim/' + anim + '/' + d + '/' + action + '.json';
  let meta;
  try { meta = await getJSON(url(dir)); }
  catch (e) { meta = await getJSON(url(0)); }
  if (!meta.frames.length) return null;
  const out = [];
  for (const f of meta.frames) {
    out.push(f);
  }
  return { meta: meta, list: out };
}

async function loadBattleSet(anim, dir) {
  if (!anim) return null;
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      let idleData = null;
      try { idleData = await loadFrames(anim, dir, 3); } catch (e) {}
      if (!idleData) idleData = await loadFrames(anim, dir, 0);
      if (!idleData) return null;
      let walkData = null;
      try { walkData = await loadFrames(anim, dir, 4); } catch (e) {}
      let backData = null;
      try { backData = await loadFrames(anim, (dir + 4) % 8, 4); } catch (e) {}
      let atkData = null;
      try { atkData = await loadFrames(anim, dir, 0); } catch (e) {}
      const hit = (atkData && atkData.meta.hits && atkData.meta.hits[0]) || 4;
      const load = async f => loadUnitFrame(
        f, '/api/play/image/' + f.image + '.png?v=7');
      let idle = await load(idleData.list[0]);
      if (!idle) throw new Error('idle image failed');
      const idleFrames = [idle];
      const idleCount = Math.min(idleData.list.length, 8);
      for (let i = 1; i < idleCount; i++) {
        const fr = await load(idleData.list[i]);
        if (fr) idleFrames.push(fr);
      }
      const hdn2 = await applyHdOverride(anim, dir, 3, idleFrames);
      if (hdn2 > 0 && hdn2 < idleFrames.length) idleFrames.length = 1;
      idle = idleFrames[0];
      let attack = [];
      if (atkData) {
        // Default (original trial): restore the old compact prefix playback.
        // ?motion=full keeps the experimental complete original clip.
        const need = BATTLE_MOTION_FULL ? atkData.list.length : Math.min(atkData.list.length, hit + 2);
        for (let i = 0; i < need; i++) {
          const fr = i === 0 ? await load(atkData.list[0]) : await load(atkData.list[i]);
          if (fr) attack.push(fr);
        }
      }
      await applyHdOverride(anim, dir, 0, attack);
      if (!attack.length) attack = [idle];
      let walk = [];
      if (walkData) {
        const wl = Math.min(walkData.list.length, 6);
        for (let i = 0; i < wl; i++) {
          const fr = await load(walkData.list[i]);
          if (fr) walk.push(fr);
        }
        await applyHdOverride(anim, dir, 4, walk);
      }
      let walkBack = [];
      if (backData) {
        const bl = Math.min(backData.list.length, 6);
        for (let i = 0; i < bl; i++) {
          const fr = await load(backData.list[i]);
          if (fr) walkBack.push(fr);
        }
        await applyHdOverride(anim, (dir + 4) % 8, 4, walkBack);
      }
      const loadExtra = async (action) => {
        try {
          const data = await loadFrames(anim, dir, action);
          if (!data || !data.list || !data.list.length) return null;
          const frames = [];
          for (const f of data.list) { const fr = await load(f); if (fr) frames.push(fr); }
          await applyHdOverride(anim, dir, action, frames);
          if (!frames.length) return null;
          return { frames: frames, ms: data.meta.time || 1000, hits: data.meta.hits || [] };
        } catch (e) { return null; }
      };
      const extra = await Promise.all([loadExtra(1), loadExtra(2), loadExtra(9), loadExtra(10), loadExtra(12)]);
      const throwClip = extra[4];
      return {
        idle: idle, attack: attack,
        walk: walk.length ? walk : attack,
        walkBack: walkBack.length ? walkBack : (walk.length ? walk : attack),
        idleFrames: idleFrames,
        idleMs: Math.max(50, 1000 / Math.max(2, (idleFrames.length - 1) * 2)),
        hit: hit,
        attackMs: atkData ? Math.max(1, Number(atkData.meta.time) || 1000) : 1000,
        hurt: extra[0] ? extra[0].frames : null,
        hurtMs: extra[0] ? extra[0].ms : 380,
        down: extra[1] ? extra[1].frames : null,
        downMs: extra[1] ? extra[1].ms : 1000,
        fail: extra[2] ? extra[2].frames : null,
        failMs: extra[2] ? extra[2].ms : 1250,
        guard: extra[3] ? extra[3].frames : null,
        guardMs: extra[3] ? extra[3].ms : 1000,
        // Original action 12 = THROW (shared throw frames inside each look).
        // It is distinct from action 0 ATTACK and only armed for throw weapons.
        throw: throwClip ? throwClip.frames : null,
        throwMs: throwClip ? throwClip.ms : 1500,
        throwHit: throwClip && throwClip.hits.length ? throwClip.hits[0] : 12
      };
    } catch (e) { /* retry */ }
    await sleep(280);
  }
  return null;
}

// Original battle pacing: stand → run to the target → strike → run back → stand.
const ATK_RUN = 500, ATK_HIT = 300, ATK_BACK = 500;
function pingPong(arr, ticks) {
  const n = arr.length;
  if (n <= 1) return arr[0];
  const k = Math.floor(ticks) % (2 * n - 2);
  return arr[k < n ? k : 2 * n - 2 - k];
}
function idleFrame(set, phase) {
  const arr = (set.idleFrames && set.idleFrames.length) ? set.idleFrames : [set.idle];
  const ms = set.idleMs || 250;
  return pingPong(arr, phase * IDLE_FREQUENCY_SCALE / ms);
}
function setReact(u, key, ms) {
  if (!u || !u.set || !u.set[key] || !u.set[key].length) return;
  const now = performance.now();
  u.react = { key: key, start: now, until: ms == null ? null : now + ms };
}
function setDown(u) {
  if (!u || !u.set || !u.set.down || !u.set.down.length) return;
  u.downAt = performance.now();
  u.react = null;
  u.atkAnim = null;
}
function unitPose(u) {
  if (!u || !u.set) return { fr: null, dx: 0, dy: 0 };
  if (u.downAt) {
    const arr = u.set.down;
    if (arr && arr.length) {
      const ms = u.set.downMs || 1000;
      const idx = Math.min(arr.length - 1, Math.floor((performance.now() - u.downAt) / Math.max(1, ms) * arr.length));
      return { fr: arr[Math.max(0, idx)], dx: 0, dy: 0 };
    }
    return { fr: null, dx: 0, dy: 0 };
  }
  if (u.walk) {
    const wfa = u.set.walk;
    if (wfa && wfa.length) {
      const wi = Math.floor((performance.now() - u.walk.start) / 60) % wfa.length;
      return { fr: wfa[(wi + wfa.length) % wfa.length], dx: 0, dy: 0 };
    }
  }
  const rx = u.react;
  if (rx) {
    if (rx.until != null && performance.now() >= rx.until) u.react = null;
    else {
      const arr = u.set[rx.key];
      if (arr && arr.length) {
        let idx = 0;
        if (arr.length > 1 && rx.until != null) {
          const k = Math.max(0, Math.min(0.9999, (performance.now() - rx.start) / Math.max(1, rx.until - rx.start)));
          idx = Math.min(arr.length - 1, Math.floor(k * arr.length));
        }
        return { fr: arr[idx], dx: 0, dy: 0 };
      }
      u.react = null;
    }
  }
  const a = u.atkAnim;
  if (!a) return { fr: idleFrame(u.set, B.idlePhase), dx: 0, dy: 0 };
  a.elapsed = (a.elapsed || 0) + (S.dt || 16.7);
  const t = a.elapsed;
  if (a.strike) {
    const sa = (a.clip === 'throw' && u.set.throw && u.set.throw.length) ? u.set.throw : (u.set.attack || []);
    const stotal = a.total || 560;
    if (!sa.length || t >= stotal) { u.atkAnim = null; return { fr: idleFrame(u.set, B.idlePhase), dx: 0, dy: 0 }; }
    return { fr: sa[Math.min(sa.length - 1, Math.floor(t / stotal * sa.length))], dx: 0, dy: 0 };
  }
  const walk = u.set.walk, atk = u.set.attack, hit = u.set.hit || 0;
  if (t < ATK_RUN) {
    const k = t / ATK_RUN;
    const fr = walk[Math.min(walk.length - 1, Math.floor(k * walk.length))];
    return { fr: fr, dx: a.dx * k, dy: a.dy * k };
  }
  if (t < ATK_RUN + ATK_HIT) {
    const s = (t - ATK_RUN) / ATK_HIT;
    const i = Math.min(atk.length - 1, Math.max(0, hit - 1 + Math.floor(s * 3)));
    return { fr: atk[i], dx: a.dx, dy: a.dy };
  }
  if (t < ATK_RUN + ATK_HIT + ATK_BACK) {
    const s = (t - ATK_RUN - ATK_HIT) / ATK_BACK;
    const k = 1 - s;
    const back = u.set.walkBack || walk;
    const fr = back[Math.min(back.length - 1, Math.floor(s * back.length))];
    return { fr: fr, dx: a.dx * k, dy: a.dy * k };
  }
  u.atkAnim = null;
  return { fr: idleFrame(u.set, B.idlePhase), dx: 0, dy: 0 };
}

async function startBattle(data) {
  // v8.81 battle-entry transition: remember the last world frame, then
  // crossfade/dive from that centered player view into the staged board.
  B.introSnapshot = null;
  try {
    const snap = document.createElement('canvas');
    if (snap && snap.getContext) {
      snap.width = cv.width; snap.height = cv.height;
      snap.getContext('2d').drawImage(cv, 0, 0);
      B.introSnapshot = snap;
    }
  } catch (e) { B.introSnapshot = null; }
  B.intro = { start:performance.now(), dur:1250, ready:false };
  TAC_BOARD = null;
  B.active = true;
  AU.bgm('sabgm_b0');
  document.body.classList.add('inbattle');
  B.enemies = data.enemies.map(e => Object.assign({}, e, { dead: false, sprite: null, spriteInfo: null }));
  (P.pets || []).forEach(p => { if (p && !p.max_hp) applyFamilyStats(p, false); });
  B.target = 0;
  B.log = [];
  B.floats = [];
  B.hits = [];
  B.slashes = [];
  B.arrows = [];
  B.axeThrows = [];
  B.boom = null;
  B.defending = false; B.petDefending = false; B.pendingPlayer = null; B.petAiming = false; B.playerAiming = false; B.tac = null;
  document.getElementById('battle').classList.remove('tactics');
  delete P.downAt; delete P.falling; P.paralysis = 0; P.face = { e: 0, s: -1 }; if (P.react) P.react = null;
  (P.pets || []).forEach(p => { delete p.downAt; delete p.falling; p.paralysis = 0; p.face = { e: 0, s: -1 }; if (p.react) p.react = null; });
  document.getElementById('battle').classList.remove('petphase');
  document.getElementById('battle').classList.remove('targeting');
  document.getElementById('battle').classList.add('on');
  document.getElementById('bBadge').textContent =
    'Lv' + P.level + ' · HP ' + P.hp + '/' + P.maxhp + ' · MP ' + P.mp + ' · 金币 ' + P.gold;
  blog('遭遇 ' + B.enemies.map(e => e.name + (e.family ? '（' + e.family.name + '）' : '')).join('、') + '！');
  setHint('载入战斗素材…');
  B.phase = 'busy';
  setBusy(true);
  const themePromise = getJSON('/api/play/battle/theme/' + S.mapId + '/' + S.player.e + '/' + S.player.s)
    .catch(() => ({ theme:(S.map && S.map.battle_theme) || 'grass' }));
  B.bg = await loadImage('/api/play/battle/bg/' + S.mapId + '/' + S.player.e + '/' + S.player.s + '.png?v=7');
  const themeResult = await themePromise;
  B.terrainTheme = (themeResult && TAC_THEME_INFO[themeResult.theme]) ? themeResult.theme : 'grass';
  prepareBattleBoard(B.terrainTheme, Math.floor(Math.random() * 5));
  await preloadBattlePropArt();
  for (const e of B.enemies) {
    const set = await loadBattleSet(e.anim, 7);
    if (set) {
      e.set = set;
      e.dir = 7;
      e.sprite = set.idle.im; e.spriteInfo = set.idle;
      e.scale = Math.min(1, 100 / unitFrameH(set.idle), 100 / unitFrameW(set.idle));
      BATTLE_SET_CACHE.set(e.anim + ':7', set);
    }
  }
  const playerAnim = playerAnimId();
  if (B.playerSet && B.playerAnim !== playerAnim) {
    B.playerSet = null; B.playerSprite = null; P.set = null;
  }
  if (!B.playerSet) {
    const set = await loadBattleSet(playerAnim, 3);
    if (set) {
      B.playerSet = set;
      B.playerSprite = set.idle;
      B.playerAnim = playerAnim;
    B.playerScale = Math.min(1, 120 / unitFrameH(set.idle), 110 / unitFrameW(set.idle));
    }
  }
  if (B.playerSet) BATTLE_SET_CACHE.set(playerAnim + ':3', B.playerSet);
  resetBattlePetCache();
  const battlePets = activeBattlePets();
  for (let i = 0; i < battlePets.length; i++) {
    const pet = battlePets[i];
    const petAnim = pet.anim || 100373;
    let set = BATTLE_SET_CACHE.get(petAnim + ':3') || null;
    if (!set) {
      set = await loadBattleSet(petAnim, 3);
      if (!set) set = await loadBattleSet(100373, 3);
      if (set) BATTLE_SET_CACHE.set(petAnim + ':3', set);
    }
    if (!set) continue;
    pet.set = set;
    pet.spriteInfo = set.idle;
    pet.scale = Math.min(1, 100 / unitFrameH(set.idle), 100 / unitFrameW(set.idle));
    B.petSets[i] = set;
    B.petSprites[i] = set.idle;
    B.petScales[i] = pet.scale;
    B.petAnims[i] = petAnim;
  }
  B.petSet = B.petSets[0] || null;
  B.petSprite = B.petSprites[0] || null;
  B.petScale = B.petScales[0] || 1;
  B.petAnim = B.petAnims[0] || 0;
  B.intro = { start:performance.now(), dur:1100, ready:true };
  setBusy(false);
  tacticsBegin();
  S.last = performance.now();
}

function updateHint() {
  const t = currentTarget();
  setHint(t ? ('目标：' + t.name + (t.family ? '（' + t.family.name + '）' : '') + ' Lv' + t.level + '  HP ' + Math.max(0, t.hp) + '/' + t.max_hp) : '');
}

function addFloat(x, y, text) {
  const raw = text == null ? '' : String(text);
  const info = floatToneInfo(raw);
  const totalLife = info.tone === 'crit' ? 1.45 : (info.tone === 'poison' ? 1.28 : 1.15);
  // Keep same-frame feedback readable: when a unit gets several messages at
  // once, alternate them into nearby lanes instead of stacking the text.
  let ox = 0;
  const taken = cx => (B.floats || []).some(q => q && q.life > .32 && Math.abs(Number(q.y) - y) < 32 &&
    Math.abs((Number(q.x) + Number(q.ox || 0)) - cx) < 46);
  if (taken(x)) {
    for (let lane = 1; lane <= 6; lane++) {
      const c = (lane % 2 ? 1 : -1) * Math.ceil(lane / 2) * 40;
      if (!taken(x + c)) { ox = c; break; }
    }
  }
  B.floatSeq = (B.floatSeq || 0) + 1;
  B.floats.push({ x: x, y: y, text: raw, life: totalLife, totalLife: totalLife, ox: ox, seed: B.floatSeq });
}

function damageOf(attacker, defender, mult) {
  let def = Number(defender.defence) || 0;
  if (defender.status && defender.status.type === 'stone') def *= 2;
  const base = attacker.attack * 1.2 - def * 0.6;
  return Math.max(1, Math.round((base + rand(5)) * (mult || 1) * elementDamageMultiplier(attacker, defender)));
}

function lunge(from, to) {
  if (!from || !from.pos || !to) return;
  from.atkAnim = {
    elapsed: 0, dur: 600,
    dx: (to.x - from.pos.x) * 0.8, dy: (to.y - from.pos.y) * 0.8
  };
}
function shake(o) { if (o) o.shakeUntil = performance.now() + 280; }
function animOff(o) {
  if (!o || !o.atkAnim) return { x: 0, y: 0 };
  o.atkAnim.elapsed = (o.atkAnim.elapsed || 0) + (S.dt || 16.7);
  const t = o.atkAnim.elapsed / o.atkAnim.dur;
  if (t >= 1) { o.atkAnim = null; return { x: 0, y: 0 }; }
  const k = Math.sin(Math.PI * t);
  return { x: o.atkAnim.dx * k, y: o.atkAnim.dy * k };
}
function shakeOff(o) {
  if (!o || !o.shakeUntil) return 0;
  if (performance.now() > o.shakeUntil) { o.shakeUntil = 0; return 0; }
  return Math.sin(performance.now() / 16) * 4;
}

// Bow attacks launch a visible arrow from the archer toward the target. The
// arrow is pure Canvas 2D (no extra binary asset) and lives in B.arrows until
// it reaches the target; the damage/crit number lands right after it.
function spawnBowArrow(attacker, target, opts) {
  opts = opts || {};
  if (!attacker || !target || B.arrows.length >= 8) return null;
  let ax = Number(attacker.ax), ay = Number(attacker.ay);
  let tx = Number(target.ax), ty = Number(target.ay);
  if (!Number.isFinite(ax) || !Number.isFinite(ay)) {
    try { const a = attacker.pos || battleUnitAnchor(attacker); ax = a.x; ay = a.y; } catch (e) {}
  }
  if (!Number.isFinite(tx) || !Number.isFinite(ty)) {
    try { const b = target.pos || battleUnitAnchor(target); tx = b.x; ty = b.y; } catch (e) {}
  }
  if (![ax, ay, tx, ty].every(Number.isFinite)) return null;
  let dx = tx - ax, dy = (ty - 34) - (ay - 48);
  const dist = Math.hypot(dx, dy);
  if (dist < 1) return null;
  const ux = dx / dist, uy = dy / dist;
  const arrow = {
    kind: 'bow',
    sx: ax + ux * 22, sy: ay - 48,
    ex: tx - ux * 8, ey: ty - 38,
    dx: dx, dy: dy,
    lift: Math.max(14, Math.min(42, dist * 0.11)),
    start: performance.now() + (opts.quick ? 60 : 180),
    dur: opts.quick ? 150 : Math.max(250, Math.min(380, dist * 1.05))
  };
  B.arrows.push(arrow);
  return arrow;
}

function arrowPointAt(a, t) {
  t = Math.max(0, Math.min(1, t));
  const x = a.sx + (a.ex - a.sx) * t;
  const y = a.sy + (a.ey - a.sy) * t - a.lift * Math.sin(Math.PI * t);
  return { x: x, y: y };
}

// Original THROW clip timing (action 12): the hit/release frame is the one
// carrying the >=10000 hit sound in the client animation metadata.
function throwAxeAttackTiming(set) {
  if (!set || !Array.isArray(set.throw) || !set.throw.length) return null;
  const frames = set.throw.length;
  const rawTime = Math.max(1, Number(set.throwMs) || 1500);
  // Original client loadsprbin.cpp: each frame is held for
  // floor(action_time / frame_count / 16) original ticks of 16 ms.
  const ticksPerFrame = Math.max(1, Math.floor(rawTime / frames / 16));
  const frameMs = ticksPerFrame * 16;
  const total = frames * frameMs;
  const hitIndex = Math.max(0, Math.min(frames - 1, Number.isFinite(Number(set.throwHit)) ? Number(set.throwHit) : 12));
  const releaseDelay = hitIndex * frameMs;
  const flightMs = 280;
  return { total: total, frames: frames, frameMs: frameMs, hitIndex: hitIndex, releaseDelay: releaseDelay, flightMs: flightMs, damageDelay: releaseDelay + flightMs };
}

// Normal physical attacks keep the full original action-0 clip and timing.
function basicAttackTiming(set) {
  if (!set || !Array.isArray(set.attack) || !set.attack.length) return null;
  const frames = set.attack.length;
  const rawTime = Math.max(1, Number(set.attackMs) || 1000);
  const ticksPerFrame = Math.max(1, Math.floor(rawTime / frames / 16));
  const frameMs = ticksPerFrame * 16;
  const total = frames * frameMs;
  const hitIndex = Math.max(0, Math.min(frames - 1, Number.isFinite(Number(set.hit)) ? Number(set.hit) : 0));
  const hitDelay = hitIndex * frameMs;
  return { total: total, frames: frames, frameMs: frameMs, hitIndex: hitIndex, hitDelay: hitDelay };
}

function hurtReactionMs(normalAttack, attackClockStart, now) {
  if (!normalAttack) return 380;
  const remain = Math.max(0, normalAttack.total - (now - attackClockStart));
  return Math.max(380, remain + 80);
}

const THROW_AXE_FX_CACHE = new Map();
function throwAxeEffectFrames(dir) {
  const d = ((Number(dir) || 0) % 8 + 8) % 8;
  if (THROW_AXE_FX_CACHE.has(d)) return THROW_AXE_FX_CACHE.get(d);
  const promise = loadFrames(100504, d, 0).then(async data => {
    const out = [];
    for (const f of data.list) {
      const im = await loadImage(unitFrameSrc(f, '/api/play/image/' + f.image + '.png?v=7'));
      if (im) out.push({ im: im, ox: f.ox, oy: f.oy, w: Number(f.w) || im.width, h: Number(f.h) || im.height });
    }
    return out;
  }).catch(() => null);
  THROW_AXE_FX_CACHE.set(d, promise);
  return promise;
}

// Original thrown-weapon art: axe body = animation 100504, its ground shadow =
// 100505.  Playback starts at the THROW hit frame and arcs from hand to target.
function spawnThrownAxe(attacker, target, opts) {
  opts = opts || {};
  if (!attacker || !target || !Array.isArray(B.axeThrows) || B.axeThrows.length >= 8) return null;
  let ax = attacker.ax, ay = attacker.ay, tx = target.ax, ty = target.ay;
  try {
    if (!Number.isFinite(ax) || !Number.isFinite(ay)) { const a = battleUnitAnchor(attacker); ax = a.x; ay = a.y; }
    if (!Number.isFinite(tx) || !Number.isFinite(ty)) { const a = battleUnitAnchor(target); tx = a.x; ty = a.y; }
  } catch (e) { return null; }
  const dx = tx - ax, dy = (ty - 32) - (ay - 46), dist = Math.hypot(dx, dy);
  if (!Number.isFinite(dist) || dist < 1) return null;
  const dir = opts.dir != null ? opts.dir : (attacker.ge != null && target.ge != null ? tacDirBetween(attacker, target) : (Number(attacker.dir) || 0));
  const item = {
    sx: ax + dx * 0.16, sy: ay - 46, ex: tx, ey: ty - 34,
    lift: Math.max(14, Math.min(46, dist * 0.09)),
    start: performance.now() + Math.max(0, Number(opts.startDelay) || 0),
    dur: Math.max(80, Number(opts.dur) || 280), dir: dir, frames: null
  };
  B.axeThrows.push(item);
  throwAxeEffectFrames(dir).then(frames => { if (frames && frames.length) item.frames = frames; });
  return item;
}

function thrownAxePointAt(a, t) {
  t = Math.max(0, Math.min(1, t));
  return { x: a.sx + (a.ex - a.sx) * t, y: a.sy + (a.ey - a.sy) * t - a.lift * Math.sin(Math.PI * t) };
}

async function hitEnemyFistCombo(attacker, target, label, mult, opts) {
  const baseMult = Number(mult) || 1;
  for (let i = 1; i <= FIST_COMBO_HITS; i++) {
    if (!target || target.dead) break;
    if (!attacker || (attacker.hp || 0) <= 0) break;
    await hitEnemy(attacker, target, label + '·连击' + i, FIST_COMBO_MULT * baseMult,
      Object.assign({}, opts, { comboPart: true, quick: true, attackAnimMs: 220 }));
    if (!target || target.dead) break;
    if (!attacker || (attacker.hp || 0) <= 0) break;
  }
}

async function hitEnemy(attacker, target, label, mult, opts) {
  opts = opts || {};
  if (!target || target.dead) return;
  if (!opts.comboPart && attacker === P && isPlayerFist()) {
    await hitEnemyFistCombo(attacker, target, label, mult, opts);
    return;
  }
  const wantsThrow = attacker === P && isPlayerThrowAxe() && !!opts.throwAxe;
  AU.sfx('sap_02');
  if (B.tac) {
    // Face the target and turn the victim toward its attacker (original damageAng + 4), loading that direction's sprite set on demand.
    if (attacker && attacker.ge != null && target.ge != null) {
      const fd = tacDirBetween(attacker, target);
      if (!opts.keepAttackerFacing) {
        await ensureTacDir(attacker, fd);
        const de = Math.sign(target.ge - attacker.ge), ds = Math.sign(target.gs - attacker.gs);
        if (Math.abs(de) + Math.abs(ds) === 1) attacker.face = { e: de, s: ds };
      }
      await ensureTacDir(target, (fd + 4) % 8);
      const tde = Math.sign(attacker.ge - target.ge), tds = Math.sign(attacker.gs - target.gs);
      if (Math.abs(tde) + Math.abs(tds) === 1) target.face = { e: tde, s: tds };
      B.lastStrike = { attacker: tacName(attacker), target: (target === P ? '你' : target.name), dir: fd, targetDir: (fd + 4) % 8 };
    }
  }
  // Thrown axes use the original action-12 THROW clip, not the axe-set
  // action-0 ATTACK swing.  The flying axe launches exactly on the clip's
  // original hit/release frame and lands before damage is applied.
  const throwTiming = wantsThrow && attacker.set ? throwAxeAttackTiming(attacker.set) : null;
  const throwing = !!throwTiming && !opts.noAttackAnim;
  const normalAttack = (BATTLE_MOTION_FULL && !throwing && !opts.quick && !opts.noAttackAnim && attacker && attacker.set)
    ? basicAttackTiming(attacker.set) : null;
  let attackClockStart = 0;
  if (throwing) {
    attacker.atkAnim = { elapsed: 0, total: throwTiming.total, strike: true, clip: 'throw' };
    attackClockStart = performance.now();
  } else if (normalAttack) {
    attacker.atkAnim = { elapsed: 0, total: normalAttack.total, strike: true, clip: 'attack' };
    attackClockStart = performance.now();
  } else if (B.tac) {
    // Tactical attacks are already in range: play the ordinary attack clip in place.
    if (!opts.noAttackAnim && attacker && attacker.set && attacker.set.attack && attacker.set.attack.length) {
      attacker.atkAnim = { elapsed: 0, total: opts.attackAnimMs || 560, strike: true };
    }
  } else if (!opts.noAttackAnim && target.ax != null) lunge(attacker, { x: target.ax, y: target.ay });
  if (attacker === P && isPlayerBow() && !opts.noProjectile) spawnBowArrow(attacker, target, opts);
  if (throwing && !opts.noProjectile) {
    spawnThrownAxe(attacker, target, { startDelay: throwTiming.releaseDelay, dur: throwTiming.flightMs });
  }
  const arrivalDelay = throwing ? throwTiming.damageDelay : (normalAttack ? normalAttack.hitDelay : (opts.quick ? 170 : 560));
  await sleep(arrivalDelay);

  const tname = target === P ? '你' : target.name;
  const res = rollAttack(attacker, target, mult);
  if (res.miss) {
    addFloat(target.ax || S.vw * 0.65, (target.ay || S.vh * 0.45) - 50, 'MISS');
    blog(label + ' 的攻击被 ' + tname + ' 闪避了');
    if (normalAttack) {
      const remain = normalAttack.total - (performance.now() - attackClockStart);
      if (remain > 0) await sleep(remain);
    } else await sleep(opts.quick ? 80 : 230);
    return;
  }

  let dmg = res.damage;
  if (target.defending) dmg = Math.max(1, Math.round(dmg * 0.70));
  target.hp -= dmg;
  if (target.status && target.status.type === 'sleep' && dmg > 0) {
    target.status = null;
    blog(tname + ' 被攻击惊醒');
    addFloat(target.ax || S.vw * 0.65, (target.ay || S.vh * 0.45) - 50, '醒来');
  }
  addFloat(target.ax || S.vw * 0.65, (target.ay || S.vh * 0.45) - 50, '-' + dmg + (res.crit ? ' 暴击' : ''));
  blog(label + (res.crit ? ' 暴击，对 ' : ' 对 ') + tname + ' 造成 ' + dmg + ' 点伤害');
  shake(target);
  AU.sfx('sad_01');
  B.hits.push({ x: target.ax || S.vw * 0.65, y: (target.ay || S.vh * 0.45) - 30, t: performance.now() });
  if (attacker === P) {
    B.slashes.push({ x: target.ax || S.vw * 0.65, y: (target.ay || S.vh * 0.45) - 34, t: performance.now() });
  }

  const healed = applyLifesteal(attacker, dmg);
  if (healed > 0) {
    addFloat(attacker.ax || S.vw * 0.5, (attacker.ay || S.vh * 0.4) - 50, '+' + healed);
    blog(label + ' 吸血回复 ' + healed + ' 点 HP');
  }

  let pendingDeath = false;
  if (target.hp <= 0) {
    target.hp = 0;
    blog(tname + ' 倒下了');
    if (normalAttack) {
      // Do not collapse yet: stay in the hit reaction while the attacker's
      // original clip finishes, then start the actual down animation.
      pendingDeath = true; target.falling = true;
      setReact(target, 'hurt', hurtReactionMs(normalAttack, attackClockStart, performance.now()));
    } else {
      target.dead = true;
      setDown(target);
    }
  } else if (target.defending && target.set && target.set.guard && target.set.guard.length) {
    setReact(target, 'guard', null);
  } else {
    // Keep the target in its hurt reaction for the attacker's remaining full
    // clip (+ one small display grace). A pet's longer original action must
    // not leave the monster popping back to standing while the pet is still
    // finishing its wind-up/recovery frames.
    setReact(target, 'hurt', hurtReactionMs(normalAttack, attackClockStart, performance.now()));
  }

  // 投掷斧（type 18）：继承原投石的麻痹控制；25% 概率令目标下回合无法行动。
  if (!opts.noWeaponEffect && target.hp > 0 && attacker === P && isPlayerThrowAxe()) {
    if (Math.random() < THROW_AXE_PARALYSIS_CHANCE) {
      if (B.tac) {
        if (tacSetStatus(target, 'paralysis', attacker, 1, '投掷斧')) {
          addFloat(target.ax || S.vw * 0.65, (target.ay || S.vh * 0.45) - 50, '麻痹!');
          blog(tname + ' 被麻痹了');
        }
      } else {
        target.paralysis = Math.max(1, Number(target.paralysis) || 0);
        addFloat(target.ax || S.vw * 0.65, (target.ay || S.vh * 0.45) - 50, '麻痹!');
        blog(tname + ' 被麻痹了，本回合无法行动');
      }
    }
  }

  if (!opts.noCounter && target.hp > 0 && attacker && (attacker.hp || 0) > 0) {
    const counterRate = combatDerived(target).counter;
    if (counterRate > 0 && Math.random() < counterRate) {
      addFloat(target.ax || S.vw * 0.6, (target.ay || S.vh * 0.4) - 50, '反击！');
      blog(tname + ' 触发反击！');
      await sleep(180);
      await hitEnemy(target, attacker, tname, 1, { noCounter: true, counter: true });
    }
  }
  if (normalAttack) {
    // Let the complete original recovery/收招 tail play before the turn ends.
    // On a killing blow, keep the victim standing in hurt pose through that
    // tail (+80ms grace) and only then mark dead and start the falling clip.
    const remain = normalAttack.total + (pendingDeath ? 80 : 0) - (performance.now() - attackClockStart);
    if (remain > 0) await sleep(remain);
  } else await sleep(opts.quick ? 80 : 230);
  if (pendingDeath) {
    target.falling = false;
    if ((Number(target.hp) || 0) <= 0) {
      target.dead = true;
      setDown(target);
    }
  }
}

function checkVictory() {
  if (aliveEnemies().length) return false;
  victory();
  return true;
}

async function petTurn(command, targetIndex) {
  const pets = activeBattlePets().filter(pet => pet && pet.hp > 0);
  if (!pets.length) return;
  if (!command) return;
  if (command === 'defend') {
    B.petDefending = true;
    for (const pet of pets) setReact(pet, 'guard', null);
    blog(pets.map(pet => pet.name).join('、') + ' 摆出防御姿态');
    await sleep(250);
    return;
  }
  if (command === 'standby') { blog(pets.map(pet => pet.name).join('、') + ' 待机'); await sleep(250); return; }
  for (const pet of pets) {
    if (!pet || pet.hp <= 0) continue;
    let t = (targetIndex != null) ? B.enemies[targetIndex] : null;
    if (!t || t.dead) t = currentTarget();
    if (!t) return;
    if (targetIndex != null) B.target = targetIndex;
    await hitEnemy(pet, t, pet.name, 1);
    if (checkVictory()) return;
  }
}
async function enemyTurn() {
  for (const e of aliveEnemies()) {
    const pets = activeBattlePets().filter(pet => pet && pet.hp > 0);
    const pet = pets.length && Math.random() < 0.3 ? pets[Math.floor(Math.random() * pets.length)] : null;
    const hitPet = !!pet;
    const target = hitPet ? pet : P;
    if (target.pos) lunge(e, target.pos);
    await sleep(560);
    const res = rollAttack(e, target, 1);
    if (res.miss) {
      addFloat(target.pos ? target.pos.x : S.vw * 0.5, target.pos ? target.pos.y - 50 : S.vh * 0.5, 'MISS');
      blog(e.name + ' 的攻击被闪避了');
      await sleep(220);
      continue;
    }
    const guarded = hitPet ? B.petDefending : B.defending;
    const dmg = guarded ? Math.max(1, Math.round(res.damage * 0.5)) : res.damage;
    shake(target);
    const critTag = res.crit ? '（暴击）' : '';
    if (hitPet) {
      pet.hp = Math.max(0, pet.hp - dmg);
      addFloat(pet.pos.x, pet.pos.y - 50, '-' + dmg + (res.crit ? ' 暴击' : ''));
      blog(e.name + ' 攻击 ' + pet.name + critTag + '，造成 ' + dmg + ' 点伤害');
      if (pet.hp <= 0) { setDown(pet); blog(pet.name + ' 倒下了'); }
      else if (!guarded) setReact(pet, 'hurt', 380);
    } else {
      P.hp = Math.max(0, P.hp - dmg);
      addFloat(P.pos.x, P.pos.y - 60, '-' + dmg + (res.crit ? ' 暴击' : ''));
      blog(e.name + ' 攻击你' + critTag + '，造成 ' + dmg + ' 点伤害');
      if (P.hp <= 0) setDown(P);
      else if (!guarded) setReact(P, 'hurt', 380);
    }
    const healed = applyLifesteal(e, dmg);
    if (healed > 0) blog(e.name + ' 吸血回复 ' + healed + ' 点 HP');
    await sleep(220);
    if (P.hp <= 0) return;
  }
}

function captureChance(target) {
  if (!target) return 0;
  const ratio = Math.max(0, Math.min(1, 1 - target.hp / Math.max(1, target.max_hp)));
  const levelBonus = ((P.level || 1) - (target.level || 1)) * 0.02;
  return Math.max(0.02, Math.min(0.9, 0.12 + ratio * 0.6 + levelBonus));
}
async function tryCapture(target) {
  if (!target || target.dead) return false;
  const chance = captureChance(target);
  if (Math.random() < chance) {
    target.dead = true; target.captured = true;
    // Keep the wild individual's already-rolled growth (no capture reroll).
    const capturedPet = makePet(target.name, target.anim, target.level || 1, target.id, target);
    capturedPet.hp = Math.max(1, Math.min(target.hp || 1, capturedPet.max_hp));
    P.pets.push(capturedPet);
    // Captured pets join the reserve. The currently active battlefield pet and
    // its loaded sprite must NOT be replaced mid-battle.
    blog('捕捉成功！' + target.name + ' 加入了队伍（当前共 ' + P.pets.length + ' 只）');
    addFloat(target.ax || S.vw * 0.65, (target.ay || S.vh * 0.45) - 60, '捕捉成功！');
    updateHudState();
    saveGame(true);
    await sleep(450);
    return true;
  }
  blog('捕捉失败…（成功率 ' + Math.round(chance * 100) + '%）');
  setReact(P, 'fail', P.set && P.set.failMs ? P.set.failMs : 1250);
  addFloat(P.ax || S.vw * 0.3, (P.ay || S.vh * 0.5) - 55, '捕捉失败');
  await sleep(1000);
  return false;
}

function enterTargetSelect(action, skill) {
  B.pendingPlayer = { action: action, skill: skill || null, targetIndex: null };
  B.playerAiming = true;
  B.phase = 'target';
  document.getElementById('battle').classList.add('targeting');
  const labels = { attack: '请选择攻击目标：点击一个敌人', skill: '请选择技能目标：点击一个敌人', capture: '请选择捕捉目标：点击一个敌人' };
  document.getElementById('bTargetText').textContent = labels[action] || '请选择目标：点击一个敌人';
  updateHint();
}
function cancelTargetPhase() {
  if (B.phase !== 'target') return;
  B.playerAiming = false; B.pendingPlayer = null;
  document.getElementById('battle').classList.remove('targeting');
  B.phase = 'command';
  updateHint();
}
function confirmPlayerTarget(i) {
  if (B.phase !== 'target' || !B.playerAiming) return;
  B.playerAiming = false;
  B.target = i;
  document.getElementById('battle').classList.remove('targeting');
  const p = B.pendingPlayer;
  if (!p) { B.phase = 'command'; return; }
  updateHint();
  if (petAlive()) showPetPhase(p.action, p.skill, i);
  else { B.pendingPlayer = null; runTurn(p.action, p.skill, null, null, i); }
}

function isHealSkill(sk) {
  return !!(sk && (sk.code === 'MAGIC_Recovery' || sk.code === 'MAGIC_OtherRecovery' || /耐久力回复/.test(sk.description || '')));
}

function petAlive() { return activeBattlePets().some(pet => pet && pet.hp > 0); }

function showPetPhase(action, skill, targetIndex) {
  B.pendingPlayer = { action: action, skill: skill || null, targetIndex: (targetIndex == null ? null : targetIndex) };
  B.petAiming = false;
  B.phase = 'pet';
  const pet = activeBattlePets().find(p => p && p.hp > 0) || activeBattlePets()[0];
  document.getElementById('battle').classList.add('petphase');
  document.getElementById('bPetName').textContent = pet ? pet.name : '宠物';
  document.getElementById('bPetHp').textContent = pet ? ('HP ' + Math.max(0, pet.hp) + ' / ' + pet.max_hp) : '';
  document.getElementById('bPetSub').textContent = '选择本回合宠物的行动';
  document.querySelectorAll('#bPet button[data-p]').forEach(b => {
    b.disabled = b.dataset.p === 'skill';
    b.classList.remove('armed');
  });
  document.getElementById('bPetCancel').style.display = '';
  updateHint();
}

async function battleCommand(action, skill) {
  if (B.phase !== 'command' || !B.active) return;
  if (action === 'skill' && skill && isHealSkill(skill)) {
    if (P.mp < skill.mp) { blog('MP 不足，无法施放 ' + skill.name); return; }
    if (petAlive()) showPetPhase(action, skill);
    else runTurn(action, skill, null, null);
    return;
  }
  if (action === 'attack' || action === 'skill' || action === 'capture') { enterTargetSelect(action, skill); return; }
  if (action === 'flee' || !petAlive()) return runTurn(action, skill, null, null);
  showPetPhase(action, skill);
}

async function choosePetAction(cmd) {
  if (B.phase !== 'pet') return;
  if (cmd === 'attack') {
    B.petAiming = true;
    document.getElementById('bPetSub').textContent = '请点击一个敌人，宠物将攻击它';
    document.querySelectorAll('#bPet button[data-p]').forEach(b => b.classList.toggle('armed', b.dataset.p === 'attack'));
    return;
  }
  if (cmd === 'defend' || cmd === 'standby') await finishPetCommand(cmd, null);
}

async function finishPetCommand(cmd, targetIndex) {
  if (B.phase !== 'pet' || !B.pendingPlayer) return;
  const pending = B.pendingPlayer;
  B.pendingPlayer = null;
  B.petAiming = false;
  document.getElementById('battle').classList.remove('petphase');
  await runTurn(pending.action, pending.skill, cmd, targetIndex, pending.targetIndex == null ? null : pending.targetIndex);
}

function cancelPetPhase() {
  if (B.phase !== 'pet') return;
  B.pendingPlayer = null; B.petAiming = false;
  document.getElementById('battle').classList.remove('petphase');
  B.phase = 'command';
  updateHint();
}

async function runTurn(action, skill, petCmd, petTargetIndex, playerTargetIndex) {
  if (!B.active) return;
  setBusy(true);
  B.defending = false; B.petDefending = false;
  if (P.react) P.react = null;
  for (const pet of activeBattlePets()) if (pet.react) pet.react = null;
  let target = (playerTargetIndex != null) ? B.enemies[playerTargetIndex] : null;
  if (!target || target.dead) target = currentTarget();
  if (action === 'attack') {
    await hitEnemy(P, target, '你', 1, isPlayerThrowAxe() ? { throwAxe: true } : undefined);
  } else if (action === 'skill') {
    const cost = skill ? skill.mp : 5;
    if (isHealSkill(skill)) {
      if (P.mp >= cost) {
        P.mp -= cost;
        const before = P.hp;
        P.hp = Math.min(P.maxhp, P.hp + Math.max(0, skill.power || 0));
        const healed = P.hp - before;
        blog('你施放 ' + skill.name + '，回复 ' + healed + ' HP');
        addFloat(P.pos.x, P.pos.y - 60, '+' + healed);
        await sleep(450);
      } else blog('MP 不足，无法施放 ' + (skill ? skill.name : '技能'));
    } else {
      const mult = skill ? (1.4 + Math.min(1.2, skill.power / 60)) : 1.8;
      const name = skill ? skill.name : '技能';
      if (P.mp >= cost) { P.mp -= cost; blog('你施放 ' + name); await hitEnemy(P, target, '你·' + name, mult); }
      else { blog('MP 不足，只能普通攻击'); await hitEnemy(P, target, '你', 1, isPlayerThrowAxe() ? { throwAxe: true } : undefined); }
    }
  } else if (action === 'item') {
    if (P.potions > 0) { P.potions--; P.hp = Math.min(P.maxhp, P.hp + 25); blog('使用药草，回复 25 HP'); }
    else blog('没有药草了');
    await sleep(250);
  } else if (action === 'defend') {
    B.defending = true;
    setReact(P, 'guard', null);
    blog('你摆出防御姿态');
    await sleep(250);
  } else if (action === 'capture') {
    await tryCapture(target);
  } else if (action === 'flee') {
    if (Math.random() < 0.55) {
      blog('成功逃离战斗');
      await sleep(500);
      endBattle();
      return;
    }
    blog('逃跑失败');
    await sleep(250);
  }
  updateHint();
  if (checkVictory()) return;
  await sleep(220);
  await petTurn(petCmd, petTargetIndex);
  if (checkVictory()) return;
  await sleep(200);
  await enemyTurn();
  if (P.hp <= 0) { defeat(); return; }
  if (checkVictory()) return;
  B.defending = false; B.petDefending = false;
  if (P.react) P.react = null;
  for (const pet of activeBattlePets()) if (pet.react) pet.react = null;
  for (const e of B.enemies) if (e.react) e.react = null;
  setBusy(false);
  updateHint();
  document.getElementById('bBadge').textContent =
    'Lv' + P.level + ' · HP ' + P.hp + '/' + P.maxhp + ' · MP ' + P.mp + ' · 金币 ' + P.gold;
}

function materialLevelForMonster(level) {
  return Math.max(1, Math.min(11, Math.ceil((Number(level) || 1) / 10)));
}
function materialDropForEnemy(enemy) {
  if (!enemy || enemy.captured) return null;
  const names = (MONSTER_DROPS && MONSTER_DROPS.monsters && MONSTER_DROPS.monsters[String(enemy.id)]) || [];
  const catalog = (MATERIAL_CATALOG && MATERIAL_CATALOG.categories) || [];
  const eligible = names.map(name => catalog.find(category => category.name === name)).filter(Boolean);
  if (!eligible.length) return null;
  const boss = /头目|BOSS/i.test(enemy.name || '');
  if (!boss && Math.random() >= MATERIAL_DROP_CHANCE) return null;
  const category = eligible[Math.floor(Math.random() * eligible.length)];
  const level = materialLevelForMonster(enemy.level);
  const entry = (category.levels || []).find(item => item.level === level);
  if (!entry) return null;
  return { itemId: entry.itemId, name: entry.itemName, category: category.name, level };
}
function addMaterialDrop(drop) {
  if (!drop) return;
  if (!Array.isArray(P.inventory)) P.inventory = [];
  const entry = P.inventory.find(x => x && x.id === drop.itemId);
  if (entry) entry.count += 1;
  else P.inventory.push({ id: drop.itemId, count: 1 });
  if (!M.items) M.items = {};
  if (!M.items[drop.itemId]) {
    const meta = materialMetaForId(drop.itemId);
    if (meta) M.items[drop.itemId] = meta;
  }
}
async function victory() {
  B.phase = 'over';
  let exp = 0, gold = 0;
  for (const e of B.enemies) { exp += e.level * 3; gold += e.level * 2; }
  P.exp += exp; P.gold += gold;
  const dropped = {};
  for (const e of B.enemies) {
    const drop = materialDropForEnemy(e);
    if (!drop) continue;
    addMaterialDrop(drop);
    if (!dropped[drop.itemId]) dropped[drop.itemId] = { name: drop.name, count: 0 };
    dropped[drop.itemId].count += 1;
  }
  const dropSummary = Object.values(dropped).map(x => x.name + '×' + x.count).join('、');
  blog('战斗胜利！获得 ' + exp + ' 经验、' + gold + ' 金币' + (dropSummary ? '；素材：' + dropSummary : ''));
  for (const pet of P.pets) {
    pet.exp = (pet.exp || 0) + exp;
    pet.next = pet.next || Math.round(pet.level * 10);
    while (pet.exp >= pet.next) {
      pet.exp -= pet.next;
      pet.level += 1;
      pet.next = Math.max(1, Math.round(pet.next * 1.5));
      if (familyForAnim(pet.anim)) applyFamilyStats(pet, true);
      else { pet.max_hp += 4; pet.hp = pet.max_hp; pet.attack += 1; pet.defence += 1; pet.agility += 1; }
      blog(pet.name + ' 获得经验，升到 Lv' + pet.level);
    }
  }
  while (P.exp >= P.next) {
    P.exp -= P.next;
    P.level++;
    P.next = Math.round(P.next * 1.6);
    P.points = (P.points || 0) + 3;
    P.mp = P.maxmp;
    recalcPlayerStats({ fullHeal: true });
    blog('升级！现在是 Lv' + P.level + '，获得 3 点属性点，可在人物面板分配');
  }
  document.getElementById('bBadge').textContent =
    'Lv' + P.level + ' · HP ' + P.hp + '/' + P.maxhp + ' · MP ' + P.mp + ' · 金币 ' + P.gold;
  saveGame(true);
  await sleep(1200);
  endBattle();
}

async function defeat() {
  B.phase = 'over';
  P.hp = 1;
  blog(__DEFEAT_MESSAGE__);
  await sleep(1000);
  endBattle();
  await loadMap(__START_MAP_ID__);
}

function endBattle() {
  hideUnitTooltip(); B.hoverBoxes = [];
  document.body.classList.remove('inbattle');
  AU.bgm(bgmForMap(S.mapId));
  B.active = false;
  P.hp = P.maxhp; P.mp = P.maxmp; P.paralysis = 0;
  (P.pets || []).forEach(pet => { pet.hp = pet.max_hp; delete pet.downAt; pet.paralysis = 0; if (pet.react) pet.react = null; });
  delete P.downAt; if (P.react) P.react = null;
  B.floats = []; B.boom = null; B.arrows = []; B.axeThrows = [];
  document.getElementById('battle').classList.remove('on');
  document.getElementById('battle').classList.remove('petphase');
  document.getElementById('battle').classList.remove('targeting');
  B.pendingPlayer = null; B.petAiming = false; B.playerAiming = false;
  B.tac = null;
  B.intro = null; B.introSnapshot = null;
  B.occluderFade = new Map();
  document.getElementById('battle').classList.remove('tactics');
  updateHudState();
  saveGame(true);
  S.encCooldown = 3;
  S.last = performance.now();
}

// Battle ground grid: same isometric projection as the world map (tileAnchor).
// e / s are battle-local tile coordinates; every unit's anchor is a grid point.
// v8.81: rectangular screen-shaped board in (u=e+s,v=s-e) space. Cells stay
// diamonds (u,v same parity), so the outer border is a jagged diamond rim.
const BATTLE_BOARD_R = 6; // legacy numeric naming only; real bounds are TAC_U/TAC_V
const TAC_U = 13, TAC_V = 9; // 27x19 checker lattice -> 257 diamonds, rectangle ~1.87:1
const BATTLE_SHOW_GRID = true;
// Formation rules (original SA battle layout).
// Two rows per side: enemy front = s=-3, enemy back = s=-5;
// our front = row 11 (s=4), our back = row 13 (s=6).
// Each row has up to five posts C,E,G,I,K (e = -4,-2,0,2,4), with an empty
// column between adjacent posts. n -> symmetric subset, centre first then pairs:
const BATTLE_ROW = { enemyFront: -3, enemyBack: -5, ourFront: 4, ourBack: 6 };
const BATTLE_SYMMETRIC_COLUMNS = [
  [], [0], [-2, 2], [0, -2, 2], [-4, -2, 2, 4], [0, -2, 2, -4, 4]
];
// Monsters: fill the whole front row (3) before placing any in the back row (1).
function battleEnemySlots(n) {
  const total = Math.max(0, Math.min(10, Math.floor(n) || 0));
  const out = [];
  const front = Math.min(5, total);
  for (const e of BATTLE_SYMMETRIC_COLUMNS[front]) out.push({ e: e, s: BATTLE_ROW.enemyFront });
  for (const e of BATTLE_SYMMETRIC_COLUMNS[total - front]) out.push({ e: e, s: BATTLE_ROW.enemyBack });
  return out;
}
// Party side (our team, or a hostile player): pets in the front row, people behind.
function battlePartySlots(peopleCount, petCount, hostile) {
  const frontS = hostile ? BATTLE_ROW.enemyFront : BATTLE_ROW.ourFront;
  const backS = hostile ? BATTLE_ROW.enemyBack : BATTLE_ROW.ourBack;
  const cols = n => BATTLE_SYMMETRIC_COLUMNS[Math.max(0, Math.min(5, n))];
  return {
    pets: cols(petCount).map(e => ({ e: e, s: frontS })),
    people: cols(peopleCount).map(e => ({ e: e, s: backS }))
  };
}
// Our current party: up to two active pets in front, the person behind.
const BATTLE_ACTIVE_PET_LIMIT = 2;
function activeBattlePets() {
  return (P.pets || []).slice(0, BATTLE_ACTIVE_PET_LIMIT).filter(Boolean);
}
function resetBattlePetCache() {
  B.petSet = null; B.petSprite = null; B.petScale = 1; B.petAnim = 0;
  B.petSets = []; B.petSprites = []; B.petScales = []; B.petAnims = [];
  for (const pet of (P.pets || [])) {
    if (!pet) continue;
    delete pet._battleSet;
    delete pet._battleSprite;
    delete pet._battleAnim;
    delete pet._battleScale;
  }
}
const OUR_PARTY_SLOTS = battlePartySlots(1, BATTLE_ACTIVE_PET_LIMIT, false);
let BATTLE_GRID_SCALE = 1.57058; // fitted dynamically for the rectangular board at each battle
const BATTLE_CELL_SIZE_BOOST = 1.21; // two stacked +10% enlargements after viewport fitting
// v8.44: the 暴暴/暴龙 family's head reaches into the next cell. Pull only these sprites
// a little opposite their facing direction (drawing offset only; grid/occupancy unchanged).
const TYRANT_ANIMS = new Set([100371, 100372, 100373, 100374]);
const TYRANT_PULLBACK = { 1: { x: 14, y: -10 }, 3: { x: 14, y: 10 }, 5: { x: -14, y: 10 }, 7: { x: -14, y: -10 } };
function tyrantDrawShift(u) {
  return u && TYRANT_ANIMS.has(u.anim) && TYRANT_PULLBACK[u.dir] ? TYRANT_PULLBACK[u.dir] : null;
}
const BATTLE_GRID_CY = 0.5;
function battleGridAnchor(e, s) {
  return { x: S.vw * 0.5 + (e + s) * HALF_W * BATTLE_GRID_SCALE,
           y: S.vh * BATTLE_GRID_CY + (s - e) * HALF_H * BATTLE_GRID_SCALE };
}
function battleUnitAnchor(u) {
  const w = u && u.walk;
  if (!w) return battleGridAnchor(u.ge, u.gs);
  let t = (performance.now() - w.start) / Math.max(1, w.dur);
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  const a = battleGridAnchor(w.fx, w.fy), b = battleGridAnchor(w.tx, w.ty);
  return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t };
}
// ---------- v8.81 terrain rectangular boards ----------
const TAC_THEME_INFO = {
  grass: {label:'草原', base:'rgba(82,139,74,.28)', alt:'rgba(194,235,147,.15)', edge:'rgba(42,80,37,.50)', rock:'#8f978b', tree:'#4f8a4d'},
  sand:  {label:'沙漠', base:'rgba(196,158,91,.34)', alt:'rgba(255,230,164,.18)', edge:'rgba(126,91,42,.50)', rock:'#b39b79', tree:'#789957'},
  snow:  {label:'雪原', base:'rgba(188,222,231,.34)', alt:'rgba(246,255,255,.25)', edge:'rgba(87,124,148,.48)', rock:'#9aafbf', tree:'#4f7b76'},
  cave:  {label:'岩洞', base:'rgba(84,83,88,.52)', alt:'rgba(167,157,143,.17)', edge:'rgba(28,29,35,.72)', rock:'#777b82', tree:'#5b7168'},
  lava:  {label:'火山', base:'rgba(119,62,48,.45)', alt:'rgba(248,151,73,.19)', edge:'rgba(60,25,22,.68)', rock:'#6d504a', tree:'#805c45'},
  water: {label:'水滨', base:'rgba(69,139,151,.38)', alt:'rgba(182,239,228,.19)', edge:'rgba(32,77,92,.56)', rock:'#8aa7a4', tree:'#4f9584'}
};
// v8.83: blocking props are the retail game's own textures, not vector icons.
// [styled ADRN frame index, original logical width, original logical height].
// Trees are intentionally rendered small (<=56px tall) even when their source
// texture is large. Ponds use original water/lava ground tiles (tile id).
const BATTLE_PROP_ART = {
  grass: {
    tree:[[4785,84,67], [4786,84,72], [5003,124,149]],
    rock:[[5727,72,59], [5728,52,60], [5738,84,89]],
    pond:[[193,64,47], [194,64,47]]
  },
  sand: {
    tree:[[4916,148,178], [4847,124,176], [4849,120,170]],
    rock:[[5727,72,59], [5730,64,89], [5738,84,89]],
    pond:[[193,64,47]]
  },
  snow: {
    tree:[[4929,132,147], [4932,112,140], [4931,112,140], [4926,116,146]],
    rock:[[5730,64,89], [5728,52,60], [5738,84,89]],
    pond:[[194,64,47]]
  },
  cave: {
    tree:[[5599,48,58], [5600,44,55], [5601,52,51]], // original cave crystal clusters
    rock:[[5730,64,89], [5727,72,59], [5738,84,89], [5456,84,91]],
    pond:[[194,64,47]]
  },
  lava: {
    tree:[[4927,116,146], [4933,112,140], [4930,132,147]], // warm/autumn trees
    rock:[[5730,64,89], [5727,72,59], [5456,84,91]],
    pond:[[4208,64,47]] // original red-orange volcanic ground tile
  },
  water: {
    tree:[[4785,84,67], [4786,84,72], [5003,124,149]],
    rock:[[5730,64,89], [5728,52,60], [5738,84,89]],
    pond:[[193,64,47], [194,64,47]]
  }
};
// v8.85: real-map battle patches. Each variant is an actual board-shaped
// rectangle cut from map1000: ground layer, every upright/flat object and the
// original passability are copied one-for-one at the same relative offsets.
// Coordinates are the map (e,s) corresponding to battle-local (0,0).
const BATTLE_REAL_PATCHES = {
  1000: { label:'萨姆吉尔村外', variants:[
    {e:132, s:89, name:'林间石畔'},
    {e:138, s:95, name:'林边水湾'},
    {e:139, s:95, name:'湖畔古树'},
    {e:88,  s:34, name:'北岸树影'},
    {e:137, s:95, name:'林间空地'}
  ] },
  // v8.97: wild encounters use genuinely wild map100 patches only. The old
  // village-exterior crops were rejected: they could include fences, walls and
  // village edge structures. These ten origins are far from all five villages,
  // have no NPC/warp in or around the crop, and contain only natural objects
  // (trees, rocks, plants, water, sand). Selection follows the battle theme.
  100: { label:'大岛荒野', variants:[
    {e:415, s:414, theme:'grass', name:'远林水岸'},
    {e:370, s:453, theme:'grass', name:'西林水湾'},
    {e:585, s:345, theme:'grass', name:'北林石岸'},
    {e:432, s:517, theme:'grass', name:'荒野水岸'},
    {e:81,  s:516, theme:'grass', name:'西境浅湾'},
    {e:300, s:456, theme:'sand', name:'沙林树影'},
    {e:448, s:248, theme:'sand', name:'沙海绿洲'},
    {e:544, s:492, theme:'sand', name:'沙岸水湾'},
    {e:432, s:460, theme:'sand', name:'赤沙疏林'},
    {e:664, s:588, theme:'sand', name:'长滩水境'}
  ] }
};
const BATTLE_REAL_WATER_TILES = new Set([61,193,194,195,196,300,302,303,304,305,306,312,314,315,316,317,318,324,326,327,328,329,330,331,336,338,339,340,341,342,348,350,351,352,353,354,409,410,411,412,574,575,576,577,578,579,580,583,587,595,597,599,607,609,611,2252,2253,2254,2255,2256,2257,2258,2259,2260,2261,2262,2263,2264,2266,2267,2268,2269,2270,2271,2272,2273,2274,2275,2276,2277,2278,2279,2280,2281,2282,2283,2284,2285,2286,2287,2288,2289,2290,2291,2292,2293,2294,2295,2296,3129,3130,6055,6057,6059,6063,6065,6069,6071,6073,6075,6076,6077,6087,6088,6089,6091,6099,6100,6103,6105,6111,6112,6122,6123,6124,6125,6728,6729,6730,6731,6740,6741,6742,6743,6745,6751,6752,6753,6754,6755]);
const BATTLE_REAL_TREE_IDS = new Set([11020,11021,11022,11023,11024,11025,11026,11027,11028,11029,11030,11031,11032,11033,11034,11035,11036,11037,11200,11201,11202,11314,10018]);
const BATTLE_REAL_ROCK_IDS = new Set([10019,10020,10021,10200,10201,10202,12905,12906,12910,12918]);
const BATTLE_PROP_CACHE = new Map();
let TAC_BOARD = null;
let BATTLE_CELL_NAMES = new Map();
const TAC_BOARD_CELLS = (() => {
  const out = [];
  for (let v = -TAC_V; v <= TAC_V; v++) for (let u = -TAC_U; u <= TAC_U; u++) {
    if (((u - v) & 1) !== 0) continue;
    out.push({ e:(u - v) / 2, s:(u + v) / 2, u:u, v:v, key:(u - v) / 2 + ',' + (u + v) / 2 });
  }
  return out;
})();
function tacBoardHas(e, s) { return !!TAC_BOARD && TAC_BOARD.keys.has(e + ',' + s); }
function tacBoardCell(e, s) { return TAC_BOARD && TAC_BOARD.byKey.get(e + ',' + s); }
function tacUv(v, u) { return { e:(u - v) / 2, s:(u + v) / 2 }; }

function tacSeedRng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const TAC_BOARDS = {};
function tacBoardsFor(theme) {
  if (TAC_BOARDS[theme]) return TAC_BOARDS[theme];
  const themes = Object.keys(TAC_THEME_INFO); const baseSeed = 0x5A17 + themes.indexOf(theme) * 1009;
  const slots = battleEnemySlots(5).concat(OUR_PARTY_SLOTS.people, OUR_PARTY_SLOTS.pets).map(p => p.e + ',' + p.s);
  const reserved = new Set(slots);
  const variants = [];
  for (let vi = 0; vi < 5; vi++) {
    const rnd = tacSeedRng(baseSeed + vi * 7919 + 37);
    const types = theme === 'grass' ? ['tree','rock','tree','rock','pond'] :
      theme === 'sand' ? ['rock','rock','pond','tree','rock'] :
      theme === 'snow' ? ['tree','rock','pond','tree','rock'] :
      theme === 'cave' ? ['rock','rock','rock','pond','tree'] :
      theme === 'lava' ? ['rock','rock','pond','tree','rock'] : ['pond','tree','rock','pond','tree'];
    const pool = TAC_BOARD_CELLS.filter(c => !reserved.has(c.key) && Math.abs(c.v) < TAC_V - 1 && Math.abs(c.u) < TAC_U - 1);
    let obstacles = [], ok = false;
    for (let attempt = 0; attempt < 30 && !ok; attempt++) {
      const chosen = new Map(), want = 11 + vi % 4 + (theme === 'cave' ? 3 : 0);
      while (chosen.size < want) { const c = pool[Math.floor(rnd() * pool.length)]; if (!chosen.has(c.key)) chosen.set(c.key, Object.assign({type:types[chosen.size % types.length]}, c)); }
      obstacles = [...chosen.values()]; const blocked = chosen;
      const start = slots[slots.length - 2]; const seen = new Set([start]); const q = [start];
      while (q.length) { const k = q.pop(), c = blocked.get(k) || tacBoardCell(+k.split(',')[0], +k.split(',')[1]); if (!c) continue; for (const [de,ds] of TAC_DIRS) { const nk = (c.e + de) + ',' + (c.s + ds); if (blocked.has(nk) || seen.has(nk) || !tacBoardHas(c.e + de, c.s + ds)) continue; seen.add(nk); q.push(nk); } }
      ok = slots.every(k => seen.has(k)) && seen.size === TAC_BOARD_CELLS.length - blocked.size;
    }
    const deco = []; const used = new Set(obstacles.map(o => o.key));
    for (let d = 0; d < 12; d++) { const c = pool[Math.floor(rnd() * pool.length)]; if (used.has(c.key) || reserved.has(c.key) || deco.some(x => x.key === c.key)) continue; deco.push(Object.assign({}, c)); used.add(c.key); }
    variants.push({ theme:theme, variant:vi, obstacles:obstacles, decor:deco });
  }
  return TAC_BOARDS[theme] = variants;
}
function prepareBattleBoard(theme, variant) {
  theme = TAC_THEME_INFO[theme] ? theme : 'grass';
  // Fit the screen-shaped rectangle first, then enlarge every cell by the stacked boost.
  const fitScale = Math.max(1.05, Math.min(1.85,
    S.vw * 0.94 / ((2 * TAC_U + 2) * HALF_W), S.vh * 0.76 / ((2 * TAC_V + 2) * HALF_H)));
  BATTLE_GRID_SCALE = fitScale * BATTLE_CELL_SIZE_BOOST;
  B.occluderFade = new Map();
  TAC_BOARD = { theme:theme, variant:variant, cells:TAC_BOARD_CELLS, keys:new Set(TAC_BOARD_CELLS.map(c => c.key)),
    byKey:new Map(TAC_BOARD_CELLS.map(c => [c.key, c])), obstacles:[], decor:[] };
  const realDef = BATTLE_REAL_PATCHES[S.mapId];
  if (realDef) {
    const themed = realDef.variants.filter(v => !v.theme || v.theme === theme);
    const group = themed.length ? themed : realDef.variants;
    const vi = Math.floor(Number(variant) || 0) % group.length;
    const pv = group[vi];
    TAC_BOARD.variant = vi;
    TAC_BOARD.realPatch = { e:pv.e, s:pv.s, name:pv.name, label:realDef.label, mapId:S.mapId };
    TAC_BOARD.realGround = []; TAC_BOARD.realObjects = [];
    for (const c of TAC_BOARD_CELLS) {
      const me = pv.e + c.e, ms = pv.s + c.s, index = ms * S.W + me;
      const g = Number(S.layers[0][index]), o = Number(S.layers[1][index]);
      const depth = c.s - c.e, base = { e:c.e, s:c.s, mapE:me, mapS:ms, depth:depth };
      if (g > 99) TAC_BOARD.realGround.push(Object.assign({ tid:g }, base));
      if (o > 99) TAC_BOARD.realObjects.push(Object.assign({ tid:o }, base));
      if (S.block && S.block[index]) {
        const type = BATTLE_REAL_TREE_IDS.has(o) ? 'tree' : (BATTLE_REAL_ROCK_IDS.has(o) ? 'rock' :
          (BATTLE_REAL_WATER_TILES.has(g) ? 'pond' : 'prop'));
        TAC_BOARD.obstacles.push({ e:c.e, s:c.s, type:type, mapE:me, mapS:ms });
      }
    }
    // A multi-cell object may be anchored just beyond the crop but cover
    // cells inside it. Copy those blocking objects too at their original map
    // offsets (using their real occE/occS footprint) so every real blocked
    // cell has its visible source object and no invisible wall is created.
    const minLE = Math.min(...TAC_BOARD_CELLS.map(c => c.e));
    const maxLE = Math.max(...TAC_BOARD_CELLS.map(c => c.e));
    const minLS = Math.min(...TAC_BOARD_CELLS.map(c => c.s));
    const maxLS = Math.max(...TAC_BOARD_CELLS.map(c => c.s));
    for (let ls = minLS - 16; ls <= maxLS + 16; ls++) for (let le = minLE - 16; le <= maxLE + 16; le++) {
      if (tacBoardHas(le, ls)) continue; // anchors inside were copied above
      const me = pv.e + le, ms = pv.s + ls;
      if (me < 0 || ms < 0 || me >= S.W || ms >= S.H) continue;
      const o = Number(S.layers[1][ms * S.W + me]);
      if (o <= 99) continue;
      const meta = S.tileMeta && S.tileMeta[String(o)];
      if (!meta || Number(meta[4]) !== 1) continue; // only blocking objects
      const fw = Math.max(1, Number(meta[6]) || 1), fd = Math.max(1, Number(meta[7]) || 1);
      let touches = false;
      for (let yy = ls; yy >= ls - fd + 1 && !touches; yy--)
        for (let xx = le; xx <= le + fw - 1; xx++) if (tacBoardHas(xx, yy)) { touches = true; break; }
      if (touches) TAC_BOARD.realObjects.push({ tid:o, e:le, s:ls, mapE:me, mapS:ms,
        depth:ls - le, source:'outside-footprint' });
    }
    TAC_BOARD.propSource = realDef.label + '·' + pv.name;
    TAC_BOARD.decor = [];
  } else {
    const boards = tacBoardsFor(theme); const chosen = boards[variant] || boards[0];
    TAC_BOARD.obstacles = chosen.obstacles.map(c => Object.assign({}, c));
    TAC_BOARD.decor = chosen.decor.map(c => Object.assign({}, c));
    TAC_BOARD.variant = chosen.variant;
  }
  BATTLE_CELL_NAMES = new Map(TAC_BOARD_CELLS.map(c => [c.key, String.fromCharCode(65 + c.u + TAC_U) + (c.v + TAC_V + 1)]));
}
function battlePropArtKey(art) { return art.tile != null ? ('tile:' + art.tile) : ('unit:' + art.ix); }
function battlePropArtUrl(art) {
  return art.tile != null ? ('/api/play/tile/' + art.tile + '.png?v=877') : ('/api/play/unit-image/' + art.ix + '.png?v=856');
}
async function preloadBattlePropArt() {
  if (!TAC_BOARD) return;
  if (TAC_BOARD.realPatch) {
    const ids = new Set();
    for (const g of TAC_BOARD.realGround) ids.add(g.tid);
    for (const o of TAC_BOARD.realObjects) ids.add(o.tid);
    await Promise.all([...ids].map(tid => ensureTile(String(tid))));
    return;
  }
  const pools = BATTLE_PROP_ART[TAC_BOARD.theme] || BATTLE_PROP_ART.grass;
  TAC_BOARD.obstacles.forEach((o, i) => {
    const pool = pools[o.type] || pools.rock;
    const raw = pool[(TAC_BOARD.variant * 3 + i) % pool.length];
    const pond = pool === pools.pond;
    o.art = pond
      ? { tile:raw[0], w:raw[1], h:raw[2] }
      : { ix:raw[0], w:raw[1], h:raw[2] };
  });
  TAC_BOARD.propSource = '地貌·' + (TAC_THEME_INFO[TAC_BOARD.theme] || TAC_THEME_INFO.grass).label;
  const jobs = new Map();
  for (const o of TAC_BOARD.obstacles) {
    const key = battlePropArtKey(o.art);
    if (!BATTLE_PROP_CACHE.has(key) && !jobs.has(key)) {
      jobs.set(key, loadImage(battlePropArtUrl(o.art)).then(im => { if (im) BATTLE_PROP_CACHE.set(key, im); return im; }));
    }
  }
  await Promise.all([...jobs.values()]);
}
function tacObstacleAt(e, s) {
  return !!(TAC_BOARD && TAC_BOARD.obstacles && TAC_BOARD.obstacles.some(o => o.e === e && o.s === s));
}
function drawBattleGroundGrid() {
  if (!TAC_BOARD) return;
  const info = TAC_THEME_INFO[TAC_BOARD.theme] || TAC_THEME_INFO.grass;
  const isNear = (e, s) => tacBoardHas(e, s);
  if (TAC_BOARD.realPatch) {
    // Faithful crop: every ground cell uses the exact original texture from
    // its source map coordinate, at the same relative offsets as that map.
    drawRealBattleGroundTextures();
  } else {
    // Rectangle body of jagged diamond cells: a soft biome-colored tint.
    for (const c of TAC_BOARD_CELLS) {
      const a = battleGridAnchor(c.e - 0.5, c.s - 0.5), b = battleGridAnchor(c.e + 0.5, c.s - 0.5);
      const d = battleGridAnchor(c.e + 0.5, c.s + 0.5), f = battleGridAnchor(c.e - 0.5, c.s + 0.5);
      ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.lineTo(d.x,d.y); ctx.lineTo(f.x,f.y); ctx.closePath();
      ctx.fillStyle = ((c.u + c.v) & 2) ? info.alt : info.base; ctx.fill();
    }
  }
  // Inner diamond grid.
  ctx.save(); ctx.lineWidth = 0.8; ctx.strokeStyle = info.edge;
  for (const c of TAC_BOARD_CELLS) {
    const a = battleGridAnchor(c.e - 0.5, c.s - 0.5), b = battleGridAnchor(c.e + 0.5, c.s - 0.5);
    const d = battleGridAnchor(c.e + 0.5, c.s + 0.5), f = battleGridAnchor(c.e - 0.5, c.s + 0.5);
    ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.lineTo(d.x,d.y); ctx.lineTo(f.x,f.y); ctx.closePath(); ctx.stroke();
  }
  ctx.restore();
  // Jagged outer boundary: stroke only edges whose neighbouring board cell is absent.
  ctx.save(); ctx.lineWidth = 2.4; ctx.strokeStyle = 'rgba(25,30,22,.50)'; ctx.lineJoin = 'round';
  const edge = (p, q) => { ctx.beginPath(); ctx.moveTo(p.x,p.y); ctx.lineTo(q.x,q.y); ctx.stroke(); };
  for (const c of TAC_BOARD_CELLS) {
    const L = battleGridAnchor(c.e - 0.5, c.s - 0.5), T = battleGridAnchor(c.e + 0.5, c.s - 0.5);
    const R = battleGridAnchor(c.e + 0.5, c.s + 0.5), B = battleGridAnchor(c.e - 0.5, c.s + 0.5);
    if (!tacBoardHas(c.e + 1, c.s)) edge(T, R);
    if (!tacBoardHas(c.e - 1, c.s)) edge(L, B);
    if (!tacBoardHas(c.e, c.s + 1)) edge(R, B);
    if (!tacBoardHas(c.e, c.s - 1)) edge(L, T);
  }
  ctx.strokeStyle = 'rgba(255,238,185,.68)'; ctx.lineWidth = 1.15;
  for (const c of TAC_BOARD_CELLS) {
    const L = battleGridAnchor(c.e - 0.5, c.s - 0.5), T = battleGridAnchor(c.e + 0.5, c.s - 0.5);
    const R = battleGridAnchor(c.e + 0.5, c.s + 0.5), B = battleGridAnchor(c.e - 0.5, c.s + 0.5);
    if (!tacBoardHas(c.e + 1, c.s)) edge(T, R);
    if (!tacBoardHas(c.e - 1, c.s)) edge(L, B);
    if (!tacBoardHas(c.e, c.s + 1)) edge(R, B);
    if (!tacBoardHas(c.e, c.s - 1)) edge(L, T);
  }
  ctx.restore();
  if (TAC_BOARD.realPatch) drawRealBattleObjectLayer(realBattleObjectLayers().decals);
  else drawBattleDecor(info);
}
function drawRealBattleGroundTextures() {
  const sc = BATTLE_GRID_SCALE;
  const ground = TAC_BOARD.realGround.slice().sort((a, b) => (a.depth - b.depth) || (a.mapS - b.mapS));
  ctx.save();
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
  for (const g of ground) {
    const t = S.tiles[g.tid]; if (!t) continue;
    const p = battleGridAnchor(g.e, g.s);
    ctx.drawImage(t.img, Math.round(p.x + t.ox * sc), Math.round(p.y + t.oy * sc),
      Math.round(t.w * sc), Math.round(t.h * sc));
  }
  ctx.restore();
}
function realBattleObjectLayers() {
  const sc = BATTLE_GRID_SCALE;
  const decals = [], parts = [];
  for (const o of TAC_BOARD.realObjects) {
    const t = S.tiles[o.tid]; if (!t) continue;
    const p = battleGridAnchor(o.e, o.s);
    const part = { tid:o.tid, img:t.img, x:Math.round(p.x + t.ox * sc), y:Math.round(p.y + t.oy * sc),
      w:Math.round(t.w * sc), h:Math.round(t.h * sc), depth:o.depth, mapS:o.mapS,
      e:o.e, s:o.s, sx:p.x, sy:p.y, ax:Math.max(1, t.occE || 1), ay:Math.max(1, t.occS || 1),
      prio:t.prio || 0, hit:t.hit };
    if (t.hit !== 0 && (t.prio || 0) === 3) decals.push(part); else parts.push(part);
  }
  const cmp = (a, b) => (a.depth - b.depth) || (a.mapS - b.mapS);
  decals.sort(cmp); parts.sort(cmp);
  return { decals:decals, parts:parts };
}
function drawRealBattleObjectLayer(parts) {
  if (!parts || !parts.length) return;
  ctx.save();
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
  for (const part of parts) {
    ctx.globalAlpha = part.fadeAlpha == null ? 1 : part.fadeAlpha;
    ctx.drawImage(part.img, part.x, part.y, part.w, part.h);
  }
  ctx.globalAlpha = 1;
  ctx.restore();
}
// Same original map.cpp checkPrioPartsVsChar rule as world `partCoversChar`,
// evaluated in scaled battle coordinates. Upright objects (large tree crowns,
// rocks, huts) are therefore interleaved with actors instead of always
// painted underneath them.
function battlePartCoversUnit(part, actor) {
  if (part.hit !== 0 && part.prio === 3) return false;
  const behind = actor.gridE > part.e && actor.gridS < part.s;
  if (part.prio === 1) return behind;
  if (behind) return true;
  const halfH = HALF_H * BATTLE_GRID_SCALE;
  if (actor.ax > part.sx) return part.sy - (part.ax - 1) * halfH > actor.ay;
  if (actor.ax < part.sx) return part.sy - (part.ay - 1) * halfH > actor.ay;
  return part.sy > actor.ay;
}
function battleAttachmentForUnits(units) {
  const layers = realBattleObjectLayers();
  const attached = units.map(() => []);
  const behind = [];
  for (const part of layers.parts) {
    let front = -1;
    for (let j = 0; j < units.length; j++) if (battlePartCoversUnit(part, units[j])) front = j;
    if (front < 0) behind.push(part); else { attached[front].push(part); part.afterUnit = front; }
  }
  return { behind:behind, attached:attached };
}

function battleUnitMask(unit) {
  if (!unit || !unit.fr) return null;
  return imageAlphaMask(unit.fr.im,
    Math.round(unitFrameW(unit.fr) * unit.sc),
    Math.round(unitFrameH(unit.fr) * unit.sc), unit.fr);
}

function battlePartOverlapsUnit(part, unit, unitMask) {
  if (!unit) return false;
  const ux = Math.round(unit.dx), uy = Math.round(unit.dy);
  const uw = unit.fr ? Math.round(unitFrameW(unit.fr) * unit.sc)
    : (unit.kind === 'enemy' ? 52 : (unit.kind === 'pet' ? 40 : 0));
  const uh = unit.fr ? Math.round(unitFrameH(unit.fr) * unit.sc)
    : (unit.kind === 'enemy' ? 74 : (unit.kind === 'pet' ? 52 : 0));
  if (!uw || !uh) return false;
  const px = Math.round(part.x), py = Math.round(part.y);
  const pw = Math.round(part.w), ph = Math.round(part.h);
  if (ux >= px + pw || ux + uw <= px || uy >= py + ph || uy + uh <= py) return false;
  const partMask = imageAlphaMask(part.img, pw, ph);
  if (!unitMask || !partMask) return true;
  return opaqueMasksOverlap(unitMask, ux, uy, partMask, px, py);
}

function battleOccluderState(units) {
  const attachments = battleAttachmentForUnits(units);
  const unitMasks = units.map(battleUnitMask);
  const parts = attachments.behind.slice();
  for (const bucket of attachments.attached) for (const part of bucket) parts.push(part);
  for (const part of parts) {
    let occludes = false;
    if (part.afterUnit != null) {
      for (let j = 0; j <= part.afterUnit; j++) {
        if (battlePartOverlapsUnit(part, units[j], unitMasks[j])) { occludes = true; break; }
      }
    }
    part.occludesUnit = occludes;
    part.fadeAlpha = occluderFadeStep(B.occluderFade,
      'battle:' + part.e + ',' + part.s + ':' + part.tid, occludes);
  }
  return attachments;
}
function battleActorGridPosition(unit, ge, gs) {
  const w = unit && unit.walk;
  if (!w) return { e:ge, s:gs };
  let k = (performance.now() - w.start) / Math.max(1, w.dur);
  k = Math.max(0, Math.min(1, k));
  return { e:w.fx + (w.tx - w.fx) * k, s:w.fy + (w.ty - w.fy) * k };
}
function drawBattleDecor(info) {
  const now = performance.now();
  for (const d of TAC_BOARD.decor) {
    const p = battleGridAnchor(d.e, d.s), sway = Math.sin(now / 1100 + d.e * 1.7 + d.s) * 1.4;
    ctx.save(); ctx.globalAlpha = 0.86; ctx.lineCap = 'round';
    if (TAC_BOARD.theme === 'grass') {
      ctx.strokeStyle = '#3e783e'; ctx.lineWidth = 2;
      for (let k = -1; k <= 1; k++) { ctx.beginPath(); ctx.moveTo(p.x + k * 6, p.y + 5); ctx.quadraticCurveTo(p.x + k * 7 + sway, p.y - 5, p.x + k * 9 + sway, p.y - 11); ctx.stroke(); }
      ctx.fillStyle = '#f2d65a'; ctx.beginPath(); ctx.arc(p.x + sway, p.y - 12, 2.2, 0, Math.PI * 2); ctx.fill();
    } else if (TAC_BOARD.theme === 'sand') {
      ctx.strokeStyle = '#a38658'; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(p.x - 12, p.y + 2); ctx.quadraticCurveTo(p.x, p.y - 3, p.x + 12, p.y + 1); ctx.stroke();
    } else if (TAC_BOARD.theme === 'snow') {
      ctx.fillStyle = 'rgba(245,253,255,.8)'; ctx.beginPath(); ctx.arc(p.x - 5, p.y - 5, 1.8, 0, Math.PI * 2); ctx.arc(p.x + 3, p.y + 2, 1.4, 0, Math.PI * 2); ctx.fill();
    } else if (TAC_BOARD.theme === 'cave') {
      ctx.fillStyle = 'rgba(123,177,177,.50)'; ctx.beginPath(); ctx.moveTo(p.x - 3, p.y + 3); ctx.lineTo(p.x - 5, p.y - 1); ctx.lineTo(p.x - 1, p.y + 1); ctx.closePath(); ctx.fill();
    } else if (TAC_BOARD.theme === 'lava') {
      ctx.strokeStyle = 'rgba(80,38,29,.7)'; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(p.x - 10, p.y); ctx.lineTo(p.x - 3, p.y - 2); ctx.lineTo(p.x + 4, p.y + 2); ctx.lineTo(p.x + 10, p.y); ctx.stroke();
    } else {
      ctx.strokeStyle = 'rgba(190,240,231,.55)'; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(p.x, p.y, 7, 0.2, 2.3); ctx.stroke();
    }
    ctx.restore();
  }
  for (const o of TAC_BOARD.obstacles) {
    const p = battleGridAnchor(o.e, o.s);
    const art = o.art, im = art && BATTLE_PROP_CACHE.get(battlePropArtKey(art));
    if (!im) continue;
    ctx.save();
    if (art.tile == null) {
      // Original sprite texture. Trees/crystals stand on a soft contact shadow;
      // rocks sit flatter. Width/height are fitted to a small logical box, so
      // even the original tall tree art stays a compact board obstacle.
      if (o.type === 'tree') {
        ctx.fillStyle = 'rgba(20,24,18,.24)';
        ctx.beginPath(); ctx.ellipse(p.x + 1, p.y + 8, 15, 6, 0, 0, Math.PI * 2); ctx.fill();
      } else if (o.type === 'rock') {
        ctx.fillStyle = 'rgba(20,24,22,.22)';
        ctx.beginPath(); ctx.ellipse(p.x + 1, p.y + 8, 18, 6.5, 0, 0, Math.PI * 2); ctx.fill();
      }
      const box = o.type === 'tree' ? {maxW:52, maxH:56} : {maxW:48, maxH:38};
      const k = Math.min(1, box.maxW / art.w, box.maxH / art.h);
      const dw = art.w * k, dh = art.h * k;
      ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(im, p.x - dw / 2, p.y + 11 - dh, dw, dh);
    } else {
      // Ponds are original flat water/lava ground tiles at their native
      // isometric 64x47 diamond, so they align with the board cells.
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(im, p.x - art.w / 2, p.y - art.h / 2, art.w, art.h);
    }
    ctx.restore();
  }
}
function drawBattleCellNumbers() {
  ctx.save();
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.font = '700 10px "Microsoft YaHei",sans-serif';
  for (const [key, name] of BATTLE_CELL_NAMES) {
    const parts = key.split(',');
    const p = battleGridAnchor(+parts[0], +parts[1]);
    ctx.lineWidth = 1.8; ctx.strokeStyle = 'rgba(20,27,18,.62)';
    ctx.strokeText(name, p.x, p.y + 1);
    ctx.fillStyle = 'rgba(255,250,230,.9)';
    ctx.fillText(name, p.x, p.y + 1);
  }
  ctx.restore();
}

// ===== v8.44: tactical battle core =====
// Speed order -> one move (up to 4 tiles) -> one action (attack / defend / wait).
// Grid uses the existing 13x13 e,s coordinates; 4-neighbour movement, Manhattan range 1.
const TAC_DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
const TAC_MOV = 4;
const TAC_SPIRIT_RANGE = 4;
const TAC_STATUS_LABEL = {
  poison: '毒', paralysis: '麻痹', stone: '石化', sleep: '睡眠',
  confusion: '混乱', drunk: '酒醉'
};
let AUTO_BATTLE = true; // v8.49: persisted default, shared by the system-menu and in-battle switch
try { if (localStorage.getItem('sa_auto_battle') === '0') AUTO_BATTLE = false; } catch (e) {}
const TAC_CRS_DIR = [4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 7, 7, 7, 7, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4];
const BATTLE_SET_CACHE = new Map();

function tacStatusOf(u) {
  return u && u.status && u.status.remaining > 0 ? u.status : null;
}
function tacStatusLabel(type) {
  return TAC_STATUS_LABEL[type] || type || '异常';
}
function tacStatusFloatPos(u) {
  if (u && u.ax != null) return { x: u.ax, y: u.ay };
  try { return battleUnitAnchor(u || {}); } catch (e) { return { x: 0, y: 0 }; }
}
function tacSetStatus(target, type, source, remaining, label) {
  if (!target || !tacUnitAlive(target)) return false;
  if (tacStatusOf(target)) return false;
  target.status = {
    type: type,
    source: source || null,
    remaining: Math.max(1, Number(remaining) || 1),
    name: label || '',
    fresh: true,
    lastTickRound: B.tac ? B.tac.round : 0
  };
  return true;
}
function tacClearStatus(target, type) {
  const st = tacStatusOf(target);
  if (!st) return false;
  if (type && type !== 'all' && st.type !== type) return false;
  target.status = null;
  return true;
}
function tacPoisonDamage(u) {
  const vals = ['vital', 'str', 'tough', 'dex'].map(k => Number(u && u[k]));
  if (vals.every(Number.isFinite) && vals.reduce((n, v) => n + v, 0) > 0) {
    const sum = vals.reduce((n, v) => n + v, 0);
    return Math.max(1, Math.floor((sum - 20) / 4));
  }
  return Math.max(1, Math.floor(tacMaxHp(u) * 0.05));
}
function tacTickOneStatus(target, st) {
  const t = B.tac;
  if (!t || !target || !st) return;
  if (!tacUnitAlive(target)) { target.status = null; return; }
  if (st.type === 'poison') {
    const raw = tacPoisonDamage(target);
    const dmg = Math.min(raw, Math.max(0, (Number(target.hp) || 0) - 1));
    if (dmg > 0) {
      target.hp = Math.max(1, (Number(target.hp) || 0) - dmg);
      const p = tacStatusFloatPos(target);
      addFloat(p.x, p.y - 50, '-' + dmg + ' 毒');
      blog(tacName(target) + ' 受到 ' + dmg + ' 点中毒伤害');
    }
  }
  st.remaining -= 1;
  st.lastTickRound = t.round;
  st.fresh = false;
  if (st.remaining <= 0) {
    target.status = null;
    blog(tacName(target) + ' 的' + tacStatusLabel(st.type) + '状态解除了');
  }
}
function tacTickSourceStatuses(source, fallback) {
  const t = B.tac;
  if (!t) return;
  if (!fallback && !tacUnitAlive(source)) return;
  for (const u of tacUnits()) {
    const st = tacStatusOf(u);
    if (!st) continue;
    if (fallback) {
      if (tacUnitAlive(st.source)) continue;
      if (st.lastTickRound === t.round) continue;
      if (st.fresh) { st.fresh = false; continue; }
    } else {
      if (st.source !== source) continue;
      if (st.fresh) { st.fresh = false; continue; }
    }
    tacTickOneStatus(u, st);
  }
}
function tacTickField(source, fallback) {
  const t = B.tac, f = t && t.field;
  if (!f) return;
  if (fallback) {
    if (f.source && tacUnitAlive(f.source)) return;
    if (f.lastTickRound === t.round) return;
    if (f.fresh) { f.fresh = false; return; }
  } else {
    if (!source || f.source !== source) return;
    if (f.fresh) { f.fresh = false; return; }
  }
  f.remaining -= 1;
  f.lastTickRound = t.round;
  if (f.remaining <= 0) {
    t.field = null;
    blog('属性场消失了');
  }
}
function tacEndTurn(source) {
  tacTickSourceStatuses(source, false);
  tacTickField(source, false);
}
function tacTickDeadSourceStatuses() {
  tacTickSourceStatuses(null, true);
  tacTickField(null, true);
}

// Sprite sheets use 0=S, 1=SW, 2=W, 3=NW, 4=N, 5=NE, 6=E, 7=SE.
function tacDirBetween(a, b) {
  const pa = battleGridAnchor(a.ge, a.gs), pb = battleGridAnchor(b.ge, b.gs);
  const ang = Math.atan2(pb.x - pa.x, -(pb.y - pa.y));
  let crs = Math.round(ang / (Math.PI * 2) * 32) % 32;
  if (crs < 0) crs += 32;
  return TAC_CRS_DIR[crs];
}
async function ensureTacDir(u, dir) {
  if (!u || dir == null) return null;
  if (u.dir === dir && u.set) return u.set;
  const anim = u === P ? playerAnimId() : (u.anim || (activeBattlePets().includes(u) ? 100373 : 0));
  if (!anim) return null;
  const key = anim + ':' + dir;
  let set = BATTLE_SET_CACHE.get(key);
  if (!set) {
    set = await loadBattleSet(anim, dir);
    if (set) BATTLE_SET_CACHE.set(key, set);
  }
  if (set) {
    u.set = set;
    u.dir = dir;
    if (u !== P && !activeBattlePets().includes(u)) u.spriteInfo = set.idle;
  }
  return set;
}

function tacIsAlly(u) { return u === P || activeBattlePets().includes(u); }
function tacName(u) { return u === P ? '你' : (u.name || '单位'); }
function tacMaxHp(u) { return u.max_hp || u.maxhp || 1; }
function tacUnitAlive(u) {
  if (!u) return false;
  if (u === P) return P.hp > 0;
  if (activeBattlePets().includes(u)) return u.hp > 0;
  return !u.dead;
}
function tacUnits() {
  const out = [];
  if (P.hp > 0) out.push(P);
  for (const pet of activeBattlePets()) if (pet && pet.hp > 0) out.push(pet);
  for (const e of B.enemies) if (!e.dead) out.push(e);
  return out;
}
function tacKey(e, s) { return e + ',' + s; }
function tacSameSide(a, b) { return tacIsAlly(a) === tacIsAlly(b); }
function tacOcc(e, s, exclude) {
  for (const u of tacUnits()) {
    if (u === exclude) continue;
    if (u.ge === e && u.gs === s) return u;
  }
  return null;
}
function tacReachInfo(u) {
  const max = Math.max(0, u.mov == null ? TAC_MOV : u.mov);
  const start = tacKey(u.ge, u.gs);
  const dist = new Map([[start, 0]]);
  const prev = new Map();
  const q = [{ e: u.ge, s: u.gs }];
  for (let qi = 0; qi < q.length; qi++) {
    const c = q[qi], d = dist.get(tacKey(c.e, c.s));
    if (d >= max) continue;
    for (const [de, ds] of TAC_DIRS) {
      const ne = c.e + de, ns = c.s + ds;
      if (!tacBoardHas(ne, ns)) continue;
      if (tacObstacleAt(ne, ns)) continue;
      const k = tacKey(ne, ns);
      if (dist.has(k)) continue;
      if (tacOcc(ne, ns, u)) continue; // v8.44: every unit blocks movement; no passing through allies or enemies
      dist.set(k, d + 1);
      prev.set(k, tacKey(c.e, c.s));
      q.push({ e: ne, s: ns });
    }
  }
  return { dist: dist, prev: prev };
}
function tacReachable(u) {
  const info = tacReachInfo(u), max = Math.max(0, u.mov == null ? TAC_MOV : u.mov);
  const out = [];
  for (const [k, d] of info.dist) {
    if (d <= 0 || d > max) continue;
    const parts = k.split(',');
    const e = Number(parts[0]), ss = Number(parts[1]);
    if (tacOcc(e, ss, u)) continue; // cannot stop on any unit
    out.push({ e: e, s: ss, cost: d });
  }
  out.sort((a, b) => a.cost - b.cost || a.s - b.s || a.e - b.e);
  return out;
}
function tacPathTo(u, e, s) {
  const info = tacReachInfo(u);
  const from = tacKey(u.ge, u.gs), to = tacKey(e, s);
  if (!info.dist.has(to) || info.dist.get(to) <= 0) return null;
  if (tacOcc(e, s, u)) return null;
  const out = [];
  let cur = to, guard = 0;
  while (cur !== from && guard++ < 500) {
    const p = cur.split(',');
    out.push({ e: Number(p[0]), s: Number(p[1]) });
    cur = info.prev.get(cur);
    if (!cur) return null;
  }
  if (cur !== from) return null;
  out.reverse();
  return out;
}
function tacAdjacentHostiles(u) {
  if (!u || u.ge == null || u.gs == null) return [];
  const ally = tacIsAlly(u);
  return tacUnits().filter(x => x && x !== u && tacUnitAlive(x)
    && tacIsAlly(x) !== ally
    && Math.abs(x.ge - u.ge) + Math.abs(x.gs - u.gs) === 1)
    .sort((a, b) => (a.gs - b.gs) || (a.ge - b.ge) || ((a._tid || 0) - (b._tid || 0)));
}
async function tacOpportunityAttacks(u) {
  const t = B.tac;
  if (!t || !B.active || !u || t.phase === 'over' || !tacUnitAlive(u)) return false;
  const attackers = tacAdjacentHostiles(u);
  if (!attackers.length) return true;
  blog(tacName(u) + ' 准备移动，相邻敌人发动借机攻击');
  for (const attacker of attackers) {
    if (!B.active || B.tac !== t || t.phase === 'over') return false;
    if (!tacUnitAlive(u) || !tacUnitAlive(attacker)) continue;
    if (Math.abs(attacker.ge - u.ge) + Math.abs(attacker.gs - u.gs) !== 1) continue;
    const fp = tacStatusFloatPos(u);
    addFloat(fp.x, fp.y - 54, '借机攻击！');
    blog(tacName(attacker) + ' 对 ' + tacName(u) + ' 发起借机攻击');
    await hitEnemy(attacker, u, tacName(attacker) + '·借机攻击', 1);
    if (!B.active || B.tac !== t) return false;
    if (tacCheckEnd()) return false;
    if (!tacUnitAlive(u)) return false;
    await sleep(100);
  }
  return B.active && B.tac === t && tacUnitAlive(u);
}
async function tacWalkPath(u, steps) {
  if (!steps || !steps.length) return false;
  if (B.tac) {
    const canMove = await tacOpportunityAttacks(u);
    if (!canMove || !tacUnitAlive(u)) { u.walk = null; return false; }
  }
  for (const p of steps) {
    const fx = u.ge, fy = u.gs;
    const wd = tacDirBetween({ ge: fx, gs: fy }, { ge: p.e, gs: p.s });
    const de = p.e - fx, ds = p.s - fy;
    if (Math.abs(de) + Math.abs(ds) === 1) u.face = { e: de, s: ds };
    await ensureTacDir(u, wd);
    if (!u.set) return false;
    u.walk = { fx: fx, fy: fy, tx: p.e, ty: p.s, start: performance.now(), dur: 115 };
    if (B.tac) updateTacUI();
    await sleep(115);
    u.ge = p.e; u.gs = p.s; u.walk = null;
  }
  u.walk = null;
  return true;
}
function tacAttackRange(u) {
  return u === P && (isPlayerBow() || isPlayerThrowAxe()) ? 5 : 1;
}
function tacInAttackRange(u, target) {
  const d = Math.abs(target.ge - u.ge) + Math.abs(target.gs - u.gs);
  return d >= 1 && d <= tacAttackRange(u);
}
function tacAttackTargets(u) {
  return B.enemies.filter(e => !e.dead && tacInAttackRange(u, e));
}
function tacCaptureTargets(u) {
  // Capture is melee-adjacent only: no ranged/weapon reach, strictly one
  // orthogonal grid step from the player.
  return B.enemies.filter(e => !e.dead && Math.abs(e.ge - u.ge) + Math.abs(e.gs - u.gs) === 1);
}
function tacFaceForUnit(u) {
  const f = u && u.face;
  if (f && Math.abs(f.e) + Math.abs(f.s) === 1) return f;
  const d = u && u.dir;
  if (d === 0 || d === 1) return { e: 0, s: 1 };
  if (d === 2 || d === 3) return { e: -1, s: 0 };
  if (d === 4 || d === 5) return { e: 0, s: -1 };
  if (d === 6 || d === 7) return { e: 1, s: 0 };
  return { e: 0, s: -1 };
}
function tacFaceDir(face) {
  if (face.s > 0) return 0;
  if (face.e < 0) return 2;
  if (face.s < 0) return 4;
  return 6;
}
// v8.46: 回旋镖固定打击人物前方 3×2 区域。
// 从人物面前第 3 格开始算：前方第 3、4 行，左右各 1 格（共 3 列），中间隔两个格子。
const TAC_BOOMERANG_DEPTHS = [3, 4];
const TAC_BOOMERANG_WIDTHS = [-1, 0, 1];
function tacBoomerangCellsAt(ge, gs, face) {
  const f = face || { e: 0, s: -1 };
  const side = { e: -f.s, s: f.e };
  const cells = [];
  for (const d of TAC_BOOMERANG_DEPTHS) {
    for (const w of TAC_BOOMERANG_WIDTHS) {
      const e = ge + f.e * d + side.e * w;
      const s = gs + f.s * d + side.s * w;
      if (!tacBoardHas(e, s)) continue;
      cells.push({ e: e, s: s });
    }
  }
  return cells;
}
function tacBoomerangArea(u, face) {
  return tacBoomerangCellsAt(u.ge, u.gs, face || tacFaceForUnit(u));
}
function tacBoomerangTargets(area) {
  return B.enemies.filter(en => !en.dead && area.some(c => c.e === en.ge && c.s === en.gs));
}
function tacBoomerangPlans(u) {
  const plans = [];
  for (const face of TAC_CARDINAL_FACES) {
    const area = tacBoomerangCellsAt(u.ge, u.gs, face);
    const targets = tacBoomerangTargets(area);
    if (targets.length) plans.push({ face: face, area: area, targets: targets });
  }
  return plans;
}
function tacBoomerangEllipse(area) {
  if (!area || !area.length) return null;
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const c of area) {
    const p = battleGridAnchor(c.e, c.s);
    if (p.x < minX) minX = p.x;
    if (p.x > maxX) maxX = p.x;
    if (p.y < minY) minY = p.y;
    if (p.y > maxY) maxY = p.y;
  }
  return {
    cx: (minX + maxX) / 2,
    cy: (minY + maxY) / 2,
    rx: (maxX - minX) / 2 + HALF_W * BATTLE_GRID_SCALE,
    ry: (maxY - minY) / 2 + HALF_H * BATTLE_GRID_SCALE
  };
}
function tacCheckEnd() {
  const t = B.tac;
  if (!t || t.phase === 'over') return false;
  if (!aliveEnemies().length) { t.phase = 'over'; updateTacUI(); victory(); return true; }
  if (!tacUnits().some(tacIsAlly)) { t.phase = 'over'; updateTacUI(); defeat(); return true; }
  return false;
}
function tacDiamond(cx, cy) {
  const rx = HALF_W * BATTLE_GRID_SCALE * 0.88;
  const ry = HALF_H * BATTLE_GRID_SCALE * 0.88;
  ctx.beginPath();
  ctx.moveTo(cx - rx, cy); ctx.lineTo(cx, cy - ry); ctx.lineTo(cx + rx, cy); ctx.lineTo(cx, cy + ry);
  ctx.closePath();
}
function drawTacticsOverlay() {
  const t = B.tac; if (!t) return;
  ctx.save();
  ctx.lineWidth = 1.5;
  if (t.phase === 'move' && t.moveCells && t.moveCells.length) {
    ctx.fillStyle = 'rgba(80,165,255,0.17)';
    ctx.strokeStyle = 'rgba(125,205,255,0.55)';
    for (const c of t.moveCells) {
      const p = battleGridAnchor(c.e, c.s);
      tacDiamond(p.x, p.y); ctx.fill(); ctx.stroke();
    }
  }
  if (t.phase === 'target' && t.boomPlans) {
    ctx.fillStyle = 'rgba(255,170,60,0.18)';
    ctx.strokeStyle = 'rgba(255,215,120,0.78)';
    for (const plan of t.boomPlans) {
      for (const c of plan.area) {
        const p = battleGridAnchor(c.e, c.s);
        tacDiamond(p.x, p.y); ctx.fill(); ctx.stroke();
      }
      const ell = tacBoomerangEllipse(plan.area);
      if (ell) {
        ctx.strokeStyle = 'rgba(255,220,140,0.55)';
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.ellipse(ell.cx, ell.cy, ell.rx, ell.ry, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.strokeStyle = 'rgba(255,215,120,0.78)';
    }
  }
  if (t.phase === 'target' && t.targets) {
    const allySpell = t.actionMode === 'spirit' && t.spirit && ['heal', 'cleanse', 'revive'].includes(t.spirit.kind);
    ctx.fillStyle = t.actionMode === 'capture' ? 'rgba(50,205,145,0.24)' : (allySpell ? 'rgba(50,205,145,0.20)' : 'rgba(255,70,55,0.20)');
    ctx.strokeStyle = t.actionMode === 'capture' ? 'rgba(135,255,205,0.92)' : (allySpell ? 'rgba(135,255,205,0.86)' : 'rgba(255,150,100,0.8)');
    for (const e of t.targets) {
      const allowDead = t.actionMode === 'spirit' && t.spirit && t.spirit.kind === 'revive';
      if (!tacUnitAlive(e) && !allowDead) continue;
      const p = battleGridAnchor(e.ge, e.gs);
      tacDiamond(p.x, p.y); ctx.fill(); ctx.stroke();
    }
  }
  if (t.phase === 'target' && t.actionMode === 'spirit' && t.spirit && t.spirit.aoe) {
    ctx.fillStyle = 'rgba(90,205,255,0.09)';
    ctx.strokeStyle = 'rgba(145,230,255,0.62)';
    ctx.lineWidth = 1.4;
    for (const c of (t.spiritCenters || [])) {
      const p = battleGridAnchor(c.e, c.s);
      tacDiamond(p.x, p.y); ctx.fill(); ctx.stroke();
    }
    if (t.spiritPreview) {
      ctx.fillStyle = (t.spirit.kind === 'status') ? 'rgba(255,70,55,0.17)' : 'rgba(50,205,145,0.15)';
      ctx.strokeStyle = (t.spirit.kind === 'status') ? 'rgba(255,150,100,0.84)' : 'rgba(135,255,205,0.86)';
      for (let de = -2; de <= 2; de++) for (let ds = -2; ds <= 2; ds++) {
        const p = battleGridAnchor(t.spiritPreview.e + de, t.spiritPreview.s + ds);
        tacDiamond(p.x, p.y); ctx.fill(); ctx.stroke();
      }
    }
  }
  if (t.unit && tacUnitAlive(t.unit) && t.phase !== 'over') {
    const p = battleUnitAnchor(t.unit);
    ctx.strokeStyle = 'rgba(255,220,120,0.9)';
    ctx.lineWidth = 2.5;
    tacDiamond(p.x, p.y); ctx.stroke();
  }
  ctx.restore();
}
function updateTacUI() {
  const t = B.tac;
  syncAutoBattleUI();
  const el = document.getElementById('tacOrder');
  if (!el) return;
  if (!B.active || !t) { el.textContent = ''; return; }
  const seq = [];
  if (t.unit && tacUnitAlive(t.unit)) seq.push(t.unit);
  for (let i = t.at; i < t.order.length && seq.length < 7; i++) {
    const u = t.order[i];
    if (tacUnitAlive(u)) seq.push(u);
  }
  let html = '第' + t.round + '轮 · ';
  if (!seq.length) html += '—';
  seq.forEach((u, i) => {
    if (i) html += ' → ';
    const lab = (tacIsAlly(u) ? '我·' : '敌·') + tacName(u) + ' ' + (u.agility || 0);
    html += '<span' + (i === 0 ? ' class="cur"' : '') + '>' + lab.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</span>';
  });
  if (t.field && t.field.element) {
    html += ' · 场地：' + elementLabel(t.field.element) + ' ' + (Number(t.field.power) || 0) + '% (' + t.field.remaining + ')';
  }
  el.innerHTML = html;
  const canAct = !!(t.unit && tacIsAlly(t.unit) && (t.phase === 'move' || t.phase === 'action' || t.phase === 'target'));
  const actionLabels = {attack:'攻击', spirit:'精灵', capture:'捕捉', item:'道具', flee:'逃跑', defend:'防御', wait:'待机'};
  document.querySelectorAll('#tacCmd button').forEach(b => {
    const k = b.dataset.t;
    if (k === 'auto') { b.disabled = t.phase === 'over'; return; }
    let enabled = canAct;
    if (t.phase === 'target') enabled = k === (t.targetAction || 'attack');
    else if ((k === 'spirit' || k === 'capture' || k === 'item' || k === 'flee') && t.unit !== P) enabled = false;
    if (k === 'capture' && enabled && t.phase !== 'target' && t.unit === P && !tacCaptureTargets(P).length) enabled = false;
    b.disabled = !enabled;
    if (k === 'attack' || k === 'spirit' || k === 'capture') b.textContent = (t.phase === 'target' && k === (t.targetAction || 'attack')) ? '取消' : actionLabels[k];
  });
  let msg = '';
  if (t.phase === 'move' && t.unit) msg = '轮到 ' + tacName(t.unit) + '：点蓝色格移动，或直接选右上角行动';
  else if (t.phase === 'action' && t.unit) msg = tacName(t.unit) + '：选择行动（攻击/防御/待机' + (t.unit === P ? '/精灵/捕捉/道具/逃跑' : '') + '）';
  else if (t.phase === 'target' && t.unit && t.actionMode === 'spirit') msg = (t.spirit && t.spirit.aoe) ? '选择 5×5 中心格（施法距离 4）· Esc 或点“取消”返回' : '选择精灵目标 · Esc 或点“取消”返回';
  else if (t.phase === 'target' && t.unit && t.actionMode === 'capture') msg = '选择相邻的敌人进行捕捉：目标HP越低、你等级越高，成功率越高 · Esc 或点“取消”返回';
  else if (t.phase === 'target' && t.unit) msg = (t.boomPlans && t.boomPlans.length) ? '回旋镖：点击任意方向高亮的 3×2 范围确认（会转向）· Esc 或点“取消”返回' : (tacAttackRange(t.unit) > 1 ? '选择射程 1~5 内的敌人（相邻目标命中 -20%）· Esc 或点“取消”返回' : '选择相邻（上下左右）的敌人 · Esc 或点“取消”返回');
  else if (t.phase === 'busy' && t.unit) msg = t.unit.walk ? '移动中：' + tacName(t.unit) + '…' : ((tacIsAlly(t.unit) ? '行动中：' : '敌方行动：') + tacName(t.unit) + '…');
  else if (t.phase === 'over') msg = '战斗结束';
  else msg = '第' + t.round + '轮';
  setHint(msg);
}
function tacticsStartRound() {
  const t = B.tac; if (!t) return;
  const units = tacUnits();
  applyRoundRegen(units);
  units.forEach((u, i) => { u._tid = i; });
  t.order = units.slice().sort((a, b) =>
    ((b.agility || 0) - (a.agility || 0)) ||
    ((tacIsAlly(a) ? 0 : 1) - (tacIsAlly(b) ? 0 : 1)) ||
    ((a._tid || 0) - (b._tid || 0)));
  t.round++;
  t.at = 0; t.unit = null; t.phase = 'busy'; t.moved = false; t.moveCells = []; t.targets = []; t.boomPlans = null; t.actionMode = ''; t.targetAction = '';
  t.spirit = null; t.spiritCenters = []; t.spiritPreview = null;
  updateTacUI();
}
async function tacticsNextTurn() {
  while (true) {
    const t = B.tac;
    if (!t || !B.active || t.phase === 'over') return;
    if (t.at >= t.order.length) {
      tacTickDeadSourceStatuses();
      tacticsStartRound();
      if (!B.tac || !B.tac.order.length) return;
      continue;
    }
    const u = t.order[t.at++];
    if (!tacUnitAlive(u)) continue;
    t.unit = u; t.moved = false; t.targets = []; t.moveCells = []; t.boomPlans = null; t.actionMode = ''; t.targetAction = '';
    t.spirit = null; t.spiritCenters = []; t.spiritPreview = null;
    if (u.defending) u.defending = false; // defend lasts until the start of its next own turn
    if (u.react) u.react = null;
    const st0 = tacStatusOf(u);
    if (st0 && (st0.type === 'paralysis' || st0.type === 'stone' || st0.type === 'sleep')) {
      t.phase = 'busy';
      updateTacUI();
      const label = tacStatusLabel(st0.type);
      blog(tacName(u) + ' 处于' + label + '状态，本回合无法行动');
      const p = tacStatusFloatPos(u); addFloat(p.x, p.y - 50, label);
      await sleep(620);
      if (B.tac !== t || !B.active) return;
      tacEndTurn(u);
      continue;
    }
    if (st0 && st0.type === 'confusion') {
      t.phase = 'busy';
      updateTacUI();
      blog(tacName(u) + ' 处于混乱状态，无法正常控制');
      const cp = tacStatusFloatPos(u); addFloat(cp.x, cp.y - 50, '混乱');
      await sleep(260);
      if (B.tac !== t || !B.active) return;
      await tacConfusedAct(u);
      if (B.tac !== t || !B.active || t.phase === 'over') return;
      tacEndTurn(u);
      continue;
    }
    if (tacIsAlly(u)) {
      if (AUTO_BATTLE) {
        await tacAutoAllyAct(u);
        if (B.tac !== t || !B.active || t.phase === 'over') return;
        tacEndTurn(u);
        await sleep(220);
        continue;
      }
      t.phase = 'move';
      t.moveCells = tacReachable(u);
      updateTacUI();
      return;
    }
    t.phase = 'busy';
    updateTacUI();
    await sleep(350);
    if (B.tac !== t || !B.active) return;
    await tacEnemyAct(u);
    if (B.tac !== t || !B.active || t.phase === 'over') return;
    tacEndTurn(u);
    await sleep(220);
  }
}
async function tacConfusedAct(u) {
  const t = B.tac;
  if (!t || !B.active || !u) return;
  const candidates = tacUnits().filter(x => x !== u && tacInAttackRange(u, x));
  if (!candidates.length) {
    blog(tacName(u) + ' 混乱中找不到可攻击目标，跳过行动');
    t.phase = 'busy'; updateTacUI(); await sleep(520);
    return;
  }
  const target = candidates[Math.floor(Math.random() * candidates.length)];
  blog(tacName(u) + ' 混乱中随机攻击了 ' + tacName(target));
  await hitEnemy(u, target, tacName(u) + '·混乱', 1, { noCounter: u === P && isPlayerRangedWeapon(), throwAxe: u === P && isPlayerThrowAxe() });
  if (B.tac !== t || !B.active) return;
  tacCheckEnd();
}

function tacCancelTarget() {
  const t = B.tac; if (!t || t.phase !== 'target') return;
  t.phase = t.moved ? 'action' : 'move';
  t.targets = [];
  t.boomPlans = null;
  t.spirit = null; t.spiritCenters = []; t.spiritPreview = null;
  t.actionMode = ''; t.targetAction = '';
  updateTacUI();
}
function tacFinishAction() {
  const t = B.tac; if (!t) return;
  const source = t.unit;
  sleep(300).then(() => {
    if (B.tac !== t || !B.active) return;
    tacEndTurn(source);
    if (t.phase === 'over' || tacCheckEnd()) return;
    tacticsNextTurn();
  });
}
function tacPlayerCommand(kind) {
  const t = B.tac;
  if (!t || !B.active || t.phase === 'over' || t.phase === 'busy') return;
  const u = t.unit;
  if (!u || !tacIsAlly(u)) return;
  if (t.phase === 'target') { tacCancelTarget(); return; }
  if (t.phase !== 'move' && t.phase !== 'action') return;
  if (kind === 'spirit') {
    if (u !== P) return;
    openTacSpirits();
    return;
  }
  if (kind === 'attack') {
    if (u === P && isPlayerBoomerang()) {
      const plans = tacBoomerangPlans(u);
      if (!plans.length) {
        setHint('回旋镖前后左右四个方向的 3×2 范围内都没有敌人：先移动靠近');
        return;
      }
      const seen = new Set();
      t.targets = [];
      for (const plan of plans) {
        for (const target of plan.targets) {
          if (seen.has(target)) continue;
          seen.add(target);
          t.targets.push(target);
        }
      }
      t.boomPlans = plans;
      t.actionMode = 'attack'; t.targetAction = 'attack'; t.phase = 'target';
      updateTacUI();
      return;
    }
    const targets = tacAttackTargets(u);
    if (!targets.length) {
      const range = tacAttackRange(u);
      setHint(range > 1 ? ('射程 ' + range + ' 格内没有敌人：先移动靠近') : '没有相邻的敌人：先点蓝色格移动靠近（射程 1）');
      return;
    }
    t.targets = targets;
    t.actionMode = 'attack'; t.targetAction = 'attack'; t.phase = 'target';
    updateTacUI();
    return;
  }
  if (kind === 'capture') {
    if (u !== P) return;
    const targets = tacCaptureTargets(P);
    if (!targets.length) { setHint('没有相邻的敌人：先点蓝色格移动到敌人旁边（上下左右相邻）再捕捉'); return; }
    t.targets = targets; t.boomPlans = null;
    t.actionMode = 'capture'; t.targetAction = 'capture'; t.phase = 'target';
    updateTacUI();
    return;
  }
  if (kind === 'item') {
    if (u !== P) return;
    openBattleItems();
    return;
  }
  if (kind === 'flee') {
    if (u !== P) return;
    tacAttemptFlee();
    return;
  }
  if (kind === 'defend' || kind === 'wait') {
    t.phase = 'busy'; t.moveCells = []; t.targets = [];
    if (kind === 'defend') { u.defending = true; setReact(u, 'guard', null); blog(tacName(u) + ' 摆出防御姿态'); }
    else blog(tacName(u) + ' 待机');
    updateTacUI();
    tacFinishAction();
  }
}
function tacCellClick(e, s) {
  const t = B.tac;
  if (!t || !B.active || t.phase === 'over' || t.phase === 'busy') return;
  const u = t.unit;
  if (!u || !tacIsAlly(u)) return;
  if (t.phase === 'move') {
    const c = (t.moveCells || []).find(x => x.e === e && x.s === s);
    if (c) {
      t.phase = 'busy'; t.moveCells = [];
      updateTacUI();
      (async () => {
        const path = tacPathTo(u, e, s);
        if (!path || !path.length) {
          if (B.tac === t) { t.phase = 'move'; t.moveCells = tacReachable(u); updateTacUI(); }
          return;
        }
        const moved = await tacWalkPath(u, path);
        if (B.tac !== t || !B.active || t.phase === 'over') return;
        if (!tacUnitAlive(u)) {
          tacEndTurn(u);
          await sleep(160);
          if (B.tac !== t || !B.active || t.phase === 'over') return;
          tacticsNextTurn();
          return;
        }
        if (!moved) return;
        t.moved = true; t.phase = 'action'; t.moveCells = [];
        updateTacUI();
      })();
      return;
    }
    if (e !== u.ge || s !== u.gs) setHint('该格不在移动范围内：点蓝色格移动，或直接选择右上角行动');
    return;
  }
  if (t.phase === 'target') {
    if (t.actionMode === 'spirit') { tacSpiritClick(e, s); return; }
    if (t.actionMode === 'capture') {
      const capTgt = B.enemies.find(en => !en.dead && en.ge === e && en.gs === s);
      if (capTgt && (t.targets || []).includes(capTgt)) { tacPerformCapture(capTgt); return; }
      setHint('点击高亮的敌人进行捕捉 · Esc 或点“取消”返回');
      return;
    }
    if (t.boomPlans && t.boomPlans.length) {
      for (const plan of t.boomPlans) {
        if (plan.area.some(c => c.e === e && c.s === s)) {
          tacExecuteBoomerang(t, plan);
          return;
        }
      }
      setHint('回旋镖：点击任意方向高亮的 3×2 范围确认，Esc 取消');
      return;
    }
    const tgt = B.enemies.find(en => !en.dead && en.ge === e && en.gs === s);
    if (tgt && (t.targets || []).includes(tgt) && tacInAttackRange(u, tgt)) { tacPerformAttack(tgt); return; }
    const range = tacAttackRange(u);
    setHint(range > 1 ? ('射程 ' + range + '：选择范围内的敌人（相邻目标命中 -20%）') : '射程 1：只能攻击与 ' + tacName(u) + ' 上下左右相邻的敌人');
  }
}
async function tacPerformAttack(target) {
  const t = B.tac;
  if (!t || !B.active) return;
  const u = t.unit;
  if (!u || !tacIsAlly(u) || !target || target.dead) return;
  if (!tacInAttackRange(u, target)) return;
  t.phase = 'busy'; t.targets = []; t.moveCells = []; t.boomPlans = null;
  updateTacUI();
  await hitEnemy(u, target, tacName(u), 1, { noCounter: u === P && isPlayerRangedWeapon(), throwAxe: u === P && isPlayerThrowAxe() });
  if (B.tac !== t || !B.active) return;
  tacEndTurn(u);
  if (tacCheckEnd()) return;
  await sleep(250);
  await tacticsNextTurn();
}
async function tacPerformCapture(target) {
  const t = B.tac;
  if (!t || !B.active || !target || target.dead) return;
  const u = t.unit;
  if (!u || !tacIsAlly(u)) return;
  t.phase = 'busy'; t.targets = []; t.moveCells = []; t.boomPlans = null;
  t.actionMode = ''; t.targetAction = '';
  updateTacUI();
  await tryCapture(target);
  if (B.tac !== t || !B.active) return;
  tacEndTurn(u);
  if (tacCheckEnd()) return;
  await sleep(180);
  await tacticsNextTurn();
}
function fleeChance() {
  const es = aliveEnemies();
  if (!es.length) return 1;
  const avg = es.reduce((n, e) => n + (Number(e.agility) || 0), 0) / es.length;
  return Math.max(0.15, Math.min(0.9, 0.35 + ((Number(P.agility) || 0) - avg) * 0.006));
}
async function tacAttemptFlee() {
  const t = B.tac;
  if (!t || !B.active || t.unit !== P || (t.phase !== 'move' && t.phase !== 'action')) return;
  t.phase = 'busy'; t.targets = []; t.moveCells = []; t.boomPlans = null;
  t.actionMode = ''; t.targetAction = '';
  updateTacUI();
  const chance = fleeChance();
  if (Math.random() < chance) {
    blog('逃跑成功！');
    addFloat(P.ax || S.vw * 0.3, (P.ay || S.vh * 0.5) - 55, '逃跑成功');
    await sleep(450);
    if (B.tac !== t || !B.active) return;
    t.phase = 'over';
    updateTacUI();
    endBattle();
    return;
  }
  blog('逃跑失败…（成功率 ' + Math.round(chance * 100) + '%）');
  setReact(P, 'fail', P.set && P.set.failMs ? P.set.failMs : 1250);
  addFloat(P.ax || S.vw * 0.3, (P.ay || S.vh * 0.5) - 55, '逃跑失败');
  await sleep(900);
  if (B.tac !== t || !B.active) return;
  tacEndTurn(P);
  await tacticsNextTurn();
}
function battleItemEffect(meta) {
  if (!meta) return null;
  const name = String(meta.name || ''), desc = String(meta.description || '');
  if (/^药草[1-5]$/.test(name)) return {kind:'hp', amount:25, label:'耐久 +25', scope:'self'};
  if (!/回复/.test(desc)) return null;
  let m = desc.match(/耐(?:久力)?\s*(\d+)/);
  if (m) {
    const amount = Math.max(1, Number(m[1]) || 0);
    return {kind:'hp', amount:amount, label:'耐久 +'+amount+(/全体/.test(desc)?' · 我方全体':''), scope:/全体/.test(desc)?'all':'self'};
  }
  m = desc.match(/气(?:力)?\s*(\d+)/);
  if (m) return {kind:'mp', amount:Math.max(1, Number(m[1]) || 0), label:'气力 +'+Number(m[1]), scope:'self'};
  return null;
}
function tacSpellSupported(sp) {
  if (!sp) return false;
  if (sp.kind === 'heal' || sp.kind === 'cleanse' || sp.kind === 'revive') return true;
  if (sp.kind === 'field' || sp.kind === 'reverse') return true;
  if (sp.kind === 'status') {
    return ['poison', 'stone', 'sleep', 'confusion', 'paralysis'].includes(sp.status);
  }
  return false;
}
function tacSpellLabel(sp) {
  if (!sp) return '';
  if (sp.kind === 'heal') return '治疗';
  if (sp.kind === 'cleanse') return '净化';
  if (sp.kind === 'revive') return '复活';
  if (sp.kind === 'status') return '状态';
  if (sp.kind === 'field') return '属性场';
  if (sp.kind === 'reverse') return '属性反转';
  return '精灵';
}
function tacEquippedSpells() {
  const out = [];
  for (const [slot, it] of Object.entries(P.equip || {})) {
    if (!it || !it.spell) continue;
    out.push({ spell: it.spell, itemName: it.name || ('装备 ' + it.id), itemId: it.id, slot: slot });
  }
  return out;
}
async function openTacSpirits() {
  const t = B.tac;
  if (!B.active || !t || t.unit !== P || (t.phase !== 'move' && t.phase !== 'action')) return;
  const panel = document.getElementById('skillPanel'), list = document.getElementById('skList');
  if (!panel || !list) return;
  const title = document.getElementById('skTitleText'); if (title) title.textContent = '装备精灵';
  document.getElementById('skClose').textContent = '返回';
  document.getElementById('skMp').textContent = 'HP ' + P.hp + ' / ' + P.maxhp + ' · MP ' + P.mp + ' / ' + P.maxmp;
  list.innerHTML = '<div style="color:#8f7c5c;padding:6px 0">读取装备…</div>';
  panel.classList.add('on');
  try { await refreshEquippedItemMeta(); } catch (e) {}
  if (!B.active || !B.tac || B.tac.unit !== P) return;
  list.innerHTML = '';
  const entries = tacEquippedSpells();
  entries.forEach(entry => {
    const sp = entry.spell;
    const ok = tacSpellSupported(sp);
    const cost = Math.max(0, Number(sp.mp) || 0);
    const poor = P.mp < cost;
    const b = document.createElement('button');
    b.type = 'button';
    b.disabled = !ok || poor;
    b.title = !ok ? '该精灵效果尚未接入' : (poor ? '气力不足' : '');
    b.innerHTML = '<span><b>' + ui2Esc(entry.itemName + ' · ' + sp.name) + '</b><br><small>' +
      ui2Esc((sp.description || '') + (ok ? '' : ' · 尚未接入')) + '</small></span>' +
      '<span class="mp' + (poor ? ' poor' : '') + '">' + cost + ' MP' + (poor ? ' · 不足' : '') + '</span>';
    b.onclick = () => { closeSkills(); tacBeginSpirit(sp); };
    list.appendChild(b);
  });
  if (!entries.length) list.innerHTML = '<div class="sk-empty">当前装备没有可发动的精灵</div>';
  else if (!entries.some(e => tacSpellSupported(e.spell) && P.mp >= Math.max(0, Number(e.spell.mp) || 0))) {
    list.innerHTML += '<div class="sk-empty">暂时没有可用精灵（气力不足或效果尚未接入）</div>';
  }
}
function tacSpellPool(sp) {
  if (sp && sp.kind === 'status') return B.enemies;
  if (sp && sp.kind === 'reverse') return tacUnits();
  return [P].concat(activeBattlePets()).filter(Boolean);
}
function tacSpellTargetsInArea(sp, center) {
  if (!sp || !center) return [];
  return tacSpellPool(sp).filter(x => {
    if (!x || x.ge == null || x.gs == null) return false;
    if (Math.abs(x.ge - center.e) > 2 || Math.abs(x.gs - center.s) > 2) return false;
    if (sp.kind === 'status') return !x.dead;
    if (sp.kind === 'revive') return (Number(x.hp) || 0) <= 0;
    return (Number(x.hp) || 0) > 0;
  });
}
function tacSpellSingleTargets(sp, u) {
  if (!sp || !u) return [];
  return tacSpellPool(sp).filter(x => {
    if (!x || x.ge == null || x.gs == null) return false;
    if (Math.abs(x.ge - u.ge) + Math.abs(x.gs - u.gs) > TAC_SPIRIT_RANGE) return false;
    if (sp.kind === 'status') return !x.dead;
    if (sp.kind === 'revive') return (Number(x.hp) || 0) <= 0;
    return (Number(x.hp) || 0) > 0;
  });
}
function tacSpellCenters(sp, u) {
  const out = [];
  for (const c of TAC_BOARD_CELLS) {
    if (Math.abs(c.e - u.ge) + Math.abs(c.s - u.gs) > TAC_SPIRIT_RANGE) continue;
    const center = { e: c.e, s: c.s };
    if (tacSpellTargetsInArea(sp, center).length) out.push(center);
  }
  return out;
}
function tacBeginSpirit(sp) {
  const t = B.tac;
  if (!B.active || !t || t.unit !== P || !sp) return;
  if (t.phase !== 'move' && t.phase !== 'action') return;
  if (!tacSpellSupported(sp)) { setHint('该精灵效果尚未接入'); return; }
  const cost = Math.max(0, Number(sp.mp) || 0);
  if (P.mp < cost) { setHint('气力不足，无法发动 ' + sp.name); return; }
  t.spirit = sp; t.spiritCenters = []; t.spiritPreview = null;
  t.targets = []; t.boomPlans = null; t.actionMode = 'spirit'; t.targetAction = 'spirit';
  if (sp.kind === 'field') {
    t.phase = 'busy'; updateTacUI();
    tacCastSpiritAt(sp, [], null);
    return;
  }
  if (Number(sp.target) === 0) {
    t.phase = 'busy'; updateTacUI();
    tacCastSpiritAt(sp, [P], null);
    return;
  }
  if (sp.aoe) {
    const centers = tacSpellCenters(sp, P);
    if (!centers.length) {
      t.actionMode = ''; t.targetAction = ''; t.spirit = null;
      setHint('射程内没有合适的目标');
      return;
    }
    t.phase = 'target'; t.spiritCenters = centers;
    updateTacUI();
    return;
  }
  const targets = tacSpellSingleTargets(sp, P);
  if (!targets.length) {
    t.actionMode = ''; t.targetAction = ''; t.spirit = null;
    setHint('射程内没有合适的目标');
    return;
  }
  t.phase = 'target'; t.targets = targets;
  updateTacUI();
}
function tacSpiritClick(e, ss) {
  const t = B.tac;
  if (!t || !B.active || t.phase !== 'target' || t.actionMode !== 'spirit' || !t.spirit) return;
  const sp = t.spirit;
  if (sp.aoe) {
    const center = (t.spiritCenters || []).find(c => c.e === e && c.s === ss);
    if (!center) { setHint('请选择高亮的 5×5 中心格'); return; }
    const targets = tacSpellTargetsInArea(sp, center);
    if (!targets.length) { setHint('这个范围里没有可作用的目标'); return; }
    t.phase = 'busy'; updateTacUI();
    tacCastSpiritAt(sp, targets, center);
    return;
  }
  const target = (t.targets || []).find(x => x.ge === e && x.gs === ss);
  if (!target) { setHint('请选择高亮的目标'); return; }
  t.phase = 'busy'; updateTacUI();
  tacCastSpiritAt(sp, [target], null);
}
async function tacCastSpiritAt(sp, targets, center) {
  const t = B.tac;
  if (!t || !B.active || !sp) return;
  const u = t.unit;
  const cost = Math.max(0, Number(sp.mp) || 0);
  if (!u || u !== P || P.mp < cost) { t.phase = 'action'; updateTacUI(); return; }
  P.mp -= cost;
  t.targets = []; t.spiritCenters = []; t.spiritPreview = null; t.boomPlans = null;
  t.spirit = null; t.actionMode = ''; t.targetAction = '';
  updateHudState();
  blog('你发动了 ' + sp.name + (center ? '（5×5）' : ''));
  const affected = (targets || []).filter(Boolean);
  if (sp.kind === 'field') {
    if (!sp.element || sp.element === 'none') {
      t.field = null;
      blog('属性场被调和清除了');
    } else {
      t.field = {
        element: sp.element, power: Math.max(0, Number(sp.power) || 0),
        source: u, remaining: Math.max(1, Number(sp.duration) || 1),
        fresh: true, lastTickRound: t.round
      };
      blog('属性场：' + elementLabel(sp.element) + ' ' + Math.max(0, Number(sp.power) || 0) + '%');
    }
  } else if (sp.kind === 'reverse') {
    for (const target of affected) {
      if (!tacUnitAlive(target)) continue;
      target.reversed = !target.reversed;
      blog(tacName(target) + (target.reversed ? ' 的属性反转了' : ' 的属性恢复了'));
      const p = tacStatusFloatPos(target);
      addFloat(p.x, p.y - 55, target.reversed ? '反转' : '恢复');
      await sleep(180);
      if (B.tac !== t || !B.active) return;
    }
  } else {
  for (const target of affected) {
    let note = '';
    if (sp.kind === 'heal') {
      if (!tacUnitAlive(target)) continue;
      const max = unitMaxHp(target);
      const before = Number(target.hp) || 0;
      const amount = Math.max(0, Number(sp.power) || 0);
      target.hp = Math.min(max, before + amount);
      const healed = target.hp - before;
      note = '+' + healed;
      blog(tacName(target) + ' 回复了 ' + healed + ' 点耐久力');
    } else if (sp.kind === 'cleanse') {
      const st = tacStatusOf(target);
      if (st && (sp.status === 'all' || !sp.status || st.type === sp.status)) {
        target.status = null;
        note = '净化';
        blog(tacName(target) + ' 的' + tacStatusLabel(st.type) + '状态被净化了');
      }
    } else if (sp.kind === 'revive') {
      if ((Number(target.hp) || 0) > 0) continue;
      const max = unitMaxHp(target);
      target.hp = Math.max(1, Math.min(max, Number(sp.power) || 1));
      delete target.dead; target.downAt = 0; target.react = null; target.status = null;
      note = '复活';
      blog(tacName(target) + ' 被复活了');
    } else if (sp.kind === 'status') {
      if (!tacUnitAlive(target)) continue;
      if (tacStatusOf(target)) { blog(tacName(target) + ' 已经有一个异常状态'); continue; }
      const chance = Math.max(1, Math.min(100, Number(sp.chance) || 100));
      if (Math.random() * 100 >= chance) { blog(tacName(target) + ' 抵抗了' + sp.name); continue; }
      if (tacSetStatus(target, sp.status, u, sp.duration || 1, sp.name)) {
        note = tacStatusLabel(sp.status);
        blog(tacName(target) + ' 进入了' + note + '状态');
      }
    }
    if (note) {
      const p = tacStatusFloatPos(target);
      addFloat(p.x, p.y - 55, note);
    }
    await sleep(180);
    if (B.tac !== t || !B.active) return;
  }
  }
  updateTacUI();
  saveGame(true);
  await sleep(220);
  if (B.tac !== t || !B.active) return;
  tacEndTurn(u);
  if (tacCheckEnd()) return;
  await tacticsNextTurn();
}

async function openBattleItems() {
  const t = B.tac;
  if (!B.active || !t || t.unit !== P || (t.phase !== 'move' && t.phase !== 'action')) return;
  const panel = document.getElementById('skillPanel'), list = document.getElementById('skList');
  if (!panel || !list) return;
  const title = document.getElementById('skTitleText'); if (title) title.textContent = '使用战斗道具';
  document.getElementById('skClose').textContent = '返回';
  document.getElementById('skMp').textContent = 'HP ' + P.hp + ' / ' + P.maxhp + ' · MP ' + P.mp + ' / ' + P.maxmp;
  list.innerHTML = '<div style="color:#8f7c5c;padding:6px 0">读取背包…</div>';
  panel.classList.add('on');
  await ensureItemMeta((P.inventory || []).map(e => e && e.id).filter(id => typeof id === 'number'));
  if (!B.active || !B.tac || B.tac.unit !== P || B.tac.phase === 'over' || B.tac.phase === 'busy') return;
  list.innerHTML = '';
  let usable = 0;
  (P.inventory || []).forEach(entry => {
    if (!entry || entry.count <= 0) return;
    const meta = M.items && M.items[entry.id];
    const effect = battleItemEffect(meta);
    if (!effect) return;
    usable++;
    const fullNow = effect.kind === 'hp' ? (P.hp >= P.maxhp) : (P.mp >= P.maxmp);
    const b = document.createElement('button');
    b.type = 'button'; b.disabled = fullNow;
    b.innerHTML = '<span><b>' + ui2Esc((meta.name || '物品') + ' ×' + entry.count) + '</b><br><small>' + ui2Esc(meta.description || '') + ' · ' + ui2Esc(effect.label) + '</small></span>' +
      '<span class="mp">' + (effect.kind === 'hp' ? 'HP' : 'MP') + ' +' + effect.amount + (fullNow ? ' · 已满' : '') + '</span>';
    b.onclick = () => { closeSkills(); tacUseBattleItem(entry.id); };
    list.appendChild(b);
  });
  if (!usable) list.innerHTML = '<div class="sk-empty">没有可在战斗中使用的回复道具</div>';
}
async function tacUseBattleItem(id) {
  const t = B.tac;
  if (!B.active || !t || t.unit !== P || (t.phase !== 'move' && t.phase !== 'action')) return;
  const meta = M.items && M.items[id], effect = battleItemEffect(meta);
  const entry = (P.inventory || []).find(e => e && e.id === id);
  if (!effect || !meta || !entry || entry.count <= 0) { setHint('这个物品现在不能使用'); return; }
  if (effect.kind === 'hp' && P.hp >= P.maxhp && !(effect.scope === 'all' && activeBattlePets().some(p => p.hp > 0 && p.hp < p.max_hp))) {
    setHint('耐久力已满，不需要使用'); return;
  }
  if (effect.kind === 'mp' && P.mp >= P.maxmp) { setHint('气力已满，不需要使用'); return; }
  t.phase = 'busy'; t.moveCells = []; t.targets = []; t.boomPlans = null; t.actionMode = ''; t.targetAction = '';
  entry.count -= 1;
  if (entry.count <= 0) P.inventory = (P.inventory || []).filter(e => e && e.id !== id);
  let restored = 0;
  if (effect.kind === 'hp') {
    const targets = effect.scope === 'all' ? [P].concat(activeBattlePets()) : [P];
    for (const u of targets) {
      if (!u || u.hp == null || u.hp <= 0) continue;
      const before = u.hp;
      u.hp = Math.min(u.max_hp || u.maxhp || 1, u.hp + effect.amount);
      restored += Math.max(0, u.hp - before);
    }
    blog('你使用了 ' + meta.name + '，恢复了 ' + restored + ' 点耐久力');
    addFloat(P.ax || S.vw * 0.28, (P.ay || S.vh * 0.5) - 58, '+' + restored);
  } else {
    const before = P.mp;
    P.mp = Math.min(P.maxmp || 1, P.mp + effect.amount);
    restored = Math.max(0, P.mp - before);
    blog('你使用了 ' + meta.name + '，恢复了 ' + restored + ' 点气力');
    addFloat(P.ax || S.vw * 0.28, (P.ay || S.vh * 0.5) - 58, '气力 +' + restored);
  }
  if (/药草/.test(meta.name || '')) {
    P.potions = (P.inventory || []).filter(e => /药草/.test((M.items && M.items[e.id] && M.items[e.id].name) || '')).reduce((n, e) => n + e.count, 0);
  }
  updateHudState();
  saveGame(true);
  await sleep(420);
  if (B.tac !== t || !B.active) return;
  tacEndTurn(P);
  if (tacCheckEnd()) return;
  await tacticsNextTurn();
}
async function tacBoomerangAttack(u, area, face) {
  const t = B.tac;
  if (!t || !B.active || !u || !area) return false;
  t.phase = 'busy'; t.targets = []; t.moveCells = []; t.boomPlans = null;
  updateTacUI();
  const targets = tacBoomerangTargets(area);
  if (!targets.length) return false;
  const f = face || tacFaceForUnit(u);
  u.face = { e: f.e, s: f.s };
  await ensureTacDir(u, tacFaceDir(f));
  if (u.set && u.set.attack && u.set.attack.length) u.atkAnim = { elapsed: 0, total: 680, strike: true };
  let img = null;
  try {
    const arm = P.equip && P.equip.arm;
    if (arm && arm.id != null) img = await loadImage('/api/play/item/' + arm.id + '.png?v=876');
  } catch (e) { img = null; }
  const ell = tacBoomerangEllipse(area);
  if (ell) {
    B.boom = { area: area, targets: targets, img: img, start: performance.now(), dur: 1100,
      cx: ell.cx, cy: ell.cy, rx: ell.rx, ry: ell.ry };
  }
  AU.sfx('sap_02');
  await sleep(120);
  for (const target of targets) {
    if (!tacUnitAlive(target)) continue;
    await hitEnemy(u, target, '你·回旋镖', 0.5, {
      noCounter: true, quick: true, keepAttackerFacing: true, noAttackAnim: true, noWeaponEffect: true
    });
    if (B.tac !== t || !B.active) { B.boom = null; return false; }
    if (tacCheckEnd()) { B.boom = null; return false; }
    await sleep(70);
  }
  B.boom = null;
  await sleep(140);
  return true;
}
async function tacExecuteBoomerang(t, plan) {
  const u = t && t.unit;
  if (!t || !u || !plan) return;
  const area = plan.area;
  if (plan.face) u.face = { e: plan.face.e, s: plan.face.s };
  await tacBoomerangAttack(u, area, plan.face);
  if (B.tac !== t || !B.active || t.phase === 'over') return;
  tacEndTurn(u);
  await sleep(160);
  await tacticsNextTurn();
}
async function tacEnemyAct(u, targets) {
  const t = B.tac;
  if (!t || !B.active) return;
  if (!targets) targets = tacUnits().filter(tacIsAlly);
  if (!targets.length) return;
  const distTo = a => Math.abs(a.ge - u.ge) + Math.abs(a.gs - u.gs);
  targets.sort((a, b) => distTo(a) - distTo(b) || (a.hp / tacMaxHp(a)) - (b.hp / tacMaxHp(b)) || ((a._tid || 0) - (b._tid || 0)));
  const target = targets[0];
  let adjacent = distTo(target) === 1;
  if (!adjacent) {
    const cells = tacReachable(u);
    let best = null;
    for (const c of cells) {
      if (Math.abs(c.e - target.ge) + Math.abs(c.s - target.gs) !== 1) continue;
      if (!best || c.cost < best.cost) best = c;
    }
    if (best) {
      const path = tacPathTo(u, best.e, best.s) || [{ e: best.e, s: best.s }];
      t.moved = true; t.moveCells = [];
      updateTacUI();
      await tacWalkPath(u, path);
      if (B.tac !== t || !B.active || t.phase === 'over' || !tacUnitAlive(u)) return;
      await sleep(160);
      adjacent = distTo(target) === 1;
    } else {
      let step = null, bd = Infinity;
      for (const c of cells) {
        let d = Infinity;
        for (const a of targets) d = Math.min(d, Math.abs(c.e - a.ge) + Math.abs(c.s - a.gs));
        if (d < bd || (d === bd && step && c.cost > step.cost)) { bd = d; step = c; }
      }
      if (step) {
        const path = tacPathTo(u, step.e, step.s) || [{ e: step.e, s: step.s }];
        t.moved = true; t.moveCells = [];
        updateTacUI();
        await tacWalkPath(u, path);
        if (B.tac !== t || !B.active || t.phase === 'over' || !tacUnitAlive(u)) return;
        await sleep(160);
        adjacent = false;
      }
    }
  }
  if (!tacUnitAlive(target)) return;
  if (adjacent) {
    await hitEnemy(u, target, tacName(u), 1, { noCounter: u === P && isPlayerRangedWeapon(), throwAxe: u === P && isPlayerThrowAxe() });
    if (B.tac !== t || !B.active || t.phase === 'over') return;
    tacCheckEnd();
  }
}

// v8.44: auto-battle for ally turns. Reuse the enemy AI with the opposite target list:
// walk toward the nearest enemy (or a reachable tile next to it), then attack when adjacent.
function tacAutoBoomerangPlan(u) {
  const positions = [{ e: u.ge, s: u.gs, cost: 0 }].concat(tacReachable(u));
  let best = null;
  for (const c of positions) {
    for (const face of TAC_CARDINAL_FACES) {
      const area = tacBoomerangCellsAt(c.e, c.s, face);
      const targets = tacBoomerangTargets(area);
      if (!targets.length) continue;
      const score = targets.length;
      if (!best || score > best.score || (score === best.score && c.cost < best.cell.cost)) {
        best = { cell: c, face: face, area: area, targets: targets, score: score };
      }
    }
  }
  return best;
}
async function tacAutoBoomerangAdvance(u) {
  const enemies = B.enemies.filter(e => !e.dead);
  if (!enemies.length) return;
  const cells = [{ e: u.ge, s: u.gs, cost: 0 }].concat(tacReachable(u));
  let best = null;
  for (const c of cells) {
    let dmin = Infinity;
    for (const e of enemies) {
      const d = Math.abs(c.e - e.ge) + Math.abs(c.s - e.gs);
      if (d < dmin) dmin = d;
    }
    const pref = dmin >= 2 ? Math.abs(dmin - 2) : 10 + (2 - dmin);
    if (!best || pref < best.pref || (pref === best.pref && c.cost < best.cell.cost)) {
      best = { cell: c, pref: pref };
    }
  }
  if (!best || (best.cell.e === u.ge && best.cell.s === u.gs)) return;
  const t = B.tac;
  const path = tacPathTo(u, best.cell.e, best.cell.s);
  if (!path || !path.length) return;
  t.moved = true; t.moveCells = []; updateTacUI();
  await tacWalkPath(u, path);
  if (B.tac !== t || !B.active || t.phase === 'over' || !tacUnitAlive(u)) return;
}
async function tacAutoBoomerangAct(u) {
  const t = B.tac;
  if (!t || !B.active) return;
  t.phase = 'busy'; t.moveCells = []; t.targets = []; t.boomPlans = null;
  updateTacUI();
  const plan = tacAutoBoomerangPlan(u);
  if (plan) {
    if (plan.cell.cost > 0) {
      const path = tacPathTo(u, plan.cell.e, plan.cell.s);
      if (path && path.length) {
        t.moved = true;
        await tacWalkPath(u, path);
        if (B.tac !== t || !B.active || t.phase === 'over' || !tacUnitAlive(u)) return;
      }
    }
    if (plan.targets.some(e => !e.dead) && u.ge === plan.cell.e && u.gs === plan.cell.s) {
      u.face = { e: plan.face.e, s: plan.face.s };
      const acted = await tacBoomerangAttack(u, plan.area, plan.face);
      if (acted || !B.active || B.tac !== t || t.phase === 'over') return;
    }
  }
  if (B.tac !== t || !B.active) return;
  await tacAutoBoomerangAdvance(u);
}
function tacPickRangedTargetAt(cell, targets) {
  const dist = e => Math.abs(cell.e - e.ge) + Math.abs(cell.s - e.gs);
  return targets.slice().sort((a, b) => {
    const da = dist(a), db = dist(b);
    const pa = da === 1 ? 1 : 0, pb = db === 1 ? 1 : 0;
    return pa - pb ||
      ((a.hp / tacMaxHp(a)) - (b.hp / tacMaxHp(b))) ||
      (da - db) ||
      ((a._tid || 0) - (b._tid || 0));
  })[0];
}
function tacAutoRangedPlan(u) {
  const positions = [{ e: u.ge, s: u.gs, cost: 0 }].concat(tacReachable(u));
  let best = null;
  for (const c of positions) {
    const targets = B.enemies.filter(e => {
      if (e.dead) return false;
      const d = Math.abs(c.e - e.ge) + Math.abs(c.s - e.gs);
      return d >= 1 && d <= 5;
    });
    if (!targets.length) continue;
    const target = tacPickRangedTargetAt(c, targets);
    const d = Math.abs(c.e - target.ge) + Math.abs(c.s - target.gs);
    const penalty = d === 1 ? 1 : 0;
    const hpScore = target.hp / tacMaxHp(target);
    if (!best ||
        penalty < best.penalty ||
        (penalty === best.penalty && c.cost < best.cell.cost) ||
        (penalty === best.penalty && c.cost === best.cell.cost && hpScore < best.hpScore)) {
      best = { cell: c, target: target, penalty: penalty, hpScore: hpScore };
    }
  }
  return best;
}
async function tacAutoRangedAdvance(u) {
  const enemies = B.enemies.filter(e => !e.dead);
  if (!enemies.length) return;
  const cells = [{ e: u.ge, s: u.gs, cost: 0 }].concat(tacReachable(u));
  let best = null;
  for (const c of cells) {
    let dmin = Infinity;
    for (const e of enemies) {
      const d = Math.abs(c.e - e.ge) + Math.abs(c.s - e.gs);
      if (d < dmin) dmin = d;
    }
    if (!best || dmin < best.dmin || (dmin === best.dmin && c.cost < best.cell.cost)) {
      best = { cell: c, dmin: dmin };
    }
  }
  if (!best || (best.cell.e === u.ge && best.cell.s === u.gs)) return;
  const t = B.tac;
  const path = tacPathTo(u, best.cell.e, best.cell.s);
  if (!path || !path.length) return;
  t.moved = true; t.moveCells = []; updateTacUI();
  await tacWalkPath(u, path);
  if (B.tac !== t || !B.active || t.phase === 'over' || !tacUnitAlive(u)) return;
}
async function tacAutoRangedAct(u) {
  const t = B.tac;
  if (!t || !B.active) return;
  t.phase = 'busy'; t.moveCells = []; t.targets = []; t.boomPlans = null;
  updateTacUI();
  const plan = tacAutoRangedPlan(u);
  if (plan) {
    if (plan.cell.cost > 0) {
      const path = tacPathTo(u, plan.cell.e, plan.cell.s);
      if (path && path.length) {
        t.moved = true;
        await tacWalkPath(u, path);
        if (B.tac !== t || !B.active || t.phase === 'over' || !tacUnitAlive(u)) return;
      }
    }
    if (u.ge === plan.cell.e && u.gs === plan.cell.s && plan.target && !plan.target.dead) {
      await hitEnemy(u, plan.target, tacName(u), 1, { noCounter: true, throwAxe: u === P && isPlayerThrowAxe() });
      if (B.tac !== t || !B.active) return;
      tacCheckEnd();
      return;
    }
  }
  if (B.tac !== t || !B.active) return;
  await tacAutoRangedAdvance(u);
}
async function tacAutoAllyAct(u) {
  const t = B.tac;
  if (!t || !B.active) return;
  t.phase = 'busy'; t.moveCells = []; t.targets = []; t.boomPlans = null;
  updateTacUI();
  await sleep(160);
  if (B.tac !== t || !B.active) return;
  if (u === P && isPlayerBoomerang()) {
    await tacAutoBoomerangAct(u);
    return;
  }
  if (u === P && (isPlayerBow() || isPlayerThrowAxe())) {
    await tacAutoRangedAct(u);
    return;
  }
  await tacEnemyAct(u, tacUnits().filter(x => !tacIsAlly(x)));
}

// Called when the player switches auto ON during their own (still waiting) turn.
function tacAutoStartCurrent() {
  const t = B.tac;
  if (!t || !B.active || !AUTO_BATTLE) return false;
  if (!t.unit || !tacIsAlly(t.unit)) return false;
  if (t.phase !== 'move' && t.phase !== 'action' && t.phase !== 'target') return false;
  const u = t.unit;
  (async () => {
    await tacAutoAllyAct(u);
    if (B.tac !== t || !B.active || t.phase === 'over') return;
    tacEndTurn(u);
    await sleep(220);
    if (B.tac !== t || !B.active) return;
    tacticsNextTurn();
  })();
  return true;
}

function syncAutoBattleUI() {
  const battleBtn = document.getElementById('tacAutoBtn');
  if (battleBtn) battleBtn.textContent = AUTO_BATTLE ? '自动：开' : '自动：关';
  const sysBtn = document.getElementById('autoSysBtn');
  if (sysBtn) sysBtn.textContent = AUTO_BATTLE ? '自动战斗：开' : '自动战斗：关';
}

function toggleAutoBattle() {
  AUTO_BATTLE = !AUTO_BATTLE;
  try { localStorage.setItem('sa_auto_battle', AUTO_BATTLE ? '1' : '0'); } catch (e) {}
  syncAutoBattleUI();
  const t = B.tac;
  if (!AUTO_BATTLE) {
    if (t && t.phase === 'target') {
      t.phase = t.moved ? 'action' : 'move';
      t.targets = [];
    }
    updateTacUI();
    return;
  }
  tacAutoStartCurrent();
  updateTacUI();
}

function tacticsBegin() {
  const es = battleEnemySlots(B.enemies.length);
  B.enemies.forEach((e, i) => {
    const pos = es[i] || es[es.length - 1] || { e: 0, s: BATTLE_ROW.enemyFront };
    e.ge = pos.e; e.gs = pos.s; e.mov = combatMovement(e); e.defending = false; e.atkAnim = null; e.walk = null; e.shakeUntil = 0;
    e.paralysis = 0; e.status = null; e.reversed = false; e.face = { e: 0, s: 1 };
    delete e.dead; // rebuilt as alive enemies in this battle; dead enemies have already been filtered above
  });
  P.ge = OUR_PARTY_SLOTS.people[0].e; P.gs = OUR_PARTY_SLOTS.people[0].s; P.mov = combatMovement(P);
  P.defending = false; P.paralysis = 0; P.status = null; P.reversed = false; P.atkAnim = null; P.walk = null; P.shakeUntil = 0; delete P.dead;
  P.set = B.playerSet; P.dir = 3; P.face = { e: 0, s: -1 };
  activeBattlePets().forEach((pet, i) => {
    const slot = OUR_PARTY_SLOTS.pets[i] || OUR_PARTY_SLOTS.pets[OUR_PARTY_SLOTS.pets.length - 1];
    pet.ge = slot.e; pet.gs = slot.s; pet.mov = combatMovement(pet);
    pet.defending = false; pet.paralysis = 0; pet.status = null; pet.reversed = false; pet.atkAnim = null; pet.walk = null; pet.shakeUntil = 0; delete pet.dead;
    pet.set = B.petSets[i] || B.petSet;
    if (pet.set) pet.spriteInfo = pet.set.idle;
    pet.scale = B.petScales[i] || pet.scale || 1;
    pet.dir = 3; pet.face = { e: 0, s: -1 };
  });
  B.tac = { round: 0, order: [], at: 0, unit: null, phase: 'busy', moved: false, moveCells: [], targets: [], boomPlans: null, field: null };
  B.boom = null;
  document.getElementById('battle').classList.add('tactics');
  B.phase = 'tactics';
  blog('战棋模式：按速度排队行动，每轮可移动 ' + TAC_MOV + ' 格并行动 1 次');
  tacticsStartRound();
  tacticsNextTurn();
}

function canvasRoundRectPath(x, y, w, h, r) {
  const rr = Math.max(0, Math.min(r, w / 2, h / 2));
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}
// Light frosted-glass canvas pill used by battle nameplates, status tags and feedback.
function drawFrostedPlate(x, y, w, h, r, topColor, bottomColor) {
  if (![x, y, w, h].every(Number.isFinite) || w <= 0 || h <= 0) return false;
  ctx.save();
  ctx.shadowColor = 'rgba(9,28,42,.24)'; ctx.shadowBlur = 8; ctx.shadowOffsetY = 2;
  const g = ctx.createLinearGradient(0, y, 0, y + h);
  g.addColorStop(0, topColor || 'rgba(255,255,255,.96)');
  g.addColorStop(1, bottomColor || 'rgba(221,237,246,.88)');
  canvasRoundRectPath(x, y, w, h, r);
  ctx.fillStyle = g; ctx.fill();
  ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
  ctx.lineWidth = 1.1; ctx.strokeStyle = 'rgba(255,255,255,.96)'; ctx.stroke();
  ctx.restore();
  return true;
}
function drawUnitPlate(u, name, level, hp, maxHp, options) {
  options = options || {};
  if (!u || !Number.isFinite(u.cx) || !Number.isFinite(u.dy)) return null;
  const isPlayer = !!options.player;
  // Overhead shows element icons plus resource meters. Name, level and exact
  // values live in the hover tooltip; do not draw UI text outside the icons.
  const maxMp = Number(options.maxmp != null ? options.maxmp : (isPlayer ? P.maxmp : (u.max_mp != null ? u.max_mp : u.maxmp)));
  const hasMana = Number.isFinite(maxMp) && maxMp > 0;
  const w = isPlayer ? 68 : 60;
  const hpBarH = 5.2, mpBarH = 3.4, gap = 2.2;
  const h = hasMana ? hpBarH + gap + mpBarH : hpBarH;
  const x = Math.round(u.cx - w / 2);
  const barY = Math.round(u.dy - h - 6);
  const elementLayout = battleElementIconLayout(battlePlateElementSource(u, options));
  const iconRowH = elementLayout.length ? BATTLE_ELEMENT_ICON_BIG : 0;
  const iconBarGap = elementLayout.length ? BATTLE_ELEMENT_ICON_BAR_GAP : 0;
  const y = barY - iconRowH - iconBarGap;
  const meter = (my, mh, ratio, top, bottom, bg, stroke) => {
    canvasRoundRectPath(x, my, w, mh, mh / 2);
    ctx.fillStyle = bg; ctx.fill();
    const pct = Math.max(0, Math.min(1, ratio));
    if (pct > 0) {
      const g = ctx.createLinearGradient(0, my, 0, my + mh);
      g.addColorStop(0, top); g.addColorStop(1, bottom);
      const inset = mh > 4 ? 0.8 : 0.6;
      const innerW = w - inset * 2;
      canvasRoundRectPath(x + inset, my + inset, Math.max(mh - inset * 2, innerW * pct), mh - inset * 2, Math.max(0.4, (mh - inset * 2) / 2));
      ctx.fillStyle = g; ctx.fill();
    }
    canvasRoundRectPath(x, my, w, mh, mh / 2);
    ctx.lineWidth = mh > 4 ? 1.05 : 0.85; ctx.strokeStyle = stroke; ctx.stroke();
  };
  ctx.save();
  const pct = Math.max(0, Math.min(1, (Number(hp) || 0) / Math.max(1, Number(maxHp) || 1)));
  if (options.tone === 'enemy') meter(barY, hpBarH, pct, '#f09a85', '#d25f50', 'rgba(40,47,50,.48)', 'rgba(255,244,234,.92)');
  else if (pct < 0.3) meter(barY, hpBarH, pct, '#f2b56d', '#d77c45', 'rgba(28,56,75,.40)', 'rgba(255,255,255,.90)');
  else meter(barY, hpBarH, pct, '#8edb8a', '#4ca869', 'rgba(28,56,75,.40)', 'rgba(255,255,255,.90)');
  if (hasMana) {
    const mpct = Math.max(0, Math.min(1, (Number(isPlayer ? options.mp : u.mp) || 0) / Math.max(1, maxMp)));
    meter(barY + hpBarH + gap, mpBarH, mpct, '#7bc9df', '#3f86a2', 'rgba(28,56,75,.34)', 'rgba(255,255,255,.82)');
  }
  ctx.restore();
  if (elementLayout.length) {
    const rowW = elementLayout.reduce((sum, item) => sum + item.size, 0) + BATTLE_ELEMENT_ICON_GAP * (elementLayout.length - 1);
    let left = Math.round(u.cx - rowW / 2);
    const iconCy = Math.round(barY - BATTLE_ELEMENT_ICON_BAR_GAP - BATTLE_ELEMENT_ICON_BIG / 2);
    for (const item of elementLayout) {
      drawBattleElementIcon(item, left + item.size / 2, iconCy);
      left += item.size + BATTLE_ELEMENT_ICON_GAP;
    }
  }
  const plate = { x: x, y: y, w: w, h: h + iconRowH + iconBarGap, hasMana: hasMana };
  u.plate = plate;
  return plate;
}
// v8.59: richer battle feedback. Floats are classified by text and rendered with
// tone-specific size/colour, layered outlines, and a short burst/sparkle layer.
const COMBAT_FLOAT_BASE = {
  size: 20, weight: 800, tagSize: 11, tagWeight: 800,
  ink: '#35586d', tagInk: '#35586d', outline: 'rgba(255,250,240,.97)', line: 3.6,
  shadow: 'rgba(18,38,50,.45)', glow: 'rgba(255,255,255,.2)',
  tagBg: 'rgba(255,250,240,.88)', tagBorder: 'rgba(255,255,255,.94)'
};
const COMBAT_FLOAT_TONES = {
  damage: { size: 21, ink: '#a23525', tagInk: '#8d2a1f', line: 4.0, glow: 'rgba(255,180,110,.25)' },
  crit: { size: 30, weight: 900, tagSize: 12, tagWeight: 900, ink: '#611512', tagInk: '#ffe4a3',
    line: 4.8, glow: 'rgba(255,176,54,.62)', shadow: 'rgba(84,24,0,.68)',
    tagBg: 'rgba(103,23,16,.94)', tagBorder: 'rgba(255,222,149,.94)' },
  heal: { size: 22, ink: '#147652', tagInk: '#176143', line: 4.0, glow: 'rgba(137,240,184,.45)', outline: 'rgba(247,255,247,.98)' },
  poison: { size: 22, ink: '#6b2b8e', tagInk: '#dbf7dd', line: 3.8, glow: 'rgba(194,130,238,.55)',
    outline: 'rgba(255,247,255,.97)', tagBg: 'rgba(41,108,60,.94)', tagBorder: 'rgba(183,232,188,.92)' },
  paralysis: { size: 21, ink: '#896109', line: 3.8, glow: 'rgba(255,213,83,.6)', outline: 'rgba(255,251,228,.98)' },
  stone: { size: 20, ink: '#4f5c67', glow: 'rgba(190,208,215,.36)' },
  sleep: { size: 20, ink: '#225c7e', glow: 'rgba(144,221,255,.46)' },
  confusion: { size: 22, ink: '#652c89', glow: 'rgba(209,148,245,.58)', outline: 'rgba(255,247,255,.97)' },
  drunk: { size: 20, ink: '#91500e', glow: 'rgba(255,173,91,.47)' },
  wake: { size: 19, ink: '#1e6f80', glow: 'rgba(155,236,245,.4)' },
  cleanse: { size: 20, ink: '#167168', glow: 'rgba(155,239,226,.4)' },
  revive: { size: 23, ink: '#7b5710', glow: 'rgba(255,225,147,.55)' },
  reverse: { size: 21, ink: '#5e3b9a', glow: 'rgba(207,173,255,.55)' },
  capture: { size: 21, ink: '#17636d', glow: 'rgba(154,230,234,.4)' },
  mp: { size: 20, ink: '#1c698d', glow: 'rgba(158,224,249,.4)' },
  miss: { size: 15, weight: 800, ink: '#45677c', line: 3.3, glow: 'rgba(255,255,255,.16)' },
  counter: { size: 19, ink: '#954019', glow: 'rgba(255,171,100,.4)' },
  neutral: { size: 19, ink: '#35586d', glow: 'rgba(255,255,255,.22)' }
};
function combatFloatLook(tone) {
  const base = COMBAT_FLOAT_TONES[tone] || COMBAT_FLOAT_TONES.neutral;
  const v = Object.assign({}, COMBAT_FLOAT_BASE, base);
  v.font = v.weight + ' ' + v.size + 'px "Microsoft YaHei",sans-serif';
  v.tagFont = v.tagWeight + ' ' + v.tagSize + 'px "Microsoft YaHei",sans-serif';
  if (tone === 'miss') v.font = 'italic ' + v.font;
  return v;
}
function floatToneInfo(text) {
  const raw = String(text == null ? '' : text).trim();
  if (/^MISS$/i.test(raw)) return { main: 'MISS', tag: '', tone: 'miss' };
  const m = raw.match(/^([+-]\d+)\s*(.*)$/);
  if (m) {
    const num = m[1];
    const tag = (m[2] || '').replace(/\s+/g, ' ').trim();
    if (num.charAt(0) === '+') return { main: num, tag: tag, tone: 'heal' };
    if (/暴击/.test(tag)) return { main: num, tag: '暴击', tone: 'crit' };
    if (/毒/.test(tag)) return { main: num, tag: '毒', tone: 'poison' };
    return { main: num, tag: tag, tone: 'damage' };
  }
  if (/^气力\s*/.test(raw)) return { main: raw, tag: '', tone: 'mp' };
  if (/捕捉成功|捕获成功|逃跑成功/.test(raw)) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: 'capture' };
  if (/捕捉失败|捕获失败|逃跑失败/.test(raw)) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: 'miss' };
  for (const key of Object.keys(TAC_STATUS_LABEL)) {
    if (raw.indexOf(TAC_STATUS_LABEL[key]) >= 0) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: key };
  }
  if (/反击|借机攻击/.test(raw)) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: 'counter' };
  if (/净化/.test(raw)) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: 'cleanse' };
  if (/复活/.test(raw)) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: 'revive' };
  if (/反转|恢复/.test(raw)) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: 'reverse' };
  if (/醒来/.test(raw)) return { main: raw.replace(/[!！]+$/, ''), tag: '', tone: 'wake' };
  return { main: raw, tag: '', tone: 'neutral' };
}
function drawBattleStar(x, y, r, color) {
  ctx.save();
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(x, y - r);
  ctx.quadraticCurveTo(x + r * .25, y - r * .25, x + r, y);
  ctx.quadraticCurveTo(x + r * .25, y + r * .25, x, y + r);
  ctx.quadraticCurveTo(x - r * .25, y + r * .25, x - r, y);
  ctx.quadraticCurveTo(x - r * .25, y - r * .25, x, y - r);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}
function drawCombatFloatCritBurst(age, halfW, alpha, seed) {
  const k = Math.max(0, Math.min(1, age / .46));
  const av = alpha * Math.max(0, 1 - k);
  if (av <= .01) return;
  ctx.save();
  ctx.globalAlpha = av;
  const gr = ctx.createRadialGradient(0, 0, 2, 0, 0, halfW + 30);
  gr.addColorStop(0, 'rgba(255,229,143,.34)');
  gr.addColorStop(.55, 'rgba(255,177,67,.14)');
  gr.addColorStop(1, 'rgba(255,160,50,0)');
  ctx.fillStyle = gr;
  ctx.beginPath(); ctx.arc(0, 0, halfW + 30, 0, Math.PI * 2); ctx.fill();
  ctx.rotate((seed || 0) * .07 + age * .20);
  ctx.lineCap = 'round';
  for (let i = 0; i < 14; i++) {
    const a = i * Math.PI / 7;
    const len = (i % 2 === 0 ? 17 : 10) * (1 - .45 * k);
    const r0 = Math.max(17, halfW * .5) + k * 7;
    const r1 = r0 + len;
    ctx.beginPath();
    ctx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0 * .68);
    ctx.lineTo(Math.cos(a) * r1, Math.sin(a) * r1 * .68);
    ctx.lineWidth = i % 2 === 0 ? 2.3 : 1.3;
    ctx.strokeStyle = i % 2 === 0 ? 'rgba(255,244,208,.98)' : 'rgba(255,184,79,.9)';
    ctx.stroke();
  }
  ctx.restore();
}
function drawCombatFloatDamageSlash(age, halfW, alpha) {
  const k = Math.min(1, age / .28);
  if (k >= 1) return;
  ctx.save();
  ctx.globalAlpha = alpha * (1 - k) * .85;
  ctx.strokeStyle = 'rgba(255,244,221,.96)';
  ctx.lineWidth = 2.4; ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(-halfW - 10, 8 + k * 4);
  ctx.lineTo(halfW + 10, -8 - k * 4);
  ctx.stroke();
  ctx.restore();
}
function drawCombatFloatHealSparkles(age, halfW, alpha, seed) {
  ctx.save();
  for (let i = 0; i < 6; i++) {
    const p = (age * .95 + i / 6) % 1;
    const dir = i % 2 ? 1 : -1;
    const x = dir * (halfW * .68 + 3 + (i % 3) * 3) + Math.sin((seed || 0) + i * 1.7) * 5;
    const y = -10 + Math.cos(i * 1.3) * 11 - p * 30;
    ctx.globalAlpha = alpha * (1 - p) * .85;
    ctx.strokeStyle = i % 3 === 0 ? '#f5ffe8' : '#a6f1be';
    ctx.lineWidth = 1.5;
    const s = 2.2 + 2.2 * (1 - p);
    ctx.beginPath();
    ctx.moveTo(x - s, y); ctx.lineTo(x + s, y);
    ctx.moveTo(x, y - s); ctx.lineTo(x, y + s);
    ctx.stroke();
  }
  ctx.restore();
}
function drawCombatFloatPoisonBubbles(age, halfW, alpha, seed) {
  ctx.save();
  for (let i = 0; i < 5; i++) {
    const p = (age * 1.2 + i / 5) % 1;
    const side = i % 2 ? 1 : -1;
    const x = side * (halfW * .55 + 8 + i * 2) * (.8 + .3 * p) + Math.sin((seed || 0) + i) * 3;
    const y = -16 + i * 6 - p * 28;
    const r = 1.8 + 2.8 * (1 - p);
    ctx.globalAlpha = alpha * (1 - p) * .8;
    ctx.fillStyle = 'rgba(124,61,166,.72)';
    ctx.strokeStyle = 'rgba(235,219,251,.9)';
    ctx.lineWidth = .9;
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(x - r * .32, y - r * .32, Math.max(.6, r * .28), 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,247,255,.8)'; ctx.fill();
  }
  ctx.restore();
}
function drawCombatFloatStatusRing(tone, age, halfW, alpha) {
  const look = combatFloatLook(tone);
  ctx.save();
  ctx.globalAlpha = alpha * Math.max(0, 1 - age * .75) * .75;
  ctx.strokeStyle = look.glow;
  ctx.lineWidth = 1.7;
  ctx.beginPath();
  ctx.ellipse(0, 2, halfW + 13 + age * 9, 14 + age * 4, 0, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}
function drawCombatFloat(f) {
  if (!f || !Number.isFinite(f.x) || !Number.isFinite(f.y)) return;
  const info = floatToneInfo(f.text);
  const look = combatFloatLook(info.tone);
  const total = Math.max(.01, Number(f.totalLife) || 1.1);
  const age = Math.max(0, Math.min(1, 1 - Number(f.life) / total));
  const fade = Math.max(0, Math.min(1, Number(f.life) / .33));
  const crit = info.tone === 'crit';
  const pop = 1 + (crit ? .28 : .11) * Math.sin(Math.PI * Math.min(1, age / (crit ? .36 : .28)));
  const shake = crit ? Math.sin(age * 72) * (1 - age) * 1.5 : 0;
  const drift = Math.sin(age * Math.PI + (Number(f.seed) || 0) * 1.7) * (crit ? 1.2 : 2.4);
  const x = Math.round(f.x + (Number(f.ox) || 0) + drift + shake);
  ctx.save();
  ctx.globalAlpha = fade;
  ctx.translate(x, Math.round(f.y));
  ctx.rotate(crit ? (-.035 + .012 * Math.sin(age * 17)) : (info.tone === 'damage' ? -.02 : 0));
  ctx.scale(pop, pop);
  ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.lineJoin = 'round';
  ctx.font = look.font;
  const mainW = ctx.measureText(info.main).width;
  let tagW = 0;
  if (info.tag) { ctx.font = look.tagFont; tagW = ctx.measureText(info.tag).width; }
  const tagPad = 8, gap = info.tag ? 6 : 0;
  const totalW = mainW + (info.tag ? gap + tagW + tagPad : 0);
  const tx = -totalW / 2;
  const halfW = totalW / 2;
  if (crit) drawCombatFloatCritBurst(age, halfW, fade, f.seed);
  else if (info.tone === 'heal') drawCombatFloatHealSparkles(age, halfW, fade, f.seed);
  else if (info.tone === 'poison') drawCombatFloatPoisonBubbles(age, halfW, fade, f.seed);
  else if (info.tone === 'damage' || info.tone === 'miss') drawCombatFloatDamageSlash(age, halfW, fade);
  else drawCombatFloatStatusRing(info.tone, age, halfW, fade);
  ctx.font = look.font;
  ctx.save();
  ctx.shadowColor = look.shadow; ctx.shadowBlur = 4; ctx.shadowOffsetY = 1.8;
  ctx.strokeStyle = look.outline; ctx.lineWidth = look.line;
  ctx.strokeText(info.main, tx, .5);
  ctx.restore();
  ctx.save();
  ctx.shadowColor = look.glow; ctx.shadowBlur = crit ? 14 : 8; ctx.shadowOffsetY = 0;
  ctx.fillStyle = look.ink; ctx.fillText(info.main, tx, .5);
  ctx.restore();
  if (info.tag) {
    const xx = tx + mainW + gap;
    const th = look.tagSize + 6;
    ctx.save();
    canvasRoundRectPath(xx, -th / 2 - .5, tagW + tagPad, th, th / 2);
    ctx.fillStyle = look.tagBg; ctx.fill();
    ctx.strokeStyle = look.tagBorder; ctx.lineWidth = 1; ctx.stroke();
    ctx.restore();
    ctx.font = look.tagFont; ctx.fillStyle = look.tagInk;
    ctx.fillText(info.tag, xx + tagPad / 2, .8);
  }
  ctx.restore();
}
function battleStatusTypeOf(u) {
  const st = tacStatusOf(u);
  if (st && st.type) return st.type;
  if (u && Number(u.paralysis) > 0) return 'paralysis';
  return '';
}
function drawCombatStatusFx(view, unit) {
  if (!view || !unit || view.down) return;
  const type = battleStatusTypeOf(unit);
  if (!type) return;
  const now = (B.idlePhase || 0) / 1000;
  const seed = (view.i != null ? view.i : 0) * 1.37 + (view.kind === 'enemy' ? .4 : 2.1);
  const cx = view.cx, top = view.dy;
  const base = Number.isFinite(view.base) ? view.base : top + 60;
  const h = Math.max(24, base - top);
  ctx.save();
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  if (type === 'poison') {
    const pulse = .5 + .5 * Math.sin(now * 2.3 + seed);
    ctx.save();
    ctx.globalAlpha = .35 + .22 * pulse;
    ctx.fillStyle = 'rgba(78,41,117,.20)';
    ctx.strokeStyle = 'rgba(154,109,202,.78)'; ctx.lineWidth = 1.3;
    ctx.beginPath(); ctx.ellipse(cx, base - 3, 19 + pulse * 2.5, 6.5, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.restore();
    for (let i = 0; i < 5; i++) {
      const p = (now * .38 + i * .19) % 1;
      const bx = cx + Math.sin(seed + i * 2.17 + now * 1.1) * (10 + i * 1.9);
      const by = base - 8 - p * h * .82;
      const r = 2.1 + 1.5 * Math.abs(Math.sin(seed * .7 + i * 1.3));
      ctx.save();
      ctx.globalAlpha = (1 - p) * .82;
      ctx.fillStyle = 'rgba(135,83,177,.34)';
      ctx.strokeStyle = 'rgba(222,190,247,.95)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(bx, by, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.globalAlpha = (1 - p) * .6;
      ctx.fillStyle = 'rgba(255,249,255,.95)';
      ctx.beginPath(); ctx.arc(bx - r * .32, by - r * .32, Math.max(.6, r * .25), 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
  } else if (type === 'confusion') {
    const cy = top + h * .36;
    const rx = Math.max(15, Math.min(24, h * .24));
    ctx.save();
    ctx.globalAlpha = .52; ctx.strokeStyle = 'rgba(147,93,202,.8)'; ctx.lineWidth = 1.3;
    ctx.beginPath(); ctx.ellipse(cx, cy, rx + 2, rx * .28, .10, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
    for (let i = 0; i < 3; i++) {
      const a = now * 2.5 + i * Math.PI * 2 / 3 + seed * .3;
      drawBattleStar(cx + Math.cos(a) * rx, cy + Math.sin(a) * rx * .28 - 2, 3.8 + Math.sin(a) * .9, 'rgba(255,226,143,.95)');
    }
  } else if (type === 'paralysis') {
    const flash = Math.max(0, Math.sin(now * 14 + seed * .7));
    if (flash > .18) {
      ctx.save();
      ctx.globalAlpha = .55 + .4 * flash;
      ctx.strokeStyle = 'rgba(255,208,65,.95)';
      ctx.shadowColor = 'rgba(255,203,50,.8)'; ctx.shadowBlur = 7;
      ctx.lineWidth = 1.6;
      for (let k = 0; k < 2; k++) {
        const bx = cx + (k ? 1 : -1) * (h * .15 + 2);
        const by = top + h * (.36 + k * .13);
        ctx.beginPath();
        ctx.moveTo(bx, by); ctx.lineTo(bx + 5, by + 6); ctx.lineTo(bx - 3, by + 10); ctx.lineTo(bx + 3, by + 18);
        ctx.stroke();
      }
      ctx.restore();
    }
  } else if (type === 'sleep') {
    ctx.save();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    for (let i = 0; i < 3; i++) {
      const p = (now * .37 + i * .28) % 1;
      ctx.globalAlpha = (1 - p) * .9;
      ctx.font = '800 ' + (9 + p * 8).toFixed(1) + 'px "Microsoft YaHei",sans-serif';
      ctx.lineWidth = 2.3; ctx.strokeStyle = 'rgba(27,74,105,.92)';
      const zx = cx + 9 + p * 12, zy = top + h * .25 - p * 30;
      ctx.strokeText('Z', zx, zy);
      ctx.fillStyle = 'rgba(218,247,255,.96)'; ctx.fillText('Z', zx, zy);
    }
    ctx.restore();
  } else if (type === 'stone') {
    ctx.save();
    ctx.globalAlpha = .55;
    ctx.strokeStyle = 'rgba(228,239,244,.70)'; ctx.lineWidth = 1.2;
    for (let k = 0; k < 3; k++) {
      const ox = (k - 1) * h * .15, oy = top + h * (.33 + k * .1);
      ctx.beginPath(); ctx.moveTo(cx + ox, oy); ctx.lineTo(cx + ox + 5, oy + 8); ctx.lineTo(cx + ox - 3, oy + 14); ctx.lineTo(cx + ox + 2, oy + 22); ctx.stroke();
    }
    ctx.restore();
  } else if (type === 'drunk') {
    for (let i = 0; i < 3; i++) {
      const p = (now * .31 + i * .32) % 1;
      ctx.save();
      ctx.globalAlpha = (1 - p) * .55;
      ctx.strokeStyle = 'rgba(255,184,103,.9)'; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.arc(cx + Math.sin(now * 1.9 + i * 2.1) * h * .20, top + h * .30 - p * 20 + i * 5, 3 + i, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }
  } else {
    const pulse = .5 + .5 * Math.sin(now * 3 + seed);
    ctx.save();
    ctx.globalAlpha = .25 + .2 * pulse; ctx.strokeStyle = combatFloatLook(type).glow; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.ellipse(cx, base - 3, 20 + pulse * 2, 6.5, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
  ctx.restore();
}

function drawArrowProjectiles() {
  if (!Array.isArray(B.arrows) || !B.arrows.length) return;
  const now = performance.now();
  for (let i = B.arrows.length - 1; i >= 0; i--) {
    const a = B.arrows[i];
    const t = (now - a.start) / Math.max(1, a.dur);
    if (t < 0) continue;
    if (t >= 1) { B.arrows.splice(i, 1); continue; }
    const p = arrowPointAt(a, t);
    const prev = arrowPointAt(a, Math.max(0, t - 0.08));
    const angle = Math.atan2(p.y - prev.y, p.x - prev.x);
    const alpha = Math.min(1, t / 0.08, (1 - t) / 0.08);
    B.arrowDrawCount = (B.arrowDrawCount || 0) + 1;

    // Warm light trail following the arrow's real arc.
    const tail = arrowPointAt(a, Math.max(0, t - 0.22));
    ctx.save();
    ctx.globalAlpha = Math.max(0.08, alpha);
    const trail = ctx.createLinearGradient(tail.x, tail.y, p.x, p.y);
    trail.addColorStop(0, 'rgba(255,206,105,0)');
    trail.addColorStop(0.55, 'rgba(255,221,146,.28)');
    trail.addColorStop(1, 'rgba(255,246,214,.82)');
    ctx.strokeStyle = trail;
    ctx.lineWidth = 4.5;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(tail.x, tail.y);
    ctx.lineTo(p.x, p.y);
    ctx.stroke();
    ctx.restore();

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(p.x, p.y);
    ctx.rotate(angle);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    // Soft golden edge glow keeps the arrow readable on bright battlefield art.
    ctx.shadowColor = 'rgba(255,196,96,.72)';
    ctx.shadowBlur = 7;
    ctx.strokeStyle = 'rgba(52,29,13,.92)';
    ctx.lineWidth = 4.6;
    ctx.beginPath();
    ctx.moveTo(-30, 0);
    ctx.lineTo(4, 0);
    ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = '#f6dc9e';
    ctx.lineWidth = 2.1;
    ctx.beginPath();
    ctx.moveTo(-30, 0);
    ctx.lineTo(5, 0);
    ctx.stroke();
    // Metal broadhead.
    ctx.beginPath();
    ctx.moveTo(13, 0);
    ctx.lineTo(1.5, -6.2);
    ctx.lineTo(4.0, 0);
    ctx.lineTo(1.5, 6.2);
    ctx.closePath();
    ctx.fillStyle = '#fff5d2';
    ctx.fill();
    ctx.strokeStyle = '#553015';
    ctx.lineWidth = 1.35;
    ctx.stroke();
    // Red fletching: two swept feathers at the nock.
    ctx.fillStyle = '#d8543c';
    ctx.strokeStyle = '#612114';
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(-29, 0);
    ctx.lineTo(-40, -5.5);
    ctx.lineTo(-26, -4.7);
    ctx.lineTo(-19, -0.6);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(-29, 0);
    ctx.lineTo(-40, 5.5);
    ctx.lineTo(-26, 4.7);
    ctx.lineTo(-19, 0.6);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#f3dc9e';
    ctx.beginPath();
    ctx.moveTo(-25, 0);
    ctx.lineTo(-33, -3.1);
    ctx.lineTo(-22, -2.7);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }
}

function drawThrownAxes() {
  if (!Array.isArray(B.axeThrows) || !B.axeThrows.length) return;
  const now = performance.now();
  for (let i = B.axeThrows.length - 1; i >= 0; i--) {
    const a = B.axeThrows[i];
    if (now < a.start) continue;
    const t = (now - a.start) / Math.max(1, a.dur);
    if (t >= 1) { B.axeThrows.splice(i, 1); continue; }
    const p = thrownAxePointAt(a, t);
    ctx.save();
    ctx.globalAlpha = Math.min(1, t / 0.08, (1 - t) / 0.08);
    if (a.frames && a.frames.length) {
      // Original effect 100504: three-frame spinning axe art, oriented by direction.
      const fr = a.frames[Math.min(a.frames.length - 1, Math.floor(t * a.frames.length))];
      blit(fr.im, Math.round(p.x + fr.ox), Math.round(p.y + fr.oy), Math.round(unitFrameW(fr)), Math.round(unitFrameH(fr)));
    } else {
      // One-frame startup fallback while the tiny original effect art loads.
      ctx.translate(p.x, p.y);
      ctx.rotate(t * Math.PI * 6);
      ctx.fillStyle = '#9a7654'; ctx.strokeStyle = '#3a2a1c'; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.moveTo(-11, -2); ctx.lineTo(10, -2); ctx.lineTo(10, 2); ctx.lineTo(-11, 2); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#d6d7cf';
      ctx.beginPath(); ctx.moveTo(7, -10); ctx.quadraticCurveTo(17, -2, 10, 10); ctx.lineTo(5, 3); ctx.lineTo(5, -3); ctx.closePath(); ctx.fill(); ctx.stroke();
    }
    ctx.restore();
  }
}

function drawBoomerangEffect() {
  const b = B.boom;
  if (!b) return;
  const age = (performance.now() - b.start) / Math.max(1, b.dur);
  if (age >= 1) { B.boom = null; return; }
  const cx = b.cx, cy = b.cy, rx = b.rx, ry = b.ry;
  ctx.save();
  ctx.strokeStyle = 'rgba(255,215,120,' + (0.46 * (1 - age)) + ')';
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.stroke();
  const ang = -Math.PI / 2 + age * Math.PI * 2;
  ctx.strokeStyle = 'rgba(255,240,190,' + (0.80 * (1 - age)) + ')';
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, Math.max(0, ang - Math.PI / 5), ang);
  ctx.stroke();
  const bx = cx + Math.cos(ang) * rx;
  const by = cy + Math.sin(ang) * ry;
  if (b.img && b.img.width) {
    ctx.save();
    ctx.translate(bx, by);
    ctx.rotate(ang + age * Math.PI * 2);
    ctx.globalAlpha = Math.max(0.2, 1 - age * 0.25);
    const size = 38;
    ctx.drawImage(b.img, -size / 2, -size / 2, size, size);
    ctx.restore();
  } else {
    ctx.save();
    ctx.translate(bx, by);
    ctx.rotate(ang + age * Math.PI * 2);
    ctx.fillStyle = '#f6d77a';
    ctx.strokeStyle = '#9d6a24';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(-16, -2);
    ctx.quadraticCurveTo(-1, -19, 18, -7);
    ctx.quadraticCurveTo(2, -8, 6, 10);
    ctx.quadraticCurveTo(-8, 2, -16, -2);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }
  ctx.restore();
}

function battleUnitDrawOrder(a, b) {
  // Shadows are baked into each unit frame.  Drawing a standing unit after a
  // downed one lets its opaque/soft shadow cover the fallen body, which is
  // what the HD Soft Focus art exposed.  Keep the living layer depth-sorted
  // first, then draw downed units on top (still depth-sorted among themselves)
  // so another unit's baked shadow cannot paint over a fallen unit.
  return (a.down ? 1 : 0) - (b.down ? 1 : 0) || a.base - b.base;
}

// v8.64: let the down animation play at full opacity briefly, then fade the
// fallen sprite to a more noticeably translucent state.
const DOWNED_FADE_DELAY_MS = 500;
const DOWNED_FADE_MS = 280;
const DOWNED_FINAL_ALPHA = 0.28;
function downedUnitAlpha(downAt, now) {
  const elapsed = Math.max(0, (now == null ? performance.now() : now) - Number(downAt || 0));
  if (elapsed <= DOWNED_FADE_DELAY_MS) return 1;
  const k = Math.min(1, (elapsed - DOWNED_FADE_DELAY_MS) / DOWNED_FADE_MS);
  return 1 + (DOWNED_FINAL_ALPHA - 1) * k;
}

function drawBattleIntroOverlay() {
  const it = B.intro; if (!it) return;
  const now = performance.now();
  let k = Math.max(0, Math.min(1, (now - it.start) / Math.max(1, it.dur)));
  if (!it.ready) k = Math.min(k, 0.42);
  if (k >= 1 && it.ready) { B.intro = null; return; }
  const info = TAC_THEME_INFO[B.terrainTheme] || TAC_THEME_INFO.grass;
  ctx.save();
  if (B.introSnapshot) {
    // World view (player centered) zooms slightly and crossfades into the
    // battle view where the same player is staged bottom-right.
    ctx.save();
    ctx.globalAlpha = Math.max(0, 1 - k * 1.12);
    ctx.translate(S.vw * 0.5, S.vh * 0.5);
    const z = 1 + k * 0.045; ctx.scale(z, z);
    ctx.translate(-S.vw * 0.5, -S.vh * 0.5);
    ctx.imageSmoothingEnabled = true;
    blit(B.introSnapshot, 0, 0, S.vw, S.vh);
    ctx.restore();
  }
  // Dark iris veil (loading stage) + warm reveal sweep.
  ctx.fillStyle = it.ready ? 'rgba(7,10,10,' + (0.28 * (1 - k)).toFixed(3) + ')'
    : 'rgba(7,10,12,' + (0.42 + 0.16 * Math.abs(Math.sin(now / 280))).toFixed(3) + ')';
  ctx.fillRect(0, 0, S.vw, S.vh);
  const a = Math.sin(Math.PI * k);
  if (a > 0.01) {
    const g = ctx.createLinearGradient(0, S.vh, S.vw, 0);
    g.addColorStop(0, 'rgba(255,196,98,0)'); g.addColorStop(0.48, 'rgba(255,220,142,' + (0.25 * a).toFixed(3) + ')');
    g.addColorStop(0.52, 'rgba(255,246,210,' + (0.16 * a).toFixed(3) + ')'); g.addColorStop(1, 'rgba(255,196,98,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, S.vw, S.vh);
    ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = '800 26px "Microsoft YaHei",sans-serif';
    ctx.lineWidth = 5; ctx.strokeStyle = 'rgba(26,18,10,.72)'; ctx.strokeText('遭 遇 战', S.vw * 0.5, S.vh * 0.43);
    ctx.fillStyle = '#fff0c2'; ctx.fillText('遭 遇 战', S.vw * 0.5, S.vh * 0.43);
    ctx.font = '700 12px "Microsoft YaHei",sans-serif'; ctx.fillStyle = '#ffe0a0';
    ctx.fillText(info.label + '地貌 · 第 ' + (TAC_BOARD ? TAC_BOARD.variant + 1 : 1) + ' / 5 号棋盘', S.vw * 0.5, S.vh * 0.43 + 30);
  }
  if (!it.ready) {
    ctx.globalAlpha = 1; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = '700 12px "Microsoft YaHei",sans-serif'; ctx.fillStyle = 'rgba(255,235,190,.9)';
    ctx.fillText('载入战斗界面…', S.vw * 0.5, S.vh * 0.53);
  }
  ctx.restore();
}

function drawBattle() {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = '#0c0b08';
  ctx.fillRect(0, 0, cv.width, cv.height);
  const sc = S.zoom * S.dpr;
  ctx.setTransform(sc, 0, 0, sc, 0, 0);
  ctx.imageSmoothingEnabled = false;
  B.idlePhase = (B.idlePhase || 0) + (S.dt || 16.7);
  updateOrbs();
  const scale = Math.max(S.vw / 1280, S.vh / 959);
  if (B.bg) {
    blit(B.bg, (S.vw - 1280 * scale) / 2, (S.vh - 959 * scale) / 2,
      1280 * scale, 959 * scale);
  }
  if (BATTLE_SHOW_GRID) drawBattleGroundGrid();
  if (B.tac) drawTacticsOverlay();

  const units = [];
  ctx.textAlign = 'center';
  const enemySlots = battleEnemySlots(B.enemies.length);
  B.enemies.forEach((e, i) => {
    if (e.captured) return;
    if (e.dead && !e.downAt) return;
    const gi = enemySlots[i] || enemySlots[enemySlots.length - 1];
    const gx = e.ge != null ? e.ge : gi.e, gy = e.gs != null ? e.gs : gi.s;
    const ga = battleUnitAnchor(e);
    const ax = ga.x, ay = ga.y;
    e.gridPos = { e: gx, s: gy };
    e.ax = ax; e.ay = ay; e.pos = { x: ax, y: ay };
    const pose = unitPose(e), sh = shakeOff(e);
    const fr = pose.fr || e.spriteInfo;
    const sc = e.scale || 1;
    const actorGrid = battleActorGridPosition(e, gx, gy);
    let dx, dy, base;
    const tshift = tyrantDrawShift(e);
    if (fr) {
      dx = Math.round(ax + fr.ox * sc + pose.dx + sh) + (tshift ? tshift.x : 0);
      dy = Math.round(ay + fr.oy * sc + pose.dy) + (tshift ? tshift.y : 0);
      base = dy + unitFrameH(fr) * sc;
    } else {
      dx = Math.round(ax - 26); dy = Math.round(ay - 74); base = dy + 74;
    }
    units.push({ kind: 'enemy', e: e, i: i, fr: fr, dx: dx, dy: dy, base: base, ax: ax, ay: ay, sc: sc, cx: ax + pose.dx + sh, down: !!e.downAt, downAt: e.downAt, gridE:actorGrid.e, gridS:actorGrid.s });
  });

  const myPersonSlot = OUR_PARTY_SLOTS.people[0];
  const pge = P.ge != null ? P.ge : myPersonSlot.e, pgs = P.gs != null ? P.gs : myPersonSlot.s;
  const ppa = battleUnitAnchor(P);
  const px = ppa.x, py = ppa.y;
  const playerGrid = battleActorGridPosition(P, pge, pgs);
  P.gridPos = { e: pge, s: pgs };
  P.ax = px; P.ay = py;
  P.pos = { x: px, y: py };
  if (!P.set) P.set = B.playerSet;
  const pose = unitPose(P);
  const pfr = pose.fr || B.playerSprite;
  if (pfr) {
    const sc = B.playerScale || 1;
    const sh = shakeOff(P);
    const dx = Math.round(px + pfr.ox * sc + pose.dx + sh);
    const dy = Math.round(py + pfr.oy * sc + pose.dy);
    units.push({ kind: 'player', fr: pfr, dx: dx, dy: dy, base: dy + unitFrameH(pfr) * sc, ax: px, ay: py, sc: sc, cx: px + pose.dx + sh, down: !!P.downAt, downAt: P.downAt, gridE:playerGrid.e, gridS:playerGrid.s });
  }

  activeBattlePets().forEach((pet, petIdx) => {
    if (!(pet && (pet.hp > 0 || pet.downAt || pet.falling))) return;
    const myPetSlot = OUR_PARTY_SLOTS.pets[petIdx] || OUR_PARTY_SLOTS.pets[OUR_PARTY_SLOTS.pets.length - 1];
    const tge = pet.ge != null ? pet.ge : myPetSlot.e, tgs = pet.gs != null ? pet.gs : myPetSlot.s;
    const pa = battleUnitAnchor(pet);
    const ax = pa.x, ay = pa.y;
    const petGrid = battleActorGridPosition(pet, tge, tgs);
    pet.gridPos = { e: tge, s: tgs };
    pet.ax = ax; pet.ay = ay;
    pet.pos = { x: ax, y: ay };
    const sc = pet.scale || B.petScales[petIdx] || 1;
    if (!pet.set) pet.set = B.petSets[petIdx] || B.petSet;
    const ppose = unitPose(pet);
    if (!pet.atkAnim && !pet.downAt && !pet.react) ppose.dy = Math.round(Math.sin(S.idlePhase / 180) * 1.6);
    const fr = ppose.fr || (pet.set && pet.set.idle) || B.petSprites[petIdx] || B.petSprite;
    let dx, dy, base;
    const tshift = tyrantDrawShift(pet);
    if (fr) {
      dx = Math.round(ax + fr.ox * sc + ppose.dx) + (tshift ? tshift.x : 0);
      dy = Math.round(ay + fr.oy * sc + ppose.dy) + (tshift ? tshift.y : 0);
      base = dy + unitFrameH(fr) * sc;
    } else {
      dx = Math.round(ax - 20); dy = Math.round(ay - 52); base = dy + 52;
    }
    units.push({ kind: 'pet', pet: pet, fr: fr, dx: dx, dy: dy, base: base, ax: ax, ay: ay, sc: sc, cx: ax + ppose.dx, down: !!pet.downAt, downAt: pet.downAt, gridE:petGrid.e, gridS:petGrid.s });
  });

  // v8.58: standing layer first, downed units last so baked-in shadows of
  // standing units cannot dim/cover a fallen unit.  Within each layer keep the
  // original bottom-edge depth order.
  units.sort(battleUnitDrawOrder);
  let battleAttachments = { attached:units.map(() => []), behind:[] };
  if (TAC_BOARD && TAC_BOARD.realPatch) {
    battleAttachments = battleOccluderState(units);
    // Objects not covering any actor stay behind the whole party; objects
    // covering actors are drawn immediately after the frontmost covered actor.
    drawRealBattleObjectLayer(battleAttachments.behind);
  }
  const drawAttachedParts = (j) => {
    if (battleAttachments.attached[j]) drawRealBattleObjectLayer(battleAttachments.attached[j]);
  };
  for (let unitIndex = 0; unitIndex < units.length; unitIndex++) {
    const u = units[unitIndex];
    if (u.kind === 'enemy') {
      const e = u.e;
      ctx.save();
      if (u.down) ctx.globalAlpha = downedUnitAlpha(u.downAt, performance.now());
      if (u.fr) blitUnitFrame(u.fr, u.dx, u.dy, u.sc);
      else {
        ctx.fillStyle = 'rgba(120,90,70,.85)';
        ctx.fillRect(u.dx, u.dy, 52, 74);
        ctx.fillStyle = 'rgba(230,210,170,.35)';
        ctx.fillRect(u.dx + 10, u.dy + 12, 32, 50);
      }
      ctx.restore();
      drawAttachedParts(unitIndex);
      const plate = drawUnitPlate(u, e.name, e.level, e.hp, e.max_hp, { tone: 'enemy' });
      if (plate) {
        if (!B.tac && !e.dead && u.i === B.target) {
          ctx.fillStyle = '#d29231';
          ctx.beginPath();
          ctx.moveTo(u.cx - 5, plate.y - 8); ctx.lineTo(u.cx + 5, plate.y - 8); ctx.lineTo(u.cx, plate.y - 1);
          ctx.closePath(); ctx.fill();
        }
      }
    } else if (u.kind === 'player') {
      ctx.save();
      if (u.down) ctx.globalAlpha = downedUnitAlpha(u.downAt, performance.now());
      blitUnitFrame(u.fr, u.dx, u.dy, u.sc);
      ctx.restore();
      drawAttachedParts(unitIndex);
      drawUnitPlate(u, '你', P.level, P.hp, P.maxhp, { tone: 'player', player: true, mp: P.mp, maxmp: P.maxmp });
    } else {
      const pt = u.pet;
      ctx.save();
      if (u.down) ctx.globalAlpha = downedUnitAlpha(u.downAt, performance.now());
      if (u.fr) blitUnitFrame(u.fr, u.dx, u.dy, u.sc);
      else {
        ctx.fillStyle = 'rgba(130,100,70,.85)';
        ctx.fillRect(u.dx, u.dy, 40, 52);
      }
      ctx.restore();
      drawAttachedParts(unitIndex);
      drawUnitPlate(u, pt.name, pt.level, pt.hp, pt.max_hp, { tone: 'pet' });
    }
  }
  for (const view of units) {
    const unit = view.kind === 'enemy' ? view.e : (view.kind === 'player' ? P : view.pet);
    drawCombatStatusFx(view, unit);
  }

  B.hoverBoxes = units.map(u => {
    const w = u.fr ? unitFrameW(u.fr) * u.sc : (u.kind === "enemy" ? 52 : (u.kind === "pet" ? 40 : 48));
    const h = u.fr ? unitFrameH(u.fr) * u.sc : (u.kind === "enemy" ? 74 : (u.kind === "pet" ? 52 : 64));
    const unit = u.kind === "enemy" ? u.e : (u.kind === "player" ? P : u.pet);
    return { kind: u.kind, unit: unit, x: u.dx, y: u.dy, w: w, h: h, bar: u.plate ? { x:u.plate.x, y:u.plate.y, w:u.plate.w, h:u.plate.h } : null };
  });

  // v8.44: grid shows only inside the playable board; coordinate labels are intentionally not drawn.
  drawArrowProjectiles();
  drawThrownAxes();

  for (let i = B.floats.length - 1; i >= 0; i--) {
    const f = B.floats[i];
    drawCombatFloat(f);
    f.y -= 0.8;
    f.life -= 0.012;
    if (f.life <= 0) B.floats.splice(i, 1);
  }
  for (let i = B.hits.length - 1; i >= 0; i--) {
    const h = B.hits[i];
    const age = (performance.now() - h.t) / 300;
    if (age >= 1) { B.hits.splice(i, 1); continue; }
    ctx.strokeStyle = 'rgba(255,235,170,' + (1 - age) + ')';
    ctx.lineWidth = 3;
    const r0 = 8 + age * 26;
    for (let k = 0; k < 6; k++) {
      const a = Math.PI * 2 * k / 6 + age;
      ctx.beginPath();
      ctx.moveTo(h.x + Math.cos(a) * r0, h.y + Math.sin(a) * r0);
      ctx.lineTo(h.x + Math.cos(a) * (r0 + 12), h.y + Math.sin(a) * (r0 + 12));
      ctx.stroke();
    }
  }
  for (let i = B.slashes.length - 1; i >= 0; i--) {
    const sl = B.slashes[i];
    const age = (performance.now() - sl.t) / 260;
    if (age >= 1) { B.slashes.splice(i, 1); continue; }
    ctx.strokeStyle = 'rgba(255,246,214,' + (1 - age) + ')';
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.arc(sl.x, sl.y, 22 + age * 18, -1.1 + age * 1.3, 0.9 + age * 1.3);
    ctx.stroke();
    ctx.strokeStyle = 'rgba(255,255,255,' + (1 - age) * 0.8 + ')';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(sl.x, sl.y, 16 + age * 16, -0.9 + age * 1.3, 0.7 + age * 1.3);
    ctx.stroke();
  }
  drawBoomerangEffect();
  {
    const tip = B.tac ? '战棋模式 · 棋盘内可活动 · 蓝色格 = 可移动 · 红色格 = 可攻击 · Esc 取消目标' : '点击敌人可切换目标';
    ctx.save();
    ctx.font = '700 11px "Microsoft YaHei",sans-serif'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    const tipW = Math.ceil(ctx.measureText(tip).width) + 26;
    ctx.shadowColor = 'rgba(0,0,0,.46)'; ctx.shadowBlur = 8; ctx.shadowOffsetY = 2;
    canvasRoundRectPath(14, 12, tipW, 26, 5);
    ctx.fillStyle = 'rgba(13,10,7,.84)'; ctx.fill();
    ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    ctx.lineWidth = 1; ctx.strokeStyle = 'rgba(238,197,118,.55)'; ctx.stroke();
    ctx.fillStyle = '#ffe4a6'; ctx.fillText(tip, 27, 25.5);
    ctx.restore();
  }
  drawBattleIntroOverlay();
}

// Wild encounters are slightly weaker than their family-table stats.
// Level-1 monsters keep their exact capture/training stats, so they are never
// scaled. Testbattle/dev battles keep their exact values too.
function scaleWildEncounter(data) {
  if (!data || !Array.isArray(data.enemies)) return data;
  for (const e of data.enemies) {
    if ((Number(e.level) || 1) <= 1) continue;
    const f = 0.75 + Math.random() * 0.10;
    e.hp = Math.max(5, Math.round(e.hp * f));
    e.max_hp = e.hp;
    e.attack = Math.max(1, Math.round(e.attack * f));
    e.defence = Math.max(0, Math.round(e.defence * f));
    e.agility = Math.max(1, Math.round(e.agility * f));
  }
  return data;
}

async function beginEncounter() {
  if (B.active || !S.map || !S.map.has_encounters) return;
  try {
    // Original groups may be gated by APPEARBYITEMID / NOTAPPEARBYITEMID.
    const held = new Set();
    for (const it of (P.inventory || [])) if (it && it.count > 0) held.add(Number(it.id));
    for (const eq of Object.values(P.equip || {})) if (eq && eq.id != null) held.add(Number(eq.id));
    const itemQuery = held.size ? ('&items=' + Array.from(held).join(',')) : '';
    const d = await getJSON('/api/play/encounter/' + S.mapId + '/' + S.player.e + '/' + S.player.s + '?lv=' + P.level + itemQuery);
    // Original enemy.txt level ranges and stats are authoritative; the old
    // demo-only 0.75..0.90 weakening / player-level clamp is intentionally gone.
    if (d && d.enemies && d.enemies.length) await startBattle(d);
  } catch (e) { /* no zone here */ }
}

// Dev-only visual test: /play?testbattle=251,261 starts a fixed encounter with
// the given monster ids (雷龙布洛多斯 251 + 大象玛恩摩 261 by default).
async function beginTestBattle(ids) {
  if (B.active) return;
  try {
    const d = await getJSON('/api/play/test-encounter/' + ids + '?lv=' + (P.level || 1));
    if (d && d.enemies && d.enemies.length) await startBattle(d);
  } catch (e) { blog('测试战斗失败：' + e.message); }
}

document.getElementById('bTargetCancel').addEventListener('click', cancelTargetPhase);
document.getElementById('bPet').addEventListener('click', ev => {
  const t = ev.target;
  if (t && t.dataset && t.dataset.p) { if (!t.disabled) choosePetAction(t.dataset.p); return; }
  if (t && t.id === 'bPetCancel') cancelPetPhase();
});
window.addEventListener('keydown', ev => { if (ev.key === 'Escape' && B.active) { if (B.tac) tacCancelTarget(); else if (B.phase === 'pet') cancelPetPhase(); else if (B.phase === 'target') cancelTargetPhase(); } });
document.getElementById('bCmd').addEventListener('click', ev => {
  const a = ev.target && ev.target.dataset ? ev.target.dataset.a : null;
  if (!a) return;
  if (a === 'skill') openSkills();
  else battleCommand(a);
});
document.getElementById('tacCmd').addEventListener('click', ev => {
  const t = ev.target && ev.target.dataset ? ev.target.dataset.t : null;
  if (t === 'auto') { toggleAutoBattle(); return; }
  if (t) tacPlayerCommand(t);
});
document.getElementById('encTest').addEventListener('click', beginEncounter);
document.getElementById('goIsland').addEventListener('click', () => {
  if (!B.active) loadMap(100, { e: 600, s: 450 }).catch(e => fail('切换地图失败：' + e.message));
});
document.getElementById('saveBtn').addEventListener('click', saveGame);
document.getElementById('healBtn').addEventListener('click', () => {
  P.hp = P.maxhp; P.mp = P.maxmp;
  for (const pet of activeBattlePets()) pet.hp = pet.max_hp;
  updateHudState();
  document.getElementById('bBadge').textContent =
    'Lv' + P.level + ' · HP ' + P.hp + '/' + P.maxhp + ' · MP ' + P.mp + ' · 金币 ' + P.gold;
  document.getElementById('hudState').textContent = '已恢复全部 HP / MP';
  saveGame(true);
});
document.getElementById('menuBtn').addEventListener('click', () => toggleMenu('char'));
document.getElementById('itemsBtn').addEventListener('click', () => toggleMenu('items'));
document.getElementById('petsBtn').addEventListener('click', () => toggleMenu('pets'));
document.getElementById('shopBtn').addEventListener('click', () => toggleMenu('shop'));
document.getElementById('craftBtn').addEventListener('click', () => toggleMenu('craft'));
document.getElementById('mapBtn').addEventListener('click', () => openBigMap());
document.getElementById('muteBtn').addEventListener('click', () => AU.toggle());
document.getElementById('enbBtn').addEventListener('click', toggleENB);
document.getElementById('autoSysBtn').addEventListener('click', toggleAutoBattle);
document.getElementById('travelBtn').addEventListener('click', () => openTowns());
document.getElementById('sysBtn').addEventListener('click', () => setSysOpen(!document.getElementById('sysMenu').classList.contains('on')));
cv.addEventListener('click', ev => {
  if (document.getElementById('classicMenu').classList.contains('on')) {
    ev.preventDefault(); ev.stopImmediatePropagation(); closeMenu();
  }
}, true);
document.querySelectorAll('.uiHot').forEach(b => b.addEventListener('click', () => {
  const a = b.dataset.ui;
  const el = document.getElementById('hudState');
  if (a === 'sys') setSysOpen(true);
  else if (a === 'battle') { beginEncounter(); setTimeout(() => { if (!B.active) { el.textContent = '此处没有可遭遇的怪物'; setTimeout(updateHudState, 1200); } }, 500); }
  else if (a === 'help') { el.textContent = '帮助：WASD / 方向键移动 · E 状态面板 · M 小地图 · +/- 缩放 · 地图按钮开大地图'; setTimeout(updateHudState, 2800); }
  else { el.textContent = (b.title || '该功能') + ' 暂未开放'; setTimeout(updateHudState, 1400); }
}));

document.getElementById('sysClose').addEventListener('click', () => setSysOpen(false));
for (const id of ['saveBtn','healBtn','travelBtn','goIsland','encTest']) {
  const el = document.getElementById(id);
  if (el) el.addEventListener('click', () => setSysOpen(false));
}

document.getElementById('townClose').addEventListener('click', () => closeTowns());
document.getElementById('mclose').addEventListener('click', closeMenu);
document.querySelectorAll('.mtabs button[data-tab]').forEach(b => b.addEventListener('click', () => setMenuTab(b.dataset.tab)));
document.getElementById('zoomOut').addEventListener('click', () => zoomStep(-1));
document.getElementById('zoomIn').addEventListener('click', () => zoomStep(1));
cv.addEventListener('wheel', ev => {
  ev.preventDefault();
  zoomStep(ev.deltaY > 0 ? -1 : 1);
}, { passive: false });
setZoom(S.zoomLevel);
window.addEventListener('beforeunload', () => saveGame(true));
window.addEventListener('pagehide', () => saveGame(true));
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') saveGame(true); });
cv.addEventListener('click', ev => {
  if (B.active) {
    const x = ev.clientX / S.zoom, y = ev.clientY / S.zoom;
    if (B.tac) {
      const tx = x - S.vw * 0.5, ty = y - S.vh * BATTLE_GRID_CY;
      const tsx = HALF_W * BATTLE_GRID_SCALE, tsy = HALF_H * BATTLE_GRID_SCALE;
      const ce = Math.round((tx / tsx - ty / tsy) / 2), cs = Math.round((tx / tsx + ty / tsy) / 2);
      tacCellClick(ce, cs);
      return;
    }
    B.enemies.forEach((e, i) => {
      if (e.dead) return;
      const ax = e.ax || 0, ay = e.ay || 0;
      if (Math.abs(x - ax) < 46 && y > ay - 90 && y < ay + 20) {
        B.target = i;
        updateHint();
        if (B.phase === 'target' && B.playerAiming) confirmPlayerTarget(i);
        if (B.petAiming && B.phase === 'pet') finishPetCommand('attack', i);
      }
    });
    return;
  }
  if (!S.ready) return;
  if (S.busRide) return; // passenger locked in until the mammoth reaches its stop
  const wx = ev.clientX / S.zoom + S.camX;
  const wy = ev.clientY / S.zoom + S.camY;
  const e = Math.round((wx / HALF_W - wy / HALF_H) / 2);
  const s = Math.round((wx / HALF_W + wy / HALF_H) / 2);
  const npc = S.npcs.find(n => n.e === e && n.s === s);
  if (npc) {
    if (npc.warp || npc.kind === 'warp' || npc.portal) approachNpcWarp(npc);
    else if (npc.kind === 'shop') { S.pendingWarp = null; enterNpcWarp(npc); }
    else { S.pendingWarp = null; openNpc(npc); }
    return;
  }
  const origin = S.player.moving ? S.player.moving.to : { e: S.player.e, s: S.player.s };
  const path = findPath(e, s, origin.e, origin.s);
  if (path) { S.pendingWarp = null; S.path = path; continuePath(); }
});

// Battle unit hover tooltip: pet → its family traits; player → current weapon traits; enemies → family traits.
cv.addEventListener('mousemove', ev => {
  if (!B.active) { hideUnitTooltip(); return; }
  const x = ev.clientX / S.zoom, y = ev.clientY / S.zoom;
  const boxes = B.hoverBoxes || [];
  let hit = null;
  for (let i = boxes.length - 1; i >= 0; i--) {
    const b = boxes[i];
    const bar = b.bar;
    const inSprite = x >= b.x - 10 && x <= b.x + b.w + 10 && y >= b.y - 20 && y <= b.y + b.h + 8;
    const inBar = !!bar && x >= bar.x - 4 && x <= bar.x + bar.w + 4 && y >= bar.y - 4 && y <= bar.y + bar.h + 4;
    if (inSprite || inBar) { hit = b; break; }
  }
  if (!hit) { hideUnitTooltip(); return; }
  showUnitTooltip(hit, ev.clientX, ev.clientY);
});
cv.addEventListener('mouseleave', hideUnitTooltip);
cv.addEventListener('mousemove', ev => {
  const t = B.tac;
  if (!B.active || !t || t.phase !== 'target' || t.actionMode !== 'spirit' || !t.spirit || !t.spirit.aoe) return;
  const x = ev.clientX / S.zoom, y = ev.clientY / S.zoom;
  const tx = x - S.vw * 0.5, ty = y - S.vh * BATTLE_GRID_CY;
  const tsx = HALF_W * BATTLE_GRID_SCALE, tsy = HALF_H * BATTLE_GRID_SCALE;
  const ce = Math.round((tx / tsx - ty / tsy) / 2), cs = Math.round((tx / tsx + ty / tsy) / 2);
  t.spiritPreview = (t.spiritCenters || []).some(c => c.e === ce && c.s === cs) ? { e: ce, s: cs } : null;
});
cv.addEventListener('mouseleave', () => { if (B.tac) B.tac.spiritPreview = null; });
document.addEventListener('mousemove', ev => { if (B.active && ev.target !== cv) hideUnitTooltip(); });

// Battle/tactics attach runtime-only fields to pet objects (notably .set, which holds
// HTMLImageElements). Never serialize those into localStorage: JSON turns image objects
// into plain {} and the next battle would pass them to drawImage.
const PET_RUNTIME_KEYS = ["set","sprite","spriteInfo","react","downAt","atkAnim","walk","defending","dead","falling","ge","gs","mov","gridPos","ax","ay","pos","dir","face","paralysis","status","reversed","shakeUntil","_tid"];
function cleanPetState(pet) {
  const out = Object.assign({}, pet);
  for (const k of PET_RUNTIME_KEYS) delete out[k];
  return out;
}

let AUTO_SAVE_TIMER = null;
let LAST_SAVE_AT = 0;
let LOADED_SAVE_AT = 0;
let SAVE_ERROR = '';
function updateSaveStatus() {
  const el = document.getElementById('saveStatus');
  if (!el) return;
  if (SAVE_ERROR) { el.textContent = '存档失败：' + SAVE_ERROR; return; }
  const stamp = v => new Date(v).toLocaleString('zh-CN', {hour12:false});
  el.textContent = LAST_SAVE_AT ? ('已保存到本机浏览器 · ' + stamp(LAST_SAVE_AT))
    : (LOADED_SAVE_AT ? ('已读取本机存档 · ' + stamp(LOADED_SAVE_AT)) : '新存档尚未保存');
}
function scheduleAutoSave(delay) {
  if (AUTO_SAVE_TIMER) clearTimeout(AUTO_SAVE_TIMER);
  AUTO_SAVE_TIMER = setTimeout(() => {
    AUTO_SAVE_TIMER = null;
    if (S.ready && !B.active) saveGame(true);
  }, delay == null ? 900 : delay);
}
function saveGame(silent) {
  if (!S.ready || !S.player) return;
  try {
    if (!P.charId) P.charId = newCharacterId();
    if (!P.createdAt) P.createdAt = Date.now();
    const data = {
      charId: P.charId, createdAt: P.createdAt,
      map: S.mapId, e: S.player.e, s: S.player.s, ts: Date.now(), weaponBalance: 2,
      P: {
        charId: P.charId, name: P.name || '你', appearance: P.appearance,
        village: P.village, elements: P.elements,
        level: P.level, exp: P.exp, next: P.next, hp: P.hp, maxhp: P.maxhp,
        mp: P.mp, maxmp: P.maxmp, attack: P.attack, defence: P.defence,
        agility: P.agility, gold: P.gold, potions: P.potions,
        vital: P.vital, str: P.str, tough: P.tough, dex: P.dex, points: P.points,
        equip: P.equip,
        pets: (P.pets || []).map(cleanPetState), inventory: P.inventory
      }
    };
    localStorage.setItem(__SAVE_KEY__, JSON.stringify(data));
    syncRosterWithSave(data);
    LAST_SAVE_AT = Date.now();
    SAVE_ERROR = '';
    updateSaveStatus();
    if (silent === true) return;
    const el = document.getElementById('hudState');
    el.textContent = '已保存';
    setTimeout(updateHudState, 1200);
  } catch (e) {
    SAVE_ERROR = (e && e.message) || '浏览器存储不可用';
    updateSaveStatus();
  }
}
function loadSave() {
  try {
    const raw = localStorage.getItem(__SAVE_KEY__);
    if (!raw) return null;
    const data = normalizeCharacterSave(JSON.parse(raw));
    if (!data) return null;
    const hadPrimary = ['vital', 'str', 'tough', 'dex'].every(k => typeof data.P[k] === 'number');
    const hadEquip = data.P.equip && typeof data.P.equip === 'object';
    const hadMaxMp = Number(data.P.maxmp);
    Object.assign(P, data.P);
    P.maxmp = 100;
    if (hadMaxMp !== 100) P.mp = 100;
    P.elements = Object.assign({ earth: 10, water: 0, fire: 0, wind: 0 }, P.elements || {});
    P.charId = data.charId;
    P.createdAt = Number(data.createdAt) || Number(data.ts) || Date.now();
    P.appearance = playerAppearanceInfo(P.appearance).base;
    P.village = Number(P.village) || __START_MAP_ID__;
    if (!hadPrimary) {
      P.vital = 0; P.str = 0; P.tough = 0; P.dex = 0;
      P.points = 20 + 3 * Math.max(0, (Number(P.level) || 1) - 1);
    } else {
      P.vital = Math.max(0, Number(P.vital) || 0);
      P.str = Math.max(0, Number(P.str) || 0);
      P.tough = Math.max(0, Number(P.tough) || 0);
      P.dex = Math.max(0, Number(P.dex) || 0);
      P.points = Math.max(0, Number(P.points) || 0);
    }
    if (!hadEquip) {
      P.equip = { head: null, body: null, arm: null, decoration1: null, decoration2: null };
      if (data.P.weaponItem != null) {
        const wid = Number(data.P.weaponItem);
        P.equip.arm = wid === 0 ? Object.assign({}, STARTER_ARM) : {
          id: wid, name: data.P.weapon || '武器', type: 1,
          attack: Number(data.P.weaponAttack) || 0, defence: 0, agility: 0, hp: 0, mp: 0
        };
      }
    } else {
      P.equip = Object.assign({ head: null, body: null, arm: null, decoration1: null, decoration2: null }, P.equip || {});
    }
    Object.values(P.equip || {}).forEach(it => { if (it) delete it.element; });
    // v8.46: stone (type 19) is removed; drop a legacy equipped stone from old saves.
    if (P.equip && P.equip.arm && Number(P.equip.arm.type) === 19) P.equip.arm = null;
    // v8.46: bows were doubled in the new item table. Upgrade a bow stored in
    // an older save once, before the next save writes weaponBalance: 2.
    if (!data.weaponBalance) {
      for (const slot of Object.keys(P.equip || {})) {
        const it = P.equip[slot];
        if (it && Number(it.type) === 4) it.attack = (Number(it.attack) || 0) * 2;
      }
    }
    recalcPlayerStats();
    P.pets = (data.P.pets || []).map(pet => {
      const p = Object.assign({}, cleanPetState(pet), {
        anim: pet.anim || 100373,
        hp: pet.hp == null ? pet.max_hp : pet.hp,
        max_hp: pet.max_hp || 42
      });
      if (p.monsterId == null) {
        const key = (p.name || '') + '|' + (p.anim || 100373);
        const inferred = FAMILY_LIB.petIdByNameAnim ? FAMILY_LIB.petIdByNameAnim[key] : null;
        if (inferred != null) p.monsterId = inferred;
      }
      ensurePetGrowth(p);
      applyFamilyStats(p, false);
      if (p.hp == null || p.hp > p.max_hp) p.hp = p.max_hp;
      return p;
    });
    const starterPet = makePet('巴朵兰恩', 100373, 1, 106);
    P.pets = P.pets.map(pet => (pet.anim === 100250 || pet.name === '乌力') ? Object.assign({}, starterPet, { exp: pet.exp || 0 }) : pet);
    if (!P.pets.length) P.pets = [starterPet];
    P.inventory = (data.P.inventory || []).filter(e => e && typeof e === 'object' && typeof e.id === 'number');
    if (!P.inventory.length) P.inventory = [{ id: 0, count: 1 }, { id: 2080, count: P.potions || 3 }];
    LOADED_SAVE_AT = Number(data.ts) || 0;
    updateSaveStatus();
    return data;
  } catch (e) { return null; }
}
/* v8.51: character roster (multiple local characters) + legacy sa_save migration. */
function newCharacterId() {
  return 'c' + Date.now().toString(36) + Math.floor(Math.random() * 0x100000).toString(36);
}
function normalizeCharacterSave(data) {
  if (!data || !data.P || typeof data.P !== 'object') return null;
  if (!data.charId) data.charId = newCharacterId();
  if (!data.createdAt) data.createdAt = Number(data.ts) || Date.now();
  data.P.charId = data.charId;
  if (!data.P.name) data.P.name = '你';
  const app = Number(data.P.appearance);
  data.P.appearance = PLAYER_APPEARANCES.some(a => a.base === app) ? app : PLAYER_APPEARANCE_DEFAULT;
  const village = Number(data.P.village);
  data.P.village = STARTER_VILLAGES.some(v => v.id === village) ? village : __START_MAP_ID__;
  if (!data.P.elements || typeof data.P.elements !== 'object') data.P.elements = { earth: 10, water: 0, fire: 0, wind: 0 };
  return data;
}
function readRosterRaw() {
  try {
    const parsed = JSON.parse(localStorage.getItem(__ROSTER_KEY__) || 'null');
    if (parsed && Array.isArray(parsed.characters)) return parsed;
  } catch (e) {}
  return { version: 1, activeId: null, characters: [] };
}
function writeRosterRaw(roster) {
    try { localStorage.setItem(__ROSTER_KEY__, JSON.stringify(roster)); } catch (e) {}
}
function getCharacterRoster() {
  const roster = readRosterRaw();
  roster.characters = (roster.characters || []).map(normalizeCharacterSave).filter(Boolean);
  let active = null;
    try { active = normalizeCharacterSave(JSON.parse(localStorage.getItem(__SAVE_KEY__) || 'null')); } catch (e) {}
  if (active) {
    const i = roster.characters.findIndex(c => c.charId === active.charId);
    if (i >= 0) roster.characters[i] = active; else roster.characters.push(active);
    roster.activeId = active.charId;
    try { localStorage.setItem(__SAVE_KEY__, JSON.stringify(active)); } catch (e) {}
  }
  if (roster.activeId && !roster.characters.some(c => c.charId === roster.activeId)) roster.activeId = null;
  writeRosterRaw(roster);
  return roster;
}
function syncRosterWithSave(data) {
  const roster = readRosterRaw();
  roster.characters = (roster.characters || []).map(normalizeCharacterSave).filter(Boolean);
  const i = roster.characters.findIndex(c => c.charId === data.charId);
  if (i >= 0) roster.characters[i] = data; else roster.characters.push(data);
  roster.activeId = data.charId;
  writeRosterRaw(roster);
}
function updateOrbs() {
  const hp = document.getElementById('hpFill');
  if (!hp) return;
  const hpPct = Math.max(0, Math.min(1, P.hp / Math.max(1, P.maxhp))) * 100;
  const mpPct = Math.max(0, Math.min(1, P.mp / Math.max(1, P.maxmp))) * 100;
  hp.style.height = hpPct + '%';
  document.getElementById('mpFill').style.height = mpPct + '%';
  document.getElementById('hpText').textContent = Math.max(0, P.hp) + '/' + P.maxhp;
  document.getElementById('mpText').textContent = Math.max(0, P.mp) + '/' + P.maxmp;
}
function updateHudState() {
  updateOrbs();
  const pointText = (P.points || 0) > 0 ? '  属性点 ' + P.points : '';
  document.getElementById('hudState').textContent =
    '一般频道    ' + (S.mapName || '') + ' (' + (S.mapId || '') + ')  坐标 (' + ((S.player && S.player.e) || 0) + ', ' + ((S.player && S.player.s) || 0) + ')    Lv' + P.level + '  HP ' + P.hp + '/' + P.maxhp + '  MP ' + P.mp + '/' + P.maxmp + '  ' + P.gold + ' G' + pointText;
}
function closeDialog() {
  document.getElementById('npcDialog').classList.remove('on');
  NPC_TRADE = null;
}



/* ---------------- audio ---------------- */
const AU = {
  el: null, muted: false, pending: '', started: false,
  init() {
    try { this.muted = localStorage.getItem('sa_mute') === '1'; } catch (e) {}
    if (typeof Audio !== 'function') return;
    this.el = new Audio();
    this.el.loop = true;
    this.el.volume = 0.35;
  },
  sfx(name) {
    if (this.muted || typeof Audio !== 'function') return;
    try {
      const a = new Audio('/api/play/audio/se/' + name + '.wav');
      a.volume = 0.5;
      const p = a.play();
      if (p && p.catch) p.catch(() => {});
    } catch (e) {}
  },
  bgm(name) {
    if (!this.el || !name) return;
    this.pending = name;
    if (this.muted) { this.el.pause(); return; }
    const src = '/api/play/audio/bgm/' + name + '.wav';
    if (!this.el.src.endsWith(src)) this.el.src = src;
    const p = this.el.play();
    if (p && p.catch) p.catch(() => {});
    this.started = true;
  },
  updateButton() {
    const b = document.getElementById('muteBtn');
    if (b) b.classList.toggle('off', this.muted);
  },
  toggle() {
    this.muted = !this.muted;
    try { localStorage.setItem('sa_mute', this.muted ? '1' : '0'); } catch (e) {}
    if (this.muted) { if (this.el) this.el.pause(); }
    else if (this.el) {
      if (this.pending && !this.el.src.endsWith(this.pending + '.wav')) this.el.src = '/api/play/audio/bgm/' + this.pending + '.wav';
      const p = this.el.play(); if (p && p.catch) p.catch(() => {});
    }
    this.updateButton();
  }
};
AU.init();
AU.updateButton();
function bgmForMap(id) {
  return [1000, 1001, 1002, 1100, 1101].indexOf(id) >= 0 ? 'sabgm_s0' : 'sabgm_f0';
}
function unlockAudio() {
  if (!AU.el) return;
  if (AU.pending) AU.bgm(AU.pending);
}
if (typeof document !== 'undefined' && document.addEventListener) {
  document.addEventListener('pointerdown', unlockAudio, { once: true });
  document.addEventListener('keydown', unlockAudio, { once: true });
}



/* ---------------- town travel ---------------- */
let WORLD_ATLAS_CACHE = null;
async function openTowns() {
  const panel = document.getElementById('townPanel');
  const list = document.getElementById('townList');
  if (!panel || !list) return;
  panel.classList.add('on', 'world');
  list.innerHTML = '<div style="color:#c5b18e;padding:10px 0">载入世界地图与区域野生宠物…</div>';
  try {
    if (!WORLD_ATLAS_CACHE) WORLD_ATLAS_CACHE = await getJSON('/api/play/world');
    const d = WORLD_ATLAS_CACHE || {};
    const maps = d.maps || [];
    if (!maps.length) {
      list.innerHTML = '<div class="worldNoResult">世界图鉴为空，请重新同步或导出世界数据。</div>';
      return;
    }
    // The large continents stay separate; tiny single-floor subsidiaries are
    // grouped under one expandable "other islands and secret realms" section.
    const major = new Set((d.regions || []).filter(r => (r.maps || 0) >= 7).map(r => r.island));
    const groups = new Map();
    for (const m of maps) {
      const g = major.has(m.island) ? m.island : '其他岛屿与秘境';
      if (!groups.has(g)) groups.set(g, []);
      groups.get(g).push(m);
    }
    const sum = d.summary || {};
    list.innerHTML = '<div class="world-tools"><input id="worldSearch" type="search" autocomplete="off" placeholder="搜索地图、区域、野生宠物名…"><span class="world-stats" id="worldShown"></span></div>' +
      '<div class="world-stats">已收录 ' + maps.length + ' 张可走地图 · ' + (sum.wild_maps || maps.filter(m => (m.wild || []).length).length) + ' 张地图有野生宠物 · ' + (sum.wild_species || 0) + ' 种野生宠物 · NPC ' + (sum.npcs || 0) + ' 人</div>' +
      '<div class="worldHint">点击任意地图可直接前往其安全落脚点；原始传送、NPC、地形和遇敌全部保留。绿色行是当地可遇到的野生宠物；标注“等级跟随玩家”的地图会按玩家当前等级生成敌人。</div><div id="worldGroups"></div>';
    const groupsEl = list.querySelector('#worldGroups');
    const curIsland = (S.map && (S.map.island || S.map.region)) || '';
    let opened = false;
    for (const [gname, items] of Array.from(groups.entries()).sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]))) {
      items.sort((a, b) => a.id - b.id);
      const det = document.createElement('details');
      det.className = 'worldIsland';
      const openIt = gname === curIsland;
      if (openIt) { det.open = true; opened = true; }
      const sumEl = document.createElement('summary');
      sumEl.textContent = gname + ' · ' + items.length + ' 张地图';
      const small = document.createElement('small');
      small.textContent = '野生宠物 ' + new Set(items.flatMap(m => (m.wild || []).map(w => w.id))).size + ' 种';
      sumEl.appendChild(small);
      det.appendChild(sumEl);
      for (const m of items) {
        const wild = m.wild || [];
        const scaled = m.encounter_level_mode === 'player' || m.encounter_level_mode === 'near_player';
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'worldMap';
        const wildText = wild.length
          ? '野生：' + wild.slice(0, 14).map(w => w.name + (scaled ? '' : ' Lv' + w.level_min + '–' + w.level_max)).join('、') + (wild.length > 14 ? ' 等 ' + wild.length + ' 种' : '') + (scaled ? ' · 等级跟随玩家' : '')
          : '此地图没有野生宠物（城镇 / 建筑 / 剧情场景）';
        b.innerHTML = '<span class="wm-title"><b>' + ui2Esc(m.name || ('地图 ' + m.id)) + '</b><span class="wm-sub">地图 ' + m.id + ' · ' + ui2Esc(m.region || '') + '</span></span>' +
          '<span class="wm-sub">' + (m.width || '?') + '×' + (m.height || '?') + ' · NPC ' + (m.npc_count || 0) + ' · 无立绘传送点 ' + (m.portal_count || 0) +
          (m.original_reachable ? ' · 原始传送可达' : ' · 世界旅行可达') + (m.travelable === false ? ' · 无可行走落脚点，仅展示' : '') + '</span>' +
          '<span class="' + (wild.length ? 'wm-wild' : 'wm-empty') + '">' + ui2Esc(wildText) + '</span>';
        b.dataset.search = [m.id, m.name, m.region, m.island, wild.map(w => w.name).join(' ')].join(' ').toLowerCase();
        if (m.travelable === false) { b.disabled = true; b.title = '该特殊场景当前没有可行走地块'; }
        b.addEventListener('click', async () => {
          b.disabled = true;
          try {
            const sp = await getJSON('/api/play/townspawn/' + m.id);
            closeTowns();
            setSysOpen(false);
            S.path = [];
            setHint('正在前往 ' + (m.name || ('地图 ' + m.id)) + '…');
            await loadMap(sp.map, { e: sp.e, s: sp.s });
          } catch (e) {
            b.disabled = false;
            setHint('前往失败：' + (e.message || e));
          }
        });
        det.appendChild(b);
      }
      groupsEl.appendChild(det);
    }
    if (!opened && groupsEl.firstElementChild) groupsEl.firstElementChild.open = true;
    const filter = () => {
      const q = (list.querySelector('#worldSearch').value || '').trim().toLowerCase();
      let shown = 0;
      groupsEl.querySelectorAll('.worldIsland').forEach(det => {
        let any = 0;
        det.querySelectorAll('.worldMap').forEach(b => {
          const ok = !q || (b.dataset.search || '').includes(q);
          b.hidden = !ok;
          if (ok) any++;
        });
        det.style.display = any ? '' : 'none';
        if (q && any) det.open = true;
        shown += any;
      });
      const info = list.querySelector('#worldShown');
      if (info) info.textContent = q ? ('找到 ' + shown + ' 张地图') : ('共 ' + maps.length + ' 张');
      const empty = list.querySelector('.worldNoResult');
      if (empty) empty.remove();
      if (!shown) {
        const msg = document.createElement('div'); msg.className = 'worldNoResult';
        msg.textContent = '没有匹配的地图或野生宠物'; list.appendChild(msg);
      }
    };
    list.querySelector('#worldSearch').addEventListener('input', filter);
    filter();
  } catch (e) {
    list.innerHTML = '<div class="worldNoResult">世界图鉴载入失败：' + ui2Esc(e.message || e) + '</div>';
  }
}
function closeTowns() {
  const p = document.getElementById('townPanel');
  if (p) p.classList.remove('on');
}

/* ---------------- battle skills ---------------- */
async function openSkills() {
  if (!B.active || B.phase !== 'command') return;
  const panel = document.getElementById('skillPanel');
  const list = document.getElementById('skList');
  if (!panel || !list) return;
  const title = document.getElementById('skTitleText'); if (title) title.textContent = '选择技能';
  document.getElementById('skClose').textContent = '关闭';
  list.innerHTML = '<div style="color:#8f7c5c;padding:6px 0">载入技能…</div>';
  panel.classList.add('on');
  document.getElementById('skMp').textContent = 'MP ' + P.mp + ' / ' + P.maxmp;
  try {
    const d = await getJSON('/api/play/skills?lv=' + P.level);
    list.innerHTML = '';
    (d.skills || []).forEach(sk => {
      const b = document.createElement('button');
      const poor = P.mp < sk.mp;
      b.innerHTML = '<span><b>' + sk.name + '</b><br><small>' + (sk.description || '') + '</small></span>' +
        '<span class="mp' + (poor ? ' poor' : '') + '">' + sk.mp + ' MP' + (poor ? ' · 不足' : '') + '</span>';
      b.disabled = poor;
      if (poor) b.title = 'MP 不足';
      b.onclick = () => { closeSkills(); battleCommand('skill', sk); };
      list.appendChild(b);
    });
    if (!list.children.length) list.innerHTML = '<div class="sk-empty">还没有可用技能</div>';
  } catch (e) {
    list.innerHTML = '<div class="sk-empty" style="color:#ffad8a">技能载入失败</div>';
  }
}
function closeSkills() {
  const panel = document.getElementById('skillPanel');
  if (panel) panel.classList.remove('on');
}
document.getElementById('skClose').addEventListener('click', closeSkills);

/* ---------------- minimap ---------------- */
let mmImg = null, mmKey = '', mmMeta = null, mmFull = false;
let bmImg = null, bmKey = '', bmMeta = null;
const MM_RADIUS = 12, MM_SIZE = 132, BM_SIZE = 620;


function mmBox(radius) {
  const span = radius * 2 + 1;
  const left = Math.max(0, Math.min(S.player.e - radius, Math.max(0, S.W - span)));
  const top = Math.max(0, Math.min(S.player.s - radius, Math.max(0, S.H - span)));
  return { span: span, left: left, top: top };
}

function updateMinimap() {
  if (!S.ready || !S.player) return;
  const full = (S.W <= 64 && S.H <= 64) || !!window.__STATIC__;
  const key = S.mapId + ':' + (full ? 'full' : S.player.e + ':' + S.player.s);
  if (!mmImg || key !== mmKey) {
    mmKey = key;
    mmFull = full;
    if (full) {
      const load = function (meta) {
        mmMeta = meta;
        const img = new Image();
        img.onload = function () { mmImg = img; drawSmallMap(); };
        img.src = '/api/play/minimap/' + S.mapId + '.png?size=' + MM_SIZE + '&fit=1&v=6';
      };
      if (typeof fetch === 'function') {
        fetch('/api/play/minimap/meta/' + S.mapId + '.json')
          .then(r => r.ok ? r.json() : null).catch(() => null).then(load);
      } else { load(null); }
    } else {
      const img = new Image();
      img.onload = function () { mmImg = img; drawSmallMap(); };
      img.src = '/api/play/minimap/' + S.mapId + '.png?e=' + S.player.e + '&s=' + S.player.s +
        '&r=' + MM_RADIUS + '&size=' + MM_SIZE + '&v=6';
    }
    return;
  }
  drawSmallMap();
}

function drawSmallMap() {
  const view = document.getElementById('mmCanvas');
  if (!view || !S.player) return;
  const g = view.getContext('2d');
  g.imageSmoothingEnabled = false;
  g.clearRect(0, 0, view.width, view.height);
  if (mmImg) g.drawImage(mmImg, 0, 0, view.width, view.height);
  let bx = 0, by = 0, bw = view.width, bh = view.height;
  if (mmFull) {
    if (mmMeta) { bx = mmMeta.left; by = mmMeta.top; bw = mmMeta.w; bh = mmMeta.h; }
    else { bx = 0; by = 0; bw = S.W; bh = S.H; }
  } else {
    const box = mmBox(MM_RADIUS);
    bx = box.left; by = box.top; bw = box.span; bh = box.span;
  }
  const sx = view.width / Math.max(1, bw), sy = view.height / Math.max(1, bh);
  const dot = (cx, cy, colour) => {
    const px = (cx - bx) * sx, py = (cy - by) * sy;
    if (px < -4 || py < -4 || px > view.width + 4 || py > view.height + 4) return;
    g.fillStyle = colour;
    g.fillRect(px - 1.5, py - 1.5, 3, 3);
  };
  for (const w of S.warps || []) dot(w.src_x, w.src_y, '#d8b06a');
  for (const n of S.npcs || []) dot(n.e, n.s, '#7fd06a');
  const px = (S.player.e - bx) * sx, py = (S.player.s - by) * sy;
  g.fillStyle = '#ff5540';
  g.fillRect(px - 2, py - 2, 5, 5);
  g.strokeStyle = '#ffe9b0';
  g.lineWidth = 1;
  g.strokeRect(px - 2.5, py - 2.5, 6, 6);
  const title = document.getElementById('mmTitle');
  if (title) title.textContent = S.mapName || ('地图 ' + S.mapId);
  const coord = document.getElementById('mmCoords');
  if (coord) coord.textContent = S.player.e + ', ' + S.player.s;
}

function toggleMinimap(force) {
  const el = document.getElementById('minimap');
  if (!el) return;
  const on = force === undefined ? !el.classList.contains('on') : !!force;
  el.classList.toggle('on', on);
  const btn = document.getElementById('mapBtn');
  if (btn) btn.classList.toggle('on', on);
  if (on) {
    mmImg = null; mmKey = '';
    updateMinimap();
    if (!S.mmTimer && typeof setInterval === 'function') S.mmTimer = setInterval(updateMinimap, 250);
  } else if (S.mmTimer) {
    clearInterval(S.mmTimer);
    S.mmTimer = null;
  }
}

function openBigMap() {
  const el = document.getElementById('bigmap');
  if (!el) return;
  el.classList.add('on');
  bmImg = null;
  loadBigMap();
  ui2SyncDock();
}
function closeBigMap() {
  const el = document.getElementById('bigmap');
  if (el) el.classList.remove('on');
  ui2SyncDock();
}
function loadBigMap() {
  const key = S.mapId + ':' + BM_SIZE;
  if (bmImg && bmKey === key) { drawBigMap(); return; }
  bmKey = key;
  const start = function (meta) {
    bmMeta = meta;
    const img = new Image();
    img.onload = function () { bmImg = img; drawBigMap(); };
    img.src = '/api/play/minimap/' + S.mapId + '.png?size=' + BM_SIZE + '&fit=1&v=5';
  };
  if (typeof fetch === 'function') {
    fetch('/api/play/minimap/meta/' + S.mapId + '.json')
      .then(r => r.ok ? r.json() : null)
      .catch(() => null)
      .then(start);
  } else {
    start(null);
  }
}
function drawBigMap() {
  const view = document.getElementById('bmCanvas');
  if (!view || !S.player) return;
  const g = view.getContext('2d');
  g.imageSmoothingEnabled = false;
  g.clearRect(0, 0, view.width, view.height);
  const bx = bmMeta ? bmMeta.left : 0;
  const by = bmMeta ? bmMeta.top : 0;
  const bw = bmMeta ? bmMeta.w : S.W;
  const bh = bmMeta ? bmMeta.h : S.H;
  if (bmImg) g.drawImage(bmImg, 0, 0, view.width, view.height);
  const sx = view.width / Math.max(1, bw), sy = view.height / Math.max(1, bh);
  const dot = (cx, cy, colour, size) => {
    g.fillStyle = colour;
    g.fillRect((cx - bx) * sx - size / 2, (cy - by) * sy - size / 2, size, size);
  };
  for (const w of S.warps || []) dot(w.src_x, w.src_y, '#d8b06a', 4);
  for (const n of S.npcs || []) dot(n.e, n.s, '#7fd06a', 4);
  const px = (S.player.e - bx) * sx + sx / 2, py = (S.player.s - by) * sy + sy / 2;
  g.fillStyle = '#ff5540';
  g.beginPath();
  g.arc(px, py, 5, 0, Math.PI * 2);
  g.fill();
  g.strokeStyle = '#ffe9b0';
  g.lineWidth = 2;
  g.stroke();
  const title = document.getElementById('bmTitle');
  if (title) title.textContent = (S.mapName || ('地图 ' + S.mapId)) + ' · 大地图';
  const foot = document.getElementById('bmFoot');
  if (foot) {
    const wild = (S.map && S.map.wild) || [];
    const scaled = !!(S.map && (S.map.encounter_level_mode === 'player'
      || S.map.encounter_level_mode === 'near_player'));
    const wildText = wild.length
      ? ' · 野生：' + wild.slice(0, 9).map(w => w.name + (scaled ? '' : ' Lv' + w.level_min + '–' + w.level_max)).join('、') + (wild.length > 9 ? ' 等 ' + wild.length + ' 种' : '') + (scaled ? ' · 等级跟随玩家' : '')
      : ' · 此地图无野生宠物';
    foot.textContent = '当前位置 ' + S.player.e + ', ' + S.player.s + ' · ' + (S.map.island || '') +
      ' / ' + (S.map.region || '') + wildText + ' · 绿色 NPC · 红色 玩家';
  }
}
if (document.addEventListener) document.addEventListener('DOMContentLoaded', function () {
  const mm = document.getElementById('minimap');
  if (mm) mm.addEventListener('click', openBigMap);
  const bc = document.getElementById('bmClose');
  if (bc) bc.addEventListener('click', closeBigMap);
  const bg = document.getElementById('bigmap');
  if (bg) bg.addEventListener('click', function (ev) { if (ev.target === bg) closeBigMap(); });
});
/* ---------------- character / items / pets panel ---------------- */
const M = { open: false, tab: 'char', items: null, panels: { char: false, items: false, pets: false, shop: false, craft: false }, shopStock: null, shopType: '', shopTier: '', shopMsg: '' };
const MENU_PANEL_HOSTS = { char: 'cmPanel', items: 'bagPanel', pets: 'petPanel', shop: 'shopPanel', craft: 'craftPanel' };
function panelHost(tab) { return document.getElementById(MENU_PANEL_HOSTS[tab] || ''); }
function menuAnyOpen() { return !!(M.panels.char || M.panels.items || M.panels.pets || M.panels.shop || M.panels.craft); }
function openMenu(tab) {
  tab = MENU_PANEL_HOSTS[tab] ? tab : 'char';
  if (tab === 'char' || tab === 'pets' || tab === 'shop' || tab === 'craft') {
    for (const other of ['char', 'pets', 'shop', 'craft']) {
      if (other !== tab && M.panels[other]) closeMenu(other);
    }
  }
  if (tab === 'shop') M.shopMsg = '';
  M.panels[tab] = true; M.open = true; M.tab = tab;
  if (tab === 'items') CM.sel = null;
  else if (tab === 'pets') { CM.petView = 'list'; CM.petIdx = 0; CM.petPage = 0; CM.petFacing = 1; CM.petFrame = 0; }
  const cm = document.getElementById('classicMenu'); if (cm) cm.classList.add('on');
  const host = panelHost(tab); if (host) host.hidden = false;
  ui2SyncDock();
  renderMenu(true, tab);
}
function toggleMenu(tab) { if (M.panels[tab]) closeMenu(tab); else openMenu(tab); }
function closeMenu(tab) {
  const list = (tab && M.panels[tab] !== undefined) ? [tab] : ['char', 'items', 'pets', 'shop', 'craft'];
  for (const t of list) {
    M.panels[t] = false;
    const h = panelHost(t);
    if (h) { h.hidden = true; h.innerHTML = ''; h.className = 'ui2-host'; h.removeAttribute('style'); }
    if (t === 'pets') {
      if (CM.petTimer) { clearInterval(CM.petTimer); CM.petTimer = null; }
      CM.petSeq = (CM.petSeq || 0) + 1;
    }
  }
  M.open = menuAnyOpen();
  if (!M.open) {
    const cm = document.getElementById('classicMenu'); if (cm) cm.classList.remove('on');
    document.getElementById('menu').classList.remove('on');
  }
  ui2SyncDock();
}
{
  const cm = document.getElementById('classicMenu');
  if (cm) cm.addEventListener('click', ev => { if (ev.target === cm) closeMenu(); });
}
function setMenuTab(tab) { openMenu(tab); }
function hpBar(cur, max, colour) {
  const pct = Math.max(0, Math.min(1, cur / Math.max(1, max))) * 100;
  return '<div class="bar"><i style="width:' + pct + '%;background:' + colour + '"></i></div>';
}
const CM = { sel: null, petIdx: 0, petView: 'list', petPage: 0, petFacing: 1, petFrame: 0, petTimer: null, petSeq: 0, bagClick: null, petPortraitMeta: {} };
function cmMake(host, tag, cls, x, y, w, h) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (x != null) el.style.left = x + 'px';
  if (y != null) el.style.top = y + 'px';
  if (w != null) el.style.width = w + 'px';
  if (h != null) el.style.height = h + 'px';
  host.appendChild(el);
  return el;
}
function cmBg(host, file, w, h, y) {
  const im = document.createElement('img');
  im.className = 'cm-bg';
    im.src = '/api/play/uiart/' + file + '.png?v=876';
  im.style.width = w + 'px'; im.style.height = h + 'px';
  if (y) im.style.top = y + 'px';
  im.draggable = false;
  host.appendChild(im);
  return im;
}
function cmLabel(host, text, x, y, w, size, colour) {
  const el = cmMake(host, 'span', 'cm-lbl', x, y, w, 20);
  el.textContent = '' + text;
  el.style.fontSize = (size || 13) + 'px';
  if (colour) el.style.color = colour;
  return el;
}
function cmBtn(host, file, x, y, w, h, fn, title) {
  const b = cmMake(host, 'button', 'cm-imgbtn', x, y, w, h);
    b.style.backgroundImage = "url('/api/play/uiart/" + file + ".png?v=876')";
  if (title) b.title = title;
  b.addEventListener('click', fn);
  return b;
}
function cmIcon(host, src, x, y, w, h) {
  const im = cmMake(host, 'img', 'cm-icon', x, y, w, h);
  im.src = src;
  return im;
}
function ui2Esc(s) {
  return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function itemSpiritTitle(meta) {
  if (!meta) return "";
  const bits = [];
  if (meta.spiritName) bits.push("精灵：" + meta.spiritName + (meta.spiritLevel ? " " + meta.spiritLevel : ""));
  return bits.join(" · ");
}
function ui2TraitTagHtml(t, cls) {
  if (!t) return "";
  const name = t.name || t.id || "特性";
  const desc = t.description || t.desc || "";
  return `<span class="ui2-trait-tag${cls ? " " + cls : ""}"><b>${ui2Esc(name)}</b>${desc ? `<span>${ui2Esc(desc)}</span>` : ""}</span>`;
}
function ui2TraitTagsHtml(list, cls) {
  if (!list || !list.length) return "";
  return `<div class="ui2-trait-tags">` + list.map(t => ui2TraitTagHtml(t, cls)).join("") + `</div>`;
}
function unitTooltipData(hit) {
  if (!hit || !hit.unit) return null;
  const u = hit.unit;
  let data;
  if (hit.kind === "player") {
    const arm = P.equip && P.equip.arm;
    const wt = arm ? weaponTraitForType(arm.type) : null;
    data = { title: u.name || "你", sub: "Lv" + (u.level || 1) + " · " + (arm ? ("当前武器：" + (arm.name || "武器")) : "当前武器：无"), traits: wt ? [wt] : [], cls: "weapon" };
  } else {
    const fam = familyForAnim(u.anim);
    const traits = fam && Array.isArray(fam.traits) ? fam.traits : [];
    if (hit.kind === "pet") data = { title: u.name || "宠物", sub: "Lv" + (u.level || 1) + (fam ? (" · 族：" + fam.name) : ""), traits: traits, cls: "" };
    else data = { title: u.name || "敌方单位", sub: "Lv" + (u.level || 1) + (fam ? " · " + fam.name : ""), traits: traits, cls: "" };
  }
  // Overhead plates show only the two meters.  Name/level and exact resource
  // numbers (plus statuses that used to sit above the bars) live here.
  const maxHp = Math.max(1, Number(unitMaxHp(u)) || 1);
  const hp = Math.max(0, Math.round(Number(u.hp) || 0));
  const maxMp = Number(u === P ? P.maxmp : (u.max_mp != null ? u.max_mp : u.maxmp)) || 0;
  const mp = Math.max(0, Math.round(Number(u.mp) || 0));
  data.stats = [{ label: "耐久力", value: hp + " / " + maxHp, tone: "hp" }];
  if (maxMp > 0) data.stats.push({ label: "气力", value: mp + " / " + maxMp, tone: "mp" });
  const st = tacStatusOf(u) || (u.paralysis > 0 ? { type: "paralysis", remaining: u.paralysis } : null);
  const flags = [];
  if (st) flags.push(tacStatusLabel(st.type) + (st.remaining > 0 ? " · " + st.remaining + "回合" : ""));
  if (u.reversed) flags.push("属性反转");
  if (u.dead || hp <= 0) flags.push("倒下 · 等待复活");
  if (flags.length) data.stats.push({ label: "状态", value: flags.join(" · "), tone: "status" });
  return data;
}
function ensureUnitTooltip() {
  let tip = document.getElementById("unitTooltip");
  if (!tip) {
    tip = document.createElement("div"); tip.id = "unitTooltip"; tip.className = "ui2-unit-tooltip"; tip.hidden = true;
    document.body.appendChild(tip);
  }
  return tip;
}
function hideUnitTooltip() { const tip = document.getElementById("unitTooltip"); if (tip && !tip.hidden) tip.hidden = true; }
function showUnitTooltip(hit, clientX, clientY) {
  const data = unitTooltipData(hit);
  if (!data) { hideUnitTooltip(); return; }
  const tip = ensureUnitTooltip();
  const tags = data.traits && data.traits.length ? ui2TraitTagsHtml(data.traits, data.cls) : `<span class="ui2-trait-none">无特性</span>`;
  const stats = (data.stats || []).map(row => `<div class="ui2-tip-stat ${ui2Esc(row.tone || "")}"><span>${ui2Esc(row.label)}</span><b>${ui2Esc(row.value)}</b></div>`).join("");
  tip.innerHTML = `<div class="ui2-tip-title">${ui2Esc(data.title)}</div><div class="ui2-tip-sub">${ui2Esc(data.sub)}</div>` +
    (stats ? `<div class="ui2-tip-stats">${stats}</div>` : "") + tags;
  tip.hidden = false;
  const r = tip.getBoundingClientRect();
  let x = clientX + 16, y = clientY + 16;
  if (x + r.width > innerWidth - 10) x = clientX - r.width - 14;
  if (y + r.height > innerHeight - 10) y = clientY - r.height - 14;
  tip.style.left = Math.max(8, x) + "px";
  tip.style.top = Math.max(8, y) + "px";
}
function ui2Shell(o) {

  return `<div class="ui2-win" style="--ui2-w:${o.width || 640}px"><div class="ui2-paper">` +
    `<div class="ui2-head"><span class="ui2-title">${ui2Esc(o.title || "")}</span><span class="ui2-sub">${ui2Esc(o.sub || "")}</span><button class="ui2-close" data-ui-close aria-label="关闭">×</button></div>` +
    `<div class="ui2-body">${o.body || ""}</div>` +
    `<div class="ui2-foot">${o.foot || ""}</div>` +
  `</div></div>`;
}
function ui2SyncDock() {
  document.body.classList.toggle('ui-panels-open', menuAnyOpen());
  const panelBtn = { menuBtn:'char', itemsBtn:'items', petsBtn:'pets', shopBtn:'shop', craftBtn:'craft' };
  Object.keys(panelBtn).forEach(id => { const b = document.getElementById(id); if (b) b.classList.toggle('on', !!M.panels[panelBtn[id]]); });
  const bm = document.getElementById("bigmap"), mb = document.getElementById("mapBtn");
  if (mb) mb.classList.toggle("on", !!(bm && bm.classList.contains("on")));
  const sm = document.getElementById("sysMenu"), sb = document.getElementById("sysBtn");
  if (sb) sb.classList.toggle("on", !!(sm && sm.classList.contains("on")));
}
function setSysOpen(on) {
  const m = document.getElementById("sysMenu"); if (!m) return;
  m.classList.toggle("on", !!on); ui2SyncDock();
}
async function renderMenu(animate, onlyTab) {
  const tabs = onlyTab ? [onlyTab] : ["char", "items", "pets", "shop", "craft"];
  for (const tab of tabs) {
    if (!M.panels[tab]) continue;
    const host = panelHost(tab);
    if (!host) continue;
    if (tab === "pets") {
      if (CM.petTimer) { clearInterval(CM.petTimer); CM.petTimer = null; }
      CM.petSeq = (CM.petSeq || 0) + 1;
    }
    const prevBody = host.querySelector(".ui2-body");
    const prevScroll = prevBody ? prevBody.scrollTop : 0;
    host.innerHTML = "";
    host.hidden = false;
    host.className = animate === true ? "ui2-host is-entering" : "ui2-host";
    host.dataset.tab = tab;
    host.removeAttribute("style");
    if (tab === "char") renderClassicStatus(host);
    else if (tab === "pets") renderClassicPets(host);
    else if (tab === "items") await renderClassicItems(host);
    else if (tab === "shop") await renderClassicShop(host);
    else if (tab === "craft") await renderClassicCraft(host);
    if (!M.panels[tab]) { host.innerHTML = ""; host.hidden = true; continue; }
    host.querySelectorAll("[data-ui-close]").forEach(b => b.addEventListener("click", () => closeMenu(tab)));
    const nextBody = host.querySelector(".ui2-body");
    if (nextBody && animate !== true) nextBody.scrollTop = prevScroll;
  }
}

function cmPairHtml(a, b) {
  return '<span class="split"><span class="cur">' + a + '</span><span class="sl">/</span><span class="mx">' + b + '</span></span>';
}
function ui2StatRowHtml(label, value, side) {
  return `<div class="ui2-stat" data-stat="${ui2Esc(label)}" data-stat-side="${side}"><span class="k">${label}</span><span class="v">${value}</span></div>`;
}
function ui2StatColumnsHtml(leftRows, rightRows) {
  const col = (rows, side) => `<div class="ui2-stat-col" data-stat-col="${side}">` + rows.map(r => ui2StatRowHtml(r[0], r[1], side)).join("") + `</div>`;
  return `<div class="ui2-stat-cols">` + col(leftRows, "left") + col(rightRows, "right") + `</div>`;
}
function renderClassicStatus(host) {
  const hpPct = Math.max(0, Math.min(100, P.hp / Math.max(1, P.maxhp) * 100));
  const mpPct = Math.max(0, Math.min(100, P.mp / Math.max(1, P.maxmp) * 100));
  const xpPct = Math.max(0, Math.min(100, P.exp / Math.max(1, P.next) * 100));
  const pderived = combatDerived(P);
  const fmtSignedPct = v => (v >= 0 ? '+' : '') + (v * 100).toFixed(1) + '%';
  // v8.57: two deliberate columns — attack/defence/agility left, the four
  // secondary rates right.  Stone money stays in the backpack/shop only.
  const combatLeft = [["攻击力", P.attack], ["防御力", P.defence], ["敏捷力", P.agility]];
  const combatRight = [["命中加成", fmtSignedPct(pderived.hitBonus)], ["闪避率", (pderived.dodge * 100).toFixed(1) + "%"],
    ["暴击率", (pderived.crit * 100).toFixed(1) + "%"], ["反击率", (pderived.counter * 100).toFixed(1) + "%"]];
  const allocRows = [["vital", "体力"], ["str", "腕力"], ["tough", "耐力"], ["dex", "速度"]].map(([key, label]) =>
    `<div class="ui2-alloc-row"><span class="k">${label}</span><span class="v">${Number(P[key]) || 0}<button class="ui2-btn ghost ui2-alloc-btn" data-alloc="${key}"${(P.points || 0) > 0 ? "" : " disabled"}>+1</button></span></div>`
  ).join("");
  const body = `<div class="ui2-hero">` +
    `<div class="ui2-portrait"><img src="${playerPreviewUrl(P.appearance)}" alt="${ui2Esc(playerAppearanceInfo(P.appearance).name)}"></div>` +
    `<div class="ui2-hero-main">` +
      `<div class="ui2-name-row"><span class="ui2-name">${ui2Esc(P.name || "旅行者")}</span><span class="ui2-chip gold">Lv.${P.level}</span><span class="ui2-chip green">状态良好</span></div>` +
      `<div class="ui2-subline">__CHAR_SUBLINE__</div>` +
      `<div class="ui2-bars">` +
        `<div class="ui2-bar-row"><span class="k">耐久力</span><div class="ui2-bar hp"><i style="width:${hpPct}%"></i></div><span class="v">${P.hp} / ${P.maxhp}</span></div>` +
        `<div class="ui2-bar-row"><span class="k">气力</span><div class="ui2-bar mp"><i style="width:${mpPct}%"></i></div><span class="v">${P.mp} / ${P.maxmp}</span></div>` +
        `<div class="ui2-bar-row"><span class="k">经验</span><div class="ui2-bar xp"><i style="width:${xpPct}%"></i></div><span class="v">${P.exp} / ${P.next}</span></div>` +
      `</div>` +
    `</div>` +
  `</div>` +
  `<div class="ui2-sheet ui2-combat-sheet"><div class="ui2-sheet-title">战斗与资源</div>` +
    ui2StatColumnsHtml(combatLeft, combatRight) +
  `</div>` +
  `<div class="ui2-sheet ui2-elem-sheet"><div class="ui2-sheet-title">元素属性 <span class="ui2-elem-note">地水火风 · 10 点</span></div>${elementBarsHtml(P.elements, 10)}</div>` +
  `<div class="ui2-sheet ui2-alloc-sheet"><div class="ui2-sheet-title">能力分配</div>` +
    `<div class="ui2-subline">可分配点数：<b>${P.points || 0}</b>　·　初始 20 点，每升一级 +3 点</div>` +
    `<div class="ui2-alloc-grid">${allocRows}</div>` +
  `</div>`;
  host.innerHTML = ui2Shell({
    title:"人物", sub:"状态与属性", width:580, body,
    foot:`<span class="ui2-foot-note">E 键关闭 · 初始 20 点 / 每级 3 点，在面板中分配</span><span class="ui2-grow"></span><button class="ui2-btn primary" data-ui-close>关闭</button>`
  });
  host.querySelectorAll('[data-alloc]').forEach(b => b.addEventListener('click', () => allocatePlayerPoint(b.dataset.alloc)));
}

async function renderClassicItems(host, sc) {
  const inv = P.inventory || [];
  await ensureItemMeta(inv.map(e => e.id));
  // v8.57: gear currently in an equipment slot no longer appears in the bag.
  // Extra copies of the same id still occupy their own bag slot/count.
  const bag = bagStockEntries();
  if (!CM.sel || !bag.some(e => e.id === CM.sel)) CM.sel = bag.length ? bag[0].id : null;
  const totalSlots = Math.max(30, bag.length);
  let slots = "";
  for (let i = 0; i < totalSlots; i++) {
    if (i < bag.length) {
      const entry = bag[i], meta = M.items[entry.id] || { name: "物品 " + entry.id };
      const st = itemSpiritTitle(meta);
      const canEquip = !!equipSlotForItem(meta);
      slots += `<button class="ui2-slot${entry.id === CM.sel ? " sel" : ""}" data-id="${entry.id}" title="${ui2Esc(meta.name + (st ? " · " + st : "") + (canEquip ? " · 双击装备" : ""))}"><img src="/api/play/item/${entry.id}.png?v=876" alt=""><span class="ui2-qty">${entry.count}</span></button>`;
    } else slots += `<span class="ui2-slot empty"></span>`;
  }
  const sel = bag.find(e => e.id === CM.sel);
  let detail = `<div class="ui2-detail"><div class="ui2-empty">背包是空的</div></div>`;
  if (sel) {
    const meta = M.items[sel.id] || { name: "物品 " + sel.id, description: "" };
    const price = Number(meta.price) || 0;
    const isHerb = /药草/.test(meta.name || "");
    const equipSlot = equipSlotForItem(meta);
    const equipped = isEquipped(sel.id);
    let actions = "";
    if (isHerb) actions += `<button class="ui2-btn primary" data-act="use">使用</button>`;
    else if (equipSlot) actions += `<button class="ui2-btn primary" data-act="equip"${equipped ? " disabled" : ""}>${equipped ? "已装备" : "装备"}</button>`;
    const statRows = [];
    const addStat = (k, v) => statRows.push(`<div class="ui2-stat"><span class="k">${k}</span><span class="v">${v}</span></div>`);
    if (meta.attack) addStat("攻击", (meta.attack > 0 ? "+" : "") + meta.attack);
    if (meta.defence) addStat("防御", (meta.defence > 0 ? "+" : "") + meta.defence);
    if (meta.agility) addStat("敏捷", (meta.agility > 0 ? "+" : "") + meta.agility);
    if (meta.hp) addStat("耐久", (meta.hp > 0 ? "+" : "") + meta.hp);
    if (meta.mp) addStat("气力", (meta.mp > 0 ? "+" : "") + meta.mp);
    if (price > 0) addStat("商店基准价", price + " G");
    const slotLabel = equipSlot === "decoration" ? "饰品" : (equipSlot ? equipSlotLabel(equipSlot) : "");
    const weaponTrait = equipSlot === "arm" ? weaponTraitForItem(meta) : null;
    const weaponTraitHtml = weaponTrait ? `<div class="ui2-detail-traits"><div class="ui2-detail-section">武器特性</div>${ui2TraitTagsHtml([weaponTrait], "weapon")}</div>` : "";
    const spiritText = meta.spiritName ? (String(meta.spiritName) + (meta.spiritLevel ? " Lv." + meta.spiritLevel : "")) : "";
    const spiritHtml = spiritText ? `<div class="ui2-detail-spirit" data-detail-spirit><span class="ui2-detail-section">装备精灵</span><span class="ui2-spirit-name">${ui2Esc(spiritText)}</span></div>` : "";
    detail = `<div class="ui2-detail">` +
      `<div class="ui2-detail-head"><div class="ui2-detail-icon"><img src="/api/play/item/${sel.id}.png?v=876" alt=""></div><div><div class="ui2-detail-name" title="${ui2Esc(itemSpiritTitle(meta))}">${ui2Esc(meta.name || ("物品 " + sel.id))}</div><div class="ui2-detail-tags"><span class="ui2-chip">物品</span>${slotLabel ? `<span class="ui2-chip">${slotLabel}</span>` : ""}${equipped ? `<span class="ui2-chip gold">已装备</span>` : ""}${sel.count > 1 ? `<span class="ui2-chip">×${sel.count}</span>` : ""}</div></div></div>` +
      `<div class="ui2-detail-desc">${ui2Esc(meta.description || "没有更多说明。")}</div>` +
      weaponTraitHtml +
      spiritHtml +
      (statRows.length ? `<div class="ui2-sheet ui2-detail-stats">${statRows.join("")}</div>` : "") +
      `<div class="ui2-grow"></div><div class="ui2-detail-actions">${actions}<span class="ui2-grow"></span><button class="ui2-btn ghost" data-ui-close>关闭</button></div>` +
    `</div>`;
  }
  const equipSlots = EQUIP_SLOTS.map(([key, label]) => {
    const it = P.equip && P.equip[key];
    const nm = it ? (it.name || ("物品 " + it.id)) : "";
    const wt = key === "arm" && it ? weaponTraitForType(it.type) : null;
    const st = it ? itemSpiritTitle(it) : "";
    const tip = it ? (label + "：" + nm + (wt ? " · " + wt.name + "：" + wt.desc : "") + (st ? " · " + st : "")) : (label + "：未装备");
    return `<div class="ui2-equip-slot${it ? " filled" : ""}" data-equip-slot="${key}" title="${ui2Esc(tip)}">` +
      `<span class="ui2-equip-icon">${it ? `<img src="/api/play/item/${it.id}.png?v=876" alt="">` : ""}</span>` +
      `<span class="slot-label">${label}</span>` +
      `<span class="slot-name">${it ? ui2Esc(nm) : "未装备"}</span>` +
      (st ? `<span class="slot-spirit" data-equip-spirit>${ui2Esc(st)}</span>` : "") +
      (it ? `<button class="ui2-unequip-btn" data-unequip="${key}" title="卸下${ui2Esc(nm)}">×</button>` : "") +
    `</div>`;
  }).join("");
  const body = `<div class="ui2-bag">` +
    `<div class="ui2-equip-bar"><div class="ui2-equip-bar-title">装备栏</div><div class="ui2-equip-grid">${equipSlots}</div></div>` +
    `<div class="ui2-bag-main">` +
      `<div class="ui2-bag-top"><span class="ui2-bag-caption">物品</span>` +
      `<div class="ui2-gold"><span class="ui2-muted">Stone</span><b>${P.gold}</b></div></div>` +
      `<div class="ui2-grid" data-bag-slots="${totalSlots}">${slots}</div>` +
      `<div class="ui2-bag-note">点击选择，双击可装备；已装备的移到上方装备栏，点 × 卸下。背包共 30 格。出售请找商人。</div>` +
    `</div>${detail}</div>`;
  host.innerHTML = ui2Shell({ title:"背包", sub:"装备、消耗品与材料", width:680, body });
  host.querySelectorAll(".ui2-slot[data-id]").forEach(el => el.addEventListener("click", () => bagItemClick(+el.dataset.id)));
  host.querySelectorAll("[data-unequip]").forEach(b => b.addEventListener("click", ev => { ev.stopPropagation(); unequipPlayerSlot(b.dataset.unequip); }));
  host.querySelectorAll("[data-act]").forEach(b => b.addEventListener("click", () => {
    const a = b.dataset.act;
    const meta = sel ? (M.items[sel.id] || {}) : null;
    if (a === "use") useHerb(sel.id);
    else if (a === "equip") equipItem(sel.id, meta);
    else if (a === "sell") sellItem(sel.id, meta);
  }));
}

function weaponTraitLabel(type) {
  const map = {
    0: '三段连击 120% · 每段独立命中/暴击/反击',
    1: '命中率 +5%',
    2: '破甲：无视 10% 防御',
    3: '反击率 +5%',
    4: '射程 1~5 · 暴击 +7% · 相邻命中 -20%',
    17: '3×2 AOE · 每目标 50%',
    18: '射程 1~5 · 麻痹 25% · 相邻命中 -20%'
  };
  return map[Number(type)] || '';
}
function shopBuyItem(id) {
  const item = (M.shopStock || []).find(it => it.id === id);
  if (!item) return;
  if (P.gold < item.price) {
    M.shopMsg = '金币不够。';
    renderMenu();
    return;
  }
  P.gold -= item.price;
  if (!Array.isArray(P.inventory)) P.inventory = [];
  const entry = P.inventory.find(e => e && e.id === item.id);
  if (entry) entry.count += 1;
  else P.inventory.push({ id: item.id, count: 1 });
  if (!M.items) M.items = {};
  M.items[item.id] = Object.assign({}, item);
  M.shopMsg = '买下了 ' + item.name + '。';
  updateHudState();
  saveGame(true);
  renderMenu();
}
function shopGrantTestGold() {
  P.gold += 1000000;
  M.shopMsg = '测试补给：金币 +1,000,000。';
  updateHudState();
  saveGame(true);
  renderMenu();
}
function craftInventoryCount(id) {
  const entry = (P.inventory || []).find(e => e && e.id === id);
  return entry ? Math.max(0, Number(entry.count) || 0) : 0;
}
function craftRequirements(recipe, tier) {
  const data = CRAFT_RECIPES || { materials: {} };
  return recipe.ingredients.map(ing => {
    const category = data.materials && data.materials[ing.category];
    const level = category && category.levels.find(x => x.level === tier);
    if (!level) return null;
    return { category: ing.category, name: level.name, itemId: level.itemId, need: ing.count, have: craftInventoryCount(level.itemId) };
  }).filter(Boolean);
}
function materialMetaForId(id) {
  const data = MATERIAL_CATALOG || { categories: [] };
  for (const category of data.categories || []) {
    for (const level of category.levels || []) {
      if (level.itemId !== id) continue;
      return {
        id: level.itemId, name: level.itemName, description: `${category.name}的成分 ${level.level}`,
        icon: level.icon, price: level.price || 0, attack: 0, defence: 0, agility: 0,
        type: 16, hp: 0, mp: 0, level: 0, baseTier: 0, spiritName: '', spiritLevel: 0, spell: null
      };
    }
  }
  return null;
}
function craftMetaForId(id) {
  const data = CRAFT_RECIPES || {};
  for (const recipe of data.recipes || []) {
    for (const out of recipe.outputs || []) {
      if (out.itemId !== id) continue;
      return {
        id: out.itemId, name: out.name, description: `攻 ${out.attack} 防 ${out.defence} 敏 ${out.agility}`,
        icon: out.icon, price: out.price, attack: out.attack, defence: out.defence, agility: out.agility,
        type: recipe.type, hp: 0, mp: 0, level: 0, baseTier: out.tier, spiritName: '', spiritLevel: 0, spell: null
      };
    }
  }
  return materialMetaForId(id);
}
async function renderClassicCraft(host) {
  const data = CRAFT_RECIPES || { recipes: [], materials: {}, maxTier: 10 };
  const maxTier = Number(data.maxTier) || 10;
  const tier = Math.max(1, Math.min(maxTier, Number(CRAFT.tier) || 1));
  CRAFT.tier = tier;
  const rows = (data.recipes || []).map(recipe => {
    const out = (recipe.outputs || []).find(x => x.tier === tier);
    if (!out) return '';
    const reqs = craftRequirements(recipe, tier);
    const ok = reqs.length === recipe.ingredients.length && reqs.every(x => x.have >= x.need);
    const reqHtml = reqs.map(x => `<span class="ui2-chip" title="${ui2Esc(x.category + ' ' + tier + ' · ' + x.name)}">${ui2Esc(x.name)} ×${x.need}（${x.have}/${x.need}）</span>`).join(' ');
    return `<div class="ui2-shop-row">` +
      `<img src="/api/play/item/${out.itemId}.png" alt="">` +
      `<div class="ui2-shop-info"><div class="name">${ui2Esc(out.name)}</div><div class="trait">${reqHtml}</div></div>` +
      `<div class="ui2-shop-stats">攻 ${out.attack} / 防 ${out.defence} / 敏 ${out.agility}</div>` +
      `<button class="ui2-btn primary" data-craft="${ui2Esc(recipe.key)}"${ok ? '' : ' disabled'}>合成</button>` +
    `</div>`;
  }).join('');
  const tierOpts = Array.from({ length: maxTier }, (_, i) => i + 1).map(t =>
    `<option value="${t}"${t === tier ? ' selected' : ''}>第 ${t} 档</option>`).join('');
  const body = `<div class="ui2-shop-bar">` +
      `<span class="ui2-gold">合成工坊</span>` +
      `<select data-craft-tier>${tierOpts}</select>` +
      `<span class="ui2-grow"></span>` +
      `<span class="ui2-muted">首版：1～10 档武器/防具 · 100% 成功</span>` +
    `</div>` +
    (CRAFT.msg ? `<div class="ui2-shop-msg">${ui2Esc(CRAFT.msg)}</div>` : '') +
    `<div class="ui2-shop-list">${rows || `<div class="ui2-shop-empty">当前没有可合成配方。</div>`}</div>`;
  host.innerHTML = ui2Shell({
    title: "合成工坊", sub: "消耗同档素材 · 合成 1～10 档武器/防具", width: 760, body,
    foot: `<span class="ui2-foot-note">素材来自背包；11～20 档与随机波动后续接入</span><span class="ui2-grow"></span><button class="ui2-btn primary" data-ui-close>关闭</button>`
  });
  host.querySelector('[data-craft-tier]').addEventListener('change', ev => { CRAFT.tier = Number(ev.target.value) || 1; CRAFT.msg = ''; renderMenu(); });
  host.querySelectorAll('[data-craft]').forEach(b => b.addEventListener('click', () => craftRecipe(b.dataset.craft, tier)));
}
function craftRecipe(key, tier) {
  if (B.active) { CRAFT.msg = '战斗中不能合成。'; renderMenu(); return; }
  const data = CRAFT_RECIPES;
  const recipe = data && (data.recipes || []).find(x => x.key === key);
  const out = recipe && (recipe.outputs || []).find(x => x.tier === tier);
  if (!recipe || !out) return;
  const reqs = craftRequirements(recipe, tier);
  if (reqs.length !== recipe.ingredients.length || reqs.some(x => x.have < x.need)) {
    CRAFT.msg = '素材不足，无法合成 ' + out.name + '。';
    renderMenu();
    return;
  }
  if (!Array.isArray(P.inventory)) P.inventory = [];
  for (const req of reqs) {
    const entry = P.inventory.find(e => e && e.id === req.itemId);
    if (!entry) continue;
    entry.count -= req.need;
    if (entry.count <= 0) P.inventory = P.inventory.filter(e => e && e.id !== req.itemId);
  }
  const existing = P.inventory.find(e => e && e.id === out.itemId);
  if (existing) existing.count += 1;
  else P.inventory.push({ id: out.itemId, count: 1 });
  if (!M.items) M.items = {};
  M.items[out.itemId] = {
    id: out.itemId, name: out.name, description: `攻 ${out.attack} 防 ${out.defence} 敏 ${out.agility}`,
    icon: out.icon, price: out.price, attack: out.attack, defence: out.defence, agility: out.agility,
    type: recipe.type, hp: 0, mp: 0, level: 0, baseTier: tier, spiritName: '', spiritLevel: 0, spell: null
  };
  CRAFT.msg = '合成了 ' + out.name + '。';
  updateHudState();
  saveGame(true);
  renderMenu();
}

async function renderClassicShop(host) {
  if (!M.shopStock) {
    try {
      const d = await getJSON('/api/play/weapon-shop');
      M.shopStock = (d && d.items) || [];
    } catch (e) {
      M.shopStock = [];
      M.shopMsg = '商店载入失败。';
    }
  }
  const stock = M.shopStock || [];
  const typeLabels = [[0, '拳套'], [1, '斧'], [2, '棒'], [3, '枪'], [4, '弓'], [17, '回旋镖'], [18, '投掷斧']];
  const typeVal = String(M.shopType || '');
  const tierVal = String(M.shopTier || '');
  const filtered = stock.filter(it =>
    (!typeVal || String(it.type) === typeVal) &&
    (!tierVal || String(it.tier) === tierVal));
  const typeOpts = '<option value="">全部武器</option>' + typeLabels.map(([v, label]) =>
    `<option value="${v}"${String(v) === typeVal ? ' selected' : ''}>${label}</option>`).join('');
  const tierOpts = '<option value="">全部档位</option>' + Array.from({ length: 20 }, (_, i) => i + 1).map(t =>
    `<option value="${t}"${String(t) === tierVal ? ' selected' : ''}>第 ${t} 档</option>`).join('');
  const rows = filtered.map(it =>
    `<div class="ui2-shop-row" title="${ui2Esc(itemSpiritTitle(it))}">` +
      `<img src="/api/play/item/${it.id}.png?v=876" alt="">` +
      `<div class="ui2-shop-info"><div class="name">${ui2Esc(it.name)}</div><div class="trait">${ui2Esc(weaponTraitLabel(it.type))}</div></div>` +
      `<div class="ui2-shop-stats">攻 ${it.attack} / 防 ${it.defence} / 敏 ${it.agility}</div>` +
      `<div class="ui2-shop-price">${it.price} G</div>` +
      `<button class="ui2-btn primary" data-buy="${it.id}"${P.gold >= it.price ? '' : ' disabled'}>购买</button>` +
    `</div>`).join('') || `<div class="ui2-shop-empty">当前筛选没有商品。</div>`;
  const body = `<div class="ui2-shop-bar">` +
      `<span class="ui2-gold">金币：<b>${P.gold}</b></span>` +
      `<select data-shop-type>${typeOpts}</select>` +
      `<select data-shop-tier>${tierOpts}</select>` +
      `<span class="ui2-grow"></span>` +
      `<button class="ui2-btn ghost" data-shop-gold title="测试用">测试补给 +1,000,000 G</button>` +
    `</div>` +
    (M.shopMsg ? `<div class="ui2-shop-msg">${ui2Esc(M.shopMsg)}</div>` : '') +
    `<div class="ui2-shop-list">${rows}</div>`;
  host.innerHTML = ui2Shell({
    title: "武器商店", sub: "固定标准数值 · 购买后到背包装备", width: 760, body,
    foot: `<span class="ui2-foot-note">当前为固定模板商店 · 武器特性按类型生效</span><span class="ui2-grow"></span><button class="ui2-btn primary" data-ui-close>关闭</button>`
  });
  host.querySelector('[data-shop-type]').addEventListener('change', ev => { M.shopType = ev.target.value; M.shopMsg = ''; renderMenu(); });
  host.querySelector('[data-shop-tier]').addEventListener('change', ev => { M.shopTier = ev.target.value; M.shopMsg = ''; renderMenu(); });
  host.querySelector('[data-shop-gold]').addEventListener('click', shopGrantTestGold);
  host.querySelectorAll('[data-buy]').forEach(b => b.addEventListener('click', () => shopBuyItem(+b.dataset.buy)));
}

async function ensureItemMeta(ids) {
  if (!M.items) M.items = {};
  const missing = ids.filter(id => !M.items[id]);
  if (!missing.length) return M.items;
  // /api/play/items caps one response at 40 ids; batch so the sell list can
  // still see every unique item type in a full backpack.
  for (let i = 0; i < missing.length; i += 40) {
    try {
      const d = await getJSON('/api/play/items?ids=' + missing.slice(i, i + 40).join(','));
      (d.items || []).forEach(it => { M.items[it.id] = it; });
    } catch (e) { /* keep names from save */ }
  }
  for (const id of missing) {
    if (!M.items[id]) {
      const meta = craftMetaForId(id);
      if (meta) M.items[id] = meta;
    }
  }
  return M.items;
}
async function refreshEquippedItemMeta() {
  const eq = P.equip || {};
  const ids = [];
  for (const it of Object.values(eq)) {
    if (it && it.id != null) ids.push(it.id);
  }
  if (!ids.length) return;
  await ensureItemMeta(Array.from(new Set(ids)));
  let changed = false;
  for (const slot of Object.keys(eq)) {
    const cur = eq[slot];
    if (!cur || cur.roll) continue;
    const meta = M.items && M.items[cur.id];
    if (!meta) continue;
    const next = Object.assign({}, cur, meta, { id: cur.id });
    delete next.element;
    if (cur.uid) next.uid = cur.uid;
    if (next.attack !== cur.attack || next.defence !== cur.defence || next.agility !== cur.agility ||
        next.hp !== cur.hp || next.mp !== cur.mp || next.type !== cur.type) changed = true;
    eq[slot] = next;
  }
  if (changed) {
    recalcPlayerStats();
    refreshPlayerAppearance();
    updateHudState();
    saveGame(true);
    if (M.open) renderMenu();
  }
}
function equipItem(id, meta) {
  const slot = chooseEquipSlot(Object.assign({}, meta, { id: id }));
  if (!slot) return;
  P.equip = P.equip || { head: null, body: null, arm: null, decoration1: null, decoration2: null };
  P.equip[slot] = Object.assign({}, meta, { id: id });
  recalcPlayerStats();
  refreshPlayerAppearance();
  updateHudState();
  saveGame(true);
  renderMenu();
}
function sellItem(id, meta) {
  const entry = (P.inventory || []).find(e => e.id === id);
  if (!entry || entry.count <= 0) return;
  if (isEquipped(id) && entry.count <= 1) return;
  entry.count -= 1;
  P.gold += Math.max(1, Math.floor((meta.price || 0) / 2));
  if (entry.count <= 0) P.inventory = P.inventory.filter(e => e.id !== id);
  if (/药草/.test(meta.name)) {
    P.potions = P.inventory.filter(e => e.id === id).reduce((n, e) => n + e.count, 0);
  }
  updateHudState();
  saveGame(true);
  renderMenu();
}
function useHerb(id) {
  const entry = (P.inventory || []).find(e => e.id === id);
  if (!entry || entry.count <= 0) return;
  if (P.hp >= P.maxhp) { document.getElementById('hudState').textContent = 'HP 已满'; return; }
  entry.count -= 1;
  P.hp = Math.min(P.maxhp, P.hp + 25);
  P.potions = (P.inventory || []).filter(e => /药草/.test((M.items && M.items[e.id] && M.items[e.id].name) || '')).reduce((n, e) => n + e.count, 0);
  updateHudState();
  saveGame(true);
  renderMenu();
}
function cmPetActive(idx) {
  if (!P.pets[idx]) return;
  if (idx >= BATTLE_ACTIVE_PET_LIMIT) {
    const picked = P.pets.splice(idx, 1)[0];
    const insertAt = Math.min(BATTLE_ACTIVE_PET_LIMIT - 1, P.pets.length);
    P.pets.splice(insertAt, 0, picked);
    CM.petIdx = insertAt;
  } else if (P.pets.length > BATTLE_ACTIVE_PET_LIMIT) {
    const picked = P.pets.splice(idx, 1)[0];
    const insertAt = Math.min(BATTLE_ACTIVE_PET_LIMIT, P.pets.length);
    P.pets.splice(insertAt, 0, picked);
    CM.petIdx = insertAt;
  } else return;
  resetBattlePetCache();
  saveGame(true);
  renderMenu();
}
function renderClassicPets(host) {
  if (!P.pets.length) {
    host.innerHTML = ui2Shell({ title:"宠物", sub:"队伍与状态", width:560, body:`<div class="ui2-empty">还没有宠物</div>`, foot:`<span class="ui2-foot-note">捕获或领取宠物后会显示在这里</span><span class="ui2-grow"></span><button class="ui2-btn primary" data-ui-close>关闭</button>` });
    return;
  }
  if (CM.petView === "detail") { renderClassicPetDetail(host); return; }
  const totalPages = Math.max(1, Math.ceil(P.pets.length / 5));
  const page = Math.max(0, Math.min(CM.petPage, totalPages - 1));
  CM.petPage = page;
  let rows = "";
  for (let j = 0; j < 5; j++) {
    const i = page * 5 + j;
    if (i >= P.pets.length) break;
    const pet = P.pets[i];
    rows += `<div class="ui2-pet-row${i < BATTLE_ACTIVE_PET_LIMIT ? " active" : ""}" data-i="${i}">` +
      `<button class="ui2-pet-state" data-state="${i}">${i < BATTLE_ACTIVE_PET_LIMIT ? "出战" : "休息"}</button>` +
      `<div class="ui2-pet-info"><div class="ui2-pet-name">${ui2Esc(pet.name)}</div><div class="ui2-pet-meta"><span>Lv.${pet.level}</span><span>HP ${pet.hp} / ${pet.max_hp}</span><span>攻 ${pet.attack}</span></div></div>` +
      `<span class="ui2-arrow">›</span></div>`;
  }
  const pager = P.pets.length > 5 ? `<div class="ui2-pager"><button class="ui2-btn ghost" data-petpage="-1">‹</button><span>${page + 1} / ${totalPages}</span><button class="ui2-btn ghost" data-petpage="1">›</button></div>` : "";
  const body = `<div class="ui2-pet-list">${rows}</div>${pager}`;
  host.innerHTML = ui2Shell({ title:"宠物", sub:"队伍与状态", width:560, body, foot:`<span class="ui2-foot-note">前两只宠物出战；点击“出战/休息”调整编队</span><span class="ui2-grow"></span><button class="ui2-btn primary" data-act="detail">详细资料</button><button class="ui2-btn" data-ui-close>关闭</button>` });
  host.querySelectorAll(".ui2-pet-row").forEach(r => r.addEventListener("click", () => { CM.petIdx = +r.dataset.i; CM.petView = "detail"; renderMenu(); }));
  host.querySelectorAll(".ui2-pet-state").forEach(b => b.addEventListener("click", ev => { ev.stopPropagation(); cmPetActive(+b.dataset.state); }));
  host.querySelectorAll("[data-petpage]").forEach(b => b.addEventListener("click", () => { CM.petPage = (page + Number(b.dataset.petpage) + totalPages) % totalPages; renderMenu(); }));
  const det = host.querySelector('[data-act="detail"]');
  if (det) det.addEventListener("click", () => { CM.petView = "detail"; CM.petIdx = CMPickFirst(); renderMenu(); });
}

function CMPickFirst() { return CM.petIdx >= 0 && CM.petIdx < P.pets.length ? CM.petIdx : 0; }
function renderClassicPetDetail(host) {
  const idx = Math.min(CMPickFirst(), P.pets.length - 1);
  const pet = P.pets[idx];
  const facing = (CM.petFacing == null ? 1 : CM.petFacing);
  const petMax = pet.max_hp || Math.max(1, pet.hp || 1);
  const hpPct = Math.max(0, Math.min(100, (pet.hp || 0) / petMax * 100));
  const petNext = Math.max(1, Number(pet.next) || Math.round((Number(pet.level) || 1) * 10));
  const petExp = Math.max(0, Number(pet.exp) || 0);
  const xpPct = Math.max(0, Math.min(100, petExp / petNext * 100));
  const fam = familyForAnim(pet.anim);
  // 面板数值展示加特性前的基础派生值；特性与效果在下方单独以 tag 说明。
  const ds = combatDerived(pet, { includeFamilyTraits: false });
  const fmtSignedPct = v => (v >= 0 ? '+' : '') + (v * 100).toFixed(1) + '%';
  const familyLine = fam ? ('族：' + fam.name) : '族：—';
  const familyTraits = fam && Array.isArray(fam.traits) ? fam.traits : [];
  const petElement = fam && fam.pet_profiles ? fam.pet_profiles[String(pet.monsterId)] : '';
  const petLevel = Math.max(1, Number(pet.level) || 1);
  const initialTriple = (pet.initial && validPetGrowthObject(pet.growth))
    ? Object.assign({}, pet.initial)
    : (fam ? familyStatsAtLevel(fam, 1, pet.monsterId) : null);
  const tripleDefs = [["attack", "攻击力"], ["defence", "防御力"], ["agility", "敏捷力"]];
  let growthRows = "", growthTotal = 0;
  if (initialTriple) {
    growthRows = tripleDefs.map(([key, label]) => {
      const init = Number(initialTriple[key]) || 0;
      const cur = Number(pet[key]) || 0;
      const per = petLevel > 1 ? (cur - init) / (petLevel - 1) : null;
      if (per != null) growthTotal += per;
      const perText = per == null ? '—' : ((per >= 0 ? '+' : '') + per.toFixed(2));
      return `<div class="ui2-growth-grid ui2-growth-row" data-triple="${key}" data-initial="${init}" data-current="${cur}" data-growth="${per == null ? '' : per.toFixed(2)}">` +
        `<span class="k">${label}</span><span class="ui2-growth-val">${init}</span><span class="ui2-growth-val ui2-growth-rate">${perText}</span></div>`;
    }).join('');
  }
  const petElementSheet = `<div class="ui2-sheet ui2-elem-sheet"><div class="ui2-sheet-title">元素属性</div>${elementBarsHtml(petElement, 10)}</div>`;
  const petGrowthSheet = initialTriple ? `<div class="ui2-sheet ui2-growth-sheet">` +
      `<div class="ui2-sheet-title">三围与成长 <span class="ui2-growth-formula">(当前 − 初始) ÷ (Lv − 1)</span></div>` +
      `<div class="ui2-growth-grid ui2-growth-head"><span>属性</span><span>初始</span><span>成长 / 级</span></div>` +
      growthRows +
      `<div class="ui2-growth-foot">${petLevel > 1 ? ('三围成长合计 <b>' + (growthTotal >= 0 ? '+' : '') + growthTotal.toFixed(2) + ' / 级</b> · 当前三围见上方战斗属性；每只宠物的成长在获得时已固定，成长按实际三围反推并保留两位小数。') : 'Lv.1 尚无成长；每只宠物出生时已固定自己的成长，升到 2 级后按上方当前三围继续计算。'}</div>` +
    `</div>` : '';
  // v8.57: mirror the character panel.  HP and EXP are the two top bars, so
  // they are not repeated as grid rows.  Attack/defence/agility appear once
  // here; the growth table now only adds the initial value and growth rate.
  const petCombatLeft = [["攻击力", pet.attack], ["防御力", pet.defence], ["敏捷力", pet.agility]];
  const petCombatRight = [["命中加成", fmtSignedPct(ds.hitBonus)], ["闪避率", (ds.dodge * 100).toFixed(1) + '%'],
    ["暴击率", (ds.crit * 100).toFixed(1) + '%'], ["反击率", (ds.counter * 100).toFixed(1) + '%']];
  const petCombatSheet = `<div class="ui2-sheet ui2-combat-sheet ui2-pet-combat-sheet"><div class="ui2-sheet-title">战斗属性</div>` +
    ui2StatColumnsHtml(petCombatLeft, petCombatRight) + `</div>`;
  const petBarsHtml = `<div class="ui2-bars ui2-pet-bars">` +
    `<div class="ui2-bar-row" data-pet-bar="hp"><span class="k">耐久力</span><div class="ui2-bar hp"><i style="width:${hpPct}%"></i></div><span class="v">${pet.hp} / ${pet.max_hp}</span></div>` +
    `<div class="ui2-bar-row" data-pet-bar="exp"><span class="k">经验</span><div class="ui2-bar xp"><i style="width:${xpPct}%"></i></div><span class="v">${petExp} / ${petNext}</span></div>` +
  `</div>`;
  const body = `<div class="ui2-pet-detail">` +
    `<div class="ui2-pet-stage" data-pet-stage><img id="cmPetPortrait" alt="${ui2Esc(pet.name)}" title="点击转换方向"></div>` +
    `<div class="ui2-pet-detail-main">` +
      `<div class="ui2-name-row"><span class="ui2-name">${ui2Esc(pet.name)}</span><span class="ui2-chip gold">Lv.${pet.level}</span></div>` +
      `<div class="ui2-subline">${ui2Esc(familyLine)}</div>` +
      `<div class="ui2-trait-section"><span class="ui2-trait-label">特性</span>${familyTraits.length ? ui2TraitTagsHtml(familyTraits) : `<span class="ui2-trait-none">无</span>`}</div>` +
      `<div class="ui2-subline">点击立绘可转换方向（当前 ${facing}/8）</div>` +
      petBarsHtml +
    `</div>` +
  `</div>` + petCombatSheet + petElementSheet + petGrowthSheet;
  host.innerHTML = ui2Shell({ title:"宠物", sub:"详细资料", width:560, body,
    foot:`<button class="ui2-btn" data-nav="-1">◀ 上一只</button><button class="ui2-btn" data-nav="1">下一只 ▶</button><span class="ui2-grow"></span><button class="ui2-btn" data-nav="back">返回列表</button><button class="ui2-btn" data-ui-close>关闭</button>` });
  host.querySelector('[data-nav="-1"]').addEventListener("click", () => { CM.petIdx = (idx + P.pets.length - 1) % P.pets.length; renderMenu(); });
  host.querySelector('[data-nav="1"]').addEventListener("click", () => { CM.petIdx = (idx + 1) % P.pets.length; renderMenu(); });
  host.querySelector('[data-nav="back"]').addEventListener("click", () => { CM.petView = "list"; renderMenu(); });
  const img = host.querySelector("#cmPetPortrait");
  img.style.pointerEvents = "auto"; img.style.cursor = "pointer";
  img.addEventListener("click", () => { CM.petFacing = (facing + 1) % 8; renderMenu(); });
  const anim = pet.anim || 100373;
  const seq = CM.petSeq;
  loadPetPortraitMeta(anim).then(data => {
    if (seq !== CM.petSeq || !data) return;
    const meta = data.metas[facing];
    if (!meta || !meta.frames || !meta.frames.length) return;
    // v8.58: every direction uses the same pixel scale.  Per-direction sprite
    // bounds differ (e.g. 56x110 for down vs 116x106 for left), so fitting each
    // image to the stage separately made the pet grow/shrink when turning.
    const frames = [];
    const n = Math.min(8, meta.frames.length);
    for (let i = 0; i < n; i++) {
      const mf = meta.frames[i];
      const box = petPortraitFrameBox(data, mf);
      frames.push({ mf: mf, src: unitFrameSrc(mf, "/api/play/image/" + mf.image + ".png"),
        w: box.w, h: box.h });
    }
    let k = 0;
    const show = () => {
      const f = frames[k % frames.length];
      img.style.width = f.w.toFixed(2) + "px";
      img.style.height = f.h.toFixed(2) + "px";
      img.src = f.src;
    };
    show();
    if (frames.length > 1) CM.petTimer = setInterval(() => { k = (k + 1) % frames.length; show(); }, 110);
  }).catch(() => {});
}
function petPortraitFrameBox(data, mf) {
  // One scale for every direction/frame of the pet: keep its pixel density
  // stable instead of fitting each direction to its own bounding box.
  const scale = Math.min(142 / data.maxW, 154 / data.maxH);
  return { w: Math.max(1, Number(mf.w) || data.maxW) * scale,
           h: Math.max(1, Number(mf.h) || data.maxH) * scale };
}
function loadPetPortraitMeta(anim) {
  CM.petPortraitMeta = CM.petPortraitMeta || {};
  if (CM.petPortraitMeta[anim]) return Promise.resolve(CM.petPortraitMeta[anim]);
  // A transient fetch failure for one direction must not permanently cache
  // null metadata (which left pet panel portraits blank for that facing).
  const fetchDir = dir => {
    let tries = 0;
    const go = () => getJSON("/api/play/anim/" + anim + "/" + dir + "/3.json").catch(() => {
      if (++tries >= 3) return null;
      return new Promise(r => setTimeout(r, 90)).then(go);
    });
    return go();
  };
  const maps = [0,1,2,3,4,5,6,7].map(fetchDir);
  return Promise.all(maps).then(metas => {
    let maxW = 1, maxH = 1;
    for (const meta of metas) for (const f of (meta && meta.frames) || []) {
      maxW = Math.max(maxW, Number(f.w) || 0);
      maxH = Math.max(maxH, Number(f.h) || 0);
    }
    const data = { metas: metas, maxW: maxW, maxH: maxH };
    CM.petPortraitMeta[anim] = data;
    return data;
  });
}

function approachNpcWarp(npc) {
  if (!S.ready || B.active || S.busRide) return;
  const p = S.player;
  const origin = p.moving ? p.moving.to : { e: p.e, s: p.s };
  let dest = null, path = null;
  if (npc.portal) {
    path = findPath(npc.e, npc.s, origin.e, origin.s);
    if (path) dest = { e: npc.e, s: npc.s };
  }
  if (!dest) {
    // NPCs with a graphic occupy their cell. Walk to the nearest reachable
    // adjacent cell, then talk/trigger the warp script on arrival.
    let best = null;
    for (let de = -1; de <= 1; de++) for (let ds = -1; ds <= 1; ds++) {
      if (!de && !ds) continue;
      const ne = npc.e + de, ns = npc.s + ds;
      if (!walkable(ne, ns)) continue;
      const pp = findPath(ne, ns, origin.e, origin.s);
      if (!pp) continue;
      if (!best || pp.length < best.path.length) best = { e: ne, s: ns, path: pp };
    }
    if (best) { dest = best; path = best.path; }
  }
  if (!dest) {
    const el = document.getElementById('hudState');
    if (el) el.textContent = '走不到那个传送点附近…';
    return;
  }
  S.pendingWarp = { mapId:S.mapId, e:dest.e, s:dest.s, portal:!!npc.portal, npc:npc };
  S.path = path ? path.slice() : [];
  if (S.path.length) continuePath();
  else if (!p.moving) checkWarp();
}

async function enterNpcWarp(npc) {
  if (B.active) return;
  try {
    const data = await getJSON('/api/play/npc/' + S.mapId + '/' + npc.e + '/' + npc.s);
    if (data && data.warp) {
      loadMap(data.warp.map, { e: data.warp.x, s: data.warp.y })
        .catch(e => fail('切换地图失败：' + e.message));
      return;
    }
    showDialog(data);
  } catch (e) { /* ignore */ }
}

async function openNpc(npc) {
  if (B.active || S.busRide) return;
  if (npc && npc.kind === 'bus' && npc.busRoute) {
    const d = mammothDialogData(npc);
    if (d) showDialog(d);
    return;
  }
  try {
    const data = await getJSON('/api/play/npc/' + S.mapId + '/' + npc.e + '/' + npc.s);
    showDialog(data);
  } catch (e) { /* no script at this cell */ }
}
function renderNpcWeaponShop(data, typeVal, tierVal) {
  const host = document.getElementById('dlgShop');
  host.innerHTML = '';
  const types = [[0, '拳套'], [1, '斧'], [2, '棒'], [3, '枪'], [4, '弓'], [17, '回旋镖'], [18, '投掷斧']];
  const tools = document.createElement('div');
  tools.className = 'shoptools';
  const tsel = document.createElement('select');
  tsel.innerHTML = '<option value="">全部武器</option>' + types.map(([v, label]) =>
    '<option value="' + v + '">' + label + '</option>').join('');
  const tierSel = document.createElement('select');
  tierSel.innerHTML = '<option value="">全部档位</option>' + Array.from({ length: 20 }, (_, i) => i + 1).map(t =>
    '<option value="' + t + '">第 ' + t + ' 档</option>').join('');
  tsel.value = typeVal || '';
  tierSel.value = tierVal || '';
  tools.appendChild(tsel);
  tools.appendChild(tierSel);
  host.appendChild(tools);
  const filtered = (data.shop || []).filter(it =>
    (!typeVal || String(it.type) === String(typeVal)) &&
    (!tierVal || String(it.tier) === String(tierVal)));
  filtered.forEach(item => {
    const b = document.createElement('button');
    b.className = 'weapon';
    const st = itemSpiritTitle(item);
    b.title = [weaponTraitLabel(item.type), st].filter(Boolean).join(' · ');
    b.innerHTML = '<span class="wname">' + ui2Esc(item.name) +
      '<small>攻 ' + item.attack + ' / 防 ' + item.defence + ' / 敏 ' + item.agility + '</small></span>' +
      '<span>' + item.price + ' G</span>';
    b.onclick = () => buyItem(item);
    host.appendChild(b);
  });
  if (!filtered.length) {
    const empty = document.createElement('div');
    empty.className = 'shstat';
    empty.textContent = '没有符合条件的商品。';
    host.appendChild(empty);
  }
  tsel.addEventListener('change', () => renderNpcWeaponShop(data, tsel.value, tierVal));
  tierSel.addEventListener('change', () => renderNpcWeaponShop(data, typeVal, tierSel.value));
}
let NPC_TRADE = null;

// Merchant pricing from the original item-shop script rates.  Sell eligibility
// is deliberately NOT limited by merchant type: price>0 items can be sold at
// every item merchant; zero-cost quest/event goods are inherently unsellable.
function npcMerchantPrice(meta, trade) {
  const price = Number(meta && meta.price) || 0;
  if (price <= 0) return 0;
  let rate = Number(trade && trade.sell_rate);
  if (!Number.isFinite(rate)) rate = 0.5;
  if (trade && trade.special_rate != null) {
    const sr = Number(trade.special_rate);
    if (Number.isFinite(sr) && (trade.special_ranges || []).some(r => meta.id >= r[0] && meta.id <= r[1])) rate = sr;
  }
  return Math.max(1, Math.floor(price * rate));
}

function npcTradeAction(label, cls, fn, disabled) {
  const actions = document.getElementById('dlgActions');
  const b = document.createElement('button');
  b.textContent = label;
  if (cls) b.className = cls;
  b.disabled = !!disabled;
  b.onclick = fn;
  actions.appendChild(b);
  return b;
}

async function renderNpcTrade() {
  const t = NPC_TRADE;
  if (!t) return;
  const data = t.data;
  const shop = document.getElementById('dlgShop');
  const actions = document.getElementById('dlgActions');
  const body = document.getElementById('dlgBody');
  actions.innerHTML = '';
  const msg = t.msg ? (t.msg + '\n') : '';
  if (t.mode === 'buy') {
    const prompt = (data.trade && data.trade.buy_prompt) || '想买点什么呢？';
    body.textContent = msg + prompt;
    if (!Array.isArray(data.shop) || !data.shop.length) {
      shop.innerHTML = '<div class="shstat">本店现在没有出售的商品。</div>';
    } else if (data.shop.some(item => item.tier != null)) {
      renderNpcWeaponShop(data, t.buyType || '', t.buyTier || '');
    } else {
      shop.innerHTML = '';
      data.shop.forEach(item => {
        const b = document.createElement('button');
        b.className = 'trade-row'; b.type = 'button';
        b.innerHTML = '<span class="trade-name"><b>' + ui2Esc(item.name) + '</b>' +
          (item.description ? '<small>' + ui2Esc(item.description) + '</small>' : '') + '</span>' +
          '<span class="trade-price">' + item.price + ' G</span>';
        b.title = itemSpiritTitle(item);
        b.onclick = () => buyItem(item);
        shop.appendChild(b);
      });
    }
    npcTradeAction('返回', 'ghost', () => { t.mode = 'menu'; t.msg = ''; renderNpcTrade(); });
    npcTradeAction('离开', 'ghost', closeDialog);
    return;
  }
  if (t.mode === 'sell') {
    await ensureItemMeta((P.inventory || []).map(e => e && e.id).filter(id => typeof id === 'number'));
    if (t !== NPC_TRADE) return;
    const prompt = (data.trade && data.trade.sell_prompt) || '有什么要卖的吗？';
    body.textContent = msg + prompt;
    const rows = [];
    (P.inventory || []).forEach(entry => {
      if (!entry || entry.count <= 0) return;
      const meta = M.items && M.items[entry.id];
      if (!meta || !(Number(meta.price) > 0)) return;
      const unit = npcMerchantPrice(meta, data.trade);
      const locked = isEquipped(entry.id) && entry.count <= 1;
      rows.push('<button class="trade-row" type="button" data-npc-sell="' + entry.id + '"' + (locked ? ' disabled' : '') + ' title="' + ui2Esc(itemSpiritTitle(meta)) + '">' +
        '<span class="trade-name"><b>' + ui2Esc(meta.name || ('物品 ' + entry.id)) + ' ×' + entry.count + '</b>' +
        '<small>' + (locked ? '装备中的最后一件，无法出售' : '每个 ' + unit + ' G') + '</small></span>' +
        '<span class="trade-price">' + (locked ? '装备中' : '卖出 1 个') + '</span></button>');
    });
    shop.innerHTML = rows.join('') || '<div class="shstat">身上没有可卖给商人的物品。</div>';
    shop.querySelectorAll('[data-npc-sell]').forEach(b => b.addEventListener('click', () => sellToNpc(+b.dataset.npcSell)));
    npcTradeAction('返回', 'ghost', () => { t.mode = 'menu'; t.msg = ''; renderNpcTrade(); });
    npcTradeAction('离开', 'ghost', closeDialog);
    return;
  }
  body.textContent = msg + (data.text && String(data.text).trim() ? data.text : '欢迎光临！');
  shop.innerHTML = '';
  npcTradeAction('买东西', 'primary', () => { t.mode = 'buy'; t.msg = ''; renderNpcTrade(); });
  npcTradeAction('卖东西', '', () => { t.mode = 'sell'; t.msg = ''; renderNpcTrade(); });
  npcTradeAction('离开', 'ghost', closeDialog);
}

function sellToNpc(id) {
  const t = NPC_TRADE;
  if (!t || t.mode !== 'sell') return;
  const meta = M.items && M.items[id];
  const entry = (P.inventory || []).find(e => e && e.id === id);
  if (!meta || !entry || entry.count <= 0) return;
  if (!(Number(meta.price) > 0)) { t.msg = '这个物品不能卖给商人。'; renderNpcTrade(); return; }
  if (isEquipped(id) && entry.count <= 1) { t.msg = '装备中的最后一件不能出售。'; renderNpcTrade(); return; }
  const price = npcMerchantPrice(meta, t.data.trade);
  entry.count -= 1;
  P.gold += price;
  if (entry.count <= 0) P.inventory = P.inventory.filter(e => e.id !== id);
  if (/药草/.test(meta.name || '')) {
    P.potions = P.inventory.filter(e => /药草/.test((M.items && M.items[e.id] && M.items[e.id].name) || '')).reduce((n, e) => n + e.count, 0);
  }
  t.msg = '卖出了 ' + meta.name + ' ×1，获得 ' + price + ' G。';
  updateHudState();
  saveGame(true);
  renderNpcTrade();
}

function showDialog(data) {
  NPC_TRADE = null;
  document.getElementById('npcDialog').classList.add('on');
  const isWarp = !!data.warp;
  const title = (data.name && data.name !== '?') ? data.name : (isWarp ? '入口' : '???');
  document.getElementById('dlgTitle').textContent = title;
  let bodyText = data.text || '';
  if (!bodyText || /^\d+\|\d+\|\d+$/.test(bodyText.trim())) {
    bodyText = isWarp ? '要进入这里吗？' : '……';
  }
  document.getElementById('dlgBody').textContent = bodyText;
  const shop = document.getElementById('dlgShop');
  shop.innerHTML = '';
  const actions = document.getElementById('dlgActions');
  actions.innerHTML = '';
  if (data.kind === 'shop') {
    if (!Array.isArray(data.shop)) data.shop = [];
    NPC_TRADE = { data: data, mode: 'menu', msg: '' };
    renderNpcTrade();
    return;
  }
  if (data.kind === 'bus' && data.bus) {
    const b = document.createElement('button');
    b.textContent = (data.bus.reverse ? '购买返程票 · ' : '购买车票 · ') + data.bus.fare + ' G';
    b.title = data.bus.name + '（' + data.bus.fare + ' G）';
    b.onclick = () => boardMammothBus(data.bus);
    actions.appendChild(b);
  }
  if (data.warp) {
    const b = document.createElement('button');
    b.textContent = '进入';
    b.onclick = () => {
      closeDialog();
      loadMap(data.warp.map, { e: data.warp.x, s: data.warp.y })
        .catch(e => fail('切换地图失败：' + e.message));
    };
    actions.appendChild(b);
  }
  if (data.kind === 'save') {
    const b = document.createElement('button');
    b.textContent = '记录';
    b.onclick = () => {
      saveGame();
      document.getElementById('dlgBody').textContent = '已经记录了，之后也请加油喔！';
    };
    actions.appendChild(b);
  }
  if (data.test_gold) {
    const b = document.createElement('button');
    b.textContent = '测试补给 +1,000,000 G';
    b.title = '测试用';
    b.onclick = () => {
      P.gold += 1000000;
      updateHudState();
      saveGame(true);
      document.getElementById('dlgBody').textContent = '测试补给：金币 +1,000,000。';
    };
    actions.appendChild(b);
  }
  const close = document.createElement('button');
  close.className = 'ghost';
  close.textContent = '关闭';
  close.onclick = closeDialog;
  actions.appendChild(close);
}
function buyItem(item) {
  if (P.gold < item.price) {
    if (NPC_TRADE) { NPC_TRADE.msg = '金币不够呢…'; renderNpcTrade(); }
    else document.getElementById('dlgBody').textContent = '金币不够呢…';
    return;
  }
  P.gold -= item.price;
  if (!Array.isArray(P.inventory)) P.inventory = [];
  const entry = P.inventory.find(e => e && e.id === item.id);
  if (entry) entry.count += 1;
  else P.inventory.push({ id: item.id, count: 1 });
  if (/药草/.test(item.name)) {
    P.potions = P.inventory.filter(e => /药草/.test((M.items && M.items[e.id] && M.items[e.id].name) || '')).reduce((n, e) => n + e.count, 0);
  }
  if (NPC_TRADE) {
    NPC_TRADE.msg = '买下了 ' + item.name + '。';
    updateHudState();
    saveGame(true);
    renderNpcTrade();
  } else {
    document.getElementById('dlgBody').textContent = '买下了 ' + item.name + '。';
    updateHudState();
    saveGame(true);
  }
}

function tick(now) {
  const dt = Math.min(100, now - (S.last || now));
  S.last = now;
  S.dt = dt;
  if (B.active) {
    try { drawBattle(); } catch (e) { drawError(e); }
    try { applyENB(); } catch (e) { if (window.console) console.warn('ENB frame:', e); }
    requestAnimationFrame(tick);
    return;
  }
  if (S.ready) {
    const p = S.player;
    if (S.busRide) {
      const ride = S.busRide;
      const pos = mammothRidePosition(ride, now);
      if (pos.u >= pos.total) {
        finishMammothRide(ride);
        requestAnimationFrame(tick);
        return;
      }
      if (pos.dir != null && pos.dir !== ride.dir) {
        ride.dir = pos.dir;
      }
      // Formation follower occupies the mammoth's previous path position.
      const follower = mammothRidePosition(ride, now - MAMMOTH_FOLLOWER_LAG_MS);
      if (follower.dir != null && follower.dir !== ride.riderDir) {
        ride.riderDir = follower.dir;
        p.dir = follower.dir; S.dir = follower.dir;
        ensureAnim(follower.dir);
      }
      S.walkPhase += dt;
      p.e = Math.round(follower.e); p.s = Math.round(follower.s);
      p.px = follower.fx; p.py = follower.fy;
      const hp = document.getElementById('hudPos');
      if (hp) hp.textContent = p.e + ',' + p.s;
      draw();
      try { applyENB(); } catch (e) { if (window.console) console.warn('ENB frame:', e); }
      requestAnimationFrame(tick);
      return;
    }
    if (p.moving) S.walkPhase += dt;
    else { S.walkPhase = 0; S.idlePhase += dt; }
    if (p.moving) {
      p.t += dt / TILE_MS;
      if (p.t >= 1) {
        p.e = p.moving.to.e; p.s = p.moving.to.s;
        p.moving = null; p.t = 0;
        document.getElementById('hudPos').textContent = p.e + ',' + p.s;
        placePlayer();
        if (checkWarp()) {
          requestAnimationFrame(tick);
          return;
        }
        if (S.path && S.path.length) continuePath();
        if (S.encCooldown > 0) {
          S.encCooldown--;
        } else if (S.map && S.map.has_encounters && Math.random() < 0.10) {
          beginEncounter();
        }
        scheduleAutoSave(900);
      } else {
        placePlayer();
      }
    } else {
      const d = keyDir();
      if (d) { S.pendingWarp = null; S.path = []; startMove(d); }
      else continuePath();
    }
    draw();
    try { applyENB(); } catch (e) { if (window.console) console.warn('ENB frame:', e); }
  }
  requestAnimationFrame(tick);
}
window.addEventListener('error', ev => drawError(ev.error || ev.message));
window.addEventListener('error', ev => {
  const img = ev.target;
  if (img && img.tagName === 'IMG' && String(img.src || '').includes('/api/play/item/')) img.style.visibility = 'hidden';
}, true);

window.addEventListener('keydown', function (ev) {
  const k = ev.key.toLowerCase();
  if (document.body.classList.contains('title-open')) {
    if (k === 'escape' && TITLE_VIEW !== 'home') showTitleScreen('home');
    return;
  }
  if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].indexOf(k) >= 0) {
    ev.preventDefault();
    S.keys[k] = true;
  } else if (k === 'm') {
    ev.preventDefault();
    const bm = document.getElementById('bigmap');
    if (bm && bm.classList.contains('on')) closeBigMap(); else openBigMap();
  } else if (k === 'e') {
    ev.preventDefault();
    toggleMenu('char');
  } else if (k === 'i' && !B.active) {
    ev.preventDefault();
    toggleMenu('items');
  } else if (k === 'p' && !B.active) {
    ev.preventDefault();
    toggleMenu('pets');
  } else if (k === 'b' && !B.active) {
    ev.preventDefault();
    toggleMenu('shop');
  } else if (k === 'c' && !B.active) {
    ev.preventDefault();
    toggleMenu('craft');
  } else if (k === 'escape') {
    closeMenu();
    closeBigMap();
    closeSkills();
    closeTowns();
    closeDialog();
    setSysOpen(false);
  } else if (k === '+' || k === '=') {
    ev.preventDefault();
    zoomStep(1);
  } else if (k === '-' || k === '_') {
    ev.preventDefault();
    zoomStep(-1);
  }
});
window.addEventListener('keyup', function (ev) { S.keys[ev.key.toLowerCase()] = false; });
window.addEventListener('blur', function () { S.keys = {}; });

/* ---------------- transient toasts (clean world HUD) ---------------- */
(function initUi2Toasts() {
  const layer = document.getElementById("ui2-toasts");
  const stateEl = document.getElementById("hudState");
  if (!layer || !stateEl || typeof MutationObserver !== "function") return;
  let lastText = "", lastAt = 0;
  new MutationObserver(() => {
    const text = (stateEl.textContent || "").trim();
    if (!text || text === "载入中…" || text.indexOf("一般频道") === 0) return;
    const now = Date.now();
    if (text === lastText && now - lastAt < 700) return;
    lastText = text; lastAt = now;
    const d = document.createElement("div");
    d.className = "ui2-toast"; d.textContent = text;
    layer.appendChild(d);
    setTimeout(() => { if (d.parentNode) d.parentNode.removeChild(d); }, 2700);
  }).observe(stateEl, { childList:true, characterData:true, subtree:true });
})();
/* ---------------- v8.51: title screen, character creation, character roster ---------------- */
let TITLE_VIEW = 'home';
let TITLE_BUSY = false;
let TITLE_ERROR = '';
let NEW_CHAR = null;
const NEW_CHAR_POINTS = 20;
const NEW_CHAR_ELEMENT_POINTS = 10;
const ELEMENT_CONFLICTS = { earth: 'fire', fire: 'earth', water: 'wind', wind: 'water' };
function newCharElementTotal(elements) {
  const vals = elementProfileValues(elements);
  return ['earth', 'water', 'fire', 'wind'].reduce((n, k) => n + (Number(vals[k]) || 0), 0);
}
function newCharElementCanAdd(key, elements) {
  const vals = elementProfileValues(elements);
  if ((Number(vals[key]) || 0) >= NEW_CHAR_ELEMENT_POINTS) return false;
  if (newCharElementTotal(vals) >= NEW_CHAR_ELEMENT_POINTS) return false;
  const opp = ELEMENT_CONFLICTS[key];
  return !(opp && (Number(vals[opp]) || 0) > 0);
}

function resetNewCharDraft() {
  NEW_CHAR = {
    name: '阿金', appearance: PLAYER_APPEARANCE_DEFAULT, lookTab: 'all',
    elements: { earth: 0, water: 0, fire: 0, wind: 0 },
    attrs: { vital: 5, str: 5, tough: 5, dex: 5 }, village: STARTER_VILLAGES[0].id
  };
  TITLE_ERROR = '';
}
function titleSaveStamp(ts) {
  const n = Number(ts) || 0;
  if (!n) return '尚未保存';
  const d = new Date(n);
  if (isNaN(d.getTime())) return '尚未保存';
  return d.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false });
}
function titleElementNames(elements) {
  const vals = elementProfileValues(elements);
  const labels = ELEMENT_BAR_DEFS.filter(def => Number(vals[def[0]]) > 0).map(def => def[1] + '属性');
  return labels.length ? labels.join(' / ') : '无属性';
}
function titleHomeHtml() {
  const roster = getCharacterRoster();
  const n = roster.characters.length;
  return `<div class="title-home">` +
    `<section class="title-welcome">` +
      `<div class="title-eyebrow">A NEW JOURNEY ON THE ORIGINAL ISLE</div>` +
      `<h2>你要从哪一座村庄，<br>开始这场冒险？</h2>` +
      `<p>创建一位新人物，选择属于你的形象、名字、元素、四维属性与出生村庄；或者读取本机已保存的人物，从上次停下的地方继续。</p>` +
      `<ul class="title-facts"><li>48 种原版人物形象</li><li>男、女各 24 种</li><li>元素 10 点可分配</li><li>四维属性 20 点</li></ul>` +
    `</section>` +
    `<nav class="title-menu" aria-label="开始菜单">` +
      `<button type="button" class="title-menu-btn primary" data-taction="new"><span class="num">01</span><span><b>新建人物</b><small>选择形象、名字、元素、四维属性与出生村庄</small></span><span class="go">→</span></button>` +
      `<button type="button" class="title-menu-btn" data-taction="select"><span class="num">02</span><span><b>选择已有人物</b><small>${n ? ('读取本机存档，继续冒险 · 已有 ' + n + ' 位人物') : '读取本机存档 · 暂无已保存的人物'}</small></span><span class="go">→</span></button>` +
      `<button type="button" class="title-menu-btn" data-taction="exit"><span class="num">03</span><span><b>离开游戏</b><small>关闭游戏页面，离开这片岛屿</small></span><span class="go">→</span></button>` +
    `</nav>` +
  `</div>`;
}
function titleSelectHtml() {
  const roster = getCharacterRoster();
  const chars = roster.characters.slice().sort((a, b) => Number(b.ts || 0) - Number(a.ts || 0));
  const cards = chars.map(c => {
    const pp = c.P || {};
    const app = playerAppearanceInfo(pp.appearance);
    const village = STARTER_VILLAGES.find(v => v.id === Number(pp.village));
    const active = c.charId === roster.activeId;
    return `<button type="button" class="title-char-card${active ? ' is-active' : ''}" data-taction="play" data-charid="${ui2Esc(c.charId)}" title="读取存档，开始游玩">` +
      `<span class="title-char-avatar"><img src="${playerPreviewUrl(pp.appearance)}" alt="${ui2Esc(app.name)}"></span>` +
      `<span><span class="title-char-name">${ui2Esc(pp.name || '未命名')}${active ? '<span class="title-char-active">当前</span>' : ''}</span>` +
      `<span class="title-char-meta">Lv.${Number(pp.level) || 1} · ${ui2Esc(village ? village.name : '未知村庄')} · ${ui2Esc(titleElementNames(pp.elements))}</span>` +
      `<span class="title-char-sub">${ui2Esc(app.name)} · 上次保存 ${ui2Esc(titleSaveStamp(c.ts))}</span></span>` +
      `<span class="title-char-go">›</span></button>`;
  }).join('');
  return `<section class="title-sheet">` +
    `<div class="title-panel-head"><button type="button" class="title-back" data-taction="home">← 主菜单</button><div><div class="title-panel-kicker">LOAD CHARACTER</div><h2>选择已有人物</h2></div></div>` +
    `<p class="title-panel-lead">读取本机浏览器中的存档，从上次停下的地方继续游玩。</p>` +
    (chars.length ? `<div class="title-char-grid">${cards}</div>` :
      `<div class="title-empty"><b>还没有已保存的人物</b><p>先创建一位新人物，存档会自动记录在这个浏览器里。</p><button type="button" class="title-action primary" data-taction="new">新建人物</button></div>`) +
    `</section>`;
}
function titleCreateHtml() {
  if (!NEW_CHAR) resetNewCharDraft();
  const d = NEW_CHAR;
  const attrs = d.attrs || {};
  const total = ['vital', 'str', 'tough', 'dex'].reduce((n, k) => n + (Number(attrs[k]) || 0), 0);
  const remain = NEW_CHAR_POINTS - total;
  const lookTab = d.lookTab || 'all';
  const lookTabs = [{key:'all', label:'全部 48'}, {key:'male', label:'男角色 24'}, {key:'female', label:'女角色 24'}].map(t =>
    `<button type="button" class="title-look-tab${lookTab === t.key ? ' on' : ''}" data-taction="lookTab" data-value="${t.key}" aria-pressed="${lookTab === t.key}">${ui2Esc(t.label)}</button>`).join('');
  const looks = PLAYER_LOOK_TYPES.filter(g => lookTab === 'all' || lookTab === g.gender).map(group => {
    const rows = group.styles.map((style, si) => {
      const styles = PLAYER_APPEARANCES.filter(a => a.gender === group.gender && a.shortName === style);
      const colors = styles.map(a =>
        `<button type="button" class="title-look${a.base === Number(d.appearance) ? ' on' : ''}" data-taction="look" data-value="${a.base}" title="${ui2Esc(a.name)}" aria-label="${ui2Esc(group.label + ' ' + style + ' ' + a.colorName)}" aria-pressed="${a.base === Number(d.appearance)}">` +
          `<img src="/api/play/unit-image/${a.preview}.png?v=857" alt="" loading="lazy"><span>${ui2Esc(a.colorName)}</span></button>`).join('');
      return `<div class="title-look-type"><div class="title-look-type-name">${ui2Esc(style)}<small>造型 ${String(si + 1).padStart(2, '0')}</small></div><div class="title-look-colors">${colors}</div></div>`;
    }).join('');
    return `<div class="title-look-gender">${ui2Esc(group.label)}<small>6种造型 · 每种4种配色 · 共24种</small></div><div class="title-look-grid">${rows}</div>`;
  }).join('');
  const elementVals = elementProfileValues(d.elements);
  const elemTotal = newCharElementTotal(elementVals);
  const elemRemain = NEW_CHAR_ELEMENT_POINTS - elemTotal;
  const elementBeats = { earth: '水', water: '火', fire: '风', wind: '地' };
  const elements = ELEMENT_BAR_DEFS.map(([key, label, color]) => {
    const val = Number(elementVals[key]) || 0;
    const canAdd = newCharElementCanAdd(key, elementVals);
    return `<div class="title-elem-row${val > 0 ? ' on' : ''}" data-element="${key}" data-value="${val}" style="--tone:${color}">` +
      `<span class="title-elem-label">${label}属性<small>克${elementBeats[key]}</small></span>` +
      `<button type="button" class="title-step" data-taction="elemMinus" data-element="${key}" aria-label="${label}元素减一点"${val <= 0 ? ' disabled' : ''}>−</button>` +
      `<span class="title-elem-val">${val}</span>` +
      `<button type="button" class="title-step" data-taction="elemPlus" data-element="${key}" aria-label="${label}元素加一点"${canAdd ? '' : ' disabled'}>+</button></div>`;
  }).join('');
  const attrDefs = [['vital', '体力', '耐久力'], ['str', '腕力', '攻击力'], ['tough', '耐力', '防御力'], ['dex', '速度', '敏捷力']];
  const attrRows = attrDefs.map(([key, label, tip]) => {
    const val = Number(attrs[key]) || 0;
    return `<div class="title-attr-row"><span class="title-attr-name">${label}<small>${tip}</small></span>` +
      `<button type="button" class="title-step" data-taction="attrMinus" data-stat="${key}" aria-label="${label}减一点"${val <= 0 ? ' disabled' : ''}>−</button>` +
      `<span class="title-attr-val">${val}</span>` +
      `<button type="button" class="title-step" data-taction="attrPlus" data-stat="${key}" aria-label="${label}加一点"${remain <= 0 ? ' disabled' : ''}>+</button></div>`;
  }).join('');
  const villages = STARTER_VILLAGES.map(v =>
    `<button type="button" class="title-village-btn${Number(d.village) === v.id ? ' on' : ''}" data-taction="village" data-value="${v.id}" aria-pressed="${Number(d.village) === v.id}"><b>${v.name}</b><small>${v.island}</small></button>`).join('');
  const err = TITLE_ERROR ? `<div class="title-error" role="alert">${ui2Esc(TITLE_ERROR)}</div>` : '<div class="title-error" role="alert"></div>';
  const nameEsc = ui2Esc(d.name).replace(/"/g, '&quot;');
  return `<section class="title-sheet title-subpage title-create">` +
    `<div class="title-panel-head"><button type="button" class="title-back" data-taction="home">← 主菜单</button><div><div class="title-panel-kicker">CREATE CHARACTER</div><h2>新建人物</h2></div></div>` +
    `<p class="title-panel-lead">从 48 种原版人物形象（男、女角色各6种造型×4种配色）中挑选，填好名字，再选择元素、四维属性与出生村庄。创建后会保存到本机，并自动带入这个角色。</p>` +
    `<div class="title-create-grid">` +
      `<div>` +
        `<div class="title-create-block"><h3>人物形象 <small>原版12种造型 × 4种配色 · 男、女各24种</small></h3><div class="title-look-tabs">${lookTabs}</div><div class="title-look-groups">${looks}</div></div>` +
        `<div class="title-create-block" style="margin-top:10px"><h3>人物名字</h3><input id="newCharName" type="text" maxlength="16" value="${nameEsc}" placeholder="请输入名字" autocomplete="off" spellcheck="false" aria-label="人物名字"><p class="title-field-note">最多 16 个字，名字会显示在人物面板和存档卡上。</p></div>` +
        `<div class="title-create-block" style="margin-top:10px"><h3>元素 <small>共 ${NEW_CHAR_ELEMENT_POINTS} 点 · 地克水 · 水克火 · 火克风 · 风克地</small></h3>` +
        `<div class="title-points"><span>元素点数 已分配 <b>${elemTotal}</b> / ${NEW_CHAR_ELEMENT_POINTS} · 剩余 <b>${elemRemain}</b></span><button type="button" class="title-action" style="padding:3px 8px;font-size:10px" data-taction="elemsClear">清空重分</button></div>` +
        `<div class="title-elem-grid">${elements}</div>` +
        `<p class="title-field-note">一共 10 点，和宠物元素一样分配。<b>地元素与火元素冲突</b>、<b>水元素与风元素冲突</b>，冲突的两项不能同时分配；可全投一个属性，或分给相邻两项（如水3火7）。</p></div>` +
      `</div>` +
      `<div>` +
        `<div class="title-create-block"><h3>四维属性 <small>共 ${NEW_CHAR_POINTS} 点 · 也就是原版的思维属性</small></h3>` +
          `<div class="title-points"><span>已分配 <b>${total}</b> / ${NEW_CHAR_POINTS} · 剩余 <b>${remain}</b></span><button type="button" class="title-action" style="padding:3px 8px;font-size:10px" data-taction="attrsEven">均衡 5 / 5 / 5 / 5</button></div>` +
          `${attrRows}` +
          `<p class="title-field-note">体力 → 耐久力，腕力 → 攻击力，耐力 → 防御力，速度 → 敏捷力。</p>` +
        `</div>` +
        `<div class="title-create-block" style="margin-top:10px"><h3>出生村庄 <small>决定你醒来的第一张地图</small></h3><div class="title-village-grid">${villages}</div></div>` +
      `</div>` +
    `</div>` +
    `${err}` +
    `<div class="title-create-foot"><button type="button" class="title-action" data-taction="home">取消</button><span class="title-grow"></span><button type="button" class="title-action primary" data-taction="create"${TITLE_BUSY ? ' disabled' : ''}>${TITLE_BUSY ? '正在创建…' : '创建并进入游戏'}</button></div>` +
  `</section>`;
}
function titleExitHtml() {
  return `<section class="title-sheet title-exit"><div class="title-panel-kicker">LEAVE THE ISLAND</div><h2>你已离开游戏</h2>` +
    `<p>如果游戏页面没有自动关闭，可以直接关闭这个标签页。<br>你的人物存档仍保留在本机浏览器中，下一次还可以从这里读取。</p>` +
    `<button type="button" class="title-action primary" data-taction="home">返回开始界面</button></section>`;
}
function bindTitleControls() {
  const pane = document.getElementById('titlePane');
  if (!pane) return;
  pane.querySelectorAll('[data-taction]').forEach(btn => btn.addEventListener('click', onTitleAction));
  const inp = document.getElementById('newCharName');
  if (inp) {
    inp.addEventListener('input', () => { if (NEW_CHAR) NEW_CHAR.name = inp.value; });
    inp.addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); submitNewCharacter(); } });
  }
}
function onTitleAction(ev) {
  const btn = ev.currentTarget;
  const act = btn.getAttribute('data-taction');
  if (!act) return;
  if (act === 'new') { resetNewCharDraft(); showTitleScreen('create'); return; }
  if (act === 'select') { TITLE_ERROR = ''; showTitleScreen('select'); return; }
  if (act === 'home') { TITLE_ERROR = ''; showTitleScreen('home'); return; }
  if (act === 'exit') { leaveGameFromTitle(); return; }
  if (act === 'play') { startExistingCharacter(btn.getAttribute('data-charid')); return; }
  if (!NEW_CHAR) resetNewCharDraft();
  if (act === 'lookTab') {
    const tab = btn.getAttribute('data-value');
    NEW_CHAR.lookTab = ['all', 'male', 'female'].indexOf(tab) >= 0 ? tab : 'all';
    TITLE_ERROR = ''; renderTitle('create'); return;
  }
  if (act === 'look') { NEW_CHAR.appearance = Number(btn.getAttribute('data-value')); TITLE_ERROR = ''; renderTitle('create'); return; }
  if (act === 'elemPlus' || act === 'elemMinus') {
    const key = btn.getAttribute('data-element');
    if (ELEMENT_BAR_DEFS.some(def => def[0] === key)) {
      const vals = elementProfileValues(NEW_CHAR.elements);
      const cur = Number(vals[key]) || 0;
      if (act === 'elemPlus' && newCharElementCanAdd(key, vals)) vals[key] = cur + 1;
      else if (act === 'elemMinus' && cur > 0) vals[key] = cur - 1;
      NEW_CHAR.elements = vals;
    }
    TITLE_ERROR = ''; renderTitle('create'); return;
  }
  if (act === 'elemsClear') { NEW_CHAR.elements = { earth: 0, water: 0, fire: 0, wind: 0 }; TITLE_ERROR = ''; renderTitle('create'); return; }
  if (act === 'village') { NEW_CHAR.village = Number(btn.getAttribute('data-value')); TITLE_ERROR = ''; renderTitle('create'); return; }
  if (act === 'attrPlus' || act === 'attrMinus') {
    const stat = btn.getAttribute('data-stat');
    const cur = Number(NEW_CHAR.attrs[stat]) || 0;
    const total = ['vital', 'str', 'tough', 'dex'].reduce((n, k) => n + (Number(NEW_CHAR.attrs[k]) || 0), 0);
    if (act === 'attrPlus' && total < NEW_CHAR_POINTS) NEW_CHAR.attrs[stat] = cur + 1;
    else if (act === 'attrMinus' && cur > 0) NEW_CHAR.attrs[stat] = cur - 1;
    TITLE_ERROR = ''; renderTitle('create'); return;
  }
  if (act === 'attrsEven') { NEW_CHAR.attrs = { vital: 5, str: 5, tough: 5, dex: 5 }; TITLE_ERROR = ''; renderTitle('create'); return; }
  if (act === 'create') { submitNewCharacter(); return; }
}
function renderTitle(view) {
  TITLE_VIEW = view || 'home';
  const screen = document.getElementById('titleScreen');
  if (!screen) return;
  screen.hidden = false;
  screen.dataset.view = TITLE_VIEW;
  document.body.classList.add('title-open');
  const pane = document.getElementById('titlePane');
  if (!pane) return;
  if (TITLE_VIEW === 'create') pane.innerHTML = titleCreateHtml();
  else if (TITLE_VIEW === 'select') pane.innerHTML = titleSelectHtml();
  else if (TITLE_VIEW === 'exit') pane.innerHTML = titleExitHtml();
  else pane.innerHTML = titleHomeHtml();
  bindTitleControls();
  screen.scrollTop = 0;
}
function showTitleScreen(view) {
  TITLE_BUSY = false;
  if ((view || 'home') !== 'create' && view !== 'exit') TITLE_ERROR = '';
  const loading = document.getElementById('loading');
  if (loading) loading.style.display = 'none';
  renderTitle(view || 'home');
}
function hideTitleScreen() {
  const screen = document.getElementById('titleScreen');
  if (screen) screen.hidden = true;
  document.body.classList.remove('title-open');
}
function startExistingCharacter(charId) {
  if (TITLE_BUSY) return;
  TITLE_BUSY = true;
  const roster = getCharacterRoster();
  const found = roster.characters.find(c => c.charId === charId);
  if (!found) { TITLE_BUSY = false; TITLE_ERROR = '没有找到这张人物存档。'; renderTitle('select'); return; }
  try { localStorage.setItem(__SAVE_KEY__, JSON.stringify(found)); } catch (e) {
    TITLE_BUSY = false; TITLE_ERROR = '浏览器存储不可用，无法读取存档。'; renderTitle('select'); return;
  }
  roster.activeId = found.charId;
  writeRosterRaw(roster);
  const saved = loadSave();
  if (!saved) { TITLE_BUSY = false; TITLE_ERROR = '读取存档失败，请确认档案没有被损坏。'; renderTitle('select'); return; }
  TITLE_BUSY = false;
  hideTitleScreen();
  startGameWorld(saved, { fresh: false });
}
function validateNewCharacter() {
  if (!NEW_CHAR) return '请重新打开新建人物。';
  const name = String(NEW_CHAR.name || '').trim().replace(/\s+/g, ' ');
  if (!name) return '请先为人物起一个名字。';
  if ([...name].length > 16) return '名字最多 16 个字。';
  const attrs = NEW_CHAR.attrs || {};
  const total = ['vital', 'str', 'tough', 'dex'].reduce((n, k) => n + (Number(attrs[k]) || 0), 0);
  if (total !== NEW_CHAR_POINTS) return '四维属性需要正好分配 ' + NEW_CHAR_POINTS + ' 点（现在是 ' + total + ' 点）。';
  if (!PLAYER_APPEARANCES.some(a => a.base === Number(NEW_CHAR.appearance))) return '请选择人物形象。';
  const ev = elementProfileValues(NEW_CHAR.elements);
  for (const key of ['earth', 'water', 'fire', 'wind']) {
    if (!Number.isInteger(ev[key]) || ev[key] < 0 || ev[key] > 10) return '元素点数必须是 0–10 的整数。';
  }
  const elemTotal = newCharElementTotal(ev);
  if (elemTotal !== NEW_CHAR_ELEMENT_POINTS) return '元素需要正好分配 ' + NEW_CHAR_ELEMENT_POINTS + ' 点（现在是 ' + elemTotal + ' 点）。';
  if (ev.earth > 0 && ev.fire > 0) return '地元素和火元素冲突，不能同时分配。';
  if (ev.water > 0 && ev.wind > 0) return '水元素和风元素冲突，不能同时分配。';
  if (!STARTER_VILLAGES.some(v => v.id === Number(NEW_CHAR.village))) return '请选择出生村庄。';
  return '';
}
function resetPlayerForNewCharacter(d) {
  const attrs = d.attrs || {};
  const total = ['vital', 'str', 'tough', 'dex'].reduce((n, k) => n + (Number(attrs[k]) || 0), 0);
  const elements = elementProfileValues(d.elements);
  const pet = makePet('巴朵兰恩', 100373, 1, 106);
  for (const k of Object.keys(P)) delete P[k];
  Object.assign(P, {
    charId: newCharacterId(), createdAt: Date.now(), name: d.name, appearance: Number(d.appearance), village: Number(d.village),
    elements: elements, level: 1, exp: 0, next: 10, hp: 1, maxhp: 1, mp: 100, maxmp: 100,
    attack: 1, defence: 0, agility: 0, gold: __STARTING_GOLD__, potions: 3,
    inventory: [{ id: 0, count: 1 }, { id: 2080, count: 3 }],
    vital: Number(attrs.vital) || 0, str: Number(attrs.str) || 0, tough: Number(attrs.tough) || 0, dex: Number(attrs.dex) || 0,
    points: NEW_CHAR_POINTS - total,
    equip: { head: null, body: null, arm: Object.assign({}, STARTER_ARM), decoration1: null, decoration2: null },
    pets: [pet]
  });
  recalcPlayerStats({ fullHeal: true });
  P.hp = P.maxhp; P.mp = P.maxmp;
  S.ready = false; S.player = null; S.mapId = 0; S.map = null; S.layers = null; S.anims = {}; S.dir = 0; S.mapName = ''; S.occluderFade = new Map();
}
async function submitNewCharacter() {
  if (TITLE_BUSY || !NEW_CHAR) return;
  const inp = document.getElementById('newCharName');
  if (inp) NEW_CHAR.name = inp.value;
  NEW_CHAR.name = String(NEW_CHAR.name || '').trim().replace(/\s+/g, ' ');
  const error = validateNewCharacter();
  if (error) { TITLE_ERROR = error; renderTitle('create'); return; }
  TITLE_ERROR = '';
  TITLE_BUSY = true;
  const btn = document.querySelector('[data-taction="create"]');
  if (btn) { btn.disabled = true; btn.textContent = '正在创建…'; }
  try {
    const d = NEW_CHAR;
    const spawn = await getJSON('/api/play/townspawn/' + Number(d.village));
    if (!spawn || !spawn.map) throw new Error('出生村庄不可用');
    resetPlayerForNewCharacter(d);
    TITLE_BUSY = false;
    hideTitleScreen();
    startGameWorld(null, { fresh: true, spawn: { map: Number(spawn.map), e: Number(spawn.e), s: Number(spawn.s) } });
  } catch (e) {
    TITLE_BUSY = false;
    TITLE_ERROR = '创建失败：' + ((e && e.message) || '请稍后重试');
    renderTitle('create');
  }
}
function leaveGameFromTitle() {
  try { if (typeof window.close === 'function') window.close(); } catch (e) {}
  setTimeout(() => {
    const screen = document.getElementById('titleScreen');
    if (screen && !screen.hidden) renderTitle('exit');
  }, 80);
}
function startGameWorld(saved, opts) {
  opts = opts || {};
  TITLE_BUSY = false;
  if (!P.inventory || !P.inventory.length) P.inventory = [{ id: 0, count: 1 }, { id: 2080, count: 3 }];
  const startMap = saved ? saved.map : (opts.spawn ? opts.spawn.map : __START_MAP_ID__);
  const startSpawn = saved ? { e: saved.e, s: saved.s } : (opts.spawn ? { e: opts.spawn.e, s: opts.spawn.s } : undefined);
  loadMap(startMap, startSpawn)
    .then(() => {
      if (opts.fresh) saveGame(true);
      const bootHud = document.getElementById('hudState');
      if (bootHud) {
        bootHud.textContent = opts.fresh
          ? ('新人物已创建 · ' + (P.name || '') + ' · 自动保存中…')
          : saved ? ('已读取本机存档 · Lv' + P.level + ' · ' + (P.gold || 0) + ' G') : '已创建新存档，自动保存中…';
        setTimeout(updateHudState, 2400);
      }
      refreshEquippedItemMeta();
      // First start (or an old-save migration): all primary points are still unspent.
      if (!/[?&](?:battle=1|testbattle=|noauto=1)/.test(location.search) &&
          (P.points || 0) > 0 &&
          ((P.vital || 0) + (P.str || 0) + (P.tough || 0) + (P.dex || 0)) === 0) {
        setTimeout(() => openMenu('char'), 700);
      }
      // dev shortcut: /play?battle=1 jumps straight into an encounter
      if (/[?&]battle=1/.test(location.search)) setTimeout(() => beginEncounter(), 700);
      const tb = /[?&]testbattle=([0-9]+(?:,[0-9]+)*)/.exec(location.search);
      if (tb) setTimeout(() => beginTestBattle(tb[1]), 900);
    })
    .catch(() => loadMap(__START_MAP_ID__).catch(e => fail('启动失败：' + e.message)));
}
resize();
requestAnimationFrame(tick);
syncAutoBattleUI();
const AUTO_START = /[?&](?:autostart=1|noauto=1|battle=1|testbattle=)/.test(location.search || '');
if (AUTO_START) {
  const saved = loadSave();
  startGameWorld(saved, { fresh: false });
} else {
  showTitleScreen('home');
}
</script>
</body>
</html>
"""



def _game_blob_json(name: str, content_db=None) -> str:
    """Embed only the game-content payload built from the selected SQLite catalog."""
    with GameContent(content_db or config.GAME_CONTENT_DB) as db:
        data = db.blob(name)
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/")


DEFAULT_WORLD_PROFILE = {
    "start_map": 1000,
    "starter_villages": [
        {"id": 1000, "name": "萨姆吉尔村", "island": "萨伊那斯"},
        {"id": 2000, "name": "玛丽娜丝渔村", "island": "萨伊那斯"},
        {"id": 3000, "name": "加加村", "island": "加鲁卡"},
        {"id": 4000, "name": "卡鲁它那村", "island": "加鲁卡"},
    ],
    "title_bg_url": "/api/play/minimap/1000.png?size=1600&fit=1",
    "title_kicker": "萨姆吉尔的风 · 单机冒险",
    "char_subline": "萨姆吉尔 · 石器猎人",
    "defeat_message": "你倒下了…被送回萨姆吉尔",
    "save_key": "sa_save",
    "roster_key": "sa_roster",
    "starting_gold": 0,
}


def _script_json(value) -> str:
    """JSON safe to place inside a classic <script> block."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def render_play_html(profile=None, content_db=None) -> str:
    """Render the shared engine page for a world and content database.

    The default profile reproduces the existing database demo.  The light
    world passes its own start map, starter villages, title copy and storage
    keys while reusing the same UI, battle and save implementation.
    """
    values = dict(DEFAULT_WORLD_PROFILE)
    if profile:
        unknown = set(profile) - set(values)
        if unknown:
            raise ValueError(f"unknown play page profile keys: {sorted(unknown)}")
        values.update(profile)
    start_map = int(values["start_map"])
    starting_gold = int(values["starting_gold"])
    if starting_gold < 0:
        raise ValueError("starting_gold must be >= 0")
    villages = values["starter_villages"]
    if not isinstance(villages, list) or not villages:
        raise ValueError("starter_villages must be a non-empty list")
    if not any(int(v.get("id", -1)) == start_map for v in villages):
        raise ValueError("start_map must be one of starter_villages")
    rendered = PLAY_TEMPLATE
    rendered = rendered.replace("__FAMILY_LIB__", _game_blob_json("family_library", content_db))
    rendered = rendered.replace("__CRAFT_RECIPES__", _game_blob_json("recipes", content_db))
    rendered = rendered.replace("__MATERIAL_CATALOG__", _game_blob_json("materials", content_db))
    rendered = rendered.replace("__MONSTER_DROPS__", _game_blob_json("monster_drops", content_db))
    rendered = rendered.replace("__TITLE_BG_URL__", _script_json(str(values["title_bg_url"])))
    rendered = rendered.replace("__TITLE_KICKER__", html.escape(str(values["title_kicker"])))
    rendered = rendered.replace("__CHAR_SUBLINE__", html.escape(str(values["char_subline"])))
    rendered = rendered.replace("__STARTER_VILLAGES__", _script_json(villages))
    rendered = rendered.replace("__START_MAP_ID__", str(start_map))
    rendered = rendered.replace("__DEFEAT_MESSAGE__", _script_json(str(values["defeat_message"])))
    rendered = rendered.replace("__SAVE_KEY__", _script_json(str(values["save_key"])))
    rendered = rendered.replace("__ROSTER_KEY__", _script_json(str(values["roster_key"])))
    rendered = rendered.replace("__STARTING_GOLD__", str(starting_gold))
    leftovers = [token for token in (
        "__FAMILY_LIB__", "__CRAFT_RECIPES__", "__MATERIAL_CATALOG__",
        "__MONSTER_DROPS__", "__TITLE_BG_URL__", "__TITLE_KICKER__",
        "__CHAR_SUBLINE__", "__STARTER_VILLAGES__", "__START_MAP_ID__",
        "__DEFEAT_MESSAGE__", "__SAVE_KEY__", "__ROSTER_KEY__",
        "__STARTING_GOLD__",
    ) if token in rendered]
    if leftovers:
        raise ValueError(f"unresolved play page tokens: {leftovers}")
    return rendered


PLAY_HTML = render_play_html()
