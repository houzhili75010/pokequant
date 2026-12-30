# 数据边界

### Speed Map P0.1

按[更新手册](../docs/speed_map.md)手动刷新时只请求指定赛季的一张双打榜单。原始页面、索引和新报告分别留在被 Git 忽略的 data/snapshots 与 reports/local 下。保留来源、页面标题、日期、URL 和内容指纹。不要把排名顺序或源页面作为项目许可下的公开数据。使用前请核对[站点条款](https://champs.pokedb.tokyo/terms)，避免批量及连续访问。

[形态映射](species.json)按编号排序，没有使用率、赛季排名或网页原文。基础图鉴编号参照 [Pokémon Showdown Pokédex](https://github.com/smogon/pokemon-showdown/blob/3d04c821e98f0eb57591433cd517e0a25963319e/data/pokedex.ts)，物种名与已锁定 Champions 引擎对齐。形态后缀单独核对，不能从其他图鉴中同编号的排列顺序猜测。当前没有可靠映射的例子包括 0925-01 和 0666-18。如果榜单选到它们，须先核对规则配置里的 mapping。M-9 前 50 已实际重放。没有声称所有条目都合法或所有形态都覆盖。

### 发布范围

仓库保留研究者整理的数值配置、场景、少量回归对照以及本地引擎生成的结果。公开网页的原文、原始排名表、派生的 P1 矩阵与私人提示词留在仓库之外。没有收录游戏图片、音视频或对战录像。项目的 MIT 许可仅覆盖原创代码。Smogon 编译包按其[上游声明](../vendor/LICENSE)随附许可和版权信息，构建版本见[说明](../vendor/README.md)。其他来源仅链接或注明出处，未将其数据改按项目许可证发布。

- [固定队表](teams/jaylun.json) 来自本地研究文档的 JSON，公开队伍编号 [9N8HV7LDY6](https://op.gg/zh-cn/pokemon-champions/replica-teams/9N8HV7LDY6)。未验证租借代码是否仍可用。
- 排名与两张详情均为 バトルデータベース チャンピオンズ 的 M-9 双打页面，页面标记 2026-12-30 08:29。[榜单](https://champs.pokedb.tokyo/pokemon/list?season=9&rule=1) · [电柱](https://champs.pokedb.tokyo/pokemon/show/0894-00?season=9&rule=1) · [西狮海壬](https://champs.pokedb.tokyo/pokemon/show/0730-00?season=9&rule=1)。取站点[提供的 Markdown 入口](https://champs.pokedb.tokyo/llms.txt)，本地原文见 raw。来源和抓取时间见 raw/sources.json，as_of 使用原站显示时间，样本数未披露。日文列名 H/A/B/C/D/S 对应 HP、攻击、防御、特攻、特防、速度。
- opponents.tsv 是配套的人工场景表，以图鉴号和形态号关联。中英文名、指定特性和攻击由研究者选取。每只只试一种对手主攻配置，未估计道具或性格的出现概率。排名数据与假设配置独立存储。只对两张详情的可见分项做边际统计，招式可多选。
- 招式可学性已对照 [Pokémon Showdown Champions learnsets](https://github.com/smogon/pokemon-showdown/blob/3d04c821e98f0eb57591433cd517e0a25963319e/data/mods/champions/learnsets.ts)。P0 命中率及岩崩畏缩取 [Champions 招式变更](https://github.com/smogon/pokemon-showdown/blob/3d04c821e98f0eb57591433cd517e0a25963319e/data/mods/champions/moves.ts) 与[基础招式表](https://github.com/smogon/pokemon-showdown/blob/3d04c821e98f0eb57591433cd517e0a25963319e/data/moves.ts)，交叉核对 [Serebii](https://www.serebii.net/pokemonchampions/updatedattacks.shtml)。伤害、种族值、属性和威力由固定的 Smogon Champions 版本计算。
- 失败或更新不覆盖原快照。Jaylun 的原配是已公开个案，不用于宣称事前选优。不同来源和规则的样本不可直接混合。

可选 P1 数据不随 Git 分发。遵守[站点条款](https://champs.pokedb.tokyo/terms)，用 `python -m pokequant snapshot --snapshot data/snapshots/m9` 限速读取三页，再用 `python -m pokequant compare --snapshot data/snapshots/m9 --offline` 分析。页面可能已更新，不保证能再获取旧版，缺少形态映射或版本不符时停止并核实。完全重放原 P1 需要当时的原文及来源索引。P0 和 03A 均不依赖它们。
