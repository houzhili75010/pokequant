"""Exact conditional survival for HP-independent, equally likely damage rolls."""

from dataclasses import dataclass
from fractions import Fraction as F
from itertools import pairwise
from math import floor


@dataclass(frozen=True)
class Curve:
    hp: int
    rolls: tuple[int, ...]

    def __post_init__(self):
        if self.hp < 1 or len(self.rolls) != 16 or any(type(d) is not int or d < 0 for d in self.rolls):
            raise ValueError("Expected positive HP and 16 nonnegative integer rolls")

    def count(self, k):
        return sum(d < k for d in self.rolls)

    def at(self, h):
        return self.count(floor(h * self.hp))

    def grid(self, lower):
        """Uniform ratio mass for each k. h=1 alone has zero measure."""
        if not 0 <= lower < 1:
            raise ValueError("Bad HP interval")
        return [
            (k, (F(k + 1, self.hp) - max(lower, F(k, self.hp))) / (1 - lower))
            for k in range(floor(lower * self.hp), self.hp)
        ]

    def uniform(self, lower):
        mass = self.grid(lower)
        total = sum(w * self.count(k) for k, w in mass) / 16
        direct = (
            sum(max(F(0), 1 - max(lower, F(d + 1, self.hp))) for d in self.rolls) / (1 - lower) / 16
        )
        if sum(w for _, w in mass) != 1 or total != direct:
            raise ArithmeticError("Continuous survival mismatch")
        return total

    def models(self):
        full = F(self.count(self.hp), 16)
        broad = self.uniform(F(3, 4))
        return dict(M0=full, M1=self.uniform(F(9, 10)), M2=broad, M3=(full + broad) / 2)


def comparisons(left, right, mode):
    """Maximal constant-sign intervals over [0,1] or integer chip, including endpoints."""
    if mode == "ratio":
        edges = sorted({F(k, c.hp) for c in (left, right) for k in range(c.hp + 1)})
        spans = [(a, b, False) for a, b in pairwise(edges)] + [(F(1), F(1), True)]

        def delta(x):
            return left.at(x) - right.at(x)
    elif mode == "chip":
        spans = [(x, x, True) for x in range(max(left.hp, right.hp) + 1)]

        def delta(x):
            return left.count(left.hp - x) - right.count(right.hp - x)
    else:
        raise ValueError(mode)
    groups = []
    for a, b, closed in spans:
        diff = delta(a)
        sign = (diff > 0) - (diff < 0)
        if groups and groups[-1][0] == sign:
            groups[-1] = (sign, groups[-1][1], b, closed)
        else:
            groups.append((sign, a, b, closed))
    return groups


def crossover(physical, electric):
    """Sign of (1-q)*physical + q*electric. Exact endpoint handling."""
    if physical == electric == 0:
        return "恒等", None
    if physical * electric > 0:
        return ("全程占优" if physical > 0 else "全程不利"), None
    q = physical / (physical - electric)
    if q in (0, 1):
        return ("端点平局，其余占优" if physical + electric > 0 else "端点平局，其余不利"), q
    return ("高于阈值占优" if electric > 0 else "低于阈值占优"), q
