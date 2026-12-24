# 怪物族特性（traits）规范

## 定位

- **特性（traits）**：血统自带的永久战斗特性，整场战斗生效，不可驱散。
- **天赋技能（talent）**：后续逐族设计的主动/触发技能，是另一套系统。
- **战斗 Buff/Debuff**：战斗中临时添加的状态，可有时效、可被驱散/净化；与 traits 分开存储、分开显示。

## 数值约束

- traits **不修改基础四维**（初始四维 / 每级成长都不变）。
- traits 只影响衍生属性或战斗行为：
  - 自身输出伤害
  - 自身受到的伤害
  - 闪避
  - 命中
  - 吸血
  - 自愈
  - 后续可扩展：暴击、反击、状态抗性等

## 数据结构

```json
{
  "trait_defs": {
    "outgoing_damage_up": {
      "name": "强攻",
      "effects": [
        { "type": "outgoing_damage", "mode": "pct", "value": 0.10 }
      ]
    },
    "incoming_damage_down": {
      "name": "甲壳",
      "effects": [
        { "type": "incoming_damage", "mode": "pct", "value": -0.15 }
      ]
    },
    "lifesteal": {
      "name": "嗜血",
      "effects": [
        { "type": "lifesteal", "mode": "pct", "value": 0.10 }
      ]
    }
  },
  "families": [
    {
      "id": "turtle",
      "name": "乌龟系",
      "traits": ["incoming_damage_down"]
    }
  ]
}
```

## 效果字段

| type | 含义 | mode | 说明 |
|---|---|---|---|
| `outgoing_damage` | 自身造成的伤害修正 | `pct` / `flat` | 正数提高，负数降低 |
| `incoming_damage` | 自身受到的伤害修正 | `pct` / `flat` | 负数表示减伤 |
| `dodge` | 闪避修正 | `pct` / `flat` | 影响闪避判定 |
| `hit` | 命中修正 | `pct` / `flat` | 影响命中判定 |
| `lifesteal` | 吸血 | `pct` | 造成伤害后回复伤害的百分比 |
| `regen` | 自愈 | `pct_max_hp` / `flat` | 按自身回合或回合结束触发 |
| `crit_rate` | 暴击率修正 | `pct` / `flat` | 影响暴击判定 |

| `counter_rate` | 反击率修正 | `pct` / `flat` | 影响反击判定 |
| `move` | 每回合移动格数 | `flat` | MP 修正，如 -1 |

## 战斗执行顺序

1. 战斗开始时，把参战单位的 `traits` 复制到“永久特性”集合，不加入临时 buff/debuff 列表。
2. 基础四维和成长照常使用，不受 traits 影响。
3. 计算伤害时：先按攻击/防御计算基础伤害，再应用 `outgoing_damage`、`incoming_damage` 等修正。
4. 命中/闪避判定使用基础闪避/命中加 `dodge`/`hit` 修正。
5. 造成伤害后结算 `lifesteal`；按约定时机结算 `regen`。
6. 战斗结束时清空特性，不做驱散/净化处理；驱散只作用于临时 buff/debuff。

## 展示

- 单位面板显示 traits（如“甲壳”“嗜血”），作为常驻标识；
- 临时 buff/debuff 用独立图标/计时显示；
- 战斗日志区分“特性生效”和“获得/移除状态”。

## 已定义的特性

### 乌龟系

- **厚甲**（`thick_armor`）：受到的最终伤害减少 5%（`incoming_damage`, `stage: final`）
- **笨重**（`clumsy`）：闪避率减少 5%（`dodge`）
- **自愈**（`regeneration`）：每回合恢复总血量的 3%（`regen`, `timing: round_end`）

### 暴龙系（数据中对应 暴暴系）

- **凶暴**（`ferocious`）：暴击率增加 7%（`crit_rate`）

### 人龙系

- **强力**（`powerful`）：最终伤害增加 5%（`outgoing_damage`, `stage: final`）

### 乌力系

- **自愈**（`regeneration`）：每回合恢复总血量的 3%（`regen`, `timing: round_end`）

### 兔子系

- **灵巧**（`nimble`）：闪避率增加 5%（`dodge`）
- **弱力**（`weak`）：造成的最终伤害减少 5%（`outgoing_damage`, `stage: final`）
- **迅捷**（`swift`）：MP（每回合移动格子）增加 1（`move`, `flat: +1`）

### 老虎系（数据中对应 虎系）与 鸡系（数据中对应 鸟系）

- **精准**（`precise`）：命中率增加 5%（`hit`）

### 鸡系补充（数据中对应 鸟系）

- **脆弱**（`fragile`）：受到的最终伤害增加 5%（`incoming_damage`, `stage: final`）
- **灵巧**（`nimble`）：闪避率增加 5%（`dodge`）

### 飞龙系

- **复仇**（`vengeful`）：反击率增加 5%（`counter_rate`）

### 人龙系补充

- **复仇**（`vengeful`）：反击率增加 5%（`counter_rate`）
- **鲁莽**（`reckless`）：命中率下降 5%（`hit`，`value: -0.05`）

### 穿山甲系

- **复仇**（`vengeful`）：反击率增加 5%（`counter_rate`）
- **厚甲**（`thick_armor`）：受到的最终伤害减少 5%（`incoming_damage`, `stage: final`）
- **迟缓**（`slow`）：MP（每回合移动格子）减少 1（`move`, `flat: -1`）

### 大舌头系

- **厚甲**（`thick_armor`）：受到的最终伤害减少 5%
- **自愈**（`regeneration`）：每回合恢复总血量的 3%
- **迟缓**（`slow`）：MP（每回合移动格子）减少 1（`move`, `flat: -1`）

### 鲨鱼系

- **嗜血**（`bloodthirst`）：造成伤害时回复伤害的 10%（`lifesteal`）

### 乌宝宝系

- **灵巧**（`nimble`）：闪避率增加 5%
- **凶暴**（`ferocious`）：暴击率增加 7%
- **脆弱**（`fragile`）：受到的最终伤害增加 5%

### 大象系

- **自愈**（`regeneration`）：每回合恢复总血量的 3%
- **复仇**（`vengeful`）：反击率增加 5%
- **淡泊**（`serene`）：暴击率降低 7%

### 雷龙系

- **厚甲**（`thick_armor`）：受到的最终伤害减少 5%
- **强力**（`powerful`）：最终伤害增加 5%
- **笨重**（`clumsy`）：闪避率减少 5%

### 猩猩系

- **强力**（`powerful`）：最终伤害增加 5%
- **厚甲**（`thick_armor`）：受到的最终伤害减少 5%
- **鲁莽**（`reckless`）：命中率下降 5%

### 犀牛系

- **厚甲**（`thick_armor`）：受到的最终伤害减少 5%
- **强力**（`powerful`）：最终伤害增加 5%
- **淡泊**（`serene`）：暴击率降低 7%

### 蝙蝠系（加美系）

- **迅捷**（`swift`）：MP（每回合移动格子）增加 1
- **嗜血**（`bloodthirst`）：造成伤害时回复伤害的 10%
- **脆弱**（`fragile`）：受到的最终伤害增加 5%


### 鱼龙系

- **自愈**（`regeneration`）：每回合恢复总血量的 3%
- **复仇**（`vengeful`）：反击率增加 5%
- **鲁莽**（`reckless`）：命中率下降 5%

### 龙系

- **强力**（`powerful`）：最终伤害增加 5%
- **精准**（`precise`）：命中率增加 5%
- **淡泊**（`serene`）：暴击率降低 7%

### 淡泊

- **淡泊**（`serene`）：暴击率降低 7%（`crit_rate`，`value: -0.07`）
