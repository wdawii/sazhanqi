# 游戏内容数据库驱动的遇敌与掉落（v8.95）

## 不再引入 8.0 动物

v8.91 曾把 8.0 客户端的 207 个 `101xxx` 怪物动画补进 2.5 运行时，这是错误方向，现已完整移除：

- 删除 `assets-build/sprite-extras/` 补档包和导入脚本；
- 删除 `ClientCatalog` 的虚拟 ADRN/额外精灵档案加载；
- `Monster.anim_id` 重新只接受本 2.5 客户端可渲染的 `100xxx` 动画；
- 删除按 `ENEMY_TEMPNO` 取同模板怪物的旧逻辑，不再有“大象替身”“飞龙替身”。

游戏内容数据库中有 140 只普通宠物，全部使用 2.5 基础 `100xxx` 动画。8.0 的西斯达、贝瑞里、鲁贝莱欧、呼萨瑞等 `101xxx` 变体不在游戏内容里，也不会出现在遇敌、掉落、商店或测试遭遇中。

## 数据库是游戏内容本体

数据库文件为 `assets-build/game-content.db`（SQLite），游戏运行时使用 `clean-game/content.db`。两者同版本。基础玩法内容由 `tools/build_game_content.py` 生成，地图、NPC、技能、动画、图形、城镇等运行内容和媒体登记由 `tools/import_game_runtime.py` 写入。

当前数据库内容：

| 表 | 内容 |
|---|---:|
| `families` / `monsters` | 28 族 / 140 只普通宠物 |
| `player_appearances` / `player_poses` | 48 套人物形象 / 每套 5 个武器姿态 |
| `equipment_types` / `equipment_items` | 15 种装备类型 / 652 件装备 |
| `material_categories` / `material_items` | 14 类基础素材 / 154 件素材 |
| `shop_npcs` / `shop_inventory` | 216 个商店 NPC / 库存 |
| `equipment_recipes` / `recipe_outputs` | 11 类装备合成配方，1～10 档 |
| `monster_drop_categories` | 95 只怪物的掉落素材关系 |
| `encounter_zones` / `encounter_zone_groups` / `encounter_groups` / `encounter_group_members` | 42 个区域 / 82 条区域组引用 / 48 个分组 / 59 条成员槽 |
| `items` | 1,186 件游戏物品 |
| `runtime_maps` / `runtime_npcs` / `runtime_skills` / `runtime_animations` / `runtime_graphics` / `runtime_townspawns` | 187 张地图 / 1701 个 NPC / 30 级技能 / 17000 个动画定义 / 158 个图形 / 187 个出生点 |
| `runtime_assets` | 69869 个页面与媒体文件登记 |

没有放入：原始 `itemset`/`enemybase` 全表、268 条事件/NPC 家族变体、未上架装备、未引入的料理配方和食材、原始配方/材料总表。这里的含义是**游戏只有这份数据库的内容**，不是“完整游戏外面再套一层过滤”。

## 遇敌生成链路

遇敌、掉落和商店都只读取游戏内容数据库，不读取原始数据表：

1. **区域**：`encounter_zones` 中同一 `map_id`、包含角色坐标且 `zorder>0` 的记录里取最高 `zorder`。
2. **分组**：只取 `encounter_zone_groups` 中的分组；物品门槛必须由数据库中的物品满足。
3. **组内成员**：只从 `encounter_group_members JOIN monsters` 取，权重、`level_min/level_max`、`create_max` 都是数据库字段。
4. **只数/等级/属性**：按这些数据库行执行权重、模板数量上限、大怪最多 5 只、等级段规则；属性由数据库里的家族数值和 `MonsterRow` 计算。

当前可用样例：`map100(250,160)`=zone49，`map100(706,488)`=zone21，`map100(565,482)`=zone24，`map400(50,50)`=zone383，`map10003(25,25)`=zone75；`map1000` 是村庄，没有野生遇敌区域。

### 萨姆吉尔村外恢复（v8.95）

8.0 服务端表把萨姆吉尔村外的原始 2.5 分组替换成了 `119/120/122/123` 等 8.0 动物。按“只保留 140 只可渲染的 2.5 宠物”过滤后，这些分组全部消失，导致村口 `map100(706,488)`、庄园 `(606,561)` 和村西 `(565,482)` 一带不遇敌。

现在由 `tools/build_game_content.py` 补回 `opensa-web` 2.5 遇敌资料的 9 个区域和 7 个分组：

- zone 21/22（村口/庄园东南）：昆伊、凯比特 Lv1–3；
- zone 23（庄园南部）：昆伊、凯比特 Lv2–5；
- zone 24（村西）：龟之盾、绿龟 Lv1–4 + 昆伊、凯比特 Lv2–5，组权重 36:24；
- zone 25/26（村西/西北）：龟之盾、绿龟 Lv4–6；
- zone 27（村西北）：龟之盾、绿龟 Lv4–6 + 昆伊、凯比特 Lv3–5；
- zone 40（村北）：布比、布伊 Lv9–12；
- zone 65（庄园附近）：昆伊、凯比特 Lv2–3。

区域矩形、优先级和遇敌率沿用原始表，物种和等级段来自 `research/opensa-web/game/src/data/encounter.json` 的 2.5 遇敌点。8.0 的西斯达、贝瑞里等仍然不在游戏内容里，也不会以“替身”方式出现。

`BrowserApp._play_wild_zone`、`_map_has_wild_encounter` 和干净运行时的 `/api/play/encounter/...` 都只查询数据库；世界图鉴的 `wild` 列表来自 `map_wild_species`/实际分组。

## 掉落与商店

- 客户端页面内嵌的 `MONSTER_DROPS` 由数据库 `monster_drop_categories` 生成（95 只怪物，349 条关系）；只允许 14 类素材中的类别名。
- 素材等级按怪物等级计算（`clamp(ceil(level/10), 1, 11)`），素材物品只从数据库的 14 类 / 154 件中选择。
- 没有烹饪/料理配方表或食材表；当前只有数据库中的 11 类装备合成配方。
- `play_items`、`play_weapon_shop`、`_shop_items`、`play_item_png` 都按 `items` 表查询；不在表中的物品 ID 不返回元数据或图标。
- `play_monsters`/`play_monster` 也只返回数据库中的 140 只怪物，`play_test_encounter` 的 ID 必须存在于数据库。

## 数据库版运行目录

`clean-game/` 是游戏本体：

```text
clean-game/
├─ content.db            游戏内容 SQLite（唯一内容源）
├─ game_content.py       只读数据库访问/遇敌生成模块（仅标准库）
├─ server.py             数据库驱动 HTTP 运行时
├─ web/                  页面代码与已登记媒体；没有内容 JSON
├─ start.ps1 / start.sh
└─ README.md
```

`clean-game/web/api/play` 中已经没有 `map`、`npc`、`skills`、`anim`、`graphic`、`items`、`world`、`weapon-shop` 等静态内容目录/文件。页面没有静态改写 shim；`server.py` 从 `content.db` 提供这些接口，并且只允许访问 `runtime_assets` 中登记的页面/媒体路径。

启动：

```bash
python clean-game/server.py --port 8790
# http://127.0.0.1:8790/play/
```

## 验证

- `tools/tests/test_game_content.py`：数据库表/记录数、运行内容表、内外键、人物、装备、掉落、素材、配方、图鉴全部来自数据库。
- `tools/tests/test_clean_runtime.py`：媒体清单与数据库登记完全一致；静态内容目录已删除；数据库提供地图/NPC/技能/动画/商店/物品接口；页面无静态改写。
- `tools/tests/test_wild_encounters_original.py`：8.0 怪不在游戏内容；萨姆吉尔村外的昆伊/凯比特、龟之盾/绿龟和布比/布伊等级段与分组权重；zone49/75/383 的组权重、等级段、只数、多变体和掉落/商店数据库边界。
- `tools/tests/play_smoke.mjs`：完整地图载入、传送、战斗、捕捉、逃跑、商店、公交、存档与真实棋盘；随机遇敌只返回数据库怪物。
