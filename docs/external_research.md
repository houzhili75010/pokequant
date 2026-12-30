# 外部研究审阅 · 从选出到实战决策

2026-12-30 ｜ 对照 PokéQuant [7b8c99c](https://github.com/houzhili75010/pokequant/tree/7b8c99c529de87051944ae3ef3bba643c8be8478) ｜ 仅文档审阅，研究冻结

**当前最值得保住的是玩家在揭晓前的选择和判断。** 一场提前结束的胜局可能永远看不到第四只。若想解释为何选择了某条路线，事后也无法从胜负倒推出当时的预判。先看[赛前与赛后最小记录](decision_benchmark.md#实战前先保住什么)。

| 建议优先级 | 取舍 | 决策依据 |
| --- | --- | --- |
| P0 · 现在 | 固定队表版本，私存录像、视角、真实选出和少量原始预判。定义信息截止点 | 缺标签和未来信息泄漏事后难以修补 |
| P1 · 获准重启后 | 借用已有模拟器和接口规范，先做截断复盘、动作合法性检查、速度矛盾记录和小规模配对比较 | 可直接检查一个误判有没有改变选出或首回合，不依赖训练 |
| P2 · 有数据后 | 验证条件选出、速度多峰先验、联合行动覆盖和针对人类的策略。对照对手反适应 | 有充分独立样本和可靠标签才值得拟合 |
| P3 · 长期 | 完整贝叶斯搜索、专用高速引擎、神经自博弈和五组完整对战 | 需要规则对齐、可信叶值和持续评测，先证明低成本方法的瓶颈 |

以上是建议优先级，与 [Pick Four 的 P0–P6](pick_four.md) 阶段分开。调研核对了原文、附录和指定提交中的实现，未训练、运行外部项目或独立复现天梯成绩。文中的论文数字均为原作者实验，仓库成绩为作者自述，源码链接固定到阅读的提交。不同规则、赛制、账号和抽样条件下的 Elo 不能横排。

## PokaiTrainer · 最关键的参照

Max Yu，[arXiv 2608.29197v2](https://arxiv.org/abs/2608.29197v2)，2026-09-28，[论文及附录 A–E](https://arxiv.org/pdf/2608.29197v2)。v2 有与 decoupled UCT 的对照和局部最佳回应测试。预印本末尾说明计划移除线上客户端再发布、当期权重暂缓。本次未核实到可配套复跑的作者代码、权重或更新实证。不把发布计划当现成依赖。

### 一局如何求解

**条件**（`2、4，附录 B–C）。Champions M-B，Showdown BO3，明表 OTS。按论文实际使用的可见性，种类、道具、招式、特性和性格可见，仍隐藏点数、带哪四只及本次行动。对手被假设知道我方真实点数和后排。这种单边信息让步适合压力测试，会低估隐藏我方配置的用途。输入必须以具体房间实际展示为准。

1. **预览**。六选四再选首发对，每边 15 × 6 个选项。尚未抽取隐藏四只，预览层只有一个 90 × 90 矩阵。每格指定双方选出和开局，按回合子问题估值。预算内展开部分后继，其余由叶值近似。8100 是格数，不能理解为 8100 个已有实战胜率或完整求解。预览用 160 次线性 CFR 迭代，按平均策略抽我方方案。取对方策略的四只边际与语料先验混合，结合揭晓首发，形成首回合信念。
2. **区分三种未知**。四只集合是跨回合持续的世界 w，从 15 组到首发后至多 6 组。每只的点数在世界内部保留候选混合，避免全队笛卡尔积。操作是本次同时提交的联合动作，双方两槽共同决定换入、招式和目标。行动可以透露配置，不能当作下一回合固定属性。
3. **回合**。在每个 w 下，矩阵格为同一对联合操作所有保留的随机后继价值加权和。给定公开历史和我方私有信息，我方跨 w 共用一套策略，对方可依自身世界选策略。目标近似为最大化对手回应下的加权收益下界。交替线性 CFR 用反事实遗憾更新平均策略，根 300 次、子节点 100 次。倒下补位用小矩阵，中途换入仍需考虑未公开的排队动作。有限菜单的近似均衡只对相应子问题有意义。
4. **预算**（`3、4.3，表 2、5，附录 E.1）。Rust 引擎共用机制，搜索时合并相同状态、压缩伤害分支并保留关键离散差异。2% 截断且最多 8 个结果在论文探针上保留约 97% 概率质量，尾部仍可能决定胜负。原生根我方全菜单、对方限 16，内部通常 16 × 16，为换人和特殊资源留位。PUCT 和平均策略各占一半的展开路径选择，按涉及世界数计费。算力用于少数重要分支。附录 A 首次随机开局对照有 6/500 不符。修复后同批 499/500 通过，只能算回归，不能拿来估计新样本一致率。

### 观测如何改变判断

- **初值**（§4.4、附录 C）。按已知性格从队表语料取常见点数，缺时用使用统计和性格相容度降权，再给典型配置分配 15% 权重。跨成员独立近似会丢掉队内联动。把带四只与首发的联合分布留下，才能区分「常带但少首发」和「常带且常首发」。
- **证据**。新登场排除不相容的四只。根据策略给出的行动似然与引擎重放可观测结果的概率更新候选，对没看到的动作求和。比较粗粒度 HP、倒下及可重现的出手顺序，避免用真实精确 HP 代替玩家视角。行动模型、交换道具和不完整揭示都有误差，论文对弱似然设下限。相对最佳似然 5% 的下限等参数是工程防护，不能直接变成我方规则。
- **全体失配**。如果伤害等结果能复现却没有候选能解释顺序，记录矛盾，满足可识别条件时用包含同速的绝对或相对约束补入候选，重算相容性。全体不匹配与某个候选不可能要分开处理。该补救用于部署，训练阶段未开启，缺单项收益证明。
- **跨局**。锁队 BO3 保留配置证据，每局重建选出和行动状态。自博弈优化单局，不能据此断言已经优化整组的信息交换。CTS/BO1 没有下一小局用来兑现侦察收益，同名成员可能有不同道具、特性、招式、性格和职能。新对手不得继承上一位的点数结论。

### 哪部分贡献了什么

共享网络的策略头给联合动作先验，价值头为不同世界估叶值。先用 122,804 场公开录像做行为克隆，缺完整世界标签时先学标量价值。再用 663 支队伍做 32 轮搜索自博弈，实际世界可混入终局标签，其他世界更多依赖搜索回传，可能重复强化估值偏差。作者估计该轮实验自博弈约耗 250 L40S 小时，训练约耗 15 A100 小时。启发式承担候选、剪枝与展开，CFR 处理同时选择，作用需要分拆。见 `4.5–5、表 3、附录 E。

| 论文对照 | 可支持的判断 | 对 PokéQuant 的检验 |
| --- | --- | --- |
| GREEDY 对裸策略头合计胜 71%，各搜索版胜过自身裸策略。相同搜索下克隆起点对第 32 轮仅胜 19.5% | 强简单基线、搜索和后续训练都值得分开看。没有从零训练的严格等成本对照，不能单算克隆的必要性 | 固定候选，对照规则、打分、浅搜。再固定搜索换评价器 |
| 早期配对变体加入隐藏实数摘要约改善 8–12 个百分点 | 特定对照中的信息表示有用，不能外推成动态速度模块的天梯收益 | 同一批盲题依次加入速度范围、顺序、伤害，数实际改选及误改 |
| 同网络、树和菜单，UCT 用十倍迭代，对 CFR 在 2048 局胜 51.7%。知晓策略和真实世界的局部对手对两者完整混合分别胜 83.6% 和 49.6% | 普通交手接近，针对性攻击能拉开差异。该对手看不到当次随机抽样，预览与补位仍走原代理。每种 256 局，非全局可利用性界 | 加入知道套路的反制者，区分混合、固定最高分及真实玩家。附录 E.5 中对 CFR 固定最高分的攻击胜率也达 77.7% |
| 只放宽内层菜单的变体胜原生 42.6%，同时增预算、宽度和迭代的变体胜 59.6% | 预算需匹配。扩大候选不保证变强 | 同时报告时延、漏招和固定预算下的收益 |

**线上核对**（§5.4、附录 D）。对手平均约 1320。两新账号各 75 组，原生 44–31、加算力 45–30，合计 89–61 组（95% Wilson 区间 51%–67%），小局分别 95–84、98–77。原生峰值 1492，短暂进入前 500，十组内退出。结束时分别 1376、1397，作者描述反复回到 1350–1400。决策中位耗时从 2.7 秒到 23 秒，线上没有明确拉开。另换队的 142 组单列。匹配强度会变，不能把这组胜率当随机对照。

**最有用的失败样本**。可观察回合中，对手实际单槽行动覆盖约 97%，两槽联动只覆盖 64%。根估值 Brier 0.171 优于网络的 0.214，开局仍较弱。尾部配置、遗漏的联动、早期价值偏差和单次训练随机性都限制解释。先问「漏掉哪条会推翻推荐的双打路线」。CTS 还需按体系联合考虑配置与四只，分别维护双方可见信息。直接把更多隐藏变量相乘，既会爆炸也会赋予对方错误的信息优势。

## VGC-Bench · 可借用的实验骨架

Angliss 等，[AAMAS 2026 会议版](https://www.cs.utexas.edu/~pstone/Papers/bib2html-links/angliss2026vgc.pdf) `4–5、表 2–6、8–11。[cameronangliss/vgc-bench · d79f953](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/README.md) 为本次查阅版本，不假定与论文运行时完全相同。

- **环境与录像**。poke-env 连接 Showdown，PettingZoo 封装多智能体环境。每只拼全局、阵营和自身特征，12 行，可堆叠历史帧。每槽 107 种编码含目标、换人和特殊机制，第二槽要排除同一替补等冲突。预览复用连续两次双槽换入，先首发后后排。可借[环境](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/vgc_bench/src/env.py)和[轨迹转换](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/vgc_bench/logs2trajs.py#L313-L353)思路，旧赛制含太晶等机制，动作编号和掩码须按 Champions 重新校验。70 万余场 OTS 日志只能近似恢复玩家状态。可筛分数和赢家，论文 BC 未启用这两项过滤。
- **对手池**。随机、最高威力、加权启发式、LLM、BC、PPO 自博弈 SP、从历史版本均匀抽样的 FP、按经验收益矩阵均衡抽历史策略的 Double Oracle，以及 BC 初始化的后三种，共 11 类。这里均衡的对象是代理版本，不能直接当作四只选出分布。固定对手、历史对手、专门训练的攻击者分别测基本功、遗忘和漏洞。
- **交叉对战**。五个种子，嵌套 1/4/16/64 队，常规配对汇总 1000 局，LLM 配对 100 局。共同单队测试，单队 BCSP 对 64 队 BCSP 胜 69.8%。换 72 支留出队，64 队版对单队版胜 66.9%。相近构筑仍存在。专精与陌生队泛化需分报，未验证换规则迁移。单队定向攻击者在多组接近全胜，只能展示可找到的弱点，不能测出全局最佳回应。
- **LLM 的证据边界**。表 2 中 BC 初始化后继续训练的三种方法包揽各档前三，LLM 在四档分别排第 10、8、10、10。论文用 Meta-Llama-3.1-8B-Instruct，输入局面与编号选项，无专用工具循环。未给足以匹配今天推理模型的思考预算、时限和重试成本。论文说格式错误时随机选。[实际代码](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/vgc_bench/src/llm.py#L52-L111)分槽请求，[解析及预览](https://github.com/cameronangliss/vgc-bench/blob/d79f9532947ac114dce1dda2456a590afcd375b2/vgc_bench/src/llm.py#L159-L237)逐只选，预览异常可随机补，回合解析失败给负值，首槽触发默认动作，次槽交转换器。输入 0 减一还可能命中 Python 末项。不能把所有错误都算成同分布随机，也不能据此断言前沿模型或工具组表现。

## Nolelle · 与目标环境最相近的代码

[Nolelle/pokemon-vgc-ai · 2b465ca](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/README.md#L1-L18)。[配置](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/config.py#L20-L25)为 Champions M-D 单局，[运行器](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/ladder/run_ladder.py#L1219)不接受互开队表。代码能证明存在这些路径，无法从一次提交还原账号逐局运行的所有版本。

| 环节 | 可检查的实现 | 低成本借鉴与限制 |
| --- | --- | --- |
| 选出 | [组合及首发打分](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/team_preview.py#L240-L265)考虑天气等对位。[搜索候选](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/rl/rust_search.py#L2952-L3005)结合预测、使用统计和替代配置 | 常见组合外刻意留一条改变场地或天气的反例。使用率不等于针对这六只的选出率 |
| 模拟与决策 | [可选预览搜索](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/rl/rust_search.py#L3200-L3235)函数默认 8 候选、8 世界、6 种子、3 回合。[合成分数](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/rl/rust_search.py#L3335-L3377)含期望、最差两世界均值、对数先验和改选门槛。[回合搜索](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/rl/rust_search.py#L1868-L1932)比较多世界回应和续局 | 分开报告平均、尾部和改选原因。最差两个受候选划分影响。不能说[默认加载策略](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/ladder/run_ladder.py#L1396-L1406)每局执行该搜索 |
| 速度与耐久 | [顺序记忆](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/battle_memory.py#L842-L889)避开部分优先度干扰，空间反转并保留等号。[配置更新](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/opponent_belief.py#L334-L461)结合天气、状态、道具和双向伤害，允许误差并给不匹配者小权重 | 借鉴证据分级。容忍约 2% 误差、给 0.05 等打分属于模型选择，未经校准不能当概率真值 |
| 重建与人类数据 | [状态复原](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/battle_state_replay.py#L1-L118)保留本方请求、顺序及状态指纹。[BC 监督](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/src/vgc/bc/replay_supervision.py#L1-L32)限制可观察动作 | 先区分可恢复、仅执行可见、彻底缺失。复制人类行为与评价该行为的好坏分开 |
| 版本对比 | [评估设计](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/docs/md_search_evaluation.md#L38-L57)和[离线脚本](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/offline/evaluate_md_waves.py#L31-L70)区分一般队池和实用队，交换位置、配对种子、核对完整对 | 先用同一局面比较是否改选及原因。失配、超时不得只从失败组删除 |

**成绩口径**。README 在 2026-12-29 报告资料页 1516、236 胜 134 负。12-21 的 1777 是测试期间会话显示最高值。作者说明账号混用正式和实验版，机器人对局计入方式也可能不同。两数均非独立核验的单权重稳定水平。[运行说明](https://github.com/Nolelle/pokemon-vgc-ai/blob/2b465ca1809f299140f47fb1a919e98d2e365efc/README.md#L65-L78)列出的在用版本是 v4f-sd2 Wave 4，权重未入库。缺权重、逐局配置和完整版本链，无法归因。跨季至少重核队池、先验及数据时间，跨规则再核模拟器补丁、可见性、动作掩码、特征与旧权重适用性。维护这套系统远超更新本地速度榜单的成本。

## philmantatsky · 如何让新版本接受挑战

[philmantatsky/VGC-Pokemon-Showdown-AI · 56f6710](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/README.md)。M-B。作者自述以约 1.4 万场高手对局训练人类模仿对手，Transformer 策略用 PPO 和历史联盟训练，首 100 场排位 55–45，峰值 1365。不能将账号结果归给任一可选规划器。

- [训练入口](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/vgc_bench/train.py)和[回调](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/vgc_bench/src/callback.py#L39-L78)表明对手池可给固定策略留权重并轮换历史版本。人类克隆是可重复的行为参照，也会学习录像筛选偏差。
- [候选门槛](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/evaluation/run_gate_battery.py#L1-L30)区分启发式、冻结、轮换和留出模仿对手，筛选每组 1,000 局，晋级阶段重点组每组 5,000 局。README 的 25,000 局概述不能证明每次评估都跑足。[留出检查](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/evaluation/eval_heldout.py#L1-L25)仍需核对分割前去重、玩家和队伍重叠。[上线检查](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/evaluation/guard_ladder_gate.py)还看错误与保护逻辑触发。离线先冻结基线，候选未过则保留旧版和失败记录。未来仅用独立人工新局检验离线改进是否兑现。
- [模拟桥](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/tools/exact_showdown_bridge.js#L61-L80)按分支克隆状态与随机源。[可选规划器](https://github.com/philmantatsky/VGC-Pokemon-Showdown-AI/blob/56f671086c18c585617e14c90dcccf30c3ae5bcd/vgc_bench/src/exact_planner.py#L1-L20)在 Nash 模式中逐世界求均衡再平均策略。规则转移准确不消除隐藏信息偏差。先知道对方配置再分别选最优动作，可能给出实战不可执行的乐观值。借用接口前要禁止读取私有真值和未来随机数。

## 其他参照 · 选择性阅读

| 固定来源 | 可以借鉴 | 迁移界限 |
| --- | --- | --- |
| [Hinged/Pokemon-Bot · 185d258](https://github.com/Hinged/Pokemon-Bot/blob/185d258244de631e8fd2fac125c1a05a0a8d2d70/src/ai/search.ts)，[belief](https://github.com/Hinged/Pokemon-Bot/blob/185d258244de631e8fd2fac125c1a05a0a8d2d70/src/battle/belief.ts) | 状态克隆、启发式叶值与零和求解分层 | M-C 的推断与截断树，先核规则和信息泄漏 |
| [dcabatin/Ninjask · 8a59175](https://github.com/dcabatin/Ninjask/blob/8a59175f3915771285cd16fce5d7f788610ff242/README.md) | Rust 快速模拟器对照固定随机种子，随机队与比赛队分别验一致性 | 作者的两批千例对照未在本地复跑，不能覆盖所有机制 |
| [boyd-christiansen/pkmn · 1064608](https://github.com/boyd-christiansen/pkmn/blob/1064608fa71903aba923156266ea3db3b7e17888/pipeline/damage_inferencer.py#L760-L784) | 由伤害反推可行区间，跳过有干扰的速度观测 | 旧制 Reg I 努力值和简化控速处理不能照搬到 Champions |
| [sethkarten/pokechamp · f5c359e](https://github.com/sethkarten/pokechamp/blob/f5c359e166625bc1d2955aeaf9c90188b1243550/pokechamp/llm_vgc_player.py#L120-L150)，[搜索](https://github.com/sethkarten/pokechamp/blob/f5c359e166625bc1d2955aeaf9c90188b1243550/pokechamp/minimax_optimizer.py) | 让模型提候选，程序验行动、估回应、提前退出 | 有双打适配文件不足以把单打论文成绩移入 VGC |
| [mainlymatmul 的 LLM 对战记录](https://mainlymatmul.com/blog/pokemon-llm-tournament/)，2026-11-06 | 450 场 Random Battles，每对 10 场轮换座位，显式记预测、成本 | 赛制不同，每对样本少，重试成本需另计。只借评测记录方法 |

### 让模型写程序与让模型落子

Jiayi Weng，[Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/)，2026-12-24，19 路围棋与附录 A6。作者的 6.3 Astra（max）直接对 Pachi 500 为 6/32。首版程序仅 1/512。300 轮开发、36,000 盘自弈后关掉研发模型，选定程序对 Pachi 为 384/512，对 GNU Go 10 为 279/512，对 KataGo S65M 为 64/512。对不同棋力和风格的对手，终版胜率从 12.5% 到 75%，只看 Pachi 会高估适用面。

禁用神经网络和梯度下降是为了隔离专用程序能用什么方法学。写代码的模型仍是神经网络。程序通过 MCTS、自弈、局部模式表和决策树积累统计。每轮每个外部对手用 16 对种子换色，只反馈三个胜率，开发者可看自弈，不看外部棋谱。选定版本后每个对手另外用 256 对种子。更换种子隔离了盘面，反复收到同三名对手的分数仍会适配其弱点。直接落子和程序的样本、开发成本与推理量也不同。

**本地判断**。这支持把算法研发与临场推理拆成两个预算，没有证明显式程序必胜、神经网络多余或同样结果会迁移到不完全信息双打。[五组方案](decision_benchmark.md)还应留出从未反馈过的对手、队伍和更晚时间窗。

## 对已有路线的裁决

- **保留** 15 组到 90 个方案的分层、同速边界、按揭示顺序更新、先找敏感性再估分布。外部实现支持可操作性，尚未证明 Jaylun 的特定结论。
- **修正** 合理选出数、实际携带率、对方被迫付出的代价和我方获益各用独立口径。单槽覆盖、静态压缩、模拟内胜率和账号峰值均不足以替代实战检验。
- **差异化问题** 在同一对手面前，未选的龙柱能否诱导海壬、由谁兑现收益？若人类已经知道我方会利用这种倾向，策略何时反转？哪一条速度信息值得花一个行动，工具能否在限时内减少玩家误改？这些问题可用[选出反事实](pick_four.md#拆开预览影响与利用收益)、[速度信息价值](speed_map.md#速度信息值几个行动)和[盲测](decision_benchmark.md)衔接。
