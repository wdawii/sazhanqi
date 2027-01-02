# sazanqi 运行时图片包

这个目录以 Git 普通文件的形式保存游戏实际使用的全部运行时图片。图片被放进一个逻辑 ZIP，再切成多个小于 GitHub 100 MB 单文件限制的分卷；分卷本身不能单独解压。

## 还原

在仓库根目录运行：

```bash
python tools/extract_image_pack.py
```

脚本会：

1. 按 `manifest.json` 核对每个分卷的大小与 SHA-256；
2. 把分卷拼接为一个可随机读取的逻辑 ZIP；
3. 检查 ZIP 内图片数量为 91,783，并限制所有成员必须位于 `clean-game/web/api/play/`；
4. 还原到 `clean-game/web/api/play/`，同时由 ZIP CRC 校验文件内容。

只验证分卷、不写文件：

```bash
python tools/extract_image_pack.py --check-only
```

Windows、macOS 和 Linux 都只需要 Python 3.10+ 标准库。不要尝试逐个解压 `.zip.001`、`.zip.002` 等分卷。

## 内容

- 91,783 张图片，原始大小 2,078.06 MiB；
- 包含单位帧 86,107 张、地砖 3,913 张、物品 1,186 张、战斗背景 187 张、小地图 374 张、界面美术 16 张；
- 只包含 `clean-game/content.db` 的 `runtime_assets` 登记且磁盘上实际存在的图片，生成时会严格比对集合，缺失、未登记、零字节或登记大小不符都会阻止打包；
- 分卷、逻辑 ZIP 总大小、文件数和 SHA-256 以 `manifest.json` 为准。

Git 中忽略解压目录，避免同一批图片在仓库里保存两份。GitHub Release 的完整运行包直接包含这些图片，从 Release 下载的用户不需要运行本还原脚本。
