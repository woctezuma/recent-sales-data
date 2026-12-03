#!/usr/bin/env python3

import argparse
import glob
import json
import os
import sys


def load_snapshots(directory):
    files = sorted(glob.glob(os.path.join(directory, "*_steamspy.json")))
    snapshots = []
    for path in files:
        date = os.path.basename(path).split("_")[0]
        with open(path) as f:
            snapshots.append((date, json.load(f)))
    return snapshots


def cmd_top(args):
    snapshots = load_snapshots(args.directory)
    if not snapshots:
        sys.exit("No snapshots found.")
    date, data = snapshots[-1]
    rows = sorted(data.values(), key=lambda g: g.get("players_2weeks", 0), reverse=True)
    print(f"Top {args.n} games by players_2weeks on {date}:")
    for g in rows[: args.n]:
        print(f"  {g['name']:<50} {g.get('players_2weeks', 0):>12,}")


def cmd_movers(args):
    snapshots = load_snapshots(args.directory)
    if len(snapshots) < 2:
        sys.exit("Need at least two snapshots.")
    (prev_date, prev), (date, curr) = snapshots[-2], snapshots[-1]
    deltas = []
    for appid, g in curr.items():
        old = prev.get(appid)
        if old is None:
            continue
        delta = g.get("players_2weeks", 0) - old.get("players_2weeks", 0)
        deltas.append((delta, g["name"]))
    deltas.sort()
    print(f"Biggest losers in players_2weeks ({prev_date} -> {date}):")
    for delta, name in deltas[: args.n]:
        print(f"  {name:<50} {delta:>+12,}")
    print(f"Biggest gainers in players_2weeks ({prev_date} -> {date}):")
    for delta, name in deltas[-args.n :][::-1]:
        print(f"  {name:<50} {delta:>+12,}")


def cmd_track(args):
    snapshots = load_snapshots(args.directory)
    if not snapshots:
        sys.exit("No snapshots found.")
    key = str(args.appid)
    print(f"{'date':<10} {'name':<40} {'owners':>15} {'players_2weeks':>15}")
    for date, data in snapshots:
        g = data.get(key)
        if g is None:
            continue
        print(
            f"{date:<10} {g['name'][:40]:<40} {g.get('owners', 0):>15,} "
            f"{g.get('players_2weeks', 0):>15,}"
        )


def main():
    parser = argparse.ArgumentParser(description="Explore recent-sales-data snapshots.")
    parser.add_argument(
        "--directory",
        default=os.path.dirname(os.path.abspath(__file__)),
        help="Folder containing *_steamspy.json files.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_top = sub.add_parser("top", help="Top games by players_2weeks in the latest snapshot.")
    p_top.add_argument("-n", type=int, default=10)
    p_top.set_defaults(func=cmd_top)

    p_movers = sub.add_parser("movers", help="Biggest players_2weeks changes between the last two snapshots.")
    p_movers.add_argument("-n", type=int, default=10)
    p_movers.set_defaults(func=cmd_movers)

    p_track = sub.add_parser("track", help="Track one appid across all snapshots.")
    p_track.add_argument("appid", type=int)
    p_track.set_defaults(func=cmd_track)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
