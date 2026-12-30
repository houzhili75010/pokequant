import argparse
import json
import sys
from pathlib import Path

from .engine import ROOT, Engine
from .pokedb import fetch


def main():
    parser = argparse.ArgumentParser(prog="pokequant")
    parser.add_argument(
        "command",
        choices=[
            "validate",
            "explain",
            "compare",
            "snapshot",
            "query",
            "survival",
            "boundary",
            "speed-map",
        ],
    )
    parser.add_argument("--input", type=Path, help="JSON request or array. Defaults to stdin")
    parser.add_argument("--team", choices=["jaylun"], default="jaylun")
    parser.add_argument("--member", choices=["charizard"], default="charizard")
    parser.add_argument("--budgets", default="0,4,8,16,free")
    parser.add_argument("--offline", action="store_true", help="Analysis is offline by default")
    parser.add_argument("--p0", action="store_true", help="Skip the environment matrix")
    parser.add_argument("--snapshot", type=Path, help="Separate M-9 snapshot folder")
    args = parser.parse_args()
    if args.command == "speed-map":
        from studies.speed_map.run import execute

        execute(args.snapshot)
        return
    if args.command == "boundary":
        from studies.beat_the_32.final_review import execute

        execute()
        return
    if args.command == "query":
        from .api import query

        try:
            raw = (
                args.input.read_text("utf-8-sig")
                if args.input
                else sys.stdin.buffer.read().decode("utf-8-sig")
            )
            print(json.dumps(query(json.loads(raw))))
        except (OSError, ValueError) as exc:
            print(
                json.dumps({"ok": False, "error": {"code": "INPUT_OR_ENGINE", "message": str(exc)}})
            )
            raise SystemExit(1)
        return
    if args.command == "survival":
        from studies.beat_the_32.publish import execute

        execute()
        return
    if args.command == "snapshot":
        if (
            args.offline
            or not args.snapshot
            or args.snapshot.resolve() == (ROOT / "data/raw").resolve()
        ):
            parser.error("Choose a new --snapshot directory and allow network")
        fetch(args.snapshot)
        return
    from studies.beat_the_32.protocol import validate

    if args.command == "validate":
        with Engine() as engine:
            print(json.dumps({k: v["stats"] for k, v in validate(engine).items()}, indent=2))
        return
    budgets = list(dict.fromkeys(args.budgets.split(",")))
    if any(x != "free" and x not in map(str, range(67)) for x in budgets):
        parser.error("Use 0 to 66 or free")
    from studies.beat_the_32.run import run

    run(budgets, args.p0 or args.command == "explain", args.snapshot)


if __name__ == "__main__":
    main()
