"""Extract the embedded JSON literally. Never execute the rest of the document."""

import json
import re
from pathlib import Path

text = Path("Beat_the_32.md").read_text("utf8")
team = json.loads(re.search(r"```json(.*?)```", text, re.S)[1])
Path("data/teams/jaylun.json").write_text(
    json.dumps(team, indent=2, ensure_ascii=False) + "\n", "utf8"
)
