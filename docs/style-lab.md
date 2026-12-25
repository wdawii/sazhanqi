# 原版素材风格化实验（柔和 / 水彩 / 油画等）

这一轮没有改游戏运行时，也没有用 AI 重绘；所有效果都是对**同一张原版帧**做经典图像处理。输入来自现有原版渲染帧：

- 室内：`docs/assets/cinematic/original-1002.png`（720×480）
- 战斗：`docs/assets/p2-battle.png`（1280×800）

脚本：[`tools/style_lab.py`](../tools/style_lab.py)

```bash
python3 tools/style_lab.py
```

所有结果都在 `docs/assets/style-lab/`。文件名后缀 `.jpg`，为质量 94 的离线预览图；原始输入帧仍保存在原路径。

## 室内场景对比

![室内风格化总览](assets/style-lab/shop-contact-sheet.jpg)

## 战斗场景对比

![战斗风格化总览](assets/style-lab/battle-contact-sheet.jpg)

## 七种风格

| 风格 | 主要处理 | 观感 / 适合场景 |
|---|---|---|
| Soft Focus 柔焦 | Orton/screen 扩散、轻泛光、亮部保护、轻微提亮 | 最接近“柔和”的日常版本；保留可读性，适合作为全局可开关效果 |
| Dreamy Bloom 梦幻泛光 | 更大半径扩散、亮部 bloom、轻微冷粉偏色 | 氛围更强，适合室内/过场；亮色地图需要限制强度 |
| Pastel Air 粉彩 | 降饱和、提亮、压对比、柔焦、粉蓝偏色 | 粉彩插画感；适合 UI 背景、轻柔主题，但会牺牲原版颜色对比 |
| Watercolor 水彩 | Kuwahara 边缘保持、轮廓加深、纸纹、提白 | 变化最大之一，像手绘水彩/墨线；适合剧情插画、收藏图，不适合强调像素清晰的战斗画面 |
| Oil Paint 油画 | 大半径 Kuwahara、厚涂笔触、轻微画布纹理 | 最“重”的风格，笔触颗粒明显；适合静态展示或艺术化开场 |
| Warm Storybook 暖色绘本 | 柔焦、暖色偏移、纸纹、轻暗角 | 室内场景最完整的一种：柔和但不至于完全失去形体，像旧绘本 |
| Morning Mist 晨雾 | 大半径扩散、冷色雾化、低对比 | 空气感强，适合野外/清晨；会压低对比度和角色轮廓 |

## 当前观察

- **最稳妥的柔和方向**：Soft Focus 和 Warm Storybook。两者明显柔化了像素块的硬边，但仍保留角色、草地、木纹的层次。
- **最有惊喜的方向**：Watercolor 和 Oil Paint。Kuwahara 会把原版色块重组成笔触，视觉上从“像素画”直接跳到“手绘/厚涂”，但也会损失像素画的清晰度。
- **最容易过头**：Dreamy、Pastel、Morning Mist。它们在亮色场景（例如沙地战场）会明显提亮，泛光和磨砂感会冲淡颜色；如果接入运行时，需要按地图亮度限制强度。
- 这些风格都是**屏幕空间后处理**，不会生成新形状；角色像素、地图结构和原始构图仍在。

## 候选的运行时接入方式

这些效果目前只在离线脚本里。若要进游戏，最稳妥的做法是先做可选档：

1. **柔和**：Soft Focus / Storybook 作为全局开关（默认关或仅主城）。
2. **绘本**：Warm Storybook 仅室内地图。
3. **画廊/过场**：Watercolor / Oil Paint 作为截图或剧情画面风格。
4. 按地图自动调整强度，避免亮色沙地/石墙过曝。

全分辨率单张结果见以下文件：

- 室内：`shop-base.jpg`、`shop-soft-focus.jpg`、`shop-dreamy.jpg`、`shop-pastel.jpg`、`shop-watercolor.jpg`、`shop-oil.jpg`、`shop-storybook.jpg`、`shop-mist.jpg`
- 战斗：`battle-base.jpg`、`battle-soft-focus.jpg`、`battle-dreamy.jpg`、`battle-pastel.jpg`、`battle-watercolor.jpg`、`battle-oil.jpg`、`battle-storybook.jpg`、`battle-mist.jpg`

## 延伸：绘画媒介风格

油画和水彩的更多相似方向（水粉、丙烯、厚涂、湿画水彩、水墨淡彩、蛋彩、粉彩）见 [绘画媒介风格实验](paint-lab.md)。

Low Poly 与胶片/印刷颗粒感见 [Low Poly / 颗粒感风格实验](texture-lab.md)。

xBRZ 4x 后再上油画的对比见 [xBRZ 4x → 油画实验](xbrz-oil-lab.md)。
