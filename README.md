# 石器时代 2.5 · 单机版

用原客户端的美术资源 + 社区服务端的数据表，重做一个 Windows / macOS 可玩的单机版。
画面保持原版 256 色索引色 + 调色板，UI 现代化；不重绘、不 AI 超分。

## 最快开始（另一台机器 / 干净 clone）

仓库里已经带有可玩的预渲染素材包 **`game-runtime/web/`**。它不依赖原始 1.29 GB 客户端、`research/` 数据表，也不需要安装任何 pip 包，只要有 Python 3.10+：

```bash
git clone https://github.com/wdawii/sazhanqi.git
cd sazhanqi
python tools/serve_static.py          # 默认读取 game-runtime/web
# 浏览器打开 http://127.0.0.1:8790/play/
```

- **Windows**：双击 `启动Demo.bat`（内部调用 `start-demo.ps1`）。没有本机原版数据时会自动启动便携版 `8790` 端口。
- **macOS / Linux**：`bash start-demo.sh`（没有原版数据时自动走便携版；`bash start-demo.sh --portable` 可强制走便携版）。
- 便携版包含 8 张经典 Demo 地图（萨姆吉尔、大岛、村长家、道具店、宠物店、医院、武器店、村外）和它们用到的地块、人物/宠物/怪物、UI、HD 贴图与音频；可以直接进游戏、走路、传送、战斗、对话、存档。
- 当前工作区已经在本机启动了完整动态版（`8777`）时，不必再起一个 8790；两者是同一个游戏，数据格式相同。

> 便携素材包是从原版素材预渲染/解码的 Demo 切片，不是原始 `.bin` 数据；版权归原权利人，仅供学习与个人怀旧使用。

## 本机完整动态版（703 张地图）

在有原版客户端与服务端数据表的机器上，`启动Demo.bat` / `start-demo.ps1` 会优先使用完整动态版：

- `stoneage2.5/` — 原版 2.5 客户端数据（约 1.29 GB，**本地只读、不入库**）
- `research/sa25-server/stone-age-master/gmsv/data/` — 社区服务端数据表、地图脚本（**本地研究用、不入库**）
- 启动：`pwsh -File .\start-demo.ps1` → 动态服务 `http://127.0.0.1:8777/play`，按需从原版二进制解码，覆盖全部 703 张地图
- 依赖：Python 3.10+、Pillow、numpy；可用 `SA_CLIENT_ROOT`、`SA_SERVER_DATA`、`SA_BUILD_ROOT` 指向别处的数据（见 [tools/assetforge/README.md](tools/assetforge/README.md)）
- 手动命令：`cd tools && python -m assetforge serve --port 8777`

如果强制使用仓库自带素材：`pwsh -File .\start-demo.ps1 -Portable`。

## 仓库结构

```
├─ 启动Demo.bat / start-demo.ps1 / start-demo.sh   一键启动（自动选择动态版或便携版）
├─ game-runtime/                                  ★ 已入库的可玩素材包（干净 clone 直接跑）
│  ├─ README.md                                   素材包说明 / 如何更新
│  └─ web/                                        静态游戏站（play/ + api/play/... + manifest.json）
├─ tools/
│  ├─ assetforge/                                 动态服务与资产管线（Python）
│  ├─ export_static.py                            从动态服务导出便携素材包
│  ├─ serve_static.py                             零依赖静态服务器（默认读 game-runtime/web）
│  ├─ package_web.py / package_windows.py         可选的 zip / 便携目录打包
│  └─ tests/play_smoke.mjs                        离线冒烟测试
├─ docs/                                          设计文档与验证截图（docs/assets/ui、hd 是 UI/高清贴图源）
├─ assets-build/                                  内容表、家族数值、审计报告
├─ index.html / rea-main.zip                      早期原型与本地研究材料（不参与启动）
└─ 以下仅本机存在，.gitignore 不入库：
   stoneage2.5/   research/   dist/   _probe/   .tools/   .ark_key.txt
```

便携素材包目录说明见 [game-runtime/README.md](game-runtime/README.md)。Git 中只提交代码、文档和 `game-runtime/` 内的 Demo 切片素材；原始二进制、截图实验产物、密钥都不入库。

## 验证

```powershell
# 静态便携版（不需要任何原版数据）
$srv = Start-Process python -ArgumentList 'tools\serve_static.py','--root','game-runtime\web','--port','8795' -PassThru
$env:SA_BASE = 'http://127.0.0.1:8795'
node tools\tests\play_smoke.mjs
Stop-Process -Id $srv.Id
```

冒烟测试会走：载入世界 → 走路/传送 → 进入战棋战斗（含防御动作、宠物动画）→ 战后寻路 → NPC 对话 → 存档 → 商店 → 固定木桩战斗。Python 代码可先用 `python -m py_compile` 检查。

## 更新便携素材包（需要本机原版数据）

```powershell
# 终端 A：先启动动态服务（若 8777 已被占用可换 --port 8780）
cd tools; python -m assetforge serve --port 8777

# 终端 B：重新抓取；默认输出 game-runtime/web
python tools\export_static.py --base http://127.0.0.1:8777
# 想带上沿传送点可达的全部 187 张图：加 --expand 187（体积/耗时更大）
```

导出器会把 `docs/assets/ui`、`docs/assets/hd` 复制进 `game-runtime/web/api/play/`，并写 `manifest.json`（导出时间、地图列表、贴图数量）。`game-runtime/web/play/index.html` 内嵌静态 URL 改写 shim，把动态接口映射到预导出的 JSON/PNG/WAV。

## 当前 Demo 功能

- 世界：完整动态版覆盖 703 张 2.5 地图；便携静态版含 8 张经典 Demo 地图；WASD/点击寻路、传送、NPC、碰撞与遮挡。系统菜单「旅行」打开世界图鉴：按大陆/区域列出全部地图、NPC 与传送点，地图卡直接显示当地野生宠物和原始等级段，并可一键前往；详见 [世界图鉴与野生宠物](docs/world-atlas.md)。
- 战斗（v8.48 武器特性）：13×13 等距战棋，逐单位 1 移动 + 1 行动；武器类型特性（斧、棒、枪、弓、回旋镖、投斧等）、反击率、连击、反击公式；说明见 [战棋内核](docs/battle/tactics-v830/README.md)、[战斗数值](docs/battle-formulas.md)、[武器类型特性](docs/weapon-effects.md)、[合成武器模板](docs/weapon-templates.md)、[合成防具模板](docs/armor-templates.md)、[合成饰品模板](docs/accessory-templates.md)。
- 战棋指令（v8.51）：右上角新增「捕捉 / 道具 / 逃跑」。捕捉**必须与目标上下左右相邻**，按目标残血与等级差判定2%～90%，成功保留野生个体的随机成长加入后备队伍；道具可使用药草、耐久/气力回复药、回复肉等，HP/MP满时置灰，消耗1个并耗本人行动；逃跑按敏捷差判定15%～90%，成功零奖励结束战斗、失败耗行动。说明见 [战棋捕捉·道具·逃跑](docs/battle-actions.md)。
- 大地图移动/NPC表现（v8.52）：人物大地图步行速度提升50%（`TILE_MS 240→160`），寻路与自动存档照常；NPC、看板等静态地图单位取消人为整图上下浮动的呼吸偏移，固定在脚点原图。说明见 [大地图移动与地图单位表现](docs/world-movement.md)。
- 待机呼吸帧（v8.53实验，**v8.67已恢复原始速度1.0×**）：曾把大地图与战棋的待机呼吸降到0.7倍；现按“恢复抖动速度”要求还原为1.0，行走/攻击/环境脉冲不变，NPC/看板仍静止。说明见 [大地图移动与地图单位表现](docs/world-movement.md)。
- 战斗HUD（v8.57）：单位头顶只画血条和气条（玩家有气力条；无气力系统的宠物/敌人只画血条），名字、Lv、精确HP/MP和异常状态全部移入悬停Tooltip；鼠标移到条或立绘均可触发。倒地单位只让立绘以`globalAlpha=0.42`半透明显示，血条与提示保持清晰；复活清`downAt/dead`后自动恢复不透明正常站姿。说明见 [战斗单位头顶显示与倒地表现](docs/battle-hud.md)。
- 倒地遮挡修复（v8.58）：单位帧的脚下影子是烘焙在立绘里的；撤销 v8.42 的“站立层一律后画”，改为站立层先按深度画、倒地单位最后画，避免任何站立单位的立绘/影子盖住已经倒地的单位；复活后回到正常站立层。说明见 [战斗单位头顶显示与倒地表现](docs/battle-hud.md#v858修复站立单位的烘焙影子盖住倒地单位)。
- 投掷斧原版动画（v8.59）：站走外观仍用斧系组，但出手改用原版动作12 `THROW`（默认造型14帧/1500ms、松手命中帧索引12），不再播放斧系动作0普通挥砍；松手时发射原版100504三帧飞斧特效沿弧线命中后结算伤害。动画仅用于投掷斧普通物攻，不影响法术/精灵。详见 [武器类型特性·投掷斧](docs/weapon-effects.md#投掷斧)。
- 完整战斗动作帧（v8.60）：普通物理攻击不再只加载到命中帧后2帧、不再固定压成560ms；玩家/宠物/敌人的 action0 加载全部原始帧，用 `meta.time` 的原版时长（如斧10帧/1000ms、枪30帧/1200ms、巴朵兰恩17帧/2000ms），在原版命中帧时刻才结算伤害，并等剩余收招帧播完才结束行动。显式快捷的多段连击/回旋镖仍保持紧凑。详见 [战斗普通攻击完整动作](docs/battle-animation-timing.md)。
- 原版16ms拍节奏（v8.61）：按原客户端 `floor(动作时长/帧数/16)` 拍逐帧播放，不再直接用未量化毫秒。斧10帧×96ms=960ms、枪30帧×32ms=960ms、巴朵兰恩17帧×112ms=1904ms、投掷斧14帧×96ms=1344ms（松手1152ms）。呼吸帧的0.7相位倍率只作用于待机，与攻击节奏无关。详见 [战斗普通攻击完整动作](docs/battle-animation-timing.md#v861-节奏修正原版16ms拍量化与呼吸帧无关)。
- Soft Focus 人物全造型补全（v8.62）：标题可选20种人物共100套动画（100000–100099）现已全部覆盖；补跑缺失75套的20,968个唯一帧，最终缓存96,104帧≈5.93GiB。宠物面板动画帧与角色/创建页头像改走 `unitFrameSrc`/`/api/play/unit-image`，不再绕过样式缓存；NPC/场景/道具原图路径不变。详见 [全量正式落地·v8.62补全](docs/unit-final-pipeline.md#v862-补全20种可选人物造型--面板预览)。
- Soft Focus 全人物最终补齐（v8.66）：补齐原版`anim_tbl.h`全部61组人物外观305套动画的剩余48,480个唯一帧（16进程155秒）；与275套怪物/宠物合并后 **144,584 / 144,584有效唯一帧全部有4x成品，缺失0**，缓存最终约8.55GiB。覆盖action0–12全部动作、缺失引用0，文件/抽样像素校验通过。详见 [最终全量覆盖](docs/unit-final-pipeline.md#v866-最终全量61组原版人物--275组怪物宠物)。
- 原演出逻辑回跑试验（v8.67）：全部HD帧齐备后，**默认恢复原紧凑战斗演出**（普通攻击加载hit+2帧、560ms命中/播放、hurt 380ms、击杀即倒、收尾230ms），并恢复待机呼吸原始1.0×速度。保留全部HD贴图、HUD/倒地淡出、投掷斧原版THROW。实验性完整原片+16ms拍量化+延迟受击/倒地仍保留在 `?motion=full` 可对比；两种模式分别冒烟通过。详见 [v8.67说明](docs/battle-animation-timing.md#v867-用完整hd贴图回跑原战斗演出默认呼吸抖动速度恢复)。
- 受击姿势时长修复（v8.63）：怪物被打后原来固定380ms就恢复站立，较长的宠物攻击仍在收招中；现在受击hurt持续到攻击者剩余整段动作+80ms缓冲，目标死亡/防御/自己回合清理逻辑不变。详见 [战斗动作时序](docs/battle-animation-timing.md#v863-受击方姿势持续到攻击者收招完成)。
- 长毛象公交（v8.68）：接入原版六条 `bus*.arg` 路线与票价（50/50/25/30/20/40 G），还原禁带12种快递行李、钱不够拒绝、购票扣费存档、100355行走动画沿原版路径行驶、到达安全落点及终点返程站点。详见[长毛象公交](docs/mammoth-bus.md)。
- 倒地淡出延迟（v8.69）：按最新要求将击倒后保持完全不透明的时间由420ms调到 **500ms**，随后仍用280ms淡到alpha0.28；复活/血条等逻辑不变。详见[战斗HUD](docs/battle-hud.md#v869-倒地淡出延迟调到05秒)。
- 长毛象公交朝向统一（v8.70）：返程停靠象不再机械反转180°，而是与同站原版停靠象（没有原版象则与附近原站长毛象站务员）朝向一致：玛丽那丝/卡鲁它那朝上4、柯奥两只朝左2、塔姆塔姆两只朝右6；返程上车后的行走与骑乘者也用该朝向。详见[长毛象公交](docs/mammoth-bus.md#v870-站内停靠朝向统一)。
- 长毛象公交按截图纠正朝向（v8.71）：按旁边站务员MM的视觉朝向，萨姆吉尔/玛丽那丝/加加/卡鲁它那/塔姆塔姆的公交全部朝右`dir6`（16027红发MM虽rawdir4但美术面向右），柯奥两只朝左`dir2`；去程与返程停靠、骑乘行走帧一起修正。详见[长毛象公交](docs/mammoth-bus.md#v871-按用户截图纠正以旁边站务员mm的视觉朝向为准)。
- 长毛象公交45°斜向（v8.72）：原版100355只有四个正方向帧；绘制时绕脚底把右侧象顺时针转45°成右下朝向（与红发MM一致），柯奥左侧象逆时针转45°成左下。停靠/行驶底图统一旋转，骑手同时改用斜向dir7/1，站位不漂移。详见[长毛象公交](docs/mammoth-bus.md#v872-精确到45右转左转画布旋转与斜向骑手)。
- 长毛象公交方向研究纠正（v8.73）：原版100355实际有全部8方向帧，无需旋转；原客户端美术方向是`(create原始dir+3)%8`（netproc），raw4→右下斜帧7、raw6→左下斜帧1。已撤销所有画布旋转，直接使用原版对角行走帧、每帧ox/oy与对应斜向骑手帧。详见[长毛象公交](docs/mammoth-bus.md#v873-研究原版后纠正100355本来就有八方向斜帧不需要画布旋转)。
- 长毛象公交石墩朝向与真实步行速度（v8.74）：朝向改按车旁四格石墩轴——地图100/卡鲁它那/塔姆塔姆取右下美术方向7，加加两条东向石墩取左下1；返程站按所在地石墩。速度修复路标跳跃：按路径实际格数每格 **200ms**（原版`NPC_BUS_LOOPTIME`）步行，bus139.6s、bus3 55.8s、bus4 70.8s、bus2 92.6s、bus5 68.0s、bus6 131.6s，不再72ms跨一个稀疏路标。详见[长毛象公交](docs/mammoth-bus.md#v874-朝向最终规则顺着四格石墩速度恢复原版步行节奏)。
- 长毛象行驶朝向与高清贴图（v8.75）：停靠顺石墩，开动后100355每个路标段按实际移动向量的`dirForDelta`换八方向行走帧和骑手朝向，预取全部8×6帧；停靠/行驶大象均改用已完成的Soft Focus 4x帧（unit-image，逻辑96×112），不再只有行驶时高清。详见[长毛象公交](docs/mammoth-bus.md#v875-行驶时头朝移动方向大象停靠行驶全用高清帧)。
- 全量高清贴图（v8.76）：剩余 **140,706** 张原版ADRN图像全部补成xBRZ4x Soft Focus——所有静态/动画NPC、房屋桥梁石墩招牌、地面、水面、洞窟、场景物件、物品装备图标、特效；33张界面原画也xBRZ4x。最终ADRN缓存 **285,290/285,290张≈26.42GiB**，缺失0；地砖按原逻辑尺寸安全降采样、NPC/图标/UI全走styled路径。详见[全量高清贴图](docs/world-hd-textures.md)。
- 修复高清地面网格线（v8.77）：xBRZ插值alpha+LANCZOS振铃让地砖边缘半透明，叠成网格；地砖改BOX精确降采样并恢复原版硬alpha蒙版（607种地面alpha差=0），颜色仍保留HD Soft Focus。瓦片URL升`?v=877`。详见[全量高清贴图·v8.77](docs/world-hd-textures.md#v877-修复高清地面网格线box--原版硬alpha蒙版)。
- 倒地淡出延迟（v8.64）：击倒后先保持420ms完全不透明播放趴下动作，再用280ms平滑淡到alpha0.28（比旧0.42更透明），之后保持；复活仍立即恢复不透明正常站姿。血条/提示不受透明度影响。详见 [战斗HUD](docs/battle-hud.md#v864倒地淡出延迟与更深透明度)。
- 致命一击的倒地延迟（v8.65）：普通攻击击杀目标时不再在命中帧立刻倒地，而是让目标保持受击帧，等攻击者完整动作（含收招）加80ms缓冲结束后才置dead并播放趴下动作；投掷斧/快捷路径保持原时序。详见 [战斗动作时序](docs/battle-animation-timing.md#v865-致命一击也等攻击动画播完才倒地)。
- 自动战斗：系统菜单「自动战斗：开 / 关」可在战斗外设置也可在战斗内切换，选择会保存到 localStorage；进入战斗后我方默认自动靠近敌人、相邻后攻击。
- 武器商店：出生城镇出现「武器商人」；底部「商店」按钮或 `B` 键可打开固定模板武器商店（七类各 20 档，支持类型/档位筛选和测试补给），见[武器商店](docs/weapon-shop.md)。
- 家族元素：28 族的 268 条成员记录（含事件/NPC 变体）已建立逐只宠物的地/水/火/风属性数据库，见[族内宠物元素属性数据库](docs/family-elements.md)与[原版宠物元素成长偏向](docs/family-element-bias.md)；族均值与成长见[怪物族](docs/monster-families.md)；28 族代表图与元素成员见[大族图鉴](docs/family-gallery.html)。
- 人物：原版主属性、升级加点、装备槽与[装备清单](docs/equipment-catalog.html)，见[人物属性与装备](docs/character-system.md)；换武器后人物贴图随武器类型切换（原版五套姿态：空手 100020 / 斧 100021 / 棒 100022 / 枪 100023 / 弓 100024；回旋镖沿用弓系外观，投掷斧站走用斧系外观，但普通攻击出手播放原版动作12 `THROW` 的专用投掷帧）。
- 面板（v8.50）：人物 / 宠物面板按原版配色显示地、水、火、风元素条；宠物详情新增初始三围、当前等级实际三围和反推成长（`(当前 − 初始) ÷ (Lv − 1)`），见[面板说明](docs/character-system.md#v850-面板原版元素条与宠物三围成长)。
- 光影：WebGL 屏幕后处理（bloom、调色、暗角、昼夜色温），见[ENB 风格屏幕后处理](docs/ENB-postfx-v833.md)。
- 成长/存档：经验、金币、升级、宠物共享经验；`localStorage` 自动/手动存档。启动入图即自动保存随机初始宠物，落格停步约0.9秒自动保存坐标，切图后保存；系统菜单显示本机存档时间。存档按浏览器 origin 隔离，详见 [存档与自动保存](docs/saves.md)。
- 宠物随机成长（v1）：出生/捕捉时按物种均值随机生成独立的四围成长、初始值与种子，之后读档/升级固定不重抽；捕捉保留该野生个体，旧存档锁定为原均值不跳属性。总成长在约0.82～1.18倍之间、数值保留4位小数，宠物面板仍按实际三围反推观测成长。规则、公式与示例见 [宠物随机成长 v1](docs/pet-growth.md)。
- 野生宠物：已修正原始 `encount → group` 两级遇敌表解析；164 张地图有独立区域池，共 172 种，战斗按当前地图的区域池抽取。2150 个无立绘的传送/场景触发点已用可见金环标出，140 个脚本守卫可解析目的地。
- NPC：修复每份 `.create` 只读第一个生成块的解析错误，完整载入 4953 条，其中 3909 条位于有效地图（428 张图），1759 条有立绘；旧式静态 NPC 的 `graphicname=16017` 等改按地图图片编号解析（不再误用 ADRN 数组下标落到主角帧），恢复 225 张不同原版形象。详见[世界图鉴说明](docs/world-atlas.md)。
- NPC 买卖：点击道具商人先看招呼语，再选「买东西 / 卖东西 / 离开」。194 个道具商人按各自 `buy_rate`/`sell_rate`/特殊商品费率定价，通用武器商人 140 件；任何道具商人都回收全部 `price>0` 的可卖物品（药草、肉、素材、武防、笛等），不再按商店类型或原版 `LimitItemType`/`LimitItemNo` 白名单拒收；零价任务/绑定物不可卖。背包不再绕过商人直接卖东西。详见 [NPC 买卖与出售规则](docs/npc-trade.md)。
- UI：人物/背包/宠物独立面板（E/I/P，可同时打开；毛玻璃主题与武器/家族特性提示）、武器商店（B）、小地图/大地图、NPC 对话商店、系统设定、音频开关。
- 离线研究：贴图调色板现代化、CINE-1 重打光原型，见 [palette-modernization.md](docs/palette-modernization.md)、[cinematic-look.md](docs/cinematic-look.md)；柔和/水彩/油画等风格实验见 [风格化实验](docs/style-lab.md)、[绘画媒介风格实验](docs/paint-lab.md)、[Low Poly / 颗粒感实验](docs/texture-lab.md)；脚下阴影换色实验见 [阴影换色实验](docs/shadow-lab.md)；传统放大/矢量描摹实验见 [传统放大与描摹实验](docs/upscale-lab.md)；xBRZ 描边变细实验见 [描边变细实验](docs/outline-lab.md)；xBRZ 最终处理管线和耗时见 [单位最终处理管线](docs/unit-final-pipeline.md)。

## 声明

非官方同人项目，仅供学习与个人怀旧使用，不商用。
原始游戏素材与社区服务端代码的版权归各自权利人。仓库不包含原始二进制数据，仅包含运行 Demo 所需的预渲染/解码切片（`game-runtime/web/` 与 `docs/assets/`）。
