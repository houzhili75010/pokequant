import platform
import subprocess
from datetime import datetime, timezone
from time import perf_counter

import numpy as np

from pokequant.engine import COMMIT, DIGEST, ROOT, Engine
from pokequant.io import digest, save, table
from pokequant.pokedb import normalize

from .analysis import curves, detail, heatmap
from .matrix import matrix, summarize
from .protocol import BASELINES, LINES, POLICY, PROBES, validate
from .report import render
from .search import lookup, solve


def run(budgets, p0=False, raw=None):
    start = perf_counter()
    directory = ROOT / "studies/beat_the_32"
    out = directory / ("p0-replay" if p0 else "results")
    out.mkdir(exist_ok=True)
    data = ROOT / "data"
    with Engine() as engine:
        panels = validate(engine)
        front, chosen, thresholds, search = solve(engine, budgets)
        table(out / "candidates.csv", front)
        bulk, upgrades = heatmap(out, lookup(engine))
        result, changes, by_sp = detail(engine, out, front, thresholds, chosen, upgrades)
        curves(engine, out)
        meta = None
        if not p0:
            ranking, details, sources = normalize(data, raw)
            cells = matrix(engine, ranking, out, upgrades)
            summary = list(summarize(cells))
            table(out / "coverage.csv", summary)
            meta = cells, summary, details, sources
        files = [
            data / "teams/jaylun.json",
            ROOT / "pokequant/bridge.cjs",
            *directory.glob("*.py"),
            *(ROOT / "pokequant").glob("*.py"),
        ]
        if meta:
            files.extend([data / "opponents.tsv", directory / "matrix.html"])
        manifest = dict(
            study="beat_the_32",
            time=datetime.now(timezone.utc).isoformat(),
            python=platform.python_version(),
            numpy=np.__version__,
            node=subprocess.check_output(["node", "--version"], text=True).strip(),
            engine=dict(commit=COMMIT, sha256=DIGEST, generation=0, entry="calculateChampions"),
            inputs={str(f.relative_to(ROOT).as_posix()): digest(f) for f in sorted(files)},
            sources=meta[-1] if meta else None,
            base=BASELINES,
            team=panels,
            search=search,
            budget_origin="B32",
            neighborhood_origin="Jaylun",
            bulk=bulk,
            policy=POLICY,
            lines=LINES,
            probes=PROBES,
            bulk_upgrades=upgrades,
            matrix_cells=len(cells) if meta else 0,
            cache=engine.cached.cache_info()._asdict(),
        )
        render(engine, out, manifest, front, chosen, thresholds, result, changes, by_sp, meta)
        manifest["seconds"] = round(perf_counter() - start, 3)
        save(out / "manifest.json", manifest)
    print(out / "report.md")
    print(
        f"{search['space']:,} builds | {len(front)} frontier rows | {manifest['matrix_cells']} matrix cells | {manifest['seconds']}s"
    )
