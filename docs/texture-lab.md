# Low Poly / 颗粒感风格实验

这轮仍然是对同一张原版帧做经典图像处理，不使用 AI 重绘，也不改游戏运行时。

脚本：[`tools/texture_lab.py`](../tools/texture_lab.py)

```bash
python3 tools/texture_lab.py
```

结果在 `docs/assets/texture-lab/`。

## 室内场景

![室内 Low Poly 与颗粒感](assets/texture-lab/shop-texture-contact-sheet.jpg)

## 战斗场景

![战斗 Low Poly 与颗粒感](assets/texture-lab/battle-texture-contact-sheet.jpg)

## 四种风格

| 风格 | 处理 | 观感 |
|---|---|---|
| Low Poly 低多边形（粗） | 低密度三角网格、顶点抖动、按三角面取色 | 轮廓更概括，接近低面数 3D/多边形插画 |
| Low Poly Fine 低多边形（细） | 更密三角网格，在高对比边缘补点 | 保留人物和建筑的主要轮廓，细节更多 |
| Film Grain 胶片颗粒 | 亮度颗粒 + 少量彩色噪点，中间调/暗部更明显 | 最直接的“颗粒感”，适合截图、过场、胶片滤镜 |
| Print Grain 印刷颗粒 | 6 色量化 + 抖动 + 纸张颗粒 + 轻微细噪 | 更像印刷品/网点印刷，有旧漫画或 Risograph 感 |

说明：

- Low Poly 是先在原图上三角剖分，再给每个三角面填一个平均色；不会生成新形状。
- Low Poly 的两个版本都用了约 70 / 140 个高对比特征点，所以人物和建筑附近会有更小的三角面。
- Film Grain 和 Print Grain 都是**屏幕空间**风格，倍率放大后颗粒会随图像一起放大。
- Print Grain 的调色板只有 6 色，颜色会比原图少；需要更保色的话用 Film Grain。
