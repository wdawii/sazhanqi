# 绘画媒介风格实验（油画 / 水彩的延伸）

这是 [风格化实验](style-lab.md) 的续篇：同一张原版帧，仍然是经典图像处理（Kuwahara、纸纹、画布纹理、轮廓洗色），没有用 AI 重绘，也没有改游戏运行时。

脚本：[`tools/paint_lab.py`](../tools/paint_lab.py)

```bash
python3 tools/paint_lab.py
```

结果在 `docs/assets/paint-lab/`。两张总览都把原来的 OIL PAINT / WATERCOLOR 作为锚点放在前面，便于比较。

## 室内场景

![室内绘画媒介对比](assets/paint-lab/shop-paint-contact-sheet.jpg)

## 战斗场景

![战斗绘画媒介对比](assets/paint-lab/battle-paint-contact-sheet.jpg)

## 新增七种风格

| 风格 | 处理方向 | 和油画/水彩的关系 |
|---|---|---|
| Gouache 水粉 | 不透明哑光色块、轻微轮廓、纸纹、不溢色 | 介于水彩和油画之间；比水彩更平、更实 |
| Acrylic 丙烯 | 高饱和、干净色块、少量高光、细画布纹 | 更像干净的油画；比厚涂平滑、鲜亮 |
| Impasto 厚涂 | 更大 Kuwahara、明显笔触浮雕和画布纹 | 七种里最接近油画的“厚”感 |
| Wet Watercolor 湿画水彩 | 更软的边缘、湿色扩散、大片水痕 | 最接近水彩；比原 Watercolor 更松散、更湿 |
| Ink & Wash 水墨淡彩 | 降饱和、保留暖色、加强墨线、纸纹 | 更偏插画/淡彩，不是纯水墨 |
| Tempera / Plaster 蛋彩 / 灰泥 | 粉哑、降低对比、灰泥纹理、轻微轮廓 | 油画的“干”版本，接近壁画 |
| Chalk Pastel 粉彩 | 低对比粉质色、较强纸张颗粒、少量轮廓 | 油画/水彩之外的粉笔质感 |

## 当前观察

- **如果喜欢油画**：优先看 **Impasto**、**Acrylic**；两者都比原 Oil Paint 更明确地走了“厚涂/干净色块”两个方向。
- **如果喜欢水彩**：优先看 **Wet Watercolor**、**Gouache**；湿画更有扩散，水粉更平、更适合 UI/角色。
- **想要旧壁画/绘本感**：**Tempera / Plaster**、**Chalk Pastel** 更接近，但对比更低。
- **Ink & Wash** 的变化最大，颜色更灰、轮廓更重，更像插画而不是单纯绘画；如果不想要墨线，可以跳过。

## 单张结果

室内：

- OIL PAINT：`shop-oil.jpg`
- WATERCOLOR：`shop-watercolor.jpg`
- GOUACHE：`shop-gouache.jpg`
- ACRYLIC：`shop-acrylic.jpg`
- IMPASTO：`shop-impasto.jpg`
- WET WATERCOLOR：`shop-wet-watercolor.jpg`
- INK & WASH：`shop-ink-wash.jpg`
- TEMPERA / PLASTER：`shop-tempera.jpg`
- CHALK PASTEL：`shop-pastel.jpg`

战斗：

- OIL PAINT：`battle-oil.jpg`
- WATERCOLOR：`battle-watercolor.jpg`
- GOUACHE：`battle-gouache.jpg`
- ACRYLIC：`battle-acrylic.jpg`
- IMPASTO：`battle-impasto.jpg`
- WET WATERCOLOR：`battle-wet-watercolor.jpg`
- INK & WASH：`battle-ink-wash.jpg`
- TEMPERA / PLASTER：`battle-tempera.jpg`
- CHALK PASTEL：`battle-pastel.jpg`

## 另一组方向

Low Poly 和颗粒感（胶片颗粒、印刷颗粒）见 [Low Poly / 颗粒感风格实验](texture-lab.md)。

xBRZ 4x 后再上油画的对比见 [xBRZ 4x → 油画实验](xbrz-oil-lab.md)。
