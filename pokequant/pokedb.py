"""Parse the three public Markdown pages. Never infer a different season or joint set."""

import csv
import re
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

from .io import digest, read, save, table
from .rules import validate_sp

SITE = "https://champs.pokedb.tokyo/pokemon/"
SOURCE = "バトルデータベース チャンピオンズ"
# Defaults belong to the frozen Beat the 32 P1 interface only.
P1 = (9, "M-D")
PAGES = {"0894-00": "show/0894-00", "0730-00": "show/0730-00", "list": "list"}
SECTIONS = {
    "採用技": "move",
    "特性": "ability",
    "能力補正（性格）": "nature",
    "持ち物": "item",
    "能力ポイント配分": "sp",
}


def metadata(path, retrieved, season=P1[0], regulation=P1[1]):
    text = path.read_text("utf8")
    url = SITE + PAGES[path.stem] + f"?season={season}&rule=1"
    lines = text.splitlines()
    if (
        len(lines) < 3
        or f"シーズンM-{season}（ダブルバトル）" not in lines[0]
        or url not in lines[2]
    ):
        raise ValueError("Wrong season, rule, language or page")
    match = re.search(r"更新日時: (\d{4}-\d\d-\d\d \d\d:\d\d)", text)
    if not match:
        raise ValueError("Missing data date")
    stamp = match[1]
    datetime.strptime(stamp, "%Y-%m-%d %H:%M")
    return dict(
        source=SOURCE,
        url=url,
        retrieved_at=retrieved,
        as_of=stamp,
        regulation=regulation,
        season=f"M-{season}",
        format="ranked doubles",
        sample="rank order"
        if path.stem == "list"
        else "trainers using species, top listed choices",
        n=None,
        parser="1.0",
        sha256=digest(path),
    )


def fetch(folder, season=P1[0], regulation=P1[1]):
    """Explicit refresh to a new directory only. Cache successes, log errors."""
    folder.mkdir(parents=True, exist_ok=True)
    index = folder / "sources.json"
    sources = read(index) if index.exists() else {}
    for key, part in PAGES.items():
        path = folder / (key + ".md")
        if key in sources:
            if metadata(path, sources[key]["retrieved_at"], season, regulation) != sources[key]:
                raise ValueError(path)
            continue
        url = SITE + part + f".md?season={season}&rule=1"
        try:
            time.sleep(3)
            with urlopen(url, timeout=20) as r, path.open("xb") as dest:
                dest.write(r.read())
            sources[key] = metadata(
                path, datetime.now(timezone.utc).isoformat(), season, regulation
            )
            save(index, sources)
        except Exception as exc:
            with (folder / "failures.log").open("a", encoding="utf8") as f:
                print(datetime.now(timezone.utc), url, exc, file=f)
            raise


def ranking(folder, season, regulation, top_n):
    path = folder / "list.md"
    source = read(folder / "sources.json")["list"]
    if metadata(path, source["retrieved_at"], season, regulation) != source:
        raise ValueError("Ranking fingerprint, season or regulation mismatch")
    keys = []
    for line in path.read_text("utf8").splitlines():
        if not re.match(r"^\|\s*\d+\s*\|", line):
            continue
        parts = line.strip("|").split("|")
        if len(parts) != 3:
            raise ValueError(f"Malformed ranking at {len(keys) + 1}")
        rank, link, key = map(str.strip, parts)
        target = SITE + f"show/{key}.md?season={season}&rule=1"
        if (
            rank != str(len(keys) + 1)
            or key in keys
            or not re.fullmatch(r"\d{4}-\d\d", key)
            or not link.endswith(f"]({target})")
        ):
            raise ValueError(f"Inconsistent rank or form {rank}: {key}")
        keys.append(key)
        if len(keys) == top_n:
            break
    if len(keys) != top_n:
        raise ValueError(f"Requested {top_n} ranks, found {len(keys)}")
    return keys, source


def refresh(root, season, regulation, top_n):
    """Fetch only the requested doubles leaderboard, never rewrite a prior snapshot."""
    if (
        type(season) is not int
        or season < 1
        or type(top_n) is not int
        or top_n < 1
        or not re.fullmatch(r"[A-Za-z0-9-]+", regulation)
    ):
        raise ValueError("Expected positive season and top_n, and a regulation ID")
    parent = root / f"M-{season}" / regulation
    parent.mkdir(parents=True, exist_ok=True)
    url = SITE + f"list.md?season={season}&rule=1"
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        folder = Path(tmp) / "ranking"
        folder.mkdir()
        path = folder / "list.md"
        with urlopen(url, timeout=20) as r:
            path.write_bytes(r.read())
        now = datetime.now(timezone.utc)
        meta = metadata(path, now.isoformat(), season, regulation)
        save(folder / "sources.json", {"list": meta})
        ranking(folder, season, regulation, top_n)
        dest = parent / (now.strftime("%Y%m%dT%H%M%S%fZ") + "-" + meta["sha256"][:12])
        folder.rename(dest)
    return dest


def parse_sp(label):
    parts = {}
    for token in label.split():
        if not re.fullmatch("[HABCDS][0-9]+", token) or token[0] in parts:
            raise ValueError(label)
        parts[token[0]] = int(token[1:])
    sp = [parts.get(k, 0) for k in "HABCDS"]
    validate_sp(sp)
    return sp


def parse_detail(text, key):
    out = []
    for title, kind in SECTIONS.items():
        block = text.split("## " + title + "\n", 1)[1].split("\n## ", 1)[0]
        rows = re.findall(r"^\| (\d+) \| ([^|]+?) \| ([\d.]+)% \|", block, re.M)
        if not rows or len({x[1] for x in rows}) != len(rows):
            raise ValueError(title)
        for i, (rank, label, rate) in enumerate(rows, 1):
            if int(rank) != i or not 0 <= float(rate) <= 100:
                raise ValueError(label)
            out.append(
                dict(
                    key=key,
                    kind=kind,
                    rank=i,
                    label=label,
                    percent=float(rate),
                    sp=parse_sp(label) if kind == "sp" else None,
                )
            )
        if kind != "move" and sum(float(x[2]) for x in rows) > 100 + 0.05 * len(rows) + 1e-6:
            raise ValueError(title)
    return out


def normalize(data, raw=None):
    raw = raw or data / "raw"
    sources = read(raw / "sources.json")
    for key in PAGES:
        if metadata(raw / (key + ".md"), sources[key]["retrieved_at"]) != sources[key]:
            raise ValueError("Snapshot mismatch " + key)
    if len({x["as_of"] for x in sources.values()}) != 1:
        raise ValueError("Mixed updates")
    with (data / "opponents.tsv").open(encoding="utf8") as f:
        notes = {r["key"]: r for r in csv.DictReader(f, delimiter="\t")}
    ranking = []
    for rank, jp, key in re.findall(
        r"^\| (\d+) \| \[([^\]]+)\].*? \| (\d{4}-\d\d) \|",
        (raw / "list.md").read_text("utf8"),
        re.M,
    )[:50]:
        if int(rank) != len(ranking) + 1 or key in [r["key"] for r in ranking]:
            raise ValueError(rank)
        ranking.append(dict(rank=int(rank), jp=jp, form="base", **notes[key]))
    if len(ranking) != 50:
        raise ValueError("Missing ranks")
    details = []
    for key in ("0894-00", "0730-00"):
        text = (raw / (key + ".md")).read_text("utf8")
        row = ranking[int(re.search(r"使用率順位: (\d+)位", text)[1]) - 1]
        if key != row["key"] or row["jp"] not in text.splitlines()[0]:
            raise ValueError("Detail mismatch")
        details.extend(parse_detail(text, key))
    dest = data / "normalized"
    dest.mkdir(exist_ok=True)
    table(
        dest / "ranking.csv",
        ({k: v for k, v in r.items() if k not in ("move", "ability")} for r in ranking),
    )
    table(dest / "marginals.csv", (x for x in details if x["kind"] != "sp"))
    table(dest / "spreads.csv", (x for x in details if x["kind"] == "sp"))
    return ranking, details, sources


def intersection(p, q):
    return max(0, p + q - 100), min(p, q)
