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
