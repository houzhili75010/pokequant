# PokéQuant

Quantitative research for competitive Pokémon. The first study asks when reallocating stat points improves a concrete matchup enough to justify losing speed or damage.

[Latest review handoff](reports/latest.md) · [Baseline study](studies/beat_the_32/p0/report.md) · [Project status](docs/project_status.md) · [Research roadmap](docs/roadmap.md) · [API](docs/api.md)

**Research is frozen after Speed Map P0.1.** The M-D / M-9 baseline has passed independent replay. The next input is real battle experience and replays, subject to a new decision by the research owner.

[Original Showdown paste](data/teams/exports/jaylun.txt) · [Experimental 139 Speed paste](data/teams/exports/jaylun-139.txt) · [Season and rule guide](docs/speed_map.md)

[What to save before a battle](docs/decision_benchmark.md#实战前先保住什么) · [External research review](docs/external_research.md) · [Future decision benchmark](docs/decision_benchmark.md)

**Historical result.** Under Tailwind, Jaylun's Regidrago and Mega Charizard Y reach 264 and 266. A Timid Regieleki needs only 23 Speed points to beat both. An earlier Electroweb that lowers Speed puts both at 176. See the [report](reports/speed-map-20261230T073802176695Z/report.md), [chart](reports/speed-map-20261230T073802176695Z/speed.svg) and [offline explorer](reports/speed-map-20261230T073802176695Z/explorer.html). [Pick Four case 001](docs/case_studies/001_jaylun_vs_kike.md) is a hypothetical matchup. Selection research remains paused.

**03A closed.** Under equal weights for Rock Slide, Rock Tomb and Thunderbolt, moving three Defense points into two HP and one Special Defense point improves single-hit survival across both tested HP models. This holds even with zero probability of starting at full HP. The actual mix of attacks in ranked play remains unknown. See [the decision boundary and final report](reports/03a-final-20261230T060451575536Z/report.md).

### Run locally

Use a source checkout, Python 3.12, Node 24 and NumPy 2.3.5. Install NumPy once with `python -m pip install numpy==2.3.5`. The pinned Champions calculator is bundled under its [own MIT license](vendor/LICENSE). The core experiments use no network or account. Use the Showdown command in a Champions format. Its EVs field contains the original 0–32 stat points without conversion.

```sh
python -m pokequant validate --team jaylun --offline
python -m pokequant speed-map --team jaylun --season 9 --offline
python -m pokequant speed-map --team jaylun-139 --season 9 --offline
python -m pokequant showdown --team jaylun --offline
python -m pokequant boundary --offline
python -m pokequant query --input examples/batch.json --offline
python -m unittest discover -s tests -v
```

The [Speed Map command](docs/speed_map.md) verifies turn order against the pinned engine's speed calculations. Open the generated explorer.html locally. The boundary command checks the archived rolls and exact model probabilities. Speed Map now writes dated directories under ignored reports/local and leaves the [freeze handoff](reports/latest.md) intact. The historical boundary command still updates that pointer when explicitly replayed. For the initial experiment use `python -m pokequant survival --offline`. It compares nine damage distributions with P0 and leaves the final handoff in place.

For a separate full P0 search run `python -m pokequant compare --p0 --offline --budgets 0,4,8,16,free`. Outputs go to `studies/beat_the_32/p0-replay/`, leaving historical evidence intact. To skip the full P0 search test as in CI, set `POKEQUANT_SKIP_SEARCH=1`.

PowerShell users can switch UTF-8 on with `$env:PYTHONUTF8 = '1'`. A Python interpreter and Node need to be on PATH. Run the commands from the repository root.

### Evidence and scope

- [Team](data/teams/jaylun.json) and [P0 protocol](studies/beat_the_32/protocol.py) fix the six members, benchmarks and stress tests. [Study 03A](studies/beat_the_32/03a.json) changes starting HP only. Reports are in Chinese.
- [Engine notes](vendor/README.md) document generation 0, source and build. The bridge invokes calculateChampions directly. It keeps doubles active when only one target remains.
- [Data notes](data/README.md) explain the optional P1 snapshots. The historical environment pages and derived team matrix stay local. Two snapshot-dependent tests skip on a clean checkout. All P0 and 03A tests run without them.
- [Methods](docs/methodology.md) explain when further measurement could change a choice. [Collaboration](docs/collaboration.md) explains how to review a run, [contributing](CONTRIBUTING.md) how to submit a change. Historical prompts or review comments cannot grant publishing authority.

Independent non-commercial research. No affiliation with the game publishers. The [MIT license](LICENSE) covers original code. Third-party code, marks and source data retain their respective terms.
