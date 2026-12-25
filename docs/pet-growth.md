# 宠物随机成长 v1

原版同种宠物也有不同成长。现在把“物种平均成长”和“单只宠物的真实成长”分开：

- `assets-build/families.json` / `family-elements.json` 的 `pet_growth` 仍是**物种/怪物平均线**，只作为随机分布中心，不再直接充当每只宠物的固定值。
- 每只新宠物在**出生/捕捉那一刻**随机出一套四围成长 `{hp, attack, defence, agility}` 和它自己的初始四围 `initial`；之后存盘、读档、升级都只用这套值，不重抽。
- 旧存档没有 `growth` 的宠物，读档时锁定为原本的物种平均线（`growthSource: "legacy-mean"`，seed 0），不会因为升级补丁属性跳变。

## 单只宠物存盘字段

```json
{
  "uid": "pet-...",
  "monsterId": 1,
  "name": "乌力",
  "anim": 100250,
  "level": 10,
  "growth": {"hp": 9.066, "attack": 1.4594, "defence": 1.5981, "agility": 1.3874},
  "initial": {"hp": 29, "attack": 5, "defence": 4, "agility": 3},
  "growthSeed": 12345,
  "growthVersion": 1,
  "growthSource": "family"
}
```

升级公示：`round(initial[k] + (level - 1) × growth[k])`。`growth` 在宠物获得时固定；面板里的“成长 / 级”仍按 `(当前 − 这只的初始) ÷ (等级 − 1)` 反推，因此高级后估算更准确，不直接公开隐藏小数。

## v1 随机分布

同一算法在 Python (`tools/assetforge/pet_growth.py`) 与页面 JS (`rollPetGrowth`) 中逐位一致，32 位种子可复现。

1. 取该怪物在宠物数据库里的详细成长向量（没有行则用 family 均值；完全没有 family 的野生种按旧遇敌公式线性化）作为均值。
2. 32 位 LCG 产生三组均匀数之和的近似正态：`z = 2*(u1+u2+u3-1.5)`。
3. **总成长倾向** `quality = clamp(1 + 0.06*z, 0.82, 1.18)`；`rare` 怪物用较窄的 0.05。
4. 每项单独 `raw[k] = mean[k] × clamp(1 + 0.04*z, 0.80, 1.20)`（rare 0.032），四项独立抽。
5. 归一化：`scale = quality × sum(mean) / sum(raw)`，`growth[k] = floor(raw[k]×scale×10000+0.5)/10000`。这样总成长由 quality 决定，个体只是重新分配倾向；不会离谱神宠/废宠。
6. 对完全无 28 大族档案的野生种，用其原始 enemybase 数值线性化旧 `0.55+0.07×level` 公式生成可用均值（`growthSource: "fallback"`）；捕获后同样走自己的随机个体值。

同一颗种子的示例（乌力 species mean hp10.1875 / atk1.6422 / def1.8088 / agi1.5491）：

| seed | 血 | 攻 | 防 | 敏 | Lv10 三围(血/攻/防/敏) |
|---:|---:|---:|---:|---:|---|
| 0 | 9.9723 | 1.5844 | 1.8323 | 1.4962 | 119 / 19 / 20 / 16 |
| 12345 | 9.0660 | 1.4594 | 1.5981 | 1.3874 | 111 / 18 / 18 / 15 |

因此同种同等级会出现合理差异；平均值仍等于数据库均值，范围被限制在约 ±18% 总成长以内。

## 捕捉与初始宠物

- 后端 `play_encounter` / `play_test_encounter` 在生成每个野生个体时随机 `growthSeed` 并附带 `growth`, `initial`, `growthSeed`, `growthVersion`, `growthSource`。
- 前端 `makePet(..., target)` 捕捉时直接保留该个体的成长，不重新抽；先手少血不影响成长，只保留捕获时 HP。
- 初始巴朵兰恩在新建存档时用同一算法抽一次；它是独立 uid，不会与别的宠共用成长。
- 宠物 uid 使用时间+序号+随机数，重复创建不会共 uid。

## 兼容与测试

- `tools/tests/test_pet_growth.py`：同 seed 可复现、异 seed 有差异、5000/1200 次采样均值贴近数据库、上下界、无 family 兜底、后端遇敌属性与自身成长公式一致。
- `play_smoke.mjs`：Python/JS 种子 12345 结果逐项一致；升级/反复 apply 不重抽；`uid` 唯一；捕捉保留 growth/seed；旧存档 `ensurePetGrowth` 锁定均值且两次不变化。
- 旧存档迁移在 `loadGame` 的 `ensurePetGrowth`；新存档直接带 `growthVersion:1`。以后换分布/算法用新版本号，且以已存 `growth` 为准，不做追溯重抽。
