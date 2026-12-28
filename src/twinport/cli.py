"""twinport check app.toml: does the new app answer like the old one?"""

import argparse
import json
import sys
from pathlib import Path

from .check import check, first_difference, load
from .session import Action


def save(findings, path):
    data = [
        {"where": f.where, "details": f.details, "actions": [[a.kind, a.target, dict(a.values), list(a.drop)] for a in f.actions]}
        for f in findings
    ]
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def saved(path):
    for item in json.loads(Path(path).read_text(encoding="utf-8")):
        yield item, [Action(kind, target, tuple(values.items()), tuple(drop)) for kind, target, values, drop in item["actions"]]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="twinport", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    find = commands.add_parser("check", help="invent sessions and look for differences")
    find.add_argument("config")
    find.add_argument("--sessions", type=int, default=100)
    find.add_argument("--length", type=int, default=12)
    find.add_argument("--seed", type=int, default=0)
    find.add_argument("--save", help="write the differences to a file for `replay`")
    replay = commands.add_parser("replay", help="play saved differences again")
    replay.add_argument("config")
    replay.add_argument("file")
    watch = commands.add_parser("record", help="write down what a person does in the old app, for `replay`")
    watch.add_argument("config")
    watch.add_argument("file")
    watch.add_argument("--port", type=int, default=8080)
    watch.add_argument("--keep-passwords", action="store_true", help="write them as they are; without it they are replaced")
    route = commands.add_parser("serve", help="one address in front of both apps; send each path to one of them")
    route.add_argument("config")
    route.add_argument("--port", type=int, default=8080)
    args = parser.parse_args(argv)
    if args.command == "serve":
        from .front import serve

        return serve(args.config, args.port)
    old, new, config = load(args.config)
    if args.command == "record":
        from .record import record

        return record(old, args.port, args.file, args.keep_passwords)
    with old, new:
        if args.command == "replay":
            left = 0
            for item, actions in saved(args.file):
                still = first_difference(old, new, actions)
                left += bool(still)
                now = f" -> {still[1]}: {still[2][0]}" if still and still[2][0] != item["details"][0] else ""
                print(f"{'different' if still else 'same     '}  {item['where']}: {item['details'][0]}{now}")
            return 1 if left else 0

        def report(done, count):
            if sys.stderr.isatty():
                print(f"\r{done}/{args.sessions} sessions, {count} differences", end="", file=sys.stderr)

        findings, steps = check(old, new, args.sessions, args.length, args.seed, config.get("start", "/"), config["login"], report)
    print(f"\n{args.sessions} sessions, {steps} actions, {len(findings)} differences")
    for i, finding in enumerate(findings, 1):
        print(f"\n{i}. {finding.where}")
        print("\n".join(f"   {d}" for d in finding.details))
        print("   to see it: " + " -> ".join(map(str, finding.actions)))
    if args.save:
        save(findings, args.save)
    return 1 if findings else 0
