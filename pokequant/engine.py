"""Pinned, offline Champions damage worker. One cache per immutable engine process."""

import json
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .rules import validate_sp

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "1c8d037b818862259d3debbf4ac4ee363b9d8a7a"
DIGEST = "38d77eaf11f9db189de402d204b96e00151daf0b4abc75666f731482a4ab3b62"


class Engine:
    def __enter__(self):
        archive = ROOT / "vendor/calc.zip"
        if sha256(archive.read_bytes()).hexdigest() != DIGEST:
            raise ValueError("Damaged or unpinned calculator")
        self.temp = TemporaryDirectory()
        with ZipFile(archive) as z:
            z.extractall(self.temp.name)
        self.proc = Popen(
            ["node", Path(__file__).with_name("bridge.cjs"), self.temp.name],
            stdin=PIPE,
            stdout=PIPE,
            text=True,
            encoding="utf8",
        )
        self.cached = lru_cache(maxsize=16384)(self._query)
        return self

    def __exit__(self, *_):
        self.proc.stdin.close()
        self.proc.wait(timeout=10)
        self.proc.stdout.close()
        self.temp.cleanup()

    def _query(self, line):
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()
        result = json.loads(self.proc.stdout.readline())
        if "error" in result:
            raise ValueError(result["error"])
        return result

    def __call__(self, a, d=None, move=None, targets=1, field=None):
        for mon in [a, d]:
            if mon:
                validate_sp(mon["sp"])
        if targets not in (1, 2) or (field or {}).get("gameType", "Doubles") != "Doubles":
            raise ValueError("Champions doubles only")
        return self.cached(
            json.dumps(
                dict(a=a, d=d, move=move, targets=targets, field=field or {}), sort_keys=True
            )
        )
