# 原始 1x 精灵：传统放大与矢量描摹实验

目标：用当前游戏里的原始 2.5 单位帧（不是 OpenSA AI HD 帧）测试两条经典路线：

1. 传统像素画放大：xBRZ
2. 矢量描摹：VTracer

测试对象是战斗中的 4 个单位（玩家、巴朵兰恩、布洛多斯、玛恩摩），共 17 帧 idle 帧。全部从原始 1x 帧处理成 4x PNG，再临时替换进当前运行时的单位帧，截取同一场战斗。

## 工具

- xBRZ：`scalerack 0.3.1` 里的 xBRZ 实现（Zenju 的 xBRZ 算法）
- VTracer：`vtracer 1.0.0`，输出 SVG 后用 Chromium 4x 栅格化
- 另试过 Potrace 1.16 的 16/32 色分层描摹；它本质是二值描摹，多色精灵需要自己分层，测试结果有透明缝隙和色块，不适合直接用于这类彩色精灵。

VTracer 设置：

```text
filter_speckle = 0
color_precision = 8
layer_difference = 4
mode = spline
```

## 结果

![玩家单位四种处理对比](assets/upscale-lab/player-methods.jpg)

![战斗单位局部对比](assets/upscale-lab/battle-crops.jpg)

![完整战斗场景对比](assets/upscale-lab/battle-methods.jpg)

## 轮廓与体量统计

以下只统计这 17 帧，Alpha IoU 是与原始 4x nearest 版本比较：

| 方法 | 平均 alpha IoU | 平均颜色数 | 平均 PNG 大小 |
|---|---:|---:|---:|
| 原始 4x nearest | 1.000 | 99 | 12.9 KB |
| xBRZ 4x | 0.988 | 1,907 | 57.8 KB |
| VTracer 4x | 0.955 | 5,472 | 71.7 KB |
| OpenSA HD 4x | 0.955 | 37,404 | 159.5 KB |

## 观察

- **xBRZ**：最接近原版，轮廓基本保持，只是边缘更平滑。它不会新增细节，原版像素画的色块和阴影仍是主体。
- **VTracer**：有矢量化的平滑轮廓，但颜色被压成较大的色块，纹理和阴影细节减少；看起来更像 Flash/矢量插画，不是 HD 重绘。
- **OpenSA HD**：颜色数和细节量远高于这三种经典方法；AI 重绘的部分不是 xBRZ/VTracer 能替代的。
- 在当前游戏逻辑尺寸下，xBRZ 和 nearest 的差别很小；VTracer 的平滑和扁平化更容易看出来。
- 原始 1x 的纯黑阴影在三种方法里都保留下来，后续仍可继续做阴影换色。

## 结论

本机完全能跑传统放大和矢量描摹，但需要明确目标：

- 想要**稳定、无偏移、保留原版风格**：xBRZ 4x 更合适。
- 想要**矢量轮廓/图标感**：VTracer 可以试，但会牺牲纹理。
- 想要接近现有 OpenSA HD 的细节：这两条传统路线做不到，仍需要 AI 重绘/超分或重新渲染。
