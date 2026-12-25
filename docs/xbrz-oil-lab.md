# xBRZ 4x → 油画风格实验

这次把处理顺序改成：

```text
原版 1x 场景
→ xBRZ 4x
→ Oil Paint（Kuwahara，4x 分辨率下）
```

对比了三种油画笔触半径：`R5`、`R10`、`R20`。原来的 `OIL PAINT (1x)` 是之前 style-lab 的做法，保留在同一张图里作为基准。

脚本：[`tools/xbrz_oil_lab.py`](../tools/xbrz_oil_lab.py)

```bash
python3 tools/xbrz_oil_lab.py
```

## 室内场景

![室内 xBRZ 4x 后油画](assets/xbrz-oil-lab/shop-xbrz-oil-contact-sheet.jpg)

## 战斗场景

![战斗 xBRZ 4x 后油画](assets/xbrz-oil-lab/battle-xbrz-oil-contact-sheet.jpg)

## 观察

- **xBRZ 4x 后再油画**比直接 1x 油画保留更多细节：人物边缘、木纹、石墙和地板纹理都还在，但色块又被 Kuwahara 打散成笔触。
- `R5` 的笔触最细，更接近“高细节油画”；`R10` 是折中；`R20` 的笔触最大、最厚，也最容易把人物细节糊掉。
- 如果要在游戏里做“油画风格”截图，建议先试 **R10**；如果要更接近之前的厚油画，用 **R20**。
- xBRZ 本身不会生成新纹理，它主要是把原版 64×47 的像素边缘平滑到 4x；真正让它有油画感的是后面的 Kuwahara + 画布纹理。
- 这仍然只是离线视觉实验，没有改运行时。

## 单张结果

室内：

- `shop-oil-direct.jpg`
- `shop-xbrz4x.jpg`
- `shop-xbrz4x-oil-r5.jpg`
- `shop-xbrz4x-oil-r10.jpg`
- `shop-xbrz4x-oil-r20.jpg`

战斗：

- `battle-oil-direct.jpg`
- `battle-xbrz4x.jpg`
- `battle-xbrz4x-oil-r5.jpg`
- `battle-xbrz4x-oil-r10.jpg`
- `battle-xbrz4x-oil-r20.jpg`
