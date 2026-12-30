"""Level 50 SP, forms and action order. All rounding uses integer arithmetic."""

STATS = ["hp", "atk", "def", "spa", "spd", "spe"]
NATURES = {
    "Modest": (3, 1),
    "Adamant": (1, 3),
    "Timid": (5, 1),
    "Jolly": (5, 3),
    "Calm": (4, 1),
    "Quiet": (3, 5),
    "Serious": (-1, -1),
    "Brave": (1, 5),
    "Lonely": (1, 2),
    "Naughty": (1, 4),
    "Bold": (2, 1),
    "Relaxed": (2, 5),
    "Impish": (2, 3),
    "Lax": (2, 4),
    "Hasty": (5, 2),
    "Naive": (5, 4),
    "Mild": (3, 2),
    "Rash": (3, 4),
    "Gentle": (4, 2),
    "Sassy": (4, 5),
    "Careful": (4, 3),
    "Hardy": (-1, -1),
    "Docile": (-1, -1),
    "Bashful": (-1, -1),
    "Quirky": (-1, -1),
}
MEGA = {
    ("Charizard", "Charizardite Y"): ("Charizard-Mega-Y", "Drought"),
    ("Metagross", "Metagrossite"): ("Metagross-Mega", "Tough Claws"),
}


def validate_sp(sp):
    if len(sp) != 6 or any(type(x) is not int or not 0 <= x <= 32 for x in sp) or sum(sp) > 66:
        raise ValueError(f"Illegal SP {sp}")


def stats(base, sp, nature):
    validate_sp(sp)
    up, down = NATURES[nature]
    result = {}
    for i, k in enumerate(STATS):
        raw = base[k] + sp[i] + (75 if i == 0 else 20)
        result[k] = raw * (11 if i == up else 9 if i == down else 10) // 10
    return result


def mega(mon):
    species, ability = MEGA[mon["species"], mon["item"]]
    return dict(mon, species=species, ability=ability)


def speed(raw, stage=0, wind=False, unburden=False, scarf=False, paralysis=False):
    if not -6 <= stage <= 6:
        raise ValueError("Invalid speed stage")
    value = raw * (2 + max(stage, 0)) // (2 - min(stage, 0))
    value *= (2 if wind else 1) * (2 if unburden else 1)
    if scarf and not unburden:
        value = value * 3 // 2
    return min(999, value // 2 if paralysis else value)


def first(a, b, priority=0, other=0, room=False):
    if priority != other:
        return float(priority > other)
    if a == b:
        return 0.5
    return float(a < b if room else a > b)


def score(value, lines, room=False):
    return sum(first(value, b, room=room) * w for b, w in lines) / sum(w for _, w in lines)
