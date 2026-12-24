# 贴图色彩现代化：在严格保形的前提下脱离 256 色旧观感

> **2026-12-23 更新**：A 阶段（只换调色板）观感较克制；如果目标是用户给的 HD-2D 参考图那种“暗调 + 暖光 + 紫冷补光 + 泛光 + 景深”，请接着看 [cinematic-look.md](cinematic-look.md) 的 CINE-1 离线原型（重打光 + 镜头，不是 AI 重绘）。
>
> 结论先行：**能。这个项目的格式天然把“形状”和“颜色”分开了。**
> 贴图是「8-bit 索引图 + 256 项 RGB 调色板」，透明度只由索引 0 决定；
> 只要只替换调色板里的 RGB 值，不改索引图，**外轮廓 / alpha / 锚点 / 帧序在数学上不可能改变**。
> 不建议走“AI 重画贴图”那条路——之前 Seedream HD2D 原画重绘因为逐帧细微偏移造成抖动，已经停用。

本文是方案 + 已跑通原型的说明。原型**没有改默认运行时**，默认画面仍是原版调色板。

---

## 1. 先实测：问题并不是“颜色只有 256 个”

对全量客户端图片做了一次逐张解码统计（脚本只用索引图，不渲染 PNG）：

| 指标 | 数值 |
|---|---:|
| 图片数 | 285,290 |
| 总像素 | 2,270,988,336 |
| 不透明像素 | 1,165,144,226 |
| 透明索引 0 像素 | 1,105,844,110 |
| 实际用到的调色板索引 | 256 / 256 |
| 单张图不同颜色数：均值 / 中位数 / P90 / P99 / 最大 | 123.1 / 129 / 166 / 184 / 224 |
| 调色板文件数 | 16 套（Palet_0…15） |
| 当前 Demo 的取色路径 | `webapp.BrowserApp` → `ClientCatalog("Palet_1.sap")`，所有图共用一套表 |

几个关键事实：

- 单张图平均用了 **123 种颜色**，不是 16 色像素画那种少色数问题；
- `Palet_1` 里实际有 248 个不同的 RGB（16…239 中有 7 组重复）；
- 全量颜色由一套共享表决定：亮黄绿的草（OKLCH hue ≈ 138°）、高饱和橙红（C 最高 ≈ 0.21）、偏黄的沙地/肤色，全部资产一同受影响。

所以“256 色印记”真正的来源是：

1. **共享调色板的配色谱系偏旧**：荧光黄绿、重黄、高饱和橙红；
2. **低色阶 + 抖动**：色带（banding）和有序抖动网纹本身；
3. **全局一致性**：一套表被 28 万张图复用，所以整个画面统一地“旧”。

由此可以直接推出：**只把索引 PNG 转成 24-bit RGBA 是不会变现代的**——颜色仍是那 248 个，网纹也仍在。要解决的是“palette 的设计”和“色阶的连续性”。

---

## 2. 推荐路线：A → B → C

### A. 调色板级重映射（先做这个，100% 保形，零像素风险）

**原理**：`ClientCatalog.rgba()` 中是 `out[..., :3] = self.palette[arr]`，`alpha = (arr != 0)`（[client.py:447-459](../tools/assetforge/formats/client.py#L447-L459)）。索引图是形状，表是颜色。只改表：

- 尺寸、像素网格、所有像素的索引值：**不变**；
- alpha 掩码：`index == 0` 的像素仍透明，其余仍不透明，**逐位相同**；
- 精灵锚点 `(ox, oy)` / SPR 帧数据 / 动作时序：**不碰**；
- 输出依旧是纯正的 256 色索引资产，不增加任何运行时贴图内存（仍是索引 + 共享调色板）。

**做法**（已实现，见 `tools/assetforge/palette_grade.py`）：

1. sRGB → 线性 → OKLab → OKLCH；所有调节在感知空间做；
2. 围绕中灰的 S 曲线加对比（保住高光肩部）；
3. 中间彩度加 vibrance（≈ +14%），近中性灰不动；
4. 过饱和的霓虹色做 chroma soft ceiling，把最荧光的黄/红拉回来；
5. 黄绿（hue≈139°）轻微向翡翠绿转（balanced 为 +6°），草不再“荧光黄”；
6. 暗部微微偏冷、亮部微微偏暖的 split tone；
7. 只缩 chroma 做 sRGB 域映射（保 L 和 H）；
8. **保护系统色**：索引 0–15、249–255（纯原色/纯白）原样保留；按颜色值保护，所以重复色不会“一个改一个不改”；
9. 量化成 uint8 后做**碰撞修复**：若两个原本不同的颜色取整后撞了，对其中一个做 ≤3 级 RGB 的微小错开；并保证“原本相同的颜色仍相同”。

**为什么把“单射”当硬约束**：如果两个原本不同的颜色被调成同一个，图上原本靠这点色差存在的内部轮廓（不是外轮廓）会消失。我们要求每个调色板上的唯一颜色映射后仍互不相同——这是“内轮廓也不被调色吃掉”的充分条件。修复后：

- 16 / 16 套调色板 **injective = true、duplicates_consistent = true**；
- `Palet_1`：248 个唯一色 → 248 个唯一色，改了 231 / 256 项，Oklab ΔE 中位数 0.022、最大 0.077（克制的一档）；
- 系统保护项 / 透明索引 0：**0 项变化**；
- 预览中的 3 个精灵帧 alpha 掩码逐像素相同（渲染出图后再比较，不只是推导）。

**原型产物**

| 文件 | 说明 |
|---|---|
| [palette_grade.py](../tools/assetforge/palette_grade.py) | OKLab 转换、grade、碰撞修复、校验、可选接入函数 `apply_palette_grade` |
| [palette_grade_preview.py](../tools/palette_grade_preview.py) | 生成下方所有对比图 + `verify.json` |
| [color-lab/world-compare.png](assets/color-lab/world-compare.png) | 同一地图、同一帧的真实世界渲染前后对比 |
| [color-lab/sprite-compare.png](assets/color-lab/sprite-compare.png) | 角色/宠物待机帧，最近邻放大，深色底 |
| [color-lab/palette-swatch.png](assets/color-lab/palette-swatch.png) | 256 项调色板按索引排列的前后对比 |
| [color-lab/world-after-subtle.png](assets/color-lab/world-after-subtle.png) / `-balanced` / `-bold` | 三档强度 |
| [color-lab/verify.json](assets/color-lab/verify.json) | 机器可读的校验结果与语料统计 |

![世界场景前后对比](assets/color-lab/world-compare.png)

![精灵同帧对比](assets/color-lab/sprite-compare.png)

**三档强度**（`grade_palette(pal, variant)`）：

| variant | contrast | vibrance | chroma ceiling | 绿相偏移 | 观感 |
|---|---:|---:|---:|---:|---|
| subtle | 0.07 | +8% | 0.195 | +3° | 几乎不动，只去一点脏黄 |
| **balanced（建议先看）** | 0.12 | +14% | 0.185 | +6° | 草更翡翠、沙更暖、肤色更透，仍克制 |
| bold | 0.18 | +20% | 0.175 | +10° | 色彩更浓，个人口味需 A/B |

**opt-in 接入**（不写入原 `stoneage2.5/`；必须在开始出图前调用，helper 会清掉按 index 缓存的 RGBA LRU）：

```python
from assetforge.formats.client import ClientCatalog
from assetforge.palette_grade import apply_palette_grade

cat = ClientCatalog("Palet_1.sap")     # 新的 catalog
apply_palette_grade(cat, "balanced")  # 或 subtle / bold
# 之后照常渲染服务；若要 A/B，用两个 catalog 即可
```

> 注意：不要直接把调色板写回 `.sap` 期待 240–248 生效。`load_palette()` 会用 `config.SYSTEM_COLOURS_*`
> 固定覆盖 0–15 与 240–255（[client.py:28-48](../tools/assetforge/formats/client.py#L28-L48)），
> 而 `.sap` 只存 16–239。本方案是在 load 之后对内存里的 256 项表做 grade，所以 240–248 的暖色/灰阶也包含在内。

**复现命令**：

```bash
cd tools
python -m assetforge.palette_grade report          # 16 套调色板的单射/重复一致性校验
python -m assetforge.palette_grade grade Palet_1.sap --variant balanced
cd ..
python tools/palette_grade_preview.py              # 重新生成 docs/assets/color-lab/*
python -m unittest tests.test_palette_grade -v      # 在 tools/ 下跑；6 个不变式测试
```

### B. 去量化 / 去抖动（下一阶段，观感提升更大，但不再只是“换表”）

A 解决的是**色相与配色的年代感**，**不会去掉 256 色带来的色带和抖动网纹**——原型图上仍能看到点的纹理。
如果要连“256 色颗粒感”一起去掉：

- 把索引图解码成 RGBA 后，**alpha 通道逐位复制原图**（`alpha = index != 0`），只处理不透明像素的 RGB；
- 在原索引提供的色阶/等色区域边界内做边缘感知去量化：导向滤波 / 双边滤波 / 基于 ramp 位置的连续明度重建，
  只在 ΔE 小的相邻色阶之间插值，跨强边界的像素不参与（保住黑描边和硬边）；
- 目的：平滑有序抖动、填平渐变色带、让球面/金属的高光变成连续过渡；
- **注意它的承诺级别不同**：外轮廓（alpha）仍然严格相同，但内部像素颜色会变——内部线稿、细节可能被抚平，
  必须按资产类别抽样 A/B，不能直接全量推。

可行的实现工具：OpenCV guided filter / bilateral、`scikit-image` 或自写 numpy 版本；也可以先用“去抖动专用”的经典方法做小样。
**建议顺序**：先把 A 的配色确定并接入、按 A/B 看反应，再对少数“网纹最显眼”的类别（大石头、地面、背景、UI 面板）做 B 的试样。

### C. AI 重打光 / 生成式配色（只作配色参考，不能直接当最终贴图）

如果希望“像 2026 年的重制版”那样重新打光、加材质感：

- 可以用 img2img + ControlNet（lineart / softedge / tile）/ IC-Light 之类的重打光模型，输入带硬边 alpha 的原图；
- **生成图不能替换原图**：扩散模型可能改线、改脸、改帧间位置。之前 HD2D 的 Seedream 重绘方案正是因为逐帧偏移导致抖动而停用；
- 正确用法是“**只当配色提案**”：从生成图提取每个原索引区域的颜色（或每个材质的调色板 ramp），再投回原索引图 / 原调色板——
  最终输出的 alpha、索引图、锚点仍是原来的，保形性回到 A 的级别；
- 这条路成本高、需要美术审美筛选，适合局部“招牌资产”（人物、宠物、UI 大面板），不适合 285k 张全量自动化。

**设计工具层面的等价物**：美术可以在 Photoshop / GIMP / Krita 里用 Gradient Map、Camera Raw、3D LUT，
或在 DaVinci Resolve / OCIO 里做 `.cube` 调色；设好一套后仍要转成“按 palette 的映射”才能不破坏索引色。
对本项目这种 28 万张共享一套表的资产，脚本化 palette grade 的收益/成本比最高。

---

## 3. 验收清单（建议进 CI）

| 检查 | 判定 |
|---|---|
| alpha 不变 | 对每张 `alpha_out == (orig_index != 0)`；等价于两版 RGBA 的 alpha 逐位相同 |
| 索引图不变 | 输出索引数据 == 输入索引数据（A 从不重写索引） |
| 调色板映射单射 | 每个 palette 上 `unique_src == unique_dst`；相同源色输出相同（已自动化：`python -m assetforge.palette_grade report`） |
| 不丢色阶 | 单图 distinct color 数不变（由单射保证）；可再抽检相邻色对的 ΔE 不显著下降 |
| 锚点 / 时序不变 | `ox, oy`、SPR 帧表、动画帧率未变（A 完全不碰） |
| 观感 | 1× 与 2× 最近邻各看一次；人物肤色、UI 文字对比度、战斗背景、UI 面板都要 A/B |
| 透明边缘 | 留意半透明阴影/特效：它们如果来自调色板内的黑/灰，仍在保护范围外会一起变；可加白名单 |

`verify.json` 里已经记录：16 套 palette 全部单射；`Palet_1` 248→248 唯一色、改 231 项、保护项 0 改动；
三个精灵预览帧 alpha 完全一致。

---

## 4. 局限与下一步

- **一套全局 palette 的粒度上限**：同一套橙色 ramp 同时用于头发、火、金色、木材高光；A 只能整体搬色相，
  做不到“头发更暖、火更亮、木头更灰”。下一步如果要做“按材质调色”，可以按区域/语义掩码用不同的替换表，
  仍只改颜色索引→颜色 的映射，外轮廓依然不动。
- **A 不改网纹**：这是 B 的活；不要期待换 palette 就去掉抖动点。
- **运行时**：原型没有改默认显示，也没有改任何 `stoneage2.5/` 文件；是否默认开启、是否做设置里的开关，是产品决策。
- 16 套 palette 中除 `Palet_1` 外的 15 套当前 Demo 很少走；都是按同一规则变换并通过了单射校验，实际用途可在以后逐个看。
- 如果想更激进：可以给 A 增加“per-ramp 手工重设计”（例如把 206–233 的黄→红 ramp 改成现代火焰渐变），
  或在 A 的对比图基础上调 `VARIANT_PARAMS`；都只改这张 256 项表，风险仍然是 0 轮廓风险。

---

*统计脚本是临时的 `_probe/usage_probe.py`（不入库）；逐张索引统计是这次一次性扫了 285,290 张图得到的。
文中的“不重绘、不 AI 超分”的原则没有变：颜色是重新配的，形状一个像素都没动。*
