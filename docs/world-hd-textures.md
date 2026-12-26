# 全量高清贴图（v8.76）：从单位扩展到所有原始图像

## 最终覆盖

原版客户端图像记录 ADRN 共 **285,290** 张。此前只高清化了人物/宠物/怪物动作帧144,584张；本次把剩余 **140,706** 张全部处理，最终：

| 类别 | 记录数 | 管线 | 缓存尺寸 |
|---|---:|---|---:|
| 人物/宠物/怪物动作单位帧（已有） | 144,584 | xBRZ4x → Soft Focus → alpha erosion 2 → 近黑转#3a2c22 | 原始逻辑尺寸×4 |
| 其余全部 ADRN：静态NPC、房屋/桥/石墩/招牌、地面、水、洞窟、物件、物品/技能/装备图标、特效等 | 140,706 | xBRZ4x → Soft Focus **仅颜色**；不侵蚀alpha、不改近黑 | 原始实际bitmap尺寸×4 |
| 跟踪的界面美术docs/assets/ui | 33 | xBRZ4x 保持界面文字/边框锐利 | 原尺寸×4（如bar 640×24→2560×96） |
| **ADRN总缓存** | **285,290** | | **28,373,314,320字节≈26.42GiB** |

仅本机`.tools/`缓存，不提交这些GB级生成物。最终`unit-softfocus-4x`核对：文件名0..285289连续、285290个、缺失0、零字节0；抽查36张世界管线输出均为源尺寸4倍RGBA；两个尺寸字段异常的ADRN记录8614/8619按解码器实际1×4像素处理成4×16，不导致OOM。43项相关Python回归（其中新增3项全ADRN/瓦片/NPC图标校验）和动态冒烟通过；全套唯一报错仍是Windows临时目录清理的已知PermissionError，不是贴图失败。

## 为什么世界贴图不用单位的erosion/黑色重染

单位帧 Soft Focus 后要收alpha轮廓2像素（4x）并把中性近黑改棕，让角色立绘/烘焙阴影更柔和。但地砖、水面、洞窟和建筑必须保持原alpha轮廓才能无缝铺地；侵蚀会让每张瓦片边缘缩进产生缝，近黑重染会破坏洞穴/水体/阴影原画。因此世界管线：

```text
原版实际RGBA(1x)
→ xBRZ 4x
→ Soft Focus 只处理RGB、保留alpha
→ 不侵蚀、不改黑色
→ 4x RGBA PNG
```

颜色滤波对透明区仍先用最近不透明色填充，避免黑边。

## 本次处理记录

- 1x抽取：140,706张实际RGBA，342.4秒，全部成功（source `.tools/world-softfocus-src-1x/`）。
- 16进程world worker：xBRZ4x+SoftFocus，约435秒完成，最终缓存从144,584增至285,290。
- `.tools/world_softfocus_worker.py` 保存了可重复的world管线；它跳过已存在的单位帧，只处理world源目录的行号。
- UI 33张另存 `.tools/ui-hd-4x/`，用xBRZ4x不SoftFocus，避免按钮/面板文字发糊；导出时替换到静态包`api/play/uiart`。

## 运行接入（动态8777和便携站一致）

1. **地面/水面/房屋/桥/石墩/洞窟等全部瓦片**：`/api/play/tile/<tid>.png`现在从全ADRN缓存取raw4x，并在服务器以LANCZOS一次性缩回该瓦片原逻辑`rec.w×rec.h`后返回。原因：画面地砖每帧数百张，若浏览器每帧把4x PNG高质量缩回会在世界/战斗卡顿，且解码4x内存巨大。缩放后仍是经过4x xBRZ+SoftFocus的高质量成品，瓦片边缘/接缝坐标/碰撞不变。`play_map().tiles[tid]`追加第10项`"soft-focus"`供核对；客户端URL加`?v=876`避免旧缓存。
2. **所有NPC/静态地图图像**：`/api/play/graphic`返回原始逻辑w/h和`unitStyle`。客户端不再只给长毛象走HD，而是所有带样式的NPC（站务员、店员、路人、所有动画NPC）走`/api/play/unit-image/<帧>.png?v=876`，按逻辑宽高做软焦双线性绘制；停靠长毛象也包含在内。普通旧图缺缓存时仍回退原图。
3. **物品/装备/技能等图标**：`/api/play/item/<id>.png`取全ADRN缓存raw4x。CSS格子仍是原px尺寸，宽高由浏览器缩放；背包/装备/宠物面板的`image-rendering`从pixelated改为auto让4x细节保留。战斗回旋镖旋转图标仍按固定38px绘制，不会变4倍。
4. **界面原画**：`/api/play/uiart/*.png`优先返回`.tools/ui-hd-4x`的4x出品；33张栏条、按钮、面板、边框、头像框全部换高清。CSS界面图片采样改为auto；仅游戏canvas、minimap/bigmap canvas保持原pixelated规则，避免破坏canvas像素映射。
5. **投掷斧100504等原版特效帧**现在也在全ADRN缓存里，客户端投射物改走`unitFrameSrc`，顺手吃到HD。
6. `/api/play/image/<index>.png`仍是原始1x字节的回退/对照接口并保留不动；地图缩略图/minimap等程序生成的概览图不属于原版贴图，不当作材质资产，本轮不重算。

## 便携包验证

`export_static.py`重新导出：6651个文件、464.4MB。实际检查：

- `api/play/tile/100.png` 64×47、4020字节（原1x同样逻辑尺寸但平滑HD版）
- `api/play/tile/12619.png` 68×76、10462字节
- `api/play/unit-image/119172.png` 384×448（长毛象右下4x）
- `api/play/item/2080.png` 176×164（小斧头4x）
- `api/play/uiart/bar.png` 2560×96、`panel.png` 768×576（原尺寸×4）
- 静态`map/100.json`的1942个瓦片全部带`soft-focus`标记；静态unit-image共6973个
- 导出器也把每个NPC的styled首帧写入静态`unit-image`，并把33张HD界面图拷进便携包。

## 验证摘要

- 新增 `tools/tests/test_world_texture_hd.py` 3项：285,290个ADRN缓存连续齐全且尺寸合理；石墩瓦片12619返回与原始字节不同的HD逻辑尺寸PNG且map tiles标记soft-focus；静态MM graphic16027样式、小斧头4x PNG 176×164、长毛象dir7 384×448/逻辑96×112。
- `play_smoke.mjs`（`?motion=full`）完整动态冒烟通过：世界/NPC绘制、战斗/商店/宠物/标题/长毛象公交全部原有断言继续通过；NPC停靠贴图新增断言已改为HD `soft4x`，实际HD tile/NPC/item字节由上述Python用例直接请求验证。
- 最终实现提交后需刷新页面/清理缓存：tile/NPC URL已加`?v=876`，uiart保留原URL但服务器与静态包已替换。

## v8.77 修复高清地面网格线：BOX × 原版硬alpha蒙版

用户截图发现草地出现斜向网格线。实测根因不在软焦点颜色，而在alpha边缘：

- 原版地砖是菱形硬蒙版，alpha只有0/255。xBRZ 4x会把透明边界的alpha插值成0/64/128/159/191/255等多级；旧`play_tile_png`又用LANCZOS从4x缩回1x，产生振铃。607张地面样本全部检测到边界alpha变化，最大75；半透明边线叠加成网格。
- 修复：地砖缩放改成**按精确4x4块平均的BOX**，然后逐像素把输出alpha替换为原版1x RGBA的alpha。RGB颜色仍来自xBRZ4x+SoftFocus，所以仍是高清柔化色彩，但每张地砖的硬轮廓、透明角、相邻接缝与原版完全一致。
- 验证：地图1000全部607种地面砖，修复后与原始alpha的最大差=0、差异像素数=0。仍保留高清颜色，不改变isometric尺寸、锚点、排序或碰撞。
- 客户端tile URL升到`?v=877`清旧缓存。回归测试新增：“HD石墩瓦片的整个alpha通道必须与原始逐像素相同”。
- 说明：`.tools/unit-softfocus-4x`的world出品颜色/形状有效；曾尝试把140,706张world输出的alpha全部重写，过程中止，仅低编号部分被写为原版硬alpha；其余未改。地面/场景物件实际由`play_tile_png`在返回时统一恢复原alpha，不依赖该部分缓存状态；单位/NPC行走帧仍走已批准的单位软焦轮廓规则。
