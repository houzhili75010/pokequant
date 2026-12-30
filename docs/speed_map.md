# Speed Map P0.1 · 复跑、更新和队伍导出

**固定 M-D / M-9 / Jaylun 已通过独立复跑。研究冻结。** 以下均是手动命令。历史结果见[原报告](../reports/speed-map-20261230T073802176695Z/report.md)，验收记录见[交接](../reports/latest.md)。

## 离线使用

从仓库根目录运行。默认使用[原研究输入](../studies/speed_map/baseline.json)。每次在 `reports/local/` 下新建带时间的目录，包含报告、图、离线 HTML、速度点和闭区间 CSV、清单与交接。新输出留在本地，避免把真实快照、用户队伍或测试数据混入公开归档。用浏览器打开 explorer.html。用 `--output` 指定其他输出父目录。

```sh
python -m pokequant speed-map --team jaylun --season 9 --offline
python -m pokequant speed-map --team jaylun-139 --season 9 --offline
python -m pokequant speed-map --team data/teams/jaylun.json --opponent-pool data/opponents.tsv --top-n 5 --offline
python -m pokequant showdown --team jaylun --offline
python -m pokequant showdown --team jaylun-139 --output jaylun-139.txt --offline
```

[队伍版本](../data/teams/variants.json)供两个命令共用。原版与实验版共用[同一个 JSON](../data/teams/jaylun.json)。后者只把喷火龙的物防点 20 改为 14，速度点 13 改为 19，内敛裸速 139、顺风 278。未评估失去的物耐或胜率。其他队伍可直接传同结构的 JSON，使用原始形态与 Mega 石，成员、道具、四招、六维点数顺序和上限受检查。导出保留未变身状态和特性。选用 Showdown 的 Champions 格式，按其[文本解析器](https://github.com/smogon/pokemon-showdown/blob/3d04c821e98f0eb57591433cd517e0a25963319e/sim/teams.ts)将 SP 原数写进 EVs，省略零项，不换算传统努力值。默认输出到控制台，文件模式拒绝覆盖。完整参赛合法性、招式可学性和线上验证仍由目标平台判断。

## 只取榜单或一并生成

只在需要更新时按[来源条件](https://champs.pokedb.tokyo/terms)发起一次双打排名请求。数据获取和计算可分开。以下为 PowerShell 示例，前两行是一种方式，最后一行是另一种，任选其一即可。

```powershell
$snap = python -m pokequant speed-snapshot --season 9 --regulation M-D --top-n 50 --refresh
python -m pokequant speed-map --team jaylun --season 9 --regulation M-D --snapshot $snap --offline
python -m pokequant speed-map --team jaylun --season 9 --regulation M-D --battle-format champions_doubles_6pick4 --top-n 50 --refresh
```

- `--season` 取正整数。跨季前核对实际规则。默认规则仍为 M-D，不能由赛季编号推出。换季后必须给出快照、刷新或自选池，不能借旧名单冒充新赛季。刷新与离线互斥，刷新、已有快照、自选池三选一。旧 `snapshot` 命令继续服务 Beat the 32 的三页历史协议。
- 快照目录为 `data/snapshots/M-编号/规则/UTC时间-指纹/`。先临时下载，校验页面日期、赛季、双打标记、连续名次和形态链接，再发布新目录。复读核验 SHA-256 和来源索引。未映射编号会终止生成并保留榜单，可在修正规则后直接重用。失败不修改已有快照。旧 `--snapshot data/raw` 也以榜单为输入，若目录另有电柱详情会显示独立的边际诊断。
- `--top-n` 在展开 Mega 前截取，榜单默认取前 50。按[图鉴号和形态编号](../data/species.json)精确匹配，只有入选的基础成员才追加规则声明的 Mega。未知键、重复映射或引擎不支持的形态报错。未知形态不可只按图鉴号退回基础形态。
- `--opponent-pool` 使用 UTF-8 TSV，列名 en 为引擎名称，zh 可选。默认全取，指定数量按文件顺序截取。只用明确列出的形态，不追加 Mega。文件未给数据日期，报告标为自定义压力集。
- 旧研究的四项逐字节基准仅适用于默认归档输入。其他输入用动态 SVG 展示单边顺风和所选对手池上界。报告、图与 HTML 都使用本次输入。实数面板不含道具，生效状态才计入讲究围巾等。每次清单保存解析后的队表、规则、实际形态、来源日期、引擎和输入指纹。

## 规则变化需要检查什么

从 [M-D 规则文件](../data/rules/m-d.json)复制一份独立配置，用 `--rules 文件路径 --regulation 规则名` 指定。当前只支持 50 级 Champions 六选四双打。规则文件是人工确认的机制声明，无法仅凭榜单证明机制一致。

| 变化 | 处理与拒绝条件 |
| --- | --- |
| 仅赛季变化 | 规则与机制已核实时，更换 season 和榜单目录 |
| 可参赛范围变化 | 新规则名必须提供非空 legal_species 英文形态白名单。逐个校验双方及我方 Mega。M-D 的 null 仅表示使用锁定引擎范围 |
| 物种或形态变化 | 用 mapping 增补 NNNN-FF 到引擎名称。mega 每行填基础形态、石头、Mega 形态、特性和显示名。unburden 指定可测试轻装的对手。我方按真实特性判定。引擎未收录时先更新上游 |
| 速度公式、新特性效果或行动机制变化 | 只识别 champions-speed-v1 和锁定引擎。机制、引擎、等级、赛制不匹配直接拒绝。更新上游、桥接、计算与边界测试并人工复核后才能登记新机制。不要沿用旧标识绕过检查 |

## 原研究的问题与边界

在 M-D 双打、50 级、Jaylun 原配不动的前提下，哪些出手顺序不依赖对手的速度投入，哪些会因一档速度、同速或一次降速而翻转？以无修正、同优先度为基准。对方选什么、行动能否成功、击杀与最终胜率不在本次评价内。

1. [输入](../data/teams/jaylun.json)固定六只与两种可切换形态。对方用[已有场景名单](../data/opponents.tsv)的 50 个形态，补喷 Y、Mega 巨金怪与 Mega 雪妖女。按名字列示，场景无权重。每个形态分减速、中性、加速三类，分别列速度点 0–32。只改变速度轴，其他项留空，不搜索六维配点。
2. [场景表](../studies/speed_map/scenarios.json)区分裸速、单边和双方顺风、降一级、顺风后降一级、麻痹、戏法空间与轻装。逐项标明状态已生效。轻装仅对大狃拉开放。假定可出招、同优先度，无其他改序效果。单独检验高优先度、同速、道具消耗和回合内重排。
3. 分开呈现已知队表、常见配置证据和不利情景。可选的本地 M-9 边际资料只用于核实哪些假设值得保留，不能将性格与速度点边际相乘。公开复跑不依赖原始页面。
4. 输出双方实数、先同后手区间及边界。相同对手跨回合沿用同一未知配置。先动观察保留同速可能，若证据相互矛盾则回到信息与场景假设，不强行猜配置。

## 验收与停止

核对八个面板、全部对手速度格与固定 Champions 引擎。用独立算术复核电柱关键点，保留同速和不可达的反例。要求各区间无重漏、行动优先度先于空间、降速不让已行动者重复出手。对照 [Case 001](case_studies/001_jaylun_vs_kike.md) 的已知内敛与未知性格两个视角。生成带输入指纹、测试证据和限制的中文报告后停止。未取得实机对照时只声称规则模型内一致。Pick Four P0 → P1 另待确认。
