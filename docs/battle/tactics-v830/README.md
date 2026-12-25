# v8.30–v8.32 · 战棋最小内核（13×13）

> **v8.33 更新**：`USE_HD_OVERRIDES=false`，Seedream 重绘帧已停用，运行时全部回到原版 2.5 素材。下文与 01–11 截图里的“HD 覆盖/HD 姿态”只作历史记录；新光影见 [ENB-postfx-v833.md](../../ENB-postfx-v833.md)。

依据 `research/opensa-tactics-2026-12-22/.../02-战棋规则设计稿-v0.1.md` 的 MVP 第一段，并按本次选择：

- 棋盘**继续用现有 13×13**（`e,s ∈ [-6,6]`，`BATTLE_BOARD_R=6`）
- 先只做**最小战棋规则内核**，接入现有遇敌 → 战斗 → 胜利/失败

## 现在可以玩到的规则

- **行动顺序**：每轮按 `agility`（SPD）从高到低；同速我方优先，同方按队伍次序。
  - 每轮开始重新排序；界面顶部显示「当前 + 接下来」行动条。
- **每单位每轮 1 次移动 + 1 次行动**
  - 移动：四邻格（曼哈顿距离），最多 4 格；本版全部地形都是平地。
  - 不能停在任何单位格；不能穿过敌方；可以穿过友方，但不能停在其格。
  - 行动一旦执行，本回合不能再移动。
- **当前行动**：
  - **攻击**：只能打上下左右相邻 1 格的敌人（射程 1）。
  - **防御**：直到下个自己回合开始前，受伤 ×0.70；期间显示 HD 防御姿态。
  - **待机**：结束本次行动。
- 每轮结束推 `round + 1` 并重新按速度排队。
- 攻击会按现有暂停/伤害/受伤/倒地动画流程继续播放；HP 归零进入倒地（保留倒地帧到战斗结束）。
- 全敌倒 → 胜利；我方全部（主角 + 宠物）倒 → 失败。
- Esc 可退出攻击选目标阶段；按钮「攻击」此时显示为「取消」。

## 操作

1. 进入战斗后，看顶部行动条，高亮的是当前单位。
2. 蓝色菱形格 = 本回合可移动格。点任意蓝格移动；也可以不移动，直接点右上角按钮。
3. 右上角「攻击 / 防御 / 待机」。
4. 攻击时看红色菱形格（可攻击的相邻敌人），点其中一名敌人即结算；Esc 取消。
5. 行动后自动轮到下一位。

## v8.31 动作修正（对照 `prototype/battle.js`）

- **移动**：`tacReachInfo()` 保留 BFS 的 prev 指针，`tacPathTo()` 还原整条路径，`tacWalkPath()` 逐格走；每格 115ms，`unit.walk` 的 `fx/fy → tx/ty` 在 `battleUnitAnchor()` 中线性插值，并切到 `set.walk` 帧。不再一下跳过去。
- **相邻攻击**：不再用旧版 `lunge()` 的「walk 跑过去 → attack → walkBack 跑回来」演出。战术近战原地播放 `set.attack` 帧（`atkAnim = { elapsed, total:560, strike:true }`），坐标不变；伤害、受击、倒地仍走原流程。
- **防御受击**：`hitEnemy()` 发现 `target.defending` 时不再切 `hurt` 帧，而是重新挂回 `guard` 帧（对照原版参考：`guarding → pose 10`）；伤害仍 ×0.70。
- 冒烟新增断言：防护中受击后 `react==='guard'`、`unitPose().fr===set.guard[0]`；移动后 `phase==='busy'` 且 `u.walk` 存在；攻击瞬间 `atkAnim.strike===true`。

## v8.32 八方向朝向 + 资产审计

- 新增 `tacDirBetween(a,b)`：按等距屏幕坐标算 32 扇区→8 方向（0=S … 7=SE）。
- 新增 `ensureTacDir(u,dir)`：按需 `loadBattleSet(anim,dir)` 并写入 `BATTLE_SET_CACHE`，整组切到该方向的 idle/walk/attack/hurt/down/guard/fail。
- 移动：`tacWalkPath` **每一步先转向这一步的方向**再播 walk 帧；路径中途拐弯也会换向。
- 攻击：`hitEnemy` 先把攻击者转向目标，再让受害者反向 `(dir+4)%8` 面对攻击者；受伤 / 倒地 / 防御帧都取新方向的一套。`B.lastStrike` 记录方向供测试。
- 初始朝向：我方 dir3（NW），敌 dir7（SE）。

**资产审计结论：原版美术足够。**

- 665 条遭遇记录能解析到 **230 个敌方造型**；`find(anim,dir,action)` 对 action `0/1/2/3/4/9/10` × 8 方向全部存在（230/230，缺失 0）。
- 主角 `100021` 与宠物 `100373`：以上 7 个动作 × 8 方向也全部存在。
- 之前只是 loader 贪便宜只加载了 dir3（我方）/ dir7（敌方），不是缺图。
- **HD 美化层**还没铺满：`100021` 高清仅 action0/3/4 的八方向，action1/2/9/10 会回退原图；`100373` 七动作八方向都有高清，唯 `action3 dir5` 的 8 帧缺高清（回退原图）。敌方目前没有 HD。
- Smoke v8.32：方向映射 `[5,1,7,3,6,2,4,0]`；`lastStrike {"attacker":"你","target":"利则诺顿","dir":3,"targetDir":7}`；v8.31 的行走/攻击/格挡断言仍通过。

## v8.35 棋盘调整

- **所有单位都是障碍**：`tacReachInfo()` 的 BFS 现在遇到任何存活单位（无论敌我）都直接跳过；不能从队友身上穿过，也不能停在其格。初始站位下「你」的可达格从 23 降到 21，原先可穿过 G11 宠物到达的 (0,2) 已经不可达。
- **网格放大**：`BATTLE_GRID_SCALE` 从 `0.97` → `1.18`（约 +21.6% 格宽/格距），单位高亮、菱形、点击反算、方向/路径计算都共用同一个 scale。先按这个值看效果，太大/太小可直接调它。
- **只显示可活动棋盘内的网格**：`BATTLE_SHOW_GRID=true`，`drawBattleGroundGrid()` 用 13×13 棋盘边界（e,s∈[-6,6]）做 `ctx.clip()`，只在这块菱形内画格线/格纹和边框；外部完全不画。
- **不显示坐标**：不再调用 `drawBattleCellNumbers()`；左上图例也去掉坐标说明，只保留「棋盘内可活动 · 蓝色可移动 · 红色可攻击 · Esc 取消目标」。
- Smoke 新增回归：`tactics block check -> {"throughAllyLine":false,"cells":21}`，不能穿过宠物。

## v8.36 网格放大到 2.0×（v8.37 已回退）

> **v8.37：实测 2.0× 棋盘超出视口，已把 BATTLE_GRID_SCALE 改回 1.18；以下是当次实验记录。**

- BATTLE_GRID_SCALE: 1.18 → 2.0（1.25× 缩放下屏幕格子约 160×120）。目标是让相邻单位面对面时不再被前面单位的模型遮住。
- 角色 alpha mask 重采样估算（e/s 相邻、实际朝向 7/3、1.25× zoom）：
  - 朵洛将恩 / 朵洛将恩：遮挡面积从 46% → 12%
  - 巴朵兰恩 / 朵洛将恩：32% → 6%
  - 朵洛将恩 / 人龙扬奇洛斯：34% → 0%
  - 人龙 / 人龙原本就基本不遮
- 代价：13×13 棋盘现在大于视口，屏幕上下两角的钻石边缘会出屏；初始站位（含敌人前后排）仍在屏幕内。尚无镜头跟随/平移，这是“先放大看效果”的版本。
- 截图：[21-v836-grid-2x-battle.png](21-v836-grid-2x-battle.png)
- Play smoke 通过。

## v8.38 格子再放大 10%

- BATTLE_GRID_SCALE: 1.18 → **1.298**（正好是原来的 1.1 倍，屏幕格距约 +10%）
- 小步尝试：不追求相邻单位完全不遮挡，只求比 1.18 时更松一些、同时棋盘基本仍在视口内
- 单位阻挡、可移动/可攻击高亮、点击反算、朝向计算都继续共用这个 scale
- 规则与 1.18 版相同：可活动棋盘内才有网格，没有坐标，所有单位都阻挡通行
- Chrome 1.25× 缩放下实测：格子约比 1.18 大 10%，整张棋盘仍基本在视口内。截图：[22-v838-grid-11x-battle.png](22-v838-grid-11x-battle.png)

## v8.39 再放大 10%（1.298 → 1.4278）

- BATTLE_GRID_SCALE: 1.298 × 1.1 = **1.4278**，在 v8.38 基础上再 +10%
- 继续接受单位部分重叠，只求更宽松；阻挡、高亮、点击反算、朝向计算共用同一 scale
- 代价：在 1.25× 缩放下，13×13 棋盘上下顶点会出屏（约 40+ 逻辑像素）；初始站位仍可见
- play_smoke.mjs 通过；本轮独立 Chrome 测试窗口没有保持焦点，未取得新截图

## v8.40 再 +10%（1.57058）+ 雷龙/大象测试战

- BATTLE_GRID_SCALE: 1.4278 × 1.1 = **1.57058**，在 v8.39 基础上再 +10%
- 这一档在 1.25× 缩放下棋盘上下会出屏更多（约 85 逻辑像素）；仍按“先试试看”处理
- 新增 **dev-only** 固定测试战：/play?testbattle=251,261，启动后约 0.9 秒直接进入
  - 251 布洛多斯（雷龙系，anim 100351）
  - 261 玛恩摩（大象系，anim 100355）
  - 后端接口：GET /api/play/test-encounter/<ids>?lv=<level>；普通遇敌路径不变
- play_smoke.mjs 末尾增加断言：eginTestBattle('251,261') 必须进入战斗，且敌人为 布洛多斯 / 玛恩摩、anim 100351 / 100355、family 雷龙系 / 大象系
- 冒烟通过（需用 SA_BASE=http://127.0.0.1:8778 指向 v8.40 服务）

## v8.41 暴暴/暴龙系头部回拉（仅绘制偏移）

- 问题：暴暴系（暴龙，巴朵兰恩 100373 等 anim 100371–100374）头伸得比格子前沿远，邻格单位会被它盖住
- 处理：只对这四个 anim 的**绘制坐标**按朝向反向拉回一点；占位、路径、命中、锚点计算都不变
  - dir1(SW) → (+14, −10)；dir3(NW) → (+14, +10)；dir5(NE) → (−14, +10)；dir7(SE) → (−14, −10) logical px
  - 效果：朝前伸出的头从约 0.74 个格距收回到约 0.45 个格距（按 1.57 格距 / 0.847 缩放估算）
- 名字/血条仍锚在格子中心，不跟着偏移
- **正式版已生效**：drawBattle() 里无条件调用 	yrantDrawShift，不依赖 ?testbattle，普通遇敌同样回拉
- play_smoke 通过（仍含 testbattle 雷龙/大象断言）

## v8.42 覆盖顺序：站立单位在倒地单位之上

- 每个待绘单位新增 down 标记（enemy !!e.downAt、player !!P.downAt、pet !!pet.downAt）
- drawBattle() 排序从单纯 ase 改为两层：
  units.sort((a,b) => (a.down?0:1) - (b.down?0:1) || a.base - b.base)
- 结果：所有倒地单位先画（在下面），站立的存活单位后画、覆盖在倒地单位之上；同一层内仍按脚底顺序
- 只改绘制顺序，不改占位、命中或行动轮次
- play_smoke（SA_BASE=8778）通过；8778 是 v8.42

## v8.43 将画面缩放固定为 1×

- 用户当前在菜单里选到的缩放水平是 **1×**；现在把它锁死，不再提供 ZOOM_LEVELS 的其他档位
- S.zoom = S.zoomLevel = 1 为默认；旧的 localStorage.sa_zoom 值会被忽略并改写为 1
- ZOOM_LEVELS = [1]；setZoom() 强制 1，zoomStep() 无效果
- 菜单里的缩放按钮禁用，标签显示「缩放（固定） 1×」；滚轮和 +/- 热键也不会改变缩放
- 这样世界和战棋视图都用同一水平：1× 下 13×13 棋盘完整在视口内，不再因旧的 1.25×/1.5× 缩放跑出屏幕
- play_smoke（SA_BASE=8778）通过，8778 是 v8.43

## v8.44 自动战斗

- AUTO_BATTLE 默认开启：进入战斗后我方单位的回合一到就直接执行，不用手动点
- 自动队友逻辑复用既有 AI：	acAutoAllyAct → 	acEnemyAct(u, 敌方列表)
  - 选最近敌人（距离相同则优先血比例低者）
  - 优先走到与该敌人相邻的可达格；走不到就近量减少到敌方的距离
  - 进入曼哈顿距离 1 后立即普通攻击；行动结束后自动轮到下一个单位
- 战斗右上角 #tacCmd 新增「自动：开 / 关」按钮（	acAutoBtn）
  - 自动中可以在当前动作完成后关掉，下个我方回合恢复手动操作
  - 手动回合里打开则立即从当前单位开始自动（	acAutoStartCurrent）
- 每页初始默认自动开，不写 localStorage
- 冒烟：先 AUTO_BATTLE=false 跑完旧的手动流程；再把 AUTO_BATTLE=true + 	acAutoStartCurrent()，测试战自动打完（enemyHp 22/31 → 0/0，active=false，struck=true）

## v8.49 游戏外自动战斗开关 + 持久化

- 系统菜单（游戏外）新增「自动战斗：开 / 关」按钮 `autoSysBtn`，与战斗内右上角 `tacAutoBtn` 共用同一个 `AUTO_BATTLE`
- 点击任一按钮都会写入 `localStorage['sa_auto_battle']`（`1` 开 / `0` 关）；页面重新加载后按该值恢复，默认仍为开
- 游戏外先设关，再进入战斗就是纯手动；设开则进入战斗后我方单位自动靠近/攻击
- `syncAutoBattleUI()` 同时更新两处按钮文字；系统菜单显示「自动战斗：开/关」
- Smoke 新增：在游戏外调用 `toggleAutoBattle()` 后断言 `{"auto":false,"label":"自动战斗：关","ls":"0"}`；随后在战斗内用同一开关打开，自动战斗跑完
- 8778 预览验证通过；版本显示 v8.49

## 还没有迁移进战棋版的内容

技能、道具、捕捉、逃跑、远程武器/射程 > 1、SP 消耗、地形、状态、队友/多宠编成、AI 难度档位、1000 场平衡模拟。

旧的 `runTurn / petTurn / enemyTurn` 旧回合制流水仍保留在 JS 中但本模式不调用；旧指令按钮在战棋战斗中隐藏。

## 验证

- `node tools/tests/play_smoke.mjs`（v8.32 最新）：
  - 速度顺序（一次实际遭遇）：`你14 → 扬奇洛斯13 → 利则诺顿11 → 巴朵兰恩10`
  - BFS 可达格：该场第一次玩家回合记录 23 格；移动后高亮清空
  - 防御后 `react = guard`，`unitPose().fr === set.guard[0]`，下个自己回合 `defending=false`
  - 格挡受击：`react` 仍为 `guard`，`guard===true`
  - v8.32 方向映射：`tactics dir check [5,1,7,3,6,2,4,0]`；`lastStrike {"attacker":"你","target":"利则诺顿","dir":3,"targetDir":7}`
  - 通过点格子/按钮驱动整场战斗到胜利；角色升级、金币、存档回归通过
  - `extraAnim` 仍为宠物 `[hurt1, down9, fail13, guard1]`
- Chrome 实测：v8.31 抓到行走中的中间帧、原地攻击帧；v8.32 向东移动后主角从 NW 方向切到 NE 方向（目视对比截图 10/11）。

## 截图

- [01 移动范围](01-move-range.png)
- [02 移动后行动](02-after-move-action.png)
- [03 防御姿态](03-guard-pose.png)
- [04 红色攻击目标](04-target-highlight.png)
- [05 击杀后（行动条减少）](05-attack-knockout.png)
- [06 v8.31 行走中（插值中间帧）](06-walk-in-progress.png)
- [07 v8.31 行走完成后](07-after-walking.png)
- [08 v8.31 原地攻击帧](08-inplace-strike.png)
- [09 v8.31 原地攻击跟随帧](09-strike-followthrough.png)
- [10 v8.32 向东移动前（朝向 NW）](10-facing-before.png)
- [11 v8.32 向东移动后（朝向 NE）](11-facing-after.png)

## 代码位置

`tools/assetforge/playpage.py` 中 `v8.32: tactical battle core` 块：

- `tacReachInfo()` / `tacPathTo()` / `tacWalkPath()` / `battleUnitAnchor()`
- `tacDirBetween()` / `ensureTacDir()` / `BATTLE_SET_CACHE`
- `tacReachable()` / `tacCellClick()` / `tacPlayerCommand()`
- `tacticsStartRound()` / `tacticsNextTurn()` / `tacEnemyAct()`
- `drawTacticsOverlay()` / `updateTacUI()`
- `tacticsBegin()` 在 `startBattle()` 结束处调用，`endBattle()` 清理 `B.tac`

单位坐标使用动态 `ge/gs`（不是原 `OUR_PARTY_SLOTS` 的固定站位），所以移动后 `drawBattle` 会自动用新位置；初始站位仍由原来的 `battleEnemySlots()` / `OUR_PARTY_SLOTS` 给出。

## v8.55 固定缩放到 1.1×

- 接替 v8.43 的 1× 锁定：世界地图和战棋战斗都用同一个 **1.1×** 固定缩放（比原来放大 10%）。
- 仍不提供缩放档位（`ZOOM_LEVELS = [1.1]`）；滚轮、`+/-` 和缩放按钮不会改变水平，菜单标签显示「缩放（固定） 1.1×」。
- 战棋的 `battleGridAnchor()` 仍使用同一个 `BATTLE_GRID_SCALE = 1.57058`；在 1.1× 视图下有效格距再放大 10%，单位贴图和格距保持同一比例。战斗里仍能正常选中格子/单位。
- 旧存档/旧 `sa_zoom` 会被忽略并改写为 `1.1`。说明见 [大地图移动与地图单位表现](../../world-movement.md#固定画面缩放-11v855)。
