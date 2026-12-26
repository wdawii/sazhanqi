# xBRZ 单位最终处理管线

按当前确认的方向：

1. xBRZ 4x
2. Soft Focus（正式默认；Oil 可作为 `--style oil` 选项保留）
3. alpha erosion 2px（4x 域，相当于 0.5 逻辑像素）
4. 近黑中性色（含纯黑 `0,0,0` 与原版常见的 `20,20,20` 阴影黑）替换为深棕色 `RGB(58,44,34)`（保留原 alpha）

说明：原版阴影不一定是纯黑，很多帧是 `20,20,20`；而风格滤镜之后阴影可能变成近黑的中性色。只匹配严格 `0,0,0` 时，影子基本不会变化，因此实际判定使用 `max(R,G,B) ≤ 32` 且色差 `max-min ≤ 10`。黑色眼睛、描边、阴影和黑色线稿会一起变成深棕。

## 新的人物和宠物样张

测试样本：

- 人物：玩家·弓（100024）、村民（16039）、少女（16067）
- 宠物：乌力（100250）、人龙（100288）、穿山甲（100392）

![人物](assets/new-unit-samples/characters.jpg)

![宠物](assets/new-unit-samples/pets.jpg)

> 这两张是早期的基础样张；当前正式管线已改为 Soft Focus，见下面的新样张。

## Soft Focus 正式版宠物样张

![xBRZ + Soft Focus 宠物](assets/unit-soft-samples/pet-soft-focus-contact-sheet.jpg)

- 当前顺序：xBRZ 4x → Soft Focus → erosion 2px → 阴影 `#3a2c22`
- 单张输出在 `assets/unit-soft-samples/`
- 旧的 Oil R7 实验样张保留在 `assets/unit-oil-samples/` 供对比

## 全量处理耗时

本机为 Apple M1 Pro（8 核），实际处理当前便携包里的 2,803 张单位帧：

- 单进程：67.8 秒，约 24.2 ms/帧
- 8 进程并行：12.3 秒
- 输出体积：约 105 MB

按 OpenSA HD 覆盖报告里的 80,607 个唯一 HD 帧估算：

- 单进程：约 32 分钟
- 8 进程：约 6 分钟
- 输出体积：约 3 GB

以上只算“已有 1x 原始帧”后的图像处理时间，不包括下载/解包高清包、从客户端抽取原始帧、全量校验和回写。完整 8 万帧还需要对应原始 1x 帧来源。

当前 2,803 张全量结果已生成在临时目录，但还没有覆盖游戏运行时。

## 范围修正：原版 2.5 全量人物/宠物

之前统计的 2,803 帧只是当前便携包的 12 个动画集合。按 2.5 客户端的 `sprites.json` 重新统计：

- 怪物/宠物动画：276 套（`enemies` 引用的动画 ID），约 69,453 个唯一帧
- 人物动画：100000–100024，共 25 套，约 7,632 个唯一帧
- 合并去重后约 **75,125 个唯一帧**
- 2.5 全部 853 套动画（含场景/物件等）则是 226,519 个唯一帧

按前面测得的 24.2 ms/帧（单进程）/ 4.4 ms/帧（8 进程）：

| 范围 | 单进程 | 8 进程 | 输出体积 |
|---|---:|---:|---:|
| 当前便携包 2,803 帧 | 68 秒 | 12 秒 | ~105 MB |
| 2.5 人物 + 怪物/宠物 ~75,125 帧 | ~30 分钟 | ~5.5 分钟 | ~2.8 GB |
| 2.5 全部动画 226,519 帧 | ~91 分钟 | ~16.5 分钟 | ~8.5 GB |

以上不含原始帧获取、校验和回写时间；75,125 是按“人物 25 套 + 怪物/宠物 276 套”做的去重统计。

## 新请求的宠物样本

这次直接使用 2.5 原始 1x 帧，不是 8.0/HD 帧：

- 老虎：虎系·贝鲁卡（动画 100327）
- 布依：布依系·布比（动画 100254）
- 鲨鱼：鲨鱼系·克邦凯斯（动画 100339）
- 机暴：暴暴系·帖拉所伊朵（动画 100374，NPC 名“驯兽机暴”）

![老虎、布依、鲨鱼、机暴](assets/pet-samples/tiger-buyi-shark-mecha.jpg)

另外，之前那个“少女”素材实际是 16067 的玩家同套人物图形，只是地图 NPC 名叫少女，不是独立少女造型。

## 处理脚本

脚本已经进仓库：[`tools/xbrz_finalize_units.py`](../tools/xbrz_finalize_units.py)

依赖（Python 3.11+，xBRZ 由 `scalerack` 提供，风格滤镜使用 SciPy）：

```bash
python3.11 -m venv .venv-upscale
.venv-upscale/bin/pip install -r tools/requirements-upscale.txt
```

运行：

```bash
.venv-upscale/bin/python tools/xbrz_finalize_units.py \
  --src /path/to/stoneage2.5-1x-frames \
  --out /path/to/stoneage2.5-4x-final \
  --jobs 8
```

输入目录需放 **原始 1x RGBA PNG 帧**；输出文件名与输入相同，尺寸变为 4x。脚本顺序固定为：

1. `xbrz(..., factor=4)`
2. 默认 Soft Focus；`--style oil` 可改用 Oil（`--oil-radius`，默认 7；0 关闭）；`--style none` 关闭风格
3. alpha 4 邻域 erosion，默认 2 次
4. 把所有不透明近黑中性色（含 `0,0,0` 和原版 `20,20,20`）改成 `#3a2c22`，保留原 alpha


## 柔和风格替代

当前正式选择是 **Soft Focus**；Oil R7、Watercolor、Gouache 等完整对比见 [单位柔和风格对比](unit-soft-style-lab.md)。

## 全量正式落地（2026-12-26）

正式选择已经按本页固定顺序在本机跑完并接入动态运行时：

`原版 1x RGBA → xBRZ 4x → Soft Focus → alpha 4 邻域 erosion 2 次 → 不透明近黑中性色替换 RGB(58,44,34)`

- 范围：人物 25 套（100000–100024）＋怪物/宠物 275 套，共 294 套动画、75,136 个有效唯一帧；跳过了 1 个无效 `0xFFFFFFFF` 帧引用及全部非单位场景/物件/UI。
- 抽取全部原始 1x RGBA：60.5 秒，暂存 `.tools/unit-softfocus-src-1x/`。
- 16 个独立进程（每个内部 `--jobs 1`；本机 Windows 的 multiprocessing 管道不可用）实际监控耗时 **480 秒（8 分钟）**完成 75,136 帧。
- 成品缓存 `.tools/unit-softfocus-4x/`：**75,136 个 PNG，5,112,712,540 字节 ≈ 4.76 GiB**（最小 9,034 B / 最大 586,701 B）。连同原版源码数据都只在本机，不提交 5GB 生成物。
- 验证：输入/输出帧集合完全一致，缺失 0、多余 0、零字节 0；24 个分层抽样逐像素与 `finalize_rgba` 重新计算一致，尺寸均为原 1x 的 4 倍，RGBA；样本中不透明近黑中性色残留为 0；深棕替换像素实际存在。
- 抽取输入依赖 `tools/requirements-upscale.txt`（numpy/Pillow/scipy/scalerack），本机依赖安装在 ignored `.tools/upscale-deps/`；脚本本体仍是 `tools/xbrz_finalize_units.py`。

### 运行时如何读取

新增 `tools/assetforge/unit_styles.py`：只负责查找本地成品，默认目录 `.tools/unit-softfocus-4x`，可用 `SA_UNIT_STYLE_DIR` 指向其他缓存；缓存不在时透明回退原版 1x，绝不在请求中跑滤镜。

- `/api/play/anim/<anim>/<dir>/<action>.json` 的每帧新增原始逻辑尺寸 `w/h`；若该帧已有成品，再附 `unitStyle:"soft-focus"`。
- 前端 `ensureAnim`（大地图玩家）与 `loadBattleSet`（战棋中的玩家/宠物/敌人）仅对带标记的帧请求专用 `/api/play/unit-image/<id>.png?v=856`；其他图片（NPC、看板、地图、道具等）仍走 `/api/play/image/<id>.png`，不受影响。
- **4x 像素密度但保持原版逻辑尺寸**：`unitFrameW/H` 取元数据 `w/h`，`blitUnitFrame` 用原偏移与原逻辑宽高绘制；4x 源图缩回原显示大小，并对 Soft Focus 单位临时启用高质量双线性平滑，避免最近邻只取到 1/4 的像素而丢失滤镜。世界玩家粒子/裁剪/遮挡、战棋底边排序/受击框/名牌/点击框均改用逻辑尺寸。这样单位不会变成4倍大，也不会错位。
- `/api/play/unit-image/` 是单独命名空间，避免与同 ADRN 编号的 NPC/场景图互相覆盖；`play_image_png(..., styled=False)` 默认路径仍是原版。
- `tools/export_static.py` 已同步：只把带 `unitStyle` 的动画帧导入便携包 `api/play/unit-image/`（2,264 张，144.4 MB），页面与其他 JSON 同步更新；便携包总大小约209.4 MB。
- 测试：Python 全量回归 **60 项通过**（新增 overlay 选择/回退/路径测试）；动态版 `play_smoke.mjs` 全通过，并新增 styled world/battle 帧标记及逻辑宽度检查。动态和便携接口均已实际返回4x成品与原逻辑元数据。

## v8.62 补全：20种可选人物造型 & 面板预览

上面“人物25套100000–100024”的旧范围来自标题多人物功能上线前的统计，只覆盖了默认前5种造型；标题界面现在可选20种（每组base100000、100005…100095，每种5个武器姿态，即100000–100099连续100套动画）。因此之前怪物/宠物是高清而其他15种可选人物仍是原版1x，这是范围遗漏，不是4x渲染问题。

- 实际所有20种可选造型：100套动画、30,320个唯一帧；首版缓存中已有9,352个（含与其他动画共用的帧）。
- 本次仅补抽缺失的 **20,968 个原始1x帧**（13.2秒），16个进程跑同一 Soft Focus 管线95秒完成；最终本地缓存 **96,104个PNG、6,364,756,038字节≈5.93GiB**。最终集合验证：expected=96104/output=96104，missing=0/extra=0/zero=0，24个分层样本逐像素重算一致、无近黑中性色残留。
- 原版 `anim_tbl.h` 共有61个人形外观组（含NPC等）；本游戏可选/使用的20种人物已全部覆盖。未把剩余仅NPC用的外观组与场景动画纳入，宠物/怪物原275套保持原结果。
- **面板仍用老图的独立原因**：`renderClassicPetDetail` 以前直接拼 `/api/play/image/<id>.png`，绕过了战斗/世界都在用的 `unitFrameSrc`，所以宠物面板永远是原始1x。现在它读取动画元数据，带 `unitStyle:"soft-focus"` 的帧走 `/api/play/unit-image/<id>.png`；无缓存仍回退原路径。
- `playerPreviewUrl`（角色面板头像、选人列表头像）与标题创建页20种预览缩略图也改走 `/api/play/unit-image/<previewId>.png`。这些预览ID已有成品时直接高清，缺缓存时后端透明回退原版；NPC/场景/道具的普通 `/api/play/image` 路径未改。
- 冒烟：实际请求/检查默认外观以及备用外观（如100041）的metadata全为`unitStyle:"soft-focus"`；检查playerPreviewUrl、备用造型头像与宠物面板 `unitFrameSrc` 都返回unit-image URL；世界/战斗styled unit检查继续通过。动态版（8777）完整覆盖20种可选造型；便携包已重新导出、同步样式路径及20张头像预览（unit-image 4,089张、234.3MB），但便携包原本只带默认人物的部分动画，没有把新补75套全套动画都打入静态包。
