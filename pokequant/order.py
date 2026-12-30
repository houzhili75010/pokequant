"""Pairwise move order after known effects. No move selection or damage simulation."""

from dataclasses import dataclass
from itertools import groupby

from .rules import first, speed


@dataclass(frozen=True)
class State:
    stage: int = 0
    wind: bool = False
    unburden: bool = False
    scarf: bool = False
    paralysis: bool = False
    priority: int = 0

    def __post_init__(self):
        if type(self.priority) is not int or type(self.stage) is not int or abs(self.stage) > 6:
            raise ValueError("Invalid priority or speed stage")
        flags = (self.wind, self.unburden, self.scarf, self.paralysis)
        if any(type(v) is not bool for v in flags) or (self.unburden and self.scarf):
            raise ValueError("Inconsistent speed effects")

    def effective(self, raw):
        if type(raw) is not int or raw < 1:
            raise ValueError("Expected positive integer speed")
        return speed(raw, self.stage, self.wind, self.unburden, self.scarf, self.paralysis)


def compare(raw, other, ours=State(), theirs=State(), room=False):
    """From our perspective, 1 first, 0 tied, -1 last. Compare eligible moves only."""
    if type(room) is not bool:
        raise ValueError("Expected boolean room")
    chance = first(
        ours.effective(raw), theirs.effective(other), ours.priority, theirs.priority, room
    )
    return int(2 * chance - 1)


def bands(raw, opposing_speeds, ours=State(), theirs=State(), room=False):
    """Inclusive index intervals. Keep plateaus and missing tie values intact."""

    def result(index):
        return compare(raw, opposing_speeds[index], ours, theirs, room)

    for outcome, indices in groupby(range(len(opposing_speeds)), result):
        group = list(indices)
        yield group[0], group[-1], outcome


@dataclass(frozen=True)
class Observation:
    raw: int
    moved_first: bool
    ours: State = State()
    theirs: State = State()
    room: bool = False

    def permits(self, other):
        if type(self.moved_first) is not bool:
            raise ValueError("Expected observed order")
        result = compare(self.raw, other, self.ours, self.theirs, self.room)
        return result == 0 or (result > 0) == self.moved_first


def compatible(candidates, observations):
    """Intersect observations about one unchanged opposing build. No prior implied."""
    history = tuple(observations)
    return {k: v for k, v in candidates.items() if all(o.permits(v) for o in history)}


def next_actors(pending, room=False):
    """Return all possible next actors after the caller updates the pending moves."""
    best = []
    for name, (raw, state) in pending.items():
        if not best:
            best.append(name)
            continue
        other, effects = pending[best[0]]
        outcome = compare(raw, other, state, effects, room)
        if outcome > 0:
            best = [name]
        elif outcome == 0:
            best.append(name)
    return tuple(best)
