# 离线脚本接口 v1

[Speed Map](speed_map.md) 使用 `python -m pokequant speed-map --offline`。Python 端 `pokequant.order.compare(raw, other, ours, theirs, room=False)` 接受两边裸速和两个 State，按我方先、同、后手返回 1、0、−1。State 可设 stage、wind、paralysis、scarf、unburden 和 priority。传入生效后的状态，轻装不能和仍然持有的围巾并用。`bands` 合并相邻同结果的速度点，返回闭区间。下一行动前移除已行动成员，再通过 `next_actors({名称: (裸速, State)})` 取得全部可能先动者。

```python
from pokequant.order import Observation, State, compatible

wind = State(wind=True)
seen = [Observation(132, False, wind), Observation(133, True, wind)]
assert compatible({20: 264, 21: 265, 22: 266, 23: 267}, seen) == {20: 264, 21: 265, 22: 266}
```

03A 复核入口为 `python -m pokequant boundary --offline`。它从已固定的 03A 伤害档重算两种模型，输出报告、边界 CSV、图表及离线滑块，更新 reports/latest.md。历史 survival 命令仍生成带时间的 03A 初审重放，不替换最新交接。通用的 `pokequant.survival.Surface(v00, v01, v10, v11)` 按 (p,q) 四角构造，支持 `at(p,q)`、`solve_q(p)` 和 `solve_p(q)`。参数用 fractions.Fraction 保留精确值。对两个收益面求差后再解零点，返回关系说明和阈值，无唯一交点时阈值为 None。

在仓库根目录使用 Python 3.12、NumPy 2.3.5 和 Node 24。命令 `python -m pokequant query --offline --input examples/batch.json` 读取一个对象或对象数组，不传文件则读 UTF-8 标准输入。返回相同形状的 JSON，数组按输入顺序，整批复用一个 Node 进程。每一项都检查 ok，错误项返回 error.code 与 message。格式损坏或无法加载引擎时进程退出码为 1。

```python
from pokequant.api import query

mon = dict(team="jaylun", member="Charizard", form="mega", build="tweak")
stats, hit = query([dict(mon, op="stats"),
                    dict(mon, op="damage", scenario="固执双岩崩", hp=176)])
assert hit["ok"]
print(hit["result"]["hit"]["survival"])  # 15/16
```

| op | 参数与输出 |
| --- | --- |
| stats | 返回形态、性格、种族值、实数、特性和速度 |
| speed | stage 为 −6 到 6 的整数，wind、unburden、paralysis 为布尔值。原配大狃拉轻装开关表示道具已消耗 |
| damage | 喷火龙 mega，scenario 取 [P0 配置](../studies/beat_the_32/protocol.py) 中任意场景原名。可传整数 hp 覆盖受击方当前 HP，已含削血的场景禁止叠加。保留输入、命中率、16 档、范围、击杀与存活概率、剩余 HP。hit 按命中条件，including_miss 包括落空，均无暴击。单、双目标由场景确定 |
| optimize | 喷火龙 mega，不传 build，budget 为 0、4、8、16 或 free。显式启动旧 P0 搜索并筛选指定前沿，choice 为空表示示范约束无解。03A 不调用 |

team 接受 jaylun 或 jaylun_9n8hv7ldy6，省略为前者。member 用队表英文名，喷火龙另支持喷火龙、リザードン。form 默认为 base，Charizard 和 Metagross 支持 mega。build 默认为 jaylun，可指定 B32，喷火龙另有 tweak。计算引擎锁定在世代 0，每个进程只有一个规则和版本，缓存按完整双方对象、场景参数与目标数隔离。

[批量示例](../examples/batch.json) · [实现](../pokequant/api.py)。`validate` 校验面板，`explain` 重放 P0，`compare` 默认含本地 P1，`survival` 运行 03A。任意队伍导入、反求最低击杀投入、威胁扫描和 matchup 命令仍属规划。
