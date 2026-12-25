# game-runtime — 随仓库分发的可玩素材包

这个目录是 `tools/export_static.py` 的产物，**已经提交进 Git**。干净 clone 后不需要
`stoneage2.5/`、`research/` 或任何 pip 依赖，只要有 Python 3.10+ 就能运行。

```bash
# 在仓库根目录
python tools/serve_static.py            # 默认读取 game-runtime/web
# 打开 http://127.0.0.1:8790/play/
```

Windows 直接双击根目录 `启动Demo.bat`（或运行 `start-demo.ps1`），
macOS / Linux 运行 `bash start-demo.sh`。这些启动器在有本机原版数据时走完整动态版；
干净 clone 没有原始数据时自动使用本目录的便携版。

## web/ 里面有什么

| 路径 | 内容 |
|---|---|
| `web/play/index.html` | 当前完整的游戏页面（含静态 URL 改写 shim） |
| `web/api/play/map/*.json`、`layers/*.bin` | 8 张 Demo 地图的碰撞、瓦片表与传送/NPC 数据 |
| `web/api/play/world` | 便携包实际地图的世界图鉴（区域、NPC、野生宠物与等级段；动态完整版为全部 703 张） |
| `web/api/play/tile/*.png` | 地图用到的地块/物件贴图（约 2000 张） |
| `web/api/play/image/*.png` | 人物、宠物、怪物精灵帧 |
| `web/api/play/anim/.../*.json` | 人物、初始宠物和遭遇怪物的世界/战斗动作（含受伤、倒地、防御） |
| `web/api/play/uiart/*.png` | 人物/背包/宠物面板、顶部栏、快捷栏等 UI 贴图 |
| `web/api/play/hd/*.png` | 可选的 HD-2D 角色/宠物贴图覆盖 |
| `web/api/play/item/*.png`、`items/all.json` | 可获得的道具图标与元数据 |
| `web/api/play/audio/...` | 3 首 BGM + 2 个战斗音效 |
| `web/api/play/battle/...`、`encounter/...` | 战斗地面与默认遭遇 |
| `web/manifest.json` | 导出时间、地图列表、贴图数量 |

`web/api/play/test-encounter/default.json` 是给自动化/画面测试用的固定木桩战斗，普通玩家不会触发。

## 怎么更新这个目录

素材包是从实际运行的游戏里离线抓取的，必须先在**有完整原始数据的机器**上启动动态服务：

```bash
# 终端 A：启动动态服务
cd tools
python -m assetforge serve --port 8777

# 终端 B：重新导出（默认输出 game-runtime/web）
python tools/export_static.py --base http://127.0.0.1:8777 --expand 187
```

- 不写 `--expand` 时只导出 8 张经典 Demo 地图（仓库当前的便携包就是这一档，约 42 MB）。
- `--expand 187` 会沿传送点导出从这 8 张图可达的全部 187 张地图，体积和导出时间都会明显增加。
- 导出后先跑一次离线校验再提交（见根目录 README 的「验证」）。

注意：`stoneage2.5/`、`research/`、`dist/`、`_probe/`、`.tools/` 仍然只留在本机，不要提交。
本目录里的 PNG/WAV 是从原版素材预渲染的 Demo 切片，版权归原权利人，仅供学习与个人怀旧使用。
