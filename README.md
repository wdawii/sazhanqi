# sazanqi

《石器时代 2.5》单机版，项目与发布物统一命名为 **sazhanqi**，当前版本 **v9.00**。

游戏唯一内容来源是 `clean-game/content.db`。地图、图层、NPC、技能、动画定义、怪物、人物、物品、装备、商店、配方、掉落与遇敌全部在 SQLite 数据库中；网页代码和媒体只是运行时外壳。运行时媒体也逐项登记在数据库的 `runtime_assets` 表中。

## 立即运行（GitHub Release 完整包）

GitHub Release 的完整游戏按 2 GiB 附件上限拆成两个普通 ZIP：

- `sazhanqi-v9.00-core.zip`：运行代码、`content.db`、音频、文档、工具和非单位图片
- `sazhanqi-v9.00-unit-frames.zip`：全部 86,107 张单位图片

下载两个 ZIP 并解压到同一个目录，进入 `sazhanqi-v9.00/` 后：

```powershell
# Windows：双击 启动sazhanqi.bat
# 或
python clean-game\server.py --port 8790
```

```bash
# macOS / Linux
bash start-sazhanqi.sh
```

浏览器打开 <http://127.0.0.1:8790/play/>。只需要 Python 3.10+，不需要安装任何 pip 包。Release 完整包已经包含全部运行时图片，**不需要再运行图片还原脚本**。

## 从 Git 仓库运行

Git 仓库保存当前版本的全部源代码、数据库、测试、当前文档，以及 `image-pack/` 中的运行时图片包。为了不让几十万张历史图片反复进入 Git 对象库，原始运行时图片目录本身被忽略；克隆后先还原图片：

```bash
git clone https://github.com/wdawii/sazhanqi.git
cd sazhanqi
python tools/extract_image_pack.py
python clean-game/server.py
```

`extract_image_pack.py` 会先核对 `image-pack/manifest.json` 中每个分卷的大小与 SHA-256，再把它们拼接成逻辑 ZIP 并还原到 `clean-game/web/api/play/`。只验证分卷、不写文件：

```bash
python tools/extract_image_pack.py --check-only
```

图片包只包含数据库 `runtime_assets` 登记且游戏实际引用的图片；图片还原目录不会重复提交。Windows 用户可以随后双击 `启动sazhanqi.bat`，macOS / Linux 用户运行 `bash start-sazhanqi.sh`。

## 当前内容

- 187 张可达运行地图、1,701 个 NPC 交互、30 级技能、22,264 个动画定义
- 91,977 个已登记的运行时资产，其中 91,783 张运行时图片
- 86,107 张单位图片：人物、宠物、NPC 与战斗单位道具使用 `xBRZ 2x → Soft Focus → alpha erosion 1px → 近黑转 #3a2c22`
- 其余运行时图片：战斗背景 187 张、地砖 3,913 张、物品 1,186 张、小地图 374 张、界面美术 16 张
- 48 种人物形象（男女各 24 种）、28 族 140 只普通宠物、11 类装备合成配方（1～10 档）
- v9.00 界面：深色木质 / 古金 Codex 风格；盾形元素徽章（地=山峰晶石、水=水滴、火=火焰、风=三叶风旋）；创建人物羊皮纸卷轴；深色战斗 HUD 与金色棋盘边框
- 战斗地貌会按玩家脚下的真实地面 tile 选择草地、沙地、雪地、岩洞、熔岩或水滨主题；地图 100 的 5 块沙地取景包含密林、绿洲、水湾、疏林与长滩

完整功能说明见 [docs/](docs/)，游戏运行时说明见 [clean-game/README.md](clean-game/README.md)。

## 仓库结构

```text
sazhanqi/
├─ start-sazhanqi.ps1 / start-sazhanqi.sh / 启动sazhanqi.bat
├─ clean-game/                         游戏本体（数据库、服务端、页面代码、非单位图片与音频）
│  ├─ content.db                       唯一内容源
│  ├─ server.py / game_content.py      仅用 Python 标准库的运行时
│  └─ web/                             页面代码与运行时图片
├─ image-pack/                         Git 中的运行时图片逻辑 ZIP 分卷 + manifest.json
├─ tools/
│  ├─ build_image_pack.py              从数据库登记与磁盘图片生成分卷包
│  ├─ extract_image_pack.py            校验并还原分卷包
│  ├─ build_release_packages.py        生成 core + unit-frames 完整运行包
│  ├─ build_game_content.py            生成基础游戏内容数据库
│  ├─ export_static.py                 开发动态服务导出运行时
│  ├─ import_game_runtime.py           将内容收进数据库
│  ├─ build_clean_game.py              组装 clean-game
│  ├─ assetforge/                      开发用资产管线与动态素材服务（8777）
│  └─ tests/                           Python 回归与 Node 冒烟
├─ docs/                               当前版本功能、数值与构建说明
├─ assets-build/                       数据库构建输入与同版本基础数据库
└─ RELEASE_NOTES-v9.00.md
```

本地开发用的原版客户端数据、服务端数据表、`.tools/` 缓存、`artifacts/`、`ark-examples/`、密钥和下载包均被 `.gitignore` 排除，不进入新仓库。

## 图片包

`image-pack/` 包含一个逻辑 ZIP 的 24 个普通二进制分卷（每卷最多 90 MiB），对应 GitHub 单文件 100 MB 的限制。分卷不是独立压缩包，不能单独解压；请使用 `tools/extract_image_pack.py`。

- `files`：91,783 张图片
- 原始图片体积：2,078.06 MiB
- 逻辑 ZIP 体积：2,194,068,407 字节
- 清单：`image-pack/manifest.json`，包含每个分卷的大小与 SHA-256
- 解压后的相对路径与运行时一致：`clean-game/web/api/play/...`

完整 Release 包已经内置这些图片；Git 克隆只需要在首次运行前还原一次。

## 验证

完整开发回归中的部分用例需要开发机上的原版 `stoneage2.5/` 或 `research/` 数据，这两个目录不在 Git 和完整运行包中。发布包/克隆环境中的游戏运行验证以 Node 冒烟为准；v9.00 已在本机通过完整开发回归 **131 项（128 通过，3 跳过）**，并在解压后的发布包中通过 **18 项运行时 Python 测试**和完整 Node 冒烟。

```powershell
python -m unittest discover -s tools\tests -p 'test_*.py'

# 冒烟需要 Node.js，并先启动测试服务
python clean-game\server.py --port 8795
$env:SA_BASE='http://127.0.0.1:8795'
node tools\tests\play_smoke.mjs
```

Python 回归覆盖内容数据库、地图、战斗棋盘、战斗障碍、角色/宠物模板、配方、商店、掉落、遇敌与单位图片；Node 冒烟覆盖标题创建人物、世界移动与寻路、战斗、宠物、商店、存档和地图 100 的 10 个野外战场变体。

## 开发构建

完整构建仍需要开发机上的原版客户端 `stoneage2.5/` 与服务端表 `research/`，这两部分不在 Git 中。PowerShell 示例：

```powershell
# 终端 A：开发用动态素材服务
cd tools
python -m assetforge serve --port 8777

# 终端 B：生成基础数据库、导出运行时、收进数据库并组装 clean-game
python tools\build_game_content.py
python tools\export_static.py --base http://127.0.0.1:8777 --expand 187
python tools\build_clean_game.py
```

生成图片包与完整发布包：

```powershell
python tools\build_image_pack.py
python tools\build_release_packages.py
```

## 声明

非官方同人项目，仅供学习与个人怀旧使用，不商用。原始游戏素材与社区服务端代码的版权归各自权利人。仓库不包含原始 `.bin` 客户端或原始服务端数据表，只包含运行游戏所需的预渲染切片与当前版本内容。
