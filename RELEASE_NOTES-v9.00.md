# sazanqi v9.00 发布说明

这是《石器时代 2.5》单机版整理后的第一个 **sazhanqi** 发布版本。项目不再使用旧项目/发布物名称，仓库历史也已重建为只描述当前可运行版本的单提交历史。

## 完整运行包

GitHub Release 单个附件上限为 2 GiB，完整游戏约 2.1 GiB，因此拆为两个普通 ZIP。**把两个压缩包解压到同一个目录**即可得到 `sazhanqi-v9.00/` 完整游戏：

| 附件 | 内容 | 大小 |
|---|---|---:|
| `sazhanqi-v9.00-core.zip` | 运行代码、`content.db`、音频、文档、测试、工具和非单位图片 | 以 Release 页面及 `SHA256SUMS` 为准 |
| `sazhanqi-v9.00-unit-frames.zip` | 全部 86,107 张单位图片 | 以 Release 页面及 `SHA256SUMS` 为准 |
| `sazhanqi-v9.00-SHA256SUMS.txt` | 两个 ZIP 的 SHA-256 | 文本 |

启动只需要 Python 3.10+：

```powershell
# Windows
cd sazhanqi-v9.00
.\启动sazhanqi.bat
# 或 python clean-game\server.py
```

```bash
# macOS / Linux
cd sazanqi-v9.00
bash start-sazhanqi.sh
```

在浏览器打开 <http://127.0.0.1:8790/play/>。完整包内已经包含图片，不需要运行图片还原脚本，也不需要安装 pip 包。

## Git 中的图片素材

新 Git 仓库保存源码、`clean-game/content.db`、当前文档、工具、测试，以及 `image-pack/` 中的运行时图片包。图片包为 24 个小于 100 MB 的普通分卷，包含数据库登记的全部 91,783 张图片，共 2,078.06 MiB；每个分卷的大小与 SHA-256 记录在 `image-pack/manifest.json`。

```bash
git clone https://github.com/wdawii/sazhanqi.git
cd sazanqi
python tools/extract_image_pack.py
python clean-game/server.py
```

## 本版内容

- 数据库是唯一内容源：187 张运行地图、1,701 个 NPC 交互、30 级技能、22,264 个动画定义、91,977 个运行时资产。
- 单位帧统一为 xBRZ 2x、Soft Focus、alpha 1px 侵蚀与近黑转深棕；共 86,107 张。
- 深色木质 / 古金 Codex 风格界面，重新整理人物、宠物、背包、商店、Tooltip、Toast、加载层和创建人物页。
- 战斗元素徽章改为 24px / 20px 盾形图标：地=山峰晶石、水=水滴、火=火焰、风=三叶风旋，不再在图标中盖汉字。
- 战斗 HUD、行动顺序、指令区、棋盘暗角与金边统一为深色风格；修复底部快捷栏选中图标。
- 战斗地貌改为按脚下真实地面 tile 分类，地图 100 的 5 块沙地取景换成沙林树影、沙海绿洲、沙岸水湾、赤沙疏林和长滩水境。
- 保留投掷斧原版动画、双宠战斗、真实地图遮挡与淡出、长毛象公交、自动存档、随机宠物成长、装备合成等玩法。

## 仓库清理

- 旧 `.git` 历史被完全移出当前仓库，`main` 由单个当前快照提交构成；远端强制推送覆盖旧历史。
- 旧原型首页、旧实验/画风/HD2D 文档与截图、旧 UI 原型 HTML、旧实验工具脚本和旧便携打包脚本不再进入新仓库。
- 当前运行、构建、测试与功能文档保留；未使用的图片不进入图片包。
- 旧内容只在本机 `.tools/git-archive-v9.00/` 留有开发备份，不上传。

## 其他

- 完整运行包不包含原版客户端 `.bin`、服务端数据表、`research/`、本机缓存或密钥。
- 非官方同人项目，仅供学习与个人怀旧使用，不商用。原始素材版权归各自权利人。
