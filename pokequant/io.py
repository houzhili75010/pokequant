import csv
import json
from hashlib import sha256
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def save(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def table(path, rows):
    rows = iter(rows)
    first = next(rows)
    with Path(path).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=first)
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()
