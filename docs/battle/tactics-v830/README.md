# v8.30–v8.31 · 战棋最小内核（13×13）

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

## 还没有迁移进战棋版的内容

技能、道具、捕捉、逃跑、远程武器/射程 > 1、SP 消耗、地形、状态、队友/多宠编成、AI 难度档位、1000 场平衡模拟。

旧的 `runTurn / petTurn / enemyTurn` 旧回合制流水仍保留在 JS 中但本模式不调用；旧指令按钮在战棋战斗中隐藏。

## 验证

- `node tools/tests/play_smoke.mjs`（v8.31 最新）：
  - 速度顺序（一次实际遭遇）：`你14 → 扬奇洛斯13 → 利则诺顿11 → 巴朵兰恩10`
  - BFS 可达格：该场第一次玩家回合记录 23 格；移动后高亮清空
  - 防御后 `react = guard`，`unitPose().fr === set.guard[0]`，下个自己回合 `defending=false`
  - 格挡受击：`hp 80→76`，`react` 仍为 `guard`，`guard===true`
  - 移动瞬间 `phase==='busy' && u.walk===true`；攻击瞬间 `atkAnim.strike===true`
  - 通过点格子/按钮驱动整场战斗到胜利；角色升级、金币、存档回归通过
  - `extraAnim` 仍为宠物 `[hurt1, down9, fail13, guard1]`
- Chrome 实测：蓝格移动的中间帧（逐格行走）、无目标时「攻击」提示、防御姿态、红色目标高亮、原地攻击帧、击杀后行动条减少。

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

## 代码位置

`tools/assetforge/playpage.py` 中 `v8.31: tactical battle core` 块：

- `tacReachInfo()` / `tacPathTo()` / `tacWalkPath()` / `battleUnitAnchor()`
- `tacReachable()` / `tacCellClick()` / `tacPlayerCommand()`
- `tacticsStartRound()` / `tacticsNextTurn()` / `tacEnemyAct()`
- `drawTacticsOverlay()` / `updateTacUI()`
- `tacticsBegin()` 在 `startBattle()` 结束处调用，`endBattle()` 清理 `B.tac`

单位坐标使用动态 `ge/gs`（不是原 `OUR_PARTY_SLOTS` 的固定站位），所以移动后 `drawBattle` 会自动用新位置；初始站位仍由原来的 `battleEnemySlots()` / `OUR_PARTY_SLOTS` 给出。
