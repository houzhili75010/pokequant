from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(".work/dist")
with ZipFile("vendor/calc.zip", "w") as out:
    for path in sorted(root.rglob("*.js")):
        out.writestr(ZipInfo(path.relative_to(root).as_posix()), path.read_bytes(), ZIP_DEFLATED)
