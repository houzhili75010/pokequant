"""Two landed attacks on the same target, no other intervening actions."""

from bisect import bisect_left


def after_hit(hp, damage, maxhp, item="", unnerve=False):
    if item == "Focus Sash" and hp == maxhp and damage >= hp:
        return 1
    hp = max(0, hp - damage)
    if item == "Sitrus Berry" and not unnerve and 0 < hp <= maxhp // 2:
        hp += maxhp // 4
    return hp


def attack(engine, a, d, move, field):
    info = engine(a, move=move)
    n = 2 if info["spread"] else 1
    query = dict(a=a, d=d, move=move, targets=n, field=field)
    r = engine(**query)
    hp = r["hp"]
    item = d.get("item", "")
    left = [after_hit(hp, x, r["maxhp"], item, a["ability"] == "Unnerve") for x in r["rolls"]]
    # The only relevant post-hit changes for these moves and this roster,
    # conditional on no random secondary effects and no switching.
    changes = {}
    if move == "Draco Meteor":
        changes["a"] = dict(a, boosts={"spa": -2})
    if d["ability"] == "Stamina":
        changes["d"] = dict(d, boosts={"def": 1})
    if d["ability"] == "Multiscale" and min(left) < hp:
        changes["d"] = dict(d, curHP=max(1, hp - 1))
    second = engine(**(query | changes))["rolls"] if changes else r["rolls"]
    # Once a sash has triggered or full HP has been lost, no sash on hit two.
    ko2 = sum(16 - bisect_left(second, h) for h in left)
    return dict(
        move=move,
        targets=n,
        type=r["type"],
        power=r["power"],
        hp=hp,
        rolls=r["rolls"],
        remaining=left,
        ko=left.count(0),
        second=second,
        secondChanges=changes,
        ko2=ko2,
        modifiers=r["modifiers"],
    )
