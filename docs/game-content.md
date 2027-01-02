# 游戏内容数据库（v8.93）

## 数据库就是游戏本体

`clean-game/content.db` 不是“审核哪些内容可以出现”的过滤表，而是**这款游戏本身的全部内容**。运行时的地图、图层、NPC、技能、动画帧定义、图形、城镇、怪物、人物、物品、装备、素材、商店、装备配方、掉落和遇敌只从这个 SQLite 数据库读取。

数据库外只有页面/逻辑代码和媒体文件；媒体文件也逐个登记在数据库的 `runtime_assets` 表中。`clean-game/web` 中的地图、NPC、技能、动画、图形、世界和物品内容 JSON 已全部删除，不会在数据库查询失败时回退到静态副本。

## 当前游戏内容

### 玩法内容表

| 表 | 内容 | 数量 |
|---|---|---:|
| `families` / `monsters` | 普通宠物及家族 | 28 / 140 |
| `player_appearances` / `player_poses` | 人物形象与 5 个武器姿态 | 48 / 240 |
| `equipment_types` / `equipment_items` | 装备类型与装备物品 | 15 / 652 |
| `items` | 游戏物品 | 1,186 |
| `material_categories` / `material_items` | 基础素材类别与物品 | 14 / 154 |
| `shop_npcs` / `shop_inventory` | 商店 NPC 与库存 | 216 |
| `equipment_recipes` / `recipe_outputs` | 当前装备合成配方 | 11 / 110 |
| `monster_drop_categories` | 怪物掉落素材关系 | 95 只 / 349 关系 |
| `encounter_zones` / `encounter_zone_groups` / `encounter_groups` / `encounter_group_members` | 遭遇区域、组与成员槽 | 42 / 82 / 48 / 59 |

`client_payloads` 保存由这些表生成的页面内嵌数据（图鉴、素材、装备配方、掉落），`meta` 保存计数与生成摘要。

### 运行时内容表

| 表 | 内容 | 数量 |
|---|---|---:|
| `runtime_maps` | 地图 JSON + 地面/物件/标记 layer 二进制 + 战斗主题 | 187 |
| `runtime_npcs` | 按地图、e、s 索引的 NPC 交互结果 | 1,701 |
| `runtime_skills` | 按等级索引的技能数据 | 30 |
| `runtime_animations` | 按动画、方向、动作索引的完整帧定义 | 17,000 |
| `runtime_graphics` | 静态 NPC/地图图形元数据 | 158 |
| `runtime_townspawns` | 城镇出生点 | 187 |
| `runtime_blobs` | 世界图鉴、城镇列表、武器商店 | 3 |
| `runtime_assets` | 页面代码与媒体文件的登记清单（路径、大小、SHA-256、类型） | 69,869 |

`clean-game/content.db` 与 `assets-build/game-content.db` 保持同版本。`assets-build` 文件是开发构建产物；`clean-game` 文件是游戏运行库。

## 没有什么在数据库外

- 没有静态地图 JSON、图层 bin、NPC JSON、技能 JSON、动画 JSON、图形 JSON、世界 JSON、商店 JSON、物品总表；
- `clean-game/web/play/index.html` 没有 `window.__STATIC__` 或静态 API 改写 shim；所有请求走 `server.py`；
- 没有直接读取 `stoneage2.5/`、`research/` 或原始服务端表的运行时回退；
- 媒体文件只能以 `runtime_assets` 中登记的路径访问，未登记路径返回 404；
- 原始 `itemset`/`enemybase` 全表、事件/NPC 家族变体、未上架装备和未引入的料理配方/食材不属于当前游戏内容。

当前 140 只普通宠物的动画都是 2.5 基础 `100xxx` 动画；8.0 的西斯达、贝瑞里等 `101xxx` 变体不在游戏内容里。

## 表结构检查

```powershell
python -c "import sqlite3,json; c=sqlite3.connect('clean-game/content.db'); print(json.loads(c.execute(\"select value from meta where key='runtime_counts'\").fetchone()[0]))"
```

## 修改游戏内容

数据库的内容集由 `tools/build_game_content.py`（基础玩法内容）和 `tools/import_game_runtime.py`（地图、NPC、技能、动画、图形、城镇和资产清单）构建。`tools/build_clean_game.py` 会依次把导出内容导入数据库、删除静态内容文件、登记剩余运行文件并组装 `clean-game/`。

修改内容时，应修改数据库/构建来源，重新生成 `content.db`，不要在生产运行时旁边保留一份 JSON 备用内容。`tools/assetforge` 的动态服务只作为开发/导出时的素材与原始表检查工具，不是默认游戏。
