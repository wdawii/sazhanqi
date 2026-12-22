# v8.33–v8.34 · 原版素材回归 + ENB 风格屏幕后处理

## 1. Seedream HD 出图方案停用

- `tools/assetforge/playpage.py` 新增 `const USE_HD_OVERRIDES = false;`
- `applyHdOverride()` 直接返回 0，**不再加载 `/api/play/hd/` 的 Seedream 重绘帧**
- 原因：生成帧存在细微偏移，逐帧切换时会造成落地/站立抖动
- `docs/assets/hd/`、`docs/assets/hd/overrides.json` 与 `research/hd2d_actions/` **没有删除**，只作归档；运行时只使用原版 2.5 素材
- `research/opensa-hd-pack/` 的 opensa 8.0 HD 包（8.59 GB，已校验）也只存放，未使用、未解压

## 2. ENB 风格光影：可行，已做第一版（v8.33）

ENB 本质上是**屏幕空间后处理**：场景照常画完之后，对最终像素做一次着色器处理。我们不需要修改任何贴图，就能加这些效果。

### 已实现（WebGL2 后处理）

每帧 `draw()`/`drawBattle()` 把画面画完后，`applyENB()` 做：

1. 把当前 canvas 作为纹理上传
2. 全屏 fragment shader 做 **bright-pass bloom**（两圈各 8 个采样，高亮区域产生柔光）
3. 轻量 **色彩分级**：饱和度 1.07、对比度 1.025、高光偏暖 / 暗部偏冷
4. 高光 soft shoulder，避免 bloom 后过曝
5. 轻微 vignette（画面四周 0.88→1.0）
6. 结果用 `drawImage` 写回原 `#game` canvas

### 操作

- **系统菜单 → 「光影：开 / 关」**
- 设置保存在 `localStorage['sa_enb']`（未写过时默认开）
- WebGL2 不可用/编译失败时自动跳过（保持纯原图），不会阻塞游戏
- 只影响游戏 canvas；DOM UI 不套滤镜

### 调整过的参数

第一版 bloom/对比度太重，浅色战斗背景会发白。已调成现在这版：
bloom 阈值 0.68、强度 0.20、对比度 1.025、grain 无、vignette 0.88–1.0。

### 截图（Chrome 实测）

- [12 ENB 开 · 世界](battle/tactics-v830/12-enb-on-world.png)
- [13 ENB 关 · 同一位置](battle/tactics-v830/13-enb-off-world.png)
- [14 ENB 开 · 战斗](battle/tactics-v830/14-enb-on-battle.png)
- [15 上/下(左右) 对比拼图](battle/tactics-v830/15-enb-on-off-side-by-side.png)

实测 on/off 世界区域 RGB 平均差约 6–7/255；菜单按钮可正常切换并改变画面。冒烟测试仍通过。

## 3. v8.34 昼夜色温曲线（已完成）

在原有 bloom/grade 之后，按本地时间驱动一组 shader uniform：

- `ENB_TOD_KEYS` 10 个时间关键帧（0 / 4.6 / 5.7 / 7.3 / 12 / 16.5 / 18 / 19.3 / 20.5 / 24）
- 每帧用 smoothstep 在这些关键帧之间插值：`uTint` (RGB)、`uExposure`、`uSat`、`uWarm`、`uNight`
- 清晨 5.7 暖金、正午中性、18:00 金橙、20:30 后冷蓝夜晚；夜间额外加强冷阴影与 bloom
- ENB 路径启用时，`drawAmbient()` 的旧平面叠色自动让位（避免双重染色）；光影关闭或 WebGL 不可用时仍走旧 fallback
- QA：地址栏 `/play?tod=12`、`?tod=6.2`、`?tod=18.2`、`?tod=23` 可临时预览时刻（或 `localStorage.sa_tod`）

Chrome 实测同一场景（世界区域均值）：

| 时刻 | 平均 RGB | 亮度 | R/B |
|---|---:|---:|---:|
| 12:00 正午 | 139.7 / 176.3 / 112.3 | 142.8 | 1.24 |
| 06:12 清晨 | 145.9 / 177.6 / 109.3 | 144.3 | 1.34 |
| 18:12 黄昏 | 146.2 / 176.2 / 100.7 | 141.0 | 1.45 |
| 23:00 夜晚 | 114.9 / 148.9 / 123.9 | 129.2 | 0.93 |

截图：[16 正午](battle/tactics-v830/16-tod-12-noon.png) · [17 清晨](battle/tactics-v830/17-tod-062-dawn.png) · [18 黄昏](battle/tactics-v830/18-tod-182-dusk.png) · [19 夜晚](battle/tactics-v830/19-tod-23-night.png) · [20 四宫格对比](battle/tactics-v830/20-tod-curve-quad.png)

![昼夜色温四宫格](battle/tactics-v830/20-tod-curve-quad.png)

## 4. 局限 / 后续

- 这是**全屏屏幕空间**后处理，没有深度/法线缓冲，不是 Skyrim ENB 的完整 SSAO/ray tracing/景深
- 当前不读地图光照或光源：不能真正让火把照亮地面；以后可加“屏幕空间遮蔽/局部光源 sprite + 叠加层”
- 目前做了 bloom + grade + vignette + 昼夜色温曲线；后续可加可选的屏幕空间 AO、局部光源、过场/战斗不同调色档
- 参数都在 `ENB_FS` 的 GLSL 中（`search: "ENB_FS"`）
