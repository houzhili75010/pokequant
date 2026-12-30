# 冻结交接 · Speed Map P0.1

**研究开发已冻结。** 当前工作是实际对战、保留 Replay 和操作体验。后续问题从真实素材中提出，等待研究负责人重新确认。Pick Four P0/P1、Replay 解析、自动化研究日志、Beat the 32 新实验和 Meta Dynamics 均未启动。

## 实战可用材料

- [Jaylun Original · Showdown](../data/teams/exports/jaylun.txt) · [喷 Y 139 速实验版](../data/teams/exports/jaylun-139.txt) · [使用与更新说明](../docs/speed_map.md)
- [历史报告](speed-map-20261230T073802176695Z/report.md) · [电柱临界图](speed-map-20261230T073802176695Z/speed.svg) · [交互查询](speed-map-20261230T073802176695Z/explorer.html) · [速度点](speed-map-20261230T073802176695Z/speeds.csv) · [区间](speed-map-20261230T073802176695Z/intervals.csv) · [原清单](speed-map-20261230T073802176695Z/manifest.json)
- [Case 001 手工推演](../docs/case_studies/001_jaylun_vs_kike.md) 仅作备战假设，没有对局胜率或实际选出证据。

## 验收范围

研究负责人转交的 ChatGPT 独立复跑基于 `0000fca`。原 10 项专项检查通过，回归 36 项通过、3 项跳过。两张 CSV、SVG 和 HTML 与原归档逐字节一致，复核了电柱速度线及降速取整。验收仅覆盖 M-D / M-9 / Jaylun 原版，不延伸到未来规则或实机。

维护代码 [b0ba9d3](https://github.com/houzhili75010/pokequant/commit/b0ba9d314fe73a74a168a182bf92619f0bba96f8) 将队伍、规则、排名来源和历史基准分开。[新增测试](../tests/test_speed_inputs.py)覆盖 9 个维护场景。干净副本中 19 项速度专项全部通过，项目回归共 45 项通过、3 项跳过（两项依赖本地 P1 快照，一项为大规模配点搜索）。默认命令再生成的四个基准文件与原版相同。另以真实 M-9 榜单独立刷新后重放前 50，两张 CSV 与原版相同。其他赛季及规则的隔离测试仅用合成输入。

两版共用[同一队伍注册表](../data/teams/variants.json)。139 速版仅把喷火龙 6 点物防转给速度，单边顺风 278，先降一级再计顺风为 184。未复评物防损失。使用固定版 Showdown Teams.import 配合简化的图鉴辅助接口核对了两版各六只的字段，未验证线上参赛资格。

## 复跑

```sh
python -m pokequant speed-map --team jaylun --season 9 --offline
python -m pokequant showdown --team jaylun-139 --offline
python -m unittest discover -s tests -p "test_speed*.py" -v
```

手动刷新只取一张榜单，使用新的本地快照目录。规则由使用者指定，不能由赛季编号推断。未知形态、未审核的机制和不匹配的引擎均须先处理。没有真实新赛季的兼容性结论。历史归档不变，Speed Map 复跑只写独立本地目录。
