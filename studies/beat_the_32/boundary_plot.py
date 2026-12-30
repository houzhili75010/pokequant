"""Publication figure and small standalone explorer. No external scripts or fonts."""

import json
from fractions import Fraction as F
from pathlib import Path

from .boundary import EXAMPLE, differences

INK = "#142c41"
MUTED = "#536677"
A = "#a53f13"
B = "#145aab"
TOP = "#d9f1e9"
MID = "#ffe1a3"
LOW = "#e5eefd"


def plot(out, models, rows):
    left, right, top, bottom = 104, 938, 165, 735
    dx = right - left
    dy = bottom - top

    def x(p):
        return left + dx * float(p)

    def y(q):
        return bottom - dy * float(q) / 0.35

    deltas = differences(models)
    pa, pb = [deltas[k].solve_p(EXAMPLE)[1] for k in ("A", "B")]
    m3 = deltas["B"].solve_q(F(1, 2))[1]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="855" viewBox="0 0 1320 855" role="img" aria-labelledby="title desc">',
        '<title id="title">Beat the 32 — Mega Charizard Y | Conditional Survival Decision Boundary</title>',
        '<desc id="desc">Above both curves the adjustment improves conditional survival. Between them only Model B favors it. Below both the original spread wins. Each boundary is a tie for its model.</desc>',
        '<rect width="1320" height="855" fill="#ffffff"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
    ]

    def text(u, v, label, size=16, color=INK, weight=400, anchor="start", extra=""):
        svg.append(
            f'<text x="{u:.2f}" y="{v:.2f}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{label}</text>'
        )

    def line(u, v, u2, v2, color, width=1, dash=""):
        svg.append(
            f'<path d="M{u:.2f} {v:.2f} L{u2:.2f} {v2:.2f}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash or "none"}" fill="none"/>'
        )

    def box(u, v, w, h, fill, r=5):
        svg.append(
            f'<rect x="{u:.2f}" y="{v:.2f}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'
        )

    def point(u, v, c, r=6):
        svg.append(
            f'<circle cx="{u:.2f}" cy="{v:.2f}" r="{r}" fill="{c}" stroke="white" stroke-width="2.5"/>'
        )

    text(
        51,
        42,
        "POKÉQUANT    /    BEAT THE 32    /    03A",
        15,
        "#176751",
        700,
        extra='letter-spacing="1.7"',
    )
    text(50, 87, "Conditional Survival Decision Boundary", 38, INK, 700)
    text(
        51, 123, "Mega Charizard Y    ·    Move 3 Defense points to 2 HP and 1 Sp. Def.?", 21, MUTED
    )
    text(1260, 86, "M-D   /   DOUBLES", 16, MUTED, 600, "end")
    box(left, top, dx, dy, TOP, 0)
    paths = {}
    for key, fill in [("A", MID), ("B", LOW)]:
        path = "M" + " L".join(f"{x(r['p']):.2f} {y(r['q_' + key]):.2f}" for r in rows)
        paths[key] = path
        svg.append(f'<path d="{path} L{left} {bottom} Z" fill="{fill}"/>')
    for t in range(0, 101, 10):
        u = x(t / 100)
        line(u, top, u, bottom, "#ffffff", 1.25)
        text(u, bottom + 29, f"{t}%", 16, MUTED, 400, "middle")
    for t in range(0, 36, 5):
        v = y(t / 100)
        line(left, v, right, v, "#ffffff", 1.25)
        text(left - 14, v + 6, f"{t}%", 16, MUTED, 400, "end")
    line(left, top, left, bottom, MUTED)
    line(left, bottom, right, bottom, MUTED)
    text(
        27,
        450,
        "Critical Thunderbolt weight   q*",
        19,
        INK,
        600,
        "middle",
        'transform="rotate(-90 27 450)"',
    )
    text((left + right) / 2, 805, "Full-HP probability   p", 20, INK, 600, "middle")
    for q, title in [(F(1, 3), "Equal weights   33⅓%"), (EXAMPLE, "Example   15%")]:
        v = y(q)
        line(left, v, right, v, "#435664", 1.7, "7 5")
        text(right - 14, v - 8, title, 15, INK, 600, "end")
    for key, color in [("A", A), ("B", B)]:
        svg.append(
            f'<path d="{paths[key]}" fill="none" stroke="{color}" stroke-width="3.6" stroke-linejoin="round"/>'
        )
        point(left, y(rows[0]["q_" + key]), color, 5)
    for p, c in [(pb, B), (pa, A)]:
        u, v = x(p), y(EXAMPLE)
        line(u, v, u, bottom, c, 1.35, "3 5")
        point(u, v, c)
        box(u - 29, v - 46, 73, 25, "#ffffff")
        text(u + 7.5, v - 28, f"{float(p):.2%}", 16, c, 700, "middle")
    u, v = x(0.5), y(m3)
    line(u, v, u + 28, v + 47, B, 1.5)
    point(u, v, B, 5.5)
    text(u + 34, v + 65, "M3", 16, B, 700, "middle")
    text(u + 34, v + 86, f"{float(m3):.2%}", 15, B, 600, "middle")
    text(337, 295, "Robust adjustment", 21, "#0a614b", 600)
    text(169, 655, "Robust original", 21, "#234f82", 600)
    point(right, bottom, INK, 4)
    box(975, 165, 303, 570, "#f6f8fb", 12)
    text(998, 201, "HP WHEN NOT FULL", 14, MUTED, 700, extra='letter-spacing="1.1"')
    for key, c, v, caption in [
        ("A", A, 240, "Uniform (90%, 100%)"),
        ("B", B, 316, "Uniform (75%, 100%)"),
    ]:
        line(998, v - 6, 1035, v - 6, c, 4)
        text(1046, v, "Model " + key, 19, c, 700)
        text(998, v + 26, caption, 16)
    line(998, 370, 1255, 370, "#d8e1e8")
    text(998, 404, "IF YOUR WEIGHT q IS …", 14, MUTED, 700, extra='letter-spacing="1"')
    for v, c, title, note in [
        (446, TOP, "Above both", "Adjust in both models."),
        (521, MID, "Model-sensitive region", "Only B favors adjusting."),
        (596, LOW, "Below both", "Keep Jaylun in both."),
    ]:
        box(998, v - 17, 18, 18, c, 3)
        text(1026, v, title, 17, INK, 700)
        text(1026, v + 24, note, 16, MUTED)
    line(998, 651, 1255, 651, "#d8e1e8")
    text(998, 684, "On a curve, its model ties.", 16, INK, 600)
    text(998, 709, "At p = 100%, both tie at q = 0.", 15, MUTED)
    text(
        50,
        838,
        "One landed hit, no critical hits. Rock Slide and Rock Tomb split the remaining weight equally. Weights are assumptions.",
        15,
        MUTED,
    )
    svg.append("</g></svg>")
    (out / "boundary.svg").write_text("\n".join(svg), encoding="utf8")


def explorer(out, models):
    corners = {
        k: {
            name: [float(s.v00), float(s.v01), float(s.v10), float(s.v11)]
            for name, s in pair.items()
        }
        for k, pair in models.items()
    }
    template = Path(__file__).with_name("explorer.html").read_text("utf8")
    (out / "explorer.html").write_text(
        template.replace("/*MODEL*/", json.dumps(corners)), encoding="utf8"
    )
