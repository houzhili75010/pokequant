# 项目状态 · 2026-12-30

**Speed Map 已验收，P0.1 维护结束，研究开发冻结。** [速度报告](../reports/speed-map-20261230T073802176695Z/report.md) · [关键图](../reports/speed-map-20261230T073802176695Z/speed.svg) · [最新交接](../reports/latest.md) · [03A 最终报告](../reports/03a-final-20261230T060451575536Z/report.md) · [GitHub Actions](https://github.com/houzhili75010/pokequant/actions)

| 层次 | 状态 |
| --- | --- |
| 平台 | 队表、实数、速度与 Mega 切换、常驻 Champions 引擎和 [v1 请求](api.md) 已实现 |
| [Speed Map](speed_map.md) | 8 个我方面板、53 个对手形态、12 种状态，覆盖 3 类速度性格与 0–32 点。10 项专用测试通过，尚无实机验证 |
| P0 | [原报告](../studies/beat_the_32/p0/report.md) 保留 586,680 个合法解的搜索记录。独立计数和九组逐档交叉验证见 03A |
| P1 | 已有 M-9 前 20/50 全队压力矩阵。原始页和结果只留本地，本轮未扩展 |
| 03A | [第一次实验](../reports/03a-20261230T054342886580Z/report.md) 计算条件存活。最终复核统一 p、q 模型，支持双向打平求解、SVG、CSV、离线交互与自动交接 |
| 未解决 | 实机一致性、实际受击前血量与对手配置的联合分布、独立样本外效用，均不能凭压力集推断 |
| [Pick Four](pick_four.md) | 已归档 P0–P6 设计及 [Case 001 手工推演](case_studies/001_jaylun_vs_kike.md)。顺序为 P0 → P1，未启动，等待实战素材和研究负责人重新确认 |
| [研究路线图](roadmap.md) | [Meta Dynamics](meta_dynamics.md) 保留公开策略、拥挤与适应的研究问题，暂缓 |

### 冻结范围

2026-12-30 补充[外部文献及代码审阅](external_research.md)，并更新 [Pick Four](pick_four.md#拆开预览影响与利用收益) 与 [Speed Map](speed_map.md#速度信息值几个行动) 的后续设计。五组[决策评测](decision_benchmark.md)为 **Future Research / Not Started**。本次只有文档变更，沿用原研究交接与验收结果。

**实战交接**　每次改队保留实际队表，每局私存回放、自己哪一边、队伍版本和首发后排顺序。关键预判来得及就留一句。详见[最小记录示例](decision_benchmark.md#实战前先保住什么)。

先由研究负责人实际对战、保留 Replay 与操作体验，记录值得复核的具体决策。新研究须重新确认。暂停 Pick Four P0/P1、Replay 解析、自动化研究日志、新的 Beat the 32 实验和 Meta Dynamics。没有安排定时刷新或自动启动。

P0.1 支持显式赛季、规则、快照、队伍版本与对手池。[复跑与维护说明](speed_map.md) · [原版队伍](../data/teams/exports/jaylun.txt) · [139 速实验版](../data/teams/exports/jaylun-139.txt)。实验版从喷火龙物防挪 6 点到速度，只作输入验证。未核定其他赛季的合法池或新机制。

### 决策记录

初审基于掉 1 HP 后物理风险上升，倾向保留原配。跨端复核指出应先固定攻击权重。三招等权时，即使满血概率为零，微调也有正收益。两模型下的数学选择改为微调，原配只作为真实排位不确定时的保守选择。见[历史任务整理](archive/03a_final_prompt.md)和[决策方法](methodology.md)。

只有可靠的真实对战记录、新的条件权重、代表性更强的攻击集或实战反例可能改变决策时，再由项目所有者决定是否重启 03A。

Speed Map 复核了案例的行动顺序。单边顺风后，同优先度的龙柱与喷 Y 都能先于内敛满速电柱。若性格未知，胆小 23 点足以翻转判断。先手电网成功降速时，两者都变为 176。请核对[速度断点与失效条件](../reports/speed-map-20261230T073802176695Z/report.md)。

Pick Four 先问「缺少反制会多承担多少风险」，再问「玩家实际上怎么选」。火钢的伤害档位、海壬能否被替代、预览价值和实际选出均待验证。没有实盘样本或校准结论。
