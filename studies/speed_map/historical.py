"""Frozen 0000fca chart for the original M-D study only."""

VIEW = dict(
    TITLE="Jaylun",
    LABEL="Jaylun 原配",
    FORMAT="M-D　/　LV.50",
    MEMBERS="db.names",
    OWN='"Regidrago"',
    FOE='"Regieleki"',
)


def baseline_chart(ours, grid, settings):
    """Each column is an actual attainable allocation. Avoid interpolating across ties."""
    points = [0, 18, 19, 20, 21, 22, 23, 24, 32]
    fast = grid["Regieleki"]["加速"]
    wind = settings["wind"][1]
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 390" width="1000" height="390">',
        "<title>顺风已生效时，我方相对胆小电柱的出手顺序</title>",
        '<rect width="1000" height="390" fill="#f5f8f8" rx="18"/>',
        '<g font-family="system-ui,Microsoft YaHei,sans-serif" fill="#163447">',
        '<text x="38" y="42" font-size="15" letter-spacing="2">POKÉQUANT   /   SPEED MAP   •   M-D</text>',
        '<text x="38" y="87" font-size="30" font-weight="700">顺风已开，谁能抢在胆小电柱前面？</text>',
    ]
    for y, label in [(135, "电柱速度点"), (165, "电柱实数")]:
        lines.append(f'<text x="38" y="{y}" font-size="17">{label}</text>')
    for i, sp in enumerate(points):
        x = 244 + 84 * i
        for y, val in [(135, sp), (165, fast[sp])]:
            lines.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="18">{val}</text>')
    for j, (name, label) in enumerate([("Regidrago", "龙柱"), ("Charizard-Mega-Y", "喷火龙 Y")]):
        y = 184 + j * 66
        speed = wind.effective(ours[name])
        lines.append(f'<text x="38" y="{y + 35}" font-size="19">{label} · {speed}</text>')
        for i, sp in enumerate(points):
            x = 244 + 84 * i
            fill, text = ("#076960", "先手") if speed > fast[sp] else ("#933c45", "后手")
            if speed == fast[sp]:
                fill, text = "#ffda86", "同速"
            ink = "#563600" if text == "同速" else "white"
            lines += [
                f'<rect x="{x - 40}" y="{y}" width="80" height="57" fill="{fill}" rx="6"/>',
                f'<text x="{x}" y="{y + 35}" fill="{ink}" text-anchor="middle" font-size="18">{text}</text>',
            ]
    lines += [
        '<text x="38" y="354" font-size="16">我方视角 · 同优先度 · 对方无顺风 · 仅列关键投入，列距不代表点数差</text>',
        "</g></svg>",
    ]
    return "\n".join(lines)
