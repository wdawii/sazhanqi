# 单位柔和风格对比

这轮对比的是：

```text
xBRZ 4x → 柔和风格 → alpha erosion 2px → 近黑中性色→深棕
```

四个样本：虎系贝鲁卡、布依系布比、鲨鱼系克邦凯斯、暴暴系帖拉所伊朵（牌）。

## 总览

![单位柔和风格对比](assets/unit-soft-styles/unit-soft-style-contact-sheet.jpg)

## 风格

| 行 | 风格 | 特点 | 细节保留 |
|---|---|---|---|
| 1 | xBRZ 4x（无风格） | 纯放大，最清晰 | 最高 |
| 2 | Oil R7 | Kuwahara 笔触 + 画布纹 | 最低；当前油画管线 |
| 3 | Soft Focus | 高斯扩散 + 亮部柔化 | 高；只是柔焦，没有绘画笔触 |
| 4 | Watercolor | 小半径 Kuwahara + 轮廓 + 纸纹 | 中高；比 Oil 保留更多边缘 |
| 5 | Gouache | 不透明色块 + 轻微轮廓 | 中；平涂感更强 |
| 6 | Wet Watercolor | 更宽的湿色扩散 | 中低；偏水彩扩散 |
| 7 | Chalk Pastel | 低对比 + 纸张颗粒 | 中低；颗粒最明显 |

## 判断

- 如果目标是“柔和但不要丢细节”，优先看 **Soft Focus** 和 **Watercolor**。
- 如果目标是“柔和但还要有绘画材质”，**Gouache** 比 Oil R7 更稳；Wet Watercolor 更湿、更容易糊。
- Oil R7 的笔触最强，但最容易把小型单位的面部、花纹和装饰线抹掉；当前油画管线的细节损失主要来自这一步。
- Chalk Pastel 的纸张颗粒很强，适合整体氛围/截图，不适合小尺寸战斗单位。

脚本：`tools/unit_style_lab.py`。单张结果在 `assets/unit-soft-styles/PNG` 里。

> 正式方案已选 **Soft Focus**。
