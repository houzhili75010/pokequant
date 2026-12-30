"""Resolve one explicit source. The historical pool never substitutes for a failed refresh."""

import csv
from dataclasses import dataclass
from pathlib import Path

from pokequant.engine import ROOT
from pokequant.io import digest, read
from pokequant.pokedb import ranking, refresh
from pokequant.teams import REGISTRY, Rules, load_rules, team_forms, team_input

HERE = Path(__file__).parent
DEFAULT = read(HERE / "baseline.json")
IDS = ROOT / "data/species.json"
SNAPSHOTS = ROOT / "data/snapshots"


@dataclass
class Study:
    rules: Rules
    season: int
    team: str
    members: list
    pool: dict
    names: dict
    source: dict
    top_n: int
    files: dict
    baseline: bool


def pool_table(path, limit=None):
    labels = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            name = row["en"].strip()
            if not name or name in labels:
                raise ValueError(f"Blank or duplicate species: {name}")
            labels[name] = (row.get("zh") or name).strip()
            if len(labels) == limit:
                break
    if not labels or limit is not None and len(labels) != limit:
        raise ValueError("Invalid opponent pool size")
    return labels


def resolve(
    *,
    team=None,
    season=None,
    regulation=None,
    battle_format=None,
    rules_file=None,
    opponent_pool=None,
    top_n=None,
    snapshot=None,
    download=False,
    root=SNAPSHOTS,
):
    season = DEFAULT["season"] if season is None else season
    regulation = regulation or DEFAULT["regulation"]
    battle_format = battle_format or DEFAULT["battle_format"]
    if type(season) is not int or season < 1 or (top_n is not None and top_n < 1):
        raise ValueError("Expected positive season and top_n")
    if sum(bool(x) for x in (opponent_pool, snapshot, download)) > 1:
        raise ValueError("Choose one of --opponent-pool, --snapshot or --refresh")
    rules, rpath = load_rules(regulation, battle_format, rules_file)
    key = team or DEFAULT["team"]
    label, members, tpath = team_input(key, rules)
    base = ROOT / DEFAULT["opponent_pool"]
    labels = pool_table(base)
    labels.update({item[2]: item[4] for item in rules.mega})
    limit = top_n if top_n is not None else DEFAULT["top_n"]
    hist = False
    files = dict(rules=rpath, team=tpath, variants=REGISTRY, labels=base, catalog=IDS)
    if download:
        snapshot = refresh(root, season, regulation, limit)
        print(f"snapshot: {snapshot}")
    if snapshot:
        keys, source = ranking(snapshot, season, regulation, limit)
        mapping = read(IDS) | rules.mapping
        missing = [k for k in keys if k not in mapping]
        if missing:
            raise ValueError("Missing form mapping (review rules.mapping): " + ", ".join(missing))
        opponents = {mapping[k]: labels.get(mapping[k], mapping[k]) for k in keys}
        if len(opponents) != limit:
            raise ValueError("Multiple ranking keys map to one form, review mapping")
        title = (snapshot / "list.md").read_text("utf8").splitlines()[0].lstrip("# ")
        source = dict(
            source,
            kind="ranking",
            title=title,
        )
        files.update(list_page=snapshot / "list.md", source_index=snapshot / "sources.json")
    elif opponent_pool:
        opponents = pool_table(opponent_pool, top_n)
        limit = len(opponents)
        files["pool"] = opponent_pool
        source = dict(kind="custom", as_of="未提供（自定义压力集）", sha256=digest(opponent_pool))
    else:
        if season != DEFAULT["season"] or regulation != DEFAULT["regulation"]:
            raise ValueError(
                "No matching built-in pool. Choose --snapshot, --refresh or --opponent-pool"
            )
        opponents = pool_table(base, limit)
        source = dict(
            kind="baseline",
            as_of=DEFAULT["as_of"],
            sha256=digest(base),
            ranking_sha256=DEFAULT["ranking_sha256"],
        )
        hist = key == DEFAULT["team"] and not rules_file and limit == DEFAULT["top_n"]
        if hist:
            original = DEFAULT["fingerprints"]
            for path in (base, tpath, HERE / "scenarios.json"):
                if digest(path) != original[path.relative_to(ROOT).as_posix()]:
                    raise ValueError(
                        "Historical input changed. Use a separate team or opponent pool"
                    )
    labels.update(opponents)
    # Custom tables name the exact forms. Ranked pools expand only selected parents.
    if not opponent_pool:
        for parent, _, form, _, zh in rules.mega:
            if parent in opponents and (rules.legal_species is None or form in rules.legal_species):
                opponents[form] = zh
    for name in opponents:
        rules.check_species(name)
    forms = team_forms(members, rules)
    for m in forms:
        labels.setdefault(m["species"], m["species"])
    return Study(
        rules,
        season,
        label,
        forms,
        dict(sorted(opponents.items())),
        labels,
        source,
        limit,
        files,
        hist,
    )
