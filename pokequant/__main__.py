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
            "speed-snapshot",
            "showdown",
        ],
    )
    parser.add_argument("--input", type=Path, help="JSON request or array. Defaults to stdin")
    parser.add_argument("--team", help="Team registry key or JSON file")
    parser.add_argument("--season", type=int)
    parser.add_argument("--regulation")
    parser.add_argument("--battle-format")
    parser.add_argument("--rules", type=Path)
    parser.add_argument("--top-n", type=int)
    parser.add_argument("--opponent-pool", type=Path)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--member", choices=["charizard"], default="charizard")
    parser.add_argument("--budgets", default="0,4,8,16,free")
    parser.add_argument("--offline", action="store_true", help="Analysis is offline by default")
    parser.add_argument("--p0", action="store_true", help="Skip the environment matrix")
    parser.add_argument(
        "--snapshot", type=Path, help="Existing ranking folder, or legacy P1 target"
    )
    args = parser.parse_args()
    if args.offline and args.refresh:
        parser.error("--offline and --refresh conflict")
    if args.command in ("speed-map", "speed-snapshot", "showdown"):
        from studies.speed_map.inputs import DEFAULT, SNAPSHOTS

        from .teams import load_rules, showdown, team_input

        try:
            if args.command == "speed-map":
                from studies.speed_map.run import execute

                execute(
                    team=args.team,
                    season=args.season,
                    regulation=args.regulation,
                    battle_format=args.battle_format,
                    rules_file=args.rules,
                    opponent_pool=args.opponent_pool,
                    top_n=args.top_n,
                    snapshot=args.snapshot,
                    download=args.refresh,
                    output=args.output,
                )
                return
            rules, _ = load_rules(
                args.regulation or DEFAULT["regulation"],
                args.battle_format or DEFAULT["battle_format"],
                args.rules,
            )
            if args.command == "speed-snapshot":
                from .pokedb import refresh

                if args.offline or not args.refresh or args.snapshot or args.opponent_pool:
                    parser.error("speed-snapshot requires --refresh and no existing pool")
                path = refresh(
                    args.output or SNAPSHOTS,
                    DEFAULT["season"] if args.season is None else args.season,
                    rules.regulation,
                    DEFAULT["top_n"] if args.top_n is None else args.top_n,
                )
                print(path)
                return
            if (
                args.refresh
                or args.snapshot
                or args.opponent_pool
                or args.season is not None
                or args.top_n is not None
            ):
                parser.error("showdown accepts a team and rules, no ranking options")
            _, members, _ = team_input(args.team or DEFAULT["team"], rules)
            with Engine() as engine:
                paste = showdown(engine, members, rules)
            if args.output:
                with args.output.open("x", encoding="utf8", newline="\n") as dest:
                    dest.write(paste)
            else:
                sys.stdout.write(paste)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            parser.error(str(exc).splitlines()[0])
        return
    if (
        args.team not in (None, "jaylun")
        or any(
            v is not None
            for v in (
                args.season,
                args.regulation,
                args.rules,
                args.battle_format,
                args.top_n,
                args.opponent_pool,
                args.output,
            )
        )
        or args.refresh
    ):
        parser.error("Season/team options apply to speed-map, speed-snapshot and showdown only")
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
