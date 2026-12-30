# PokéQuant

Quantitative research for competitive Pokémon. The first study asks when reallocating stat points improves a concrete matchup enough to justify losing speed or damage.

[Latest review handoff](reports/latest.md) · [Baseline study](studies/beat_the_32/p0/report.md) · [Project status](docs/project_status.md) · [Research roadmap](docs/roadmap.md) · [API](docs/api.md)

### Run locally

Use a source checkout, Python 3.12, Node 24 and NumPy 2.3.5. Install NumPy once with `python -m pip install numpy==2.3.5`. The pinned Champions calculator is bundled under its [own MIT license](vendor/LICENSE). The core experiments use no network or account.

```sh
python -m pokequant validate --team jaylun --offline
python -m pokequant survival --offline
python -m pokequant query --input examples/batch.json --offline
python -m unittest discover -s tests -v
```

The survival command repeats study 03A, checks nine full damage distributions against the saved P0 run, and writes a new dated evidence folder and [latest summary](reports/latest.md). For a separate full P0 search, run `python -m pokequant compare --p0 --offline --budgets 0,4,8,16,free`. Its outputs go to `studies/beat_the_32/p0-replay/`, leaving the historical P0 evidence intact.

PowerShell users can switch UTF-8 on with `$env:PYTHONUTF8 = '1'`. A Python interpreter and Node need to be on PATH. Run the commands from the repository root.

### Evidence and scope

- [Team](data/teams/jaylun.json) and [P0 protocol](studies/beat_the_32/protocol.py) fix the six members, benchmarks and stress tests. [Study 03A](studies/beat_the_32/03a.json) changes starting HP only. Reports are in Chinese.
- [Engine notes](vendor/README.md) document generation 0, source and build. The bridge invokes calculateChampions directly. It keeps doubles active when only one target remains.
- [Data notes](data/README.md) explain the optional P1 snapshots. The historical environment pages and derived team matrix stay local. Two snapshot-dependent tests skip on a clean checkout. All P0 and 03A tests run without them.
- [Collaboration](docs/collaboration.md) explains how to review a run, [contributing](CONTRIBUTING.md) how to submit a change. Historical prompts or review comments cannot grant publishing authority.

Independent non-commercial research. No affiliation with the game publishers. The [MIT license](LICENSE) covers original code. Third-party code, marks and source data retain their respective terms.
