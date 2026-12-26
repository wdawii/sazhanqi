# 战斗普通攻击完整动作（v8.60）

## 问题不是高清材质

Soft Focus / xBRZ 只改变像素内容与逻辑等大的 4x 像素密度，不会改动画帧数、原始时长、命中索引或播放器时钟。之前的“没演完”来自 `playpage.py` 的既有实现：

1. `loadBattleSet` 对 action 0 普通攻击只加载到 `第一个命中索引 + 2` 帧，后面的收招帧没有下载。
2. 战棋里不论原版动作多长，`attacker.atkAnim.total` 固定为 `opts.attackAnimMs || 560`，把动作压缩到560ms。
3. `hitEnemy` 在560ms后结算伤害，紧接着允许下一次行动，导致后段根本没机会播。

修复前实测原版数据对照：

| 单位/武器 | 原版 action0 帧数 | 原版 time_ms | 命中索引 | 旧代码加载帧数 | 旧播放时长 |
|---|---:|---:|---:|---:|---:|
| 空手 | 10 | 1000 | 5（另有7） | 7 | 560ms |
| 斧 | 10 | 1000 | 6 | 8 | 560ms |
| 棒 | 10 | 1000 | 6 | 8 | 560ms |
| 枪 | 30 | 1200 | 22 | 24 | 560ms |
| 弓 | 20 | 1000 | 15 | 17 | 560ms |
| 乌力 | 9 | 1000 | 4 | 6 | 560ms |
| 巴朵兰恩 | 17 | 2000 | 7（另有9、14） | 9 | 560ms |

## v8.60 修改

- `loadBattleSet` 的 action0 现在加载**全部原始帧**，同时记录 `attackMs = meta.time`；`hit` 仍是原版 `meta.hits[0]`。
- 新增 `basicAttackTiming(set)`：`total` 用原版时长、`frames` 用完整帧数、`hitIndex` 用原版命中索引、`hitDelay = ceil(total * hitIndex / frames)`，即命中帧出现时间。
- `hitEnemy` 对所有未指定 `quick` / `noAttackAnim` 的普通物理攻击（玩家、宠物、敌人均适用）：
  - `atkAnim = {elapsed:0,total:原版时长,strike:true,clip:'attack'}`；
  - 等待到原版命中帧时刻才结算命中/伤害/麻痹等；
  - 未命中时也等完整动作结束；
  - 命中后在收尾前计算 `remaining = total - (performance.now() - attackClockStart)`，把剩余收招帧全部播完才返回。
- 玩家斧示例：10帧/1000ms全部加载，0ms显示第一帧、600ms命中帧索引6、999ms仍是最后第10帧、1000ms结束。枪30帧/1200ms完整，宠物17帧/2000ms完整。
- 快捷路径保留：拳套三连击、回旋镖范围连打等显式传 `quick:true` 的复合动作继续紧凑播放；投掷斧继续使用上一版原版 action12 THROW（14帧/1500ms、1286ms松手、1566ms伤害到达）。
- 高清材质本身无需回滚或重新生成。

## 验证

`tools/tests/play_smoke.mjs` 在真实战斗素材上验证玩家斧系 `attackN=10 / attackMs=1000`、`basicAttackTiming={total:1000,frames:10,hitIndex:6,hitDelay:600}`，并用 `unitPose` 检查 0ms→第1帧、600ms→命中第7帧（索引6）、999ms→最后第10帧，且投掷斧 action12 的14帧、1500ms、松手/命中测试继续通过。完整动态冒烟（移动、战斗、捕捉、逃跑、道具、存档、标题人物、Soft Focus、HUD/倒地）通过。

## v8.61 节奏修正：原版16ms拍量化，与呼吸帧无关

上一版直接把 `meta.time` 当毫秒播放仍然不够原版。对照 OpenSA `battle_movie.ts` 顶部说明和 `pattern()` 实现，原版客户端是固定的 **16ms 一拍**，每帧实际停留：

```text
ticksPerFrame = max(1, floor(动作总时长_ms ÷ 帧数 ÷ 16))
每帧毫秒       = ticksPerFrame × 16
实际播放时长   = 帧数 × 每帧毫秒
命中帧开始时刻 = 命中索引 × 每帧毫秒
```

因此原版不会按精确1000/1200ms均匀走，而是向下量化到整16ms拍。v8.60 直接用原始毫秒，某些武器仍然偏慢；例如枪原版被量化为每帧32ms、总960ms，而 v8.60 播1200ms。v8.61 的 `basicAttackTiming` 和 `throwAxeAttackTiming` 都按此公式计算，`unitPose` 继续用 `t/total*帧数` 等分，刚好与每帧整拍一致。

| 单位/武器 | 原始 time_ms / 帧数 | ticks/帧 | 每帧ms | 实际总时长 | 命中时刻 |
|---|---:|---:|---:|---:|---:|
| 空手 | 1000 / 10 | 6 | 96 | 960ms | 480ms（索引5） |
| 斧 | 1000 / 10 | 6 | 96 | 960ms | 576ms（索引6） |
| 棒 | 1000 / 10 | 6 | 96 | 960ms | 576ms |
| 枪 | 1200 / 30 | 2 | 32 | 960ms | 704ms（索引22） |
| 弓 | 1000 / 20 | 3 | 48 | 960ms | 720ms（索引15） |
| 乌力 | 1000 / 9 | 6 | 96 | 864ms | 384ms（索引4） |
| 巴朵兰恩 | 2000 / 17 | 7 | 112 | 1904ms | 784ms（索引7） |
| 投掷斧 THROW | 1500 / 14 | 6 | 96 | 1344ms | 松手1152ms（索引12）+飞斧280ms=伤害1432ms |

**呼吸帧改动无关**：`IDLE_FREQUENCY_SCALE=0.7` 只在大地图/战斗的待机呼吸两处乘以相位（`S.idlePhase * ...`、`idleFrame(... phase * ...)`），攻击分支使用 `a.elapsed += S.dt`、`unitPose` 的 `strike` 和 `sleep` 墙钟，从未乘0.7。v8.61的节奏变化来自恢复原版16ms拍量化，不是再改呼吸相位。

冒烟断言同步更新为：斧 `basicAttackTiming={total:960,frameMs:96,frames:10,hitIndex:6,hitDelay:576}`；投掷斧 `total:1344,releaseDelay:1152,damageDelay:1432`，其他动作完整性和实际原版数据检查保留。

## v8.63 受击方姿势持续到攻击者收招完成

玩家反馈“我方宠物攻击动作没结束，怪物就换回普通站立帧”。根因不是宠物帧被截断（全帧加载/原版时长已生效），而是受击者 `setReact(target,'hurt',380)` 原来固定只持续380ms。宠物原版动作较长，例如巴朵兰恩17帧×112ms=1904ms、命中约784ms，此后它还要播放约1120ms的收招，而怪物380ms后就恢复idle，造成动作错位观感。

修复：

- 新增 `hurtReactionMs(normalAttack, attackClockStart, now)`：`remaining = max(0, total - (now-start))`，返回 `max(380, remaining + 80ms显示缓冲)`；非普通完整动作/投掷斧等保持原380ms。
- 在 `hitEnemy` 命中且目标存活时使用该时长，所以怪物/任何受击者的 hurt 帧会一直保持到攻击者完整动作（含收招）结束并多留80ms，再回普通站立。目标被打死仍按倒地逻辑；防御目标仍保持guard直到其下回合；目标自己轮到行动时原有 `if(u.react)u.react=null` 照常清理。
- 该修复对玩家、宠物、敌人的普通物理攻击都一致：攻击者长动作不会让受击者过早站回。冒烟中的 `hurtReactionMs({total:1904},1000,1784)` 断言结果为1200ms（剩余1120+80），并保持原有完整动作/THROW时序测试通过。

## v8.65 致命一击也等攻击动画播完才倒地

v8.63 只延长了存活目标的hurt姿势；如果伤害直接击杀，旧代码仍在命中帧立刻 `dead=true; setDown(target)`，所以攻击者后面还有收招帧但目标已经趴下。现在 `hitEnemy` 在普通完整动作（`normalAttack`）命中并击杀时：

1. 命中帧仍立即把HP归0、记日志，但不马上置dead/进入down，也不提前消失；新增运行时 `target.falling=true`，目标继续显示hurt受击帧。
2. 不触发对死者的麻痹/反击等后续；`pet`渲染条件也确保HP已0但正在等待倒地的宠物仍被绘制。
3. 等攻击者的完整 `normalAttack.total` 收招结束，再加80ms显示缓冲后，才执行 `target.dead=true; setDown(target)`，此时才真正切换为趴下帧并开始随后420ms→280ms的淡出流程。
4. 快捷/THROW路径保持原逻辑：投掷斧伤害在松手1152ms+飞行280ms=1432ms时已晚于1344ms动作结束，不需要额外延迟。

冒烟测试用真实计时击杀一次：起手后650ms（已过命中但未到结束）检查 `hp=0`、`dead=false`、`falling=true`、`downAt=false`、仍为hurt帧、还未进入down帧；等完整攻击完成并置倒后检查 `dead=true/downAt=true/poseDown=true`，总耗时≥900ms。之后恢复测试单位状态，其余全部回归继续通过。

## v8.67 用完整HD贴图回跑原战斗演出（默认）＋呼吸抖动速度恢复

全部144,584帧高清素材齐备后，用户要求用新贴图运行回原来的战斗演出逻辑试验效果。现在**默认（不带参数）恢复以前紧凑的战斗演出**，但保留后来明确要求的HUD、倒地延迟淡出、原版THROW投掷斧和全部HD贴图：

- 普通 action0 重新只加载 `hit+2` 帧（玩家斧8帧，`attackN=8`），不再用完整剪辑。
- 普通攻击 `atkAnim.total=560ms`、命中/伤害在560ms；非击杀hurt固定380ms；击杀在命中帧立即进入倒地；动作尾再等原来的230ms。
- `IDLE_FREQUENCY_SCALE` 从实验值0.7恢复为 **1.0**，大地图待机与战棋待机呼吸都回到最初速度（即取消之前的-30%减慢）。
- 投掷斧仍用原版action12 THROW及其飞斧时序；HUD只显示血条气条、Tooltip数值、倒地420ms→alpha0.28淡出等新功能保留。
- 之前的“完整原片+16ms拍量化+受击帧覆盖+延迟击杀倒地”没有删，作为对比实验保留在 **`?motion=full`**（如 `http://127.0.0.1:8777/play?motion=full`）；默认不带参数是原逻辑。
- 两种模式分别实测：默认原逻辑 smoke 读回 `attackN=8, animTotal=560, idleScale=1`，一次普通攻击+尾等待总约798ms；`?motion=full` 的完整剪辑/16ms拍/投掷斧/延迟倒地测试全部通过。两种模式均继续使用全部HD贴图，素材覆盖率不受模式影响。
