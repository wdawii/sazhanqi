# 巴朵兰恩 100373 · 原版动作帧

来源：`D:\stoneage\stoneage2.5` 原客户端精灵数据，动画 `100373`。全部为原始 256 色帧，没有重绘或超分。

- 方向：`0=S 南`、`1=SW 西南`、`2=W 西`、`3=NW 西北`、`4=N 北`、`5=NE 东北`、`6=E 东`、`7=SE 东南`
- 合计 **904 条帧记录**（8 方向 × 113 帧），**208 张不重复图片**
- 帧记录：`anim.json`；统计：`summary.json`；图片：`images/*.png`
- 打开 [index.html](index.html) 可看全部联系表，也能选动作/方向实时播放。

| 动作 | 名称 | 每方向帧数 | 时长 | 命中帧 | 联系表 |
|---:|---|---:|---:|---|---|
| 0 | 攻击 Attack | 17 | 2000 ms | 7, 9, 14 | [action-0-attack.png](action-0-attack.png) |
| 1 | 受伤 Hit | 1 | 100 ms | — | [action-1-hit.png](action-1-hit.png) |
| 2 | 倒地 Down | 9 | 1000 ms | — | [action-2-down.png](action-2-down.png) |
| 3 | 待机 Idle | 66 | 7500 ms | — | [1–17](action-3-idle-1.png) · [18–34](action-3-idle-2.png) · [35–51](action-3-idle-3.png) · [52–66](action-3-idle-4.png) |
| 4 | 行走 Walk | 6 | 1000 ms | — | [action-4-walk.png](action-4-walk.png) |
| 9 | 捕捉失败 Capture fail | 13 | 1250 ms | — | [action-9-capture-fail.png](action-9-capture-fail.png) |
| 10 | 防御 Guard | 1 | 1000 ms | — | [action-10-guard.png](action-10-guard.png) |

说明：动作 9 是我从社区参考客户端 `battle_view.gd` 的调用处确认的：捕捉失败显示 `Fail!` 后播放该动作；`10` 是防御/戒备姿态。联系表每张按 8 个方向排 8 行，列是帧序号；每格左上角数字为帧序号（1 起）。「待机」66 帧拆成 4 张表。

重新生成：`python tools/build_badoran_frames.py`（需要本地资产服务 8777 在运行，`anim.json` 和 `images/` 已保存，可离线打开 index.html）。
