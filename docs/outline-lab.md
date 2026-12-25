# xBRZ 描边变细实验

xBRZ 会把原始 1x 的 1px 黑描边直接映射成 4x 的 4px 描边，所以在放大图里会显得比较粗。要变细，可以在 4x 图上做后处理。

本轮对比了：

- **erode 1/2**：对 alpha 剪影做 1～2 个 4x 子像素的腐蚀；
- **outline brown**：把外轮廓的深色像素改成深棕描边；
- **brown + erode1**：两者组合。

![玩家描边选项](assets/outline-lab/player-full.jpg)

![宠物描边选项](assets/outline-lab/pet-full.jpg)

![游戏内局部对比](assets/outline-lab/battle-outline-crops.jpg)

## 观察

- 原始 1px 黑线在 4x 图里是 **4px 黑色**；玩家看到的“粗黑线”主要来自这里，不是 xBRZ 额外加了线。
- **erode 1px** 相当于 0.25 逻辑像素，轮廓非常轻微内收；**erode 2px** 相当于 0.5 逻辑像素，线条明显更细，但角色轮廓也会略微缩小。
- **outline brown** 不改变线宽，只是把纯黑描边变成深棕，视觉上没那么硬；适合“不想改角色大小，只想去掉死黑感”。
- **brown + erode1** 是我目前觉得最平衡的：线比原版细一点，颜色也没那么黑。
- 这套测试也把脚下的黑色阴影一起做了腐蚀/换色；如果只想动角色外轮廓，接入时可以单独保护阴影区。

## 可能的参数化方案

- `outline_thin = 0 / 1 / 2`（4x 子像素）
- `outline_color = black / dark brown`
- 或者只对角色外轮廓做，不动阴影和内部黑色线稿。

![描边头部放大选项](assets/outline-lab/head-outline-options.jpg)

## 最终选中效果

按“选项 1”并同时给阴影上棕色：

- **基础**：xBRZ 4x
- **描边**：alpha erosion 1 个子像素，外轮廓改与阴影相同的深棕 `RGB(34,27,22)`
- **阴影**：从原始 1x 帧取出阴影蒙版再放大 4x，改成 OpenSA HD 用的深棕 `RGB(34,27,22)`，alpha 约 209
- 阴影和描边都做了同样的 1px 腐蚀

![最终玩家效果](assets/outline-lab/player-final.jpg)

![描边与阴影统一为 HD 深棕](assets/outline-lab/player-outline-compare.jpg)

![描边与阴影统一为 HD 深棕（宠物）](assets/outline-lab/pet-outline-compare.jpg)

![HD 阴影色调整对比](assets/outline-lab/player-compare.jpg)

![HD 阴影色调整对比（宠物）](assets/outline-lab/pet-compare.jpg)

![最终宠物效果](assets/outline-lab/pet-final.jpg)

![最终战斗画面](assets/outline-lab/final-battle.jpg)

这组图是临时替换帧截的最终样张，当前游戏运行时还没有全局替换为 xBRZ 版本。
