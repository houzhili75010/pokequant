"""P0.1 maintenance checks. All season changes below are synthetic, never real rankings."""

import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pokequant.engine import ROOT, Engine
from pokequant.io import digest, read, save
from pokequant.pokedb import SITE, refresh
from pokequant.teams import REGISTRY, load_rules, showdown, team_input
from studies.speed_map.inputs import DEFAULT, resolve
from studies.speed_map.run import execute


def fixture(season, keys):
    query = f"?season={season}&rule=1"
    lines = [
        f"# SYNTHETIC シーズンM-{season}（ダブルバトル）",
        "",
        f"> {SITE}list{query}",
        "- 更新日時: 2001-02-03 04:05",
    ]
    for i, key in enumerate(keys, 1):
        lines.append(f"| {i} | [Fixture]({SITE}show/{key}.md{query}) | {key} |")
    return io.BytesIO("\n".join(lines).encode("utf8"))


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_map(self, **kwargs):
        return execute(output=self.dir / "runs", **kwargs)

    def snapshot(self, season, keys):
        with patch("pokequant.pokedb.urlopen", return_value=fixture(season, keys)) as fetch:
            dest = refresh(self.dir / "snapshots", season, "M-D", len(keys))
            fetch.assert_called_once_with(f"{SITE}list.md?season={season}&rule=1", timeout=20)
        return dest

    def test_original_bytes(self):
        original = ROOT / "reports" / DEFAULT["run"]
        out = self.run_map(team="jaylun", season=9)
        for name in ["speeds.csv", "intervals.csv", "speed.svg", "explorer.html"]:
            self.assertEqual(digest(out / name), digest(original / name), name)
        panels = read(out / "manifest.json")["resolved_team"]
        self.assertEqual(len(panels), 8)
        with Engine() as engine:
            self.assertEqual(
                [engine(m)["stats"]["spe"] for m in panels], [184, 132, 133, 172, 134, 80, 133, 178]
            )

    def test_variant_changes_order(self):
        out = self.run_map(team="jaylun-139", season=9)
        with (out / "intervals.csv").open(encoding="utf-8-sig") as f:
            rows = [
                r
                for r in csv.DictReader(f)
                if r["member"] == "Charizard-Mega-Y"
                and r["opponent"] == "Regieleki"
                and r["nature"] == "加速"
                and r["scene"] == "wind"
            ]
        self.assertEqual(
            [(r["speed"], r["sp_to"], r["order"]) for r in rows], [("278", "32", "先手")]
        )
        self.assertIn("喷火龙 Y | 139 | 278", (out / "report.md").read_text("utf8"))
        self.assertNotIn("Jaylun 原配", (out / "explorer.html").read_text("utf8"))
        self.assertEqual(resolve().members[2]["sp"][-1], 13)

    def test_showdown_matches_registered_files(self):
        rules, _ = load_rules("M-D")
        with Engine() as engine:
            for key in read(REGISTRY):
                _, members, _ = team_input(key, rules)
                text = showdown(engine, members, rules)
                self.assertEqual(
                    text, (REGISTRY.parent / "exports" / (key + ".txt")).read_text("utf8")
                )
                self.assertEqual(text.count("Level: 50"), 6)
                self.assertEqual(text.count("\n- "), 24)
                self.assertIn("Charizard @ Charizardite Y", text)
                self.assertNotIn("Charizard-Mega-Y", text)
                self.assertIn("19 Spe" if key == "jaylun-139" else "13 Spe", text)

    def test_exact_custom_pool_and_custom_team(self):
        pool = self.dir / "test.tsv"
        pool.write_text("en\tzh\nGarchomp\t地龙\n", "utf8")
        team = read(REGISTRY.parent / "jaylun.json")
        team["id"] = "fixture"
        team["team"][0]["nature"] = "Bold"
        team["team"][2]["item"] = "Choice Scarf"
        save(self.dir / "new.json", team)
        out = self.run_map(team=str(self.dir / "new.json"), opponent_pool=pool)
        manifest = read(out / "manifest.json")
        self.assertEqual(manifest["opponents"], {"Garchomp": "地龙"})
        self.assertEqual(len(manifest["resolved_team"]), 7)
        html = (out / "explorer.html").read_text("utf8")
        self.assertNotIn("Jaylun", html)
        self.assertIn("fixture", html)
        self.assertNotIn("Regieleki", html)
        with self.assertRaises(ValueError):
            resolve(opponent_pool=pool, top_n=2)

    def test_synthetic_refresh_replaces_members_and_preserves_seasons(self):
        old = self.snapshot(701, ["0894-00", "0006-00"])
        before = digest(old / "list.md")
        with patch("pokequant.pokedb.urlopen", return_value=fixture(702, ["0979-00", "0026-01"])):
            out = self.run_map(season=702, top_n=2, download=True, root=self.dir / "snapshots")
        self.assertEqual(digest(old / "list.md"), before)
        self.assertEqual(len(list((self.dir / "snapshots").rglob("list.md"))), 2)
        first = resolve(snapshot=old, season=701, top_n=1)
        self.assertEqual(list(first.pool), ["Regieleki"])
        self.assertIn("Charizard-Mega-Y", resolve(snapshot=old, season=701, top_n=2).pool)
        self.assertEqual(
            set(read(out / "manifest.json")["opponents"]), {"Annihilape", "Raichu-Alola"}
        )
        report = (out / "report.md").read_text("utf8")
        self.assertIn("SYNTHETIC", report)
        for text in ["M-702", "2001-02-03 04:05", "M-D", "champions-speed-v1"]:
            self.assertIn(text, report)
        self.assertIn("Annihilape", (out / "speeds.csv").read_text("utf8"))
        with self.assertRaises(ValueError):
            resolve(snapshot=old, season=702, top_n=1)
        with self.assertRaises(ValueError):
            resolve(season=702)
        (old / "list.md").write_text("broken", "utf8")
        with self.assertRaises(ValueError):
            resolve(snapshot=old, season=701, top_n=1)

    def test_snapshot_failure_isolation(self):
        old = self.snapshot(701, ["0006-00"])
        fingerprint = digest(old / "list.md")
        for error in (TimeoutError("offline"), ValueError("bad response")):
            with (
                patch("pokequant.pokedb.urlopen", side_effect=error),
                self.assertRaises(type(error)),
            ):
                self.run_map(season=701, download=True, root=self.dir / "snapshots", top_n=1)
        with (
            patch("pokequant.pokedb.urlopen", return_value=fixture(703, ["0006-00"])),
            self.assertRaises(ValueError),
        ):
            refresh(self.dir / "snapshots", 701, "M-D", 1)
        self.assertFalse((self.dir / "runs").exists())
        self.assertEqual(digest(old / "list.md"), fingerprint)
        self.assertEqual(list((self.dir / "snapshots").rglob("list.md")), [old / "list.md"])

    def test_rule_guards(self):
        for kwargs in (
            dict(regulation="SYNTHETIC"),
            dict(battle_format="singles"),
            dict(top_n=0),
            dict(season=-1),
        ):
            with self.assertRaises(ValueError):
                resolve(**kwargs)
        _, file = load_rules("M-D")
        new = self.dir / "rules.json"
        for field in ["engine", "mechanics", "level"]:
            save(new, read(file) | {field: "unreviewed"})
            with self.assertRaisesRegex(ValueError, "manual review"):
                resolve(rules_file=new)
        # Synthetic restriction, no assertion about real seasons.
        names = [m["species"] for m in resolve().members]
        save(new, read(file) | dict(regulation="TEST", legal_species=names))
        pool = self.dir / "restricted.tsv"
        pool.write_text("en\nCharizard\n", "utf8")
        selection = resolve(regulation="TEST", rules_file=new, opponent_pool=pool)
        self.assertEqual(list(selection.pool), ["Charizard"])
        pool.write_text("en\nGarchomp\n", "utf8")
        with self.assertRaisesRegex(ValueError, "allowlist"):
            resolve(regulation="TEST", rules_file=new, opponent_pool=pool)

    def test_synthetic_rule_changes_report_and_mega_pool(self):
        _, file = load_rules("M-D")
        new = self.dir / "test.json"
        members = [m["species"] for m in resolve().members]
        save(new, read(file) | dict(regulation="TEST", legal_species=members))
        folder = self.dir / "season"
        with patch("pokequant.pokedb.urlopen", return_value=fixture(701, ["0006-00"])):
            source = refresh(folder, 701, "TEST", 1)
        out = self.run_map(season=701, snapshot=source, regulation="TEST", rules_file=new, top_n=1)
        self.assertEqual(
            set(read(out / "manifest.json")["opponents"]), {"Charizard", "Charizard-Mega-Y"}
        )
        for name in ("report.md", "explorer.html", "speed.svg"):
            text = (out / name).read_text("utf8")
            self.assertIn("TEST", text)
            self.assertNotIn("M-D", text)

    def test_unknown_form_fails_closed(self):
        folder = self.snapshot(701, ["9999-99"])
        with self.assertRaisesRegex(ValueError, "9999-99"):
            resolve(season=701, snapshot=folder, top_n=1)
        _, file = load_rules("M-D")
        rules = self.dir / "rules.json"
        save(rules, read(file) | dict(mapping={"9999-99": "Unsupported-Mega"}))
        with self.assertRaisesRegex(ValueError, "Unsupported-Mega"):
            self.run_map(season=701, snapshot=folder, top_n=1, rules_file=rules)
        self.assertFalse((self.dir / "runs").exists())
