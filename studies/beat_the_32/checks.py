"""Audit the old search without running a new five-dimensional optimization."""

from math import comb

from pokequant.io import read

from .conditional import HERE
from .protocol import PROBES, ZARD, scene


def baseline(engine):
    # Inclusion-exclusion for the bounded composition. For a fixed defense investment
    # the strict minimum HP is maxRoll + 1. d = max(0,Hsp-2) + DefSP + SpDSP.
    space = comb(70, 4) - 5 * comb(37, 4) + 10
    if space != read(HERE / "p0/manifest.json")["search"]["space"]:
        raise ValueError("P0 space mismatch")
    hp0 = engine(dict(ZARD, sp=[0] * 6))["stats"]["hp"]
    result = {"space": space}
    for probe in PROBES[:2]:
        ways = {}
        for defense in range(33):
            row = scene(engine, (0, 0, defense, 0, 0, 0), probe)
            low = max(0, max(row["rolls"]) + 1 - hp0)
            for hp in range(low, 33):
                # For the minimum d we need only try SpD=0. The other two
                # stats can absorb any remaining total in [13,64].
                rest = 66 - hp - defense
                speeds = range(max(13, rest - 32), min(32, rest) + 1)
                if speeds:
                    d = max(0, hp - 2) + defense
                    ways[d] = ways.get(d, 0) + len(speeds)
        best = min(ways)
        result[probe[0]] = dict(d=best, count_at_minimum=ways[best])
    return result
