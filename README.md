# 石器时代 2.5 · 单机版

用原客户端的美术资源 + 社区服务端的数据表，重做一个 Windows / macOS 可玩的单机版。
画面保持原版 256 色索引色 + 调色板，UI 现代化；不重绘、不 AI 超分。

## GitHub 仓库 / 多机协作

本目录已初始化为 Git 仓库（`main` 分支）。首个提交包含 `tools/`、`docs/`、`assets-build/`、根目录启动脚本，共 853 个文件（约 19 MB）。

以下目录/文件按 `.gitignore` **不入库**：

- `stoneage2.5/` — 原版 2.5 客户端数据（约 1.29 GB，版权归权利人）
- `research/` — 参考仓库、`sa25-server` 数据表、研究素材与截图
- `dist/`、`rea-main.zip`、`_probe/`、`.tools/`、`.ark_key.txt`

在新机器克隆后：把旧的 `stoneage2.5/` 和 `research/sa25-server/` 放到相同位置，或设置环境变量 `SA_CLIENT_ROOT`、`SA_SERVER_DATA` 指向它们（见 `tools/assetforge/config.py`）。`.ark_key.txt` 是本地 Seedream 密钥；`research/opensa-web` 等参考项目请从原机器单独复制或在原仓库克隆。不要提交 `.ark_key.txt`。

## 目录

| 路径 | 内容 |
|---|---|
| `stoneage2.5/` | 原始客户端资源包（只读）：图片、动画、地图、音乐 |
| `research/sa25-server/` | 社区服务端源码与数据表（只读，本地研究用） |
| `tools/assetforge/` | 资产与数据管线 + 本地资产浏览器 |
| `docs/` | 方案与审计报告 |
| `docs/石器时代2.5-单机版开发方案.md` | 总体方案（v2.1） |
| `assets-build/` | 管线产物：`audit.json`、`P0-audit.md`、`content.json` |
| `index.html` | 早期的原创 Canvas 演示，仅作交互参考（未使用原版素材） |

## 快速开始

```bash
cd tools
python -m assetforge stats     # 清点资产
python -m assetforge serve     # 打开 http://127.0.0.1:8777/ 浏览 28.5 万张图/地图/怪物
```

详见 [assetforge README](tools/assetforge/README.md)。

## 一键启动（Windows）

- 双击 `启动Demo.bat`，或运行 `pwsh -File .\start-demo.ps1`
- 会自动启动本地服务并打开 http://127.0.0.1:8777/play
- 需要本机有 Python 3.10+（脚本会优先使用当前环境的 Python）

## 便携打包（Windows）

```bash
python tools/package_windows.py
```

生成 `dist/StoneAge25-Demo/`：

- `app/assetforge`：游戏代码副本
- `assets/stoneage2.5`、`assets/server-data`：指向本机原始资源的 junction（不复制 1GB 素材）
- `启动Demo.bat` / `run.ps1`：双击即启动服务并打开浏览器
- 已验证：从便携目录启动的独立服务可以正常返回 `/play`、地图 JSON 与图片资源

## 浏览器静态构建

```bash
# 先启动一次 API 服务（导出时从本地服务抓取切片）
cd tools && python -m assetforge serve --port 8777

# 另一个终端：导出静态站（默认 8 张 Demo 地图及其图块/动画/音频/商店）
python tools/export_static.py --base http://127.0.0.1:8777 --out dist/web

# 用任意静态服务器打开（自带 URL 重写）
python tools/serve_static.py --root dist/web --port 8790
# → http://127.0.0.1:8790/play/
```

静态版通过 `tools/serve_static.py` 把动态接口改写为预导出文件：
战斗地面 → 每图 `default.png`、遇敌 → 每图默认遭遇、道具/技能/小地图 → 预生成 JSON/PNG。
当前切片：8 张 Demo 地图，约 3900 个文件 / 32 MB。

**已验证**：对静态站运行完整冒烟测试（进世界、移动、战斗、NPC 对话、存档、商店购买）全部通过。

### 浏览器便携包

```bash
python tools/package_web.py
# → dist/StoneAge25-Web/（site + serve_static.py + 启动Demo.bat）
# → dist/StoneAge25-Web.zip（约 26 MB）
```

解压后双击 `启动Demo.bat` 即可在浏览器游玩；已在解压目录上跑通完整冒烟测试。

## 当前 Demo 功能（v8.44）

- 世界：萨姆吉尔/大岛等 703 张 2.5 地图，WASD + 点击寻路，传送点、NPC、碰撞与遮挡
- 战斗（v8.44 战棋最小内核）：按区域遇敌进入 13×13 等距棋盘，按速度排序、逐单位 1 移动 + 1 行动；当前行动为相邻普攻 / 防御（受伤 ×0.70）/ 待机。可活动棋盘内显示网格（无坐标），所有单位阻挡通行，网格 1.57058×（在 1.4278 基础上再 +10%）；蓝色高亮可移动、红色可攻击，行走/攻击/受击会按站位转向八方向素材；说明见 [战棋内核说明](docs/battle/tactics-v830/README.md)；攻击与衍生属性公式见 [战斗数值设定](docs/battle-formulas.md)；人物主属性与装备见 [人物属性与装备](docs/character-system.md)，装备数据见 [装备清单](docs/equipment-catalog.html)，武器特性见 [武器类型特性](docs/weapon-effects.md)，合成武器档位见 [合成武器模板](docs/weapon-templates.md)，测试商店与地图武器商人见 [武器商店](docs/weapon-shop.md)。技能、道具、捕捉、远程、地形等后续迁移
- 光影（v8.44）：系统菜单「光影：开 / 关」切换 WebGL 屏幕后处理（bloom、轻量调色、暗角、按本地时间变化的昼夜色温曲线），不改任何素材；详见 [ENB 风格屏幕后处理](docs/ENB-postfx-v833.md)
- 成长：经验、金币、升级；**参战单位（玩家+宠物）共享经验**，宠物独立升级；战斗结束自动回满 HP/MP
- UI：暗黑风常驻 HUD、角色/道具/宠物面板（E）、小地图（局部）+ 大地图（点击小地图）、缩放（滚轮/±）
- 音频：城镇/野外/战斗 BGM + 攻击/命中音效，顶栏 ♪ 静音开关
- 商店：买入直接进背包（可堆叠），道具可**卖出（半价）**；武器可**装备替换**并按攻击力调整人物攻击
- 氛围：按本地时间叠加昼夜色调（夜晚偏蓝、黄昏偏橙）
- 存档：localStorage 自动/手动保存

## 当前进度

- **P0 已完成（2026-11-01）**：客户端格式解码、服务端表导入、地图/动画/怪物渲染、资产浏览器、全量审计。
  - 285,290 张图全部解码成功（0 失败），动画帧越界 0。
  - 打开浏览器：`cd tools && python -m assetforge serve` → http://127.0.0.1:8777/
  - 报告：[assets-build/P0-audit.md](assets-build/P0-audit.md)
- **P1 可行走世界（完成）**：http://127.0.0.1:8777/play
  - 地图 1000 萨姆吉尔可走，WASD / 点击寻路，8 方向移动，DAT 标志 + 物件占地碰撞；
  - 32 个传送点，走到即切图；原版动画、NPC 站位、相机跟随、视口懒加载；
  - 只加载与 2.5 资源匹配的 **703 张地图**：地图目录里的 8.0 地图（60000+、部分 8000+）会把 tile id 落到 2.5 的编号/UI 图上，已识别并排除；
  - 地图投影按格式文档修正为 `x=(e+s), y=(s-e)`，深度按 `s-e` 排序；出生点改为村口传送点。
- **P2 战斗闭环（完成，演示版）**：点「去大岛」→「模拟遇敌」
  - 按 `encount.txt` 区域遇敌，怪物来自 `enemybase.txt`；玩家 + 宠物对 1–3 只怪；
  - 攻击/技能/道具/防御/捕捉/逃跑、伤害浮动、HP 条、经验金币、升级、战败回城。
- **持续迭代中**：音频、技能选择、商店购买进背包、小地图/大地图已完成；
  下一步：浏览器静态构建 + Windows 便携打包、更多城镇/任务、昼夜色调、宠物技能。

![可玩世界](docs/assets/p1-world.png)

![战斗界面](docs/assets/p2-battle.png)

## 声明

非官方同人项目，仅供学习与个人怀旧使用，不商用。
原始游戏素材与社区服务端代码的版权归各自权利人；本项目仓库不分发原始数据。
