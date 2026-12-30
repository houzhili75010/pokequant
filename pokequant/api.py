"""Offline v1 batch API for registered Champions studies."""

import json

from .coverage import after_hit
from .engine import COMMIT, DIGEST, Engine
from .rules import speed


def member(request):
    from studies.beat_the_32.conditional import BUILDS
    from studies.beat_the_32.protocol import BASELINES, MEMBERS, TEAM, mega

    if request.get("team", "jaylun") not in ("jaylun", TEAM["id"]):
        raise ValueError("Unknown team")
    name = request["member"].casefold()
    if name in ("喷火龙", "リザードン"):
        name = "charizard"
    i = next((i for i, m in enumerate(MEMBERS) if m["species"].casefold() == name), None)
    if i is None:
        raise ValueError("Unknown member")
    p = MEMBERS[i].copy()
    form = request.get("form", "base")
    if form == "mega":
        p = mega(p)
    elif form != "base":
        raise ValueError("Unknown form")
    build = request.get("build", "jaylun")
    if build == "B32":
        p["sp"] = BASELINES[i]
    elif build == "tweak" and name == "charizard":
        p["sp"] = BUILDS[build]
    elif build != "jaylun":
        raise ValueError("Unsupported build")
    return p


def evaluate(engine, request):
    from studies.beat_the_32.protocol import PROBES, scene

    if not isinstance(request, dict):
        raise ValueError("Expected JSON object")
    op = request["op"]
    if op not in ("stats", "speed", "damage", "optimize"):
        raise ValueError("Unknown op")
    extras = {
        "stats": set(),
        "speed": {"stage", "wind", "unburden", "paralysis"},
        "damage": {"scenario", "hp"},
        "optimize": {"budget"},
    }
    if request.keys() - ({"op", "team", "member", "form", "build"} | extras[op]):
        raise ValueError("Unexpected fields")
    p = member(request)
    if op == "stats":
        return dict(pokemon=p, **engine(p))
    if op == "speed":
        flags = {k: request[k] for k in extras[op] if k in request}
        if type(flags.get("stage", 0)) is not int or any(
            type(v) is not bool for k, v in flags.items() if k != "stage"
        ):
            raise ValueError("Invalid speed modifiers")
        if flags.get("unburden") and p["ability"] != "Unburden":
            raise ValueError("Unburden not available")
        base = engine(p)["stats"]["spe"]
        return dict(pokemon=p, raw=base, speed=speed(base, **flags))
    if p["species"] != "Charizard-Mega-Y":
        raise ValueError("Choose member Charizard and form mega")
    if op == "optimize":
        from studies.beat_the_32.search import solve

        if "build" in request:
            raise ValueError("Optimization always starts from B32")
        b = str(request["budget"])
        if b not in ("0", "4", "8", "16", "free"):
            raise ValueError("Unsupported budget")
        front, picks, _, run = solve(engine, [b])
        return dict(front=front, choice=picks.get(b), summary=run["budgets"][0])
    probe = next((x for x in PROBES if x[0] == request["scenario"]), None)
    if probe is None:
        raise ValueError("Unknown P0 scenario")
    r = scene(engine, p["sp"], probe)
    query = r["input"]
    if "hp" in request:
        if probe[7] or type(request["hp"]) is not int or request["hp"] < 1:
            raise ValueError("Use positive integer target HP with an unchipped scenario")
        query["d"]["curHP"] = request["hp"]
        r = engine(**query)
    left = [after_hit(r["hp"], d, r["maxhp"], query["d"].get("item", "")) for d in r["rolls"]]
    ko = left.count(0) / 16
    combined = ko * probe[6] / 100
    return dict(
        input=query,
        critical=False,
        accuracy=probe[6],
        rolls=r["rolls"],
        range=[min(r["rolls"]), max(r["rolls"])],
        hp=r["hp"],
        remaining=left,
        hit=dict(ko=ko, survival=1 - ko),
        including_miss=dict(ko=combined, survival=1 - combined),
        attacker_stats=r["atk"],
        defender_stats=r["def"],
        modifiers=r["modifiers"],
    )


def query(requests):
    """One dict or a list of dicts. Batch errors are isolated, results retain order."""

    def one(e, req):
        context = dict(
            request=req,
            version=1,
            regulation="M-D",
            level=50,
            format="doubles",
            engine=COMMIT,
            sha256=DIGEST,
        )
        try:
            return dict(**context, ok=True, result=evaluate(e, req))
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            return dict(
                **context,
                ok=False,
                error=dict(code="INVALID_REQUEST", message=str(exc).splitlines()[0]),
            )

    with Engine() as e:
        result = [one(e, r) for r in requests] if isinstance(requests, list) else one(e, requests)
        return json.loads(json.dumps(result))
