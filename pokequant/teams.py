"""Shared Champions team inputs and Showdown export. Never modify the source sheet."""

import re
from dataclasses import dataclass
from pathlib import Path

from .engine import COMMIT, ROOT
from .io import read
from .rules import NATURES, STATS, validate_sp

REGISTRY = ROOT / "data/teams/variants.json"
FORMAT = "champions_doubles_6pick4"


@dataclass(frozen=True)
class Rules:
    regulation: str
    battle_format: str
    level: int
    mechanics: str
    engine: str
    legal_species: list | None
    unburden: list
    mega: list
    mapping: dict

    @property
    def status(self):
        scope = "显式形态白名单" if self.legal_species else "引擎收录范围"
        return f"已核对机制版本 · {scope} · 未认证赛季合法性"

    def check_species(self, name):
        if self.legal_species is not None and name not in self.legal_species:
            raise ValueError(f"Outside {self.regulation} allowlist: {name}")


def load_rules(regulation, battle_format=FORMAT, path=None):
    if not re.fullmatch(r"[A-Za-z0-9-]+", regulation):
        raise ValueError("Invalid regulation")
    path = path or ROOT / "data/rules" / (regulation.lower() + ".json")
    if not path.is_file():
        raise ValueError(f"Unsupported regulation {regulation}: review rules and upstream engine")
    rules = Rules(**read(path))
    if (
        rules.regulation != regulation
        or rules.battle_format != battle_format
        or battle_format != FORMAT
        or rules.level != 50
        or rules.mechanics != "champions-speed-v1"
        or rules.engine != COMMIT
    ):
        raise ValueError("Unsupported format, mechanics or engine: manual review required")
    if rules.legal_species is None and regulation != "M-D":
        raise ValueError("New regulations require a reviewed legal_species allowlist")
    if rules.legal_species is not None and (
        not isinstance(rules.legal_species, list) or not rules.legal_species
    ):
        raise ValueError("Expected nonempty legal_species")
    if (
        not isinstance(rules.mapping, dict)
        or not isinstance(rules.unburden, list)
        or not isinstance(rules.mega, list)
    ):
        raise ValueError("Invalid form mappings")
    if any(
        not re.fullmatch(r"\d{4}-\d{2}", key) or not isinstance(value, str) or not value
        for key, value in rules.mapping.items()
    ):
        raise ValueError("Use pokemon_key NNNN-FF and an exact engine species name")
    if any(
        not isinstance(row, list) or len(row) != 5 or not all(isinstance(v, str) and v for v in row)
        for row in rules.mega
    ):
        raise ValueError("Mega rows must contain base, item, form, ability and label")
    if len({(x[0], x[1]) for x in rules.mega}) != len(rules.mega):
        raise ValueError("Duplicate Mega mapping")
    return rules, path


def team_input(key, rules):
    variants = read(REGISTRY)
    entry = variants.get(key)
    path = REGISTRY.parent / entry["file"] if entry else Path(key)
    team = read(path)
    if (team["format"], team["level"], team["sp_order"]) != (
        rules.battle_format,
        rules.level,
        STATS,
    ):
        raise ValueError("Wrong team format, level or stat order")
    if team["regulation"] != rules.regulation and not rules.legal_species:
        raise ValueError("Team regulation mismatch")
    label = entry["label"] if entry else team["id"]
    if not re.fullmatch(r"[\w .-]+", label):
        raise ValueError("Invalid team label")
    members = team["team"]
    names = {m["species"] for m in members}
    if len(members) != 6 or len(names) != 6:
        raise ValueError("Expected six distinct members")
    changes = entry.get("patch", {}) if entry else {}
    if changes.keys() - names:
        raise ValueError("Unknown team patch target")
    items = set()
    for m in members:
        patch = changes.get(m["species"], {})
        if "species" in patch:
            raise ValueError("Use a new team file for species changes")
        m.update(patch)
        if set(m) != {"species", "item", "ability", "nature", "sp", "moves"}:
            raise ValueError("Unexpected team fields")
        rules.check_species(m["species"])
        validate_sp(m["sp"])
        if m["item"] and m["item"] in items:
            raise ValueError("Duplicate team item")
        items.add(m["item"])
        if (
            m["nature"] not in NATURES
            or not isinstance(m["moves"], list)
            or len(m["moves"]) != 4
            or len(set(m["moves"])) != 4
        ):
            raise ValueError("Invalid nature or move list")
        for field in [m["species"], m["ability"], *m["moves"], m["item"] or "none"]:
            if not field or any(c in field for c in "\n\r|@"):
                raise ValueError("Invalid export field")
    return label, members, path


def team_forms(members, rules):
    forms = members.copy()
    for m in members:
        for base, item, name, ability, _ in rules.mega:
            if (m["species"], m["item"]) == (base, item):
                rules.check_species(name)
                forms.append(dict(m, species=name, ability=ability))
    if len(set(m["species"] for m in forms)) != len(forms):
        raise ValueError("Duplicate resulting form")
    return forms


def showdown(engine, members, rules):
    sets = []
    for m in team_forms(members, rules):
        engine(m)
    for m in members:
        for move in m["moves"]:
            engine(m, move=move)
        lines = [
            m["species"] + (" @ " + m["item"] if m["item"] else ""),
            "Ability: " + m["ability"],
            f"Level: {rules.level}",
        ]
        points = [
            f"{v} {k}" for k, v in zip(("HP", "Atk", "Def", "SpA", "SpD", "Spe"), m["sp"]) if v
        ]
        if points:
            lines.append("EVs: " + " / ".join(points))
        lines.append(m["nature"] + " Nature")
        lines.extend("- " + move for move in m["moves"])
        sets.append("\n".join(lines))
    return "\n\n".join(sets) + "\n"
