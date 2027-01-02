# 单位最终处理管线（clean-game，xBRZ 2x）

`clean-game` 中人物、宠物、NPC 与战斗单位道具帧全部使用：

```text
原版 1x RGBA → xBRZ 2x → Soft Focus → alpha 4 邻域侵蚀 1 像素 → 不透明近黑中性色替换 RGB(58,44,34)
```

## 规格

- 2x 域的 1 像素侵蚀等价于旧 4x 管线的 2 像素，即最终逻辑像素约 0.5 px 的边缘收缩。
- 近黑判定为 `max(R,G,B) ≤ 32` 且 `max-min ≤ 10`，包含纯黑与原版常见的 `(20,20,20)`。
- 该替换保留原 alpha，把烘焙阴影、描边和纯黑区域统一为深棕 `#3a2c22`。
- 页面仍按原始逻辑 `w/h` 和原偏移绘制；2x 图只提供更高像素密度，不会把单位放大两倍。

## 运行时覆盖

- 22,264 个运行时动画定义，共 171,009 次帧引用，覆盖 85,968 张唯一动画帧。
- 另有 118 张 NPC / 静态图形与 21 张战斗单位道具图，共 **86,107** 张单位图片。
- `clean-game` 只保留上述运行时实际引用的图片；旧 `/api/play/image` 原版回退图、`/api/play/hd` 覆盖图和未引用的 UI 图均已移除。
- 运行时选择器：`tools/assetforge/unit_styles.py`（默认成品目录 `.tools/unit-softfocus-2x`，可用 `SA_UNIT_STYLE_DIR` 覆盖）。
- 开发缓存不属于本仓库；Git 运行时图片统一由 `image-pack/` 还原。

## 生成工具

```bash
python tools/xbrz_finalize_units.py --scale 2 --erode 1 --style soft-focus \
  --src /path/to/1x-frames \
  --out /path/to/soft-focus-2x \
  --jobs 8
```

依赖见 [`tools/requirements-upscale.txt`](../tools/requirements-upscale.txt)。`--style` 还支持 `oil` 与 `none`，但当前正式运行时使用 `soft-focus`。输出文件名与输入相同，尺寸变为输入的两倍，RGBA。

## 验证

- Python 回归中的 `test_unit_2x_runtime.py`、`test_player_appearance_catalogue.py` 与 `test_unit_styles.py` 检查运行时尺寸、覆盖集合、成品选择与回退。
- Node 冒烟检查世界/战斗动画帧、人物面板、宠物面板预览和元素徽章仍使用逻辑尺寸与正确的单位帧。
- 图片包生成脚本会核对 `runtime_assets` 登记与磁盘图片集合完全一致，并验证所有登记大小、零字节、分卷 SHA-256 与 ZIP CRC。
