"""Three exact post-step panels with a separate integer-chip readout."""

from fractions import Fraction as F

from .conditional import ATTACKS, BUILDS, NAMES


def plot(curves, path):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 1000" width="1160" height="1000">',
        "<title>喷火龙 Y 受击前 HP 占比与命中后存活概率</title>",
        '<rect width="1160" height="1000" fill="#f4f6f8"/>',
        '<g font-family="Segoe UI, Microsoft YaHei, sans-serif" fill="#142e42">',
    ]
    colors = {"B32": "#64738d", "jaylun": "#086bba", "tweak": "#bf470e"}

    def text(x, y, s, size=15, anchor="start", color="#142e42", weight=400):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{s}</text>'
        )

    def line(x, y, x2, y2, c="#dbe3e9"):
        svg.append(f'<path d="M{x},{y} L{x2},{y2}" stroke="{c}" fill="none"/>')

    text(32, 42, "喷火龙 Y　受击前血量与存活率", 27, weight=700)
    text(32, 73, "M-D 双打　/　一次命中、无暴击　/　阶梯按实际整数 HP 计算", 16)
    for j, b in enumerate(BUILDS):
        text(
            745 + 133 * j,
            48,
            NAMES[b] + " · " + str(curves[b, ATTACKS[0]].hp),
            18,
            color=colors[b],
            weight=700,
        )
    for i, a in enumerate(ATTACKS):
        y = 95 + i * 283
        svg.append(f'<rect x="22" y="{y}" rx="10" width="1116" height="269" fill="white"/>')
        text(44, y + 30, f"0{i + 1}　{a}", 18, weight=700)
        text(837, y + 30, "固定削血对照 · 存活档 / 16", 16, weight=600)

        def xval(h):
            return 102 + 690 * (float(h) - 0.75) * 4

        def yval(count):
            return y + 224 - count * 10.5

        for n in range(0, 17, 4):
            yy = yval(n)
            text(88, yy + 5, f"{n * 100 // 16}% ", 14, "end")
            line(102, yy, 792, yy)
        for h in range(75, 101, 5):
            xx = xval(F(h, 100))
            line(xx, y + 56, xx, y + 224)
            text(xx, y + 249, f"{h}%", 14, "middle")
        for j, b in enumerate(BUILDS):
            c = curves[b, a]
            color = colors[b]
            commands = [f"M102 {yval(c.at(F(3, 4)))}"]
            for d in sorted(set(c.rolls)):
                h = F(d + 1, c.hp)
                if F(3, 4) < h <= 1:
                    commands.append(f"H{xval(h):.4f} V{yval(c.at(h))}")
            commands.append("H792")
            width = [6, 4, 2.6][j]
            dash = 'stroke-dasharray="7 4"' if j == 2 else ""
            svg.append(
                f'<path d="{" ".join(commands)}" fill="none" stroke="{color}" stroke-width="{width}" {dash}/>'
            )
            svg.append(
                f'<circle cx="792" cy="{yval(c.count(c.hp))}" r="{6 - j * 1.5}" fill="{color}"/>'
            )
            text(837, y + 115 + j * 40, NAMES[b], 16, color=color, weight=600)
            for col, loss in enumerate([0, 1, 3, 5]):
                xx = 935 + col * 54
                if j == 0:
                    text(xx, y + 77, ("满血" if loss == 0 else f"−{loss}"), 15, "middle")
                text(xx, y + 115 + j * 40, c.count(c.hp - loss), 18, "middle", color, 600)
        line(830, y + 90, 1116, y + 90)
    text(
        34,
        971,
        "横轴为剩余比例 h，当前 HP = ⌊h × 满血⌋。橙色虚线为微调。重叠时看右表，满血端点单列。",
        16,
    )
    svg.append("</g></svg>")
    path.write_text("\n".join(svg), encoding="utf8")
