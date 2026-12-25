# 阴影换色实验

测试目标：只替换原版/当前运行帧里**烘焙在贴图中的脚下阴影**，不修改角色和场景本身，看看把黑色/深棕阴影换成浅色是什么效果。

## 处理方式

- 角色/宠物常见的影子是**深棕半透明**平涂色 `RGB(34,27,22)`，alpha 约 209；
- 怪物帧里也有**纯黑不透明**阴影 `RGB(0,0,0)`；
- 脚本先找这些阴影色的主要连通区域，再只在阴影区域替换 RGB 和 alpha；
- 纯黑情况会排除角色上半身轮廓，避免把线稿一起洗淡。

本轮测试了 4 个战斗单位：玩家、巴朵兰恩、布洛多斯、玛恩摩。

## 三种换色

| 方案 | 阴影颜色 | 透明度 |
|---|---|---|
| WARM | `RGB(120,98,70)` 浅棕 | 保持原 alpha |
| COOL | `RGB(80,100,112)` 冷灰蓝 | 保持原 alpha |
| SOFT | `RGB(120,98,70)` 浅棕 | 原 alpha × 0.55 |

另外做了 `NONE` 对照组，把阴影完全透明化。

## 结果

![局部放大对比](assets/shadow-lab/shadow-crops.jpg)

![完整战斗场景对比](assets/shadow-lab/contact-sheet.jpg)

## 观察

- 技术上可以批量替换，人物/宠物/怪物的影子都能被定位并换成浅色。
- **WARM** 最自然：阴影变成暖棕，场景整体仍然保留接地感。
- **COOL** 更偏冷灰蓝，在草地/沙地上会有一种偏环境色的阴影，和原版暖色有点冲突。
- **SOFT** 最轻，接近“没有明显阴影”的柔和效果，适合想弱化阴影的方向。
- 原版人物是半透明深棕影子，怪物更多是纯黑不透明影子；统一换色后需要注意 alpha 差异，否则怪物影子会显得比人物更实。
- 全量批处理前建议按宠物/怪物类别再检查一次，特别是身体本身有大块黑色的怪物，避免误伤轮廓。

完整截图：

- `assets/shadow-lab/battle-base.jpg`
- `assets/shadow-lab/battle-warm.jpg`
- `assets/shadow-lab/battle-cool.jpg`
- `assets/shadow-lab/battle-soft.jpg`
- `assets/shadow-lab/battle-none.jpg`

## 原始 1x 贴图复测

上一组用的是当前运行的 HD/4x 单位帧；而 OpenSA HD 的完整覆盖只有 60 个动画集合，其余大量单位是程序补帧。为排除 HD 帧本身的干扰，我又用 **原始 2.5 的 1x 单位帧** 重做了同一组战斗测试：

- 玩家、巴朵兰恩、布洛多斯、玛恩摩全部换回原始 1x 帧；
- 临时把单位缩放恢复到 1x，画面其余部分仍保持当前运行环境；
- 原始帧的脚下阴影是 **纯黑不透明**，比 HD 帧里的深棕半透明阴影更明显。

![原始 1x 局部对比](assets/shadow-lab/orig-shadow-crops.jpg)

![原始 1x 完整战斗对比](assets/shadow-lab/orig-contact-sheet.jpg)

原始 1x 版本下：

- **浅棕** 看起来最自然，黑色影子被换成暖棕色，但仍能压住角色脚底；
- **冷灰蓝** 更偏冷，和环境中的草地有点冲突；
- **浅棕半透明** 最接近淡淡落影，适合想大幅弱化黑色块的方向；
- 去除阴影的对照组最干净，但角色会显得有点悬浮。

原始 1x 完整图：

- `assets/shadow-lab/orig-battle-base.jpg`
- `assets/shadow-lab/orig-battle-warm.jpg`
- `assets/shadow-lab/orig-battle-cool.jpg`
- `assets/shadow-lab/orig-battle-soft.jpg`
- `assets/shadow-lab/orig-battle-none.jpg`
