#!/usr/bin/env python3

import argparse
import glob
import json
import os
import sys
from datetime import datetime


SNAPSHOT_GAP_WARNING_DAYS = 3


def snapshot_paths(directory):
    files = sorted(glob.glob(os.path.join(directory, "*_steamspy.json")))
    return [(os.path.basename(path).split("_")[0], path) for path in files]


def load_snapshot(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_snapshots(directory):
    return [(date, load_snapshot(path)) for date, path in snapshot_paths(directory)]


def parse_snapshot_date(value):
    for date_format in ("%Y%m%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            pass
    raise ValueError(f"Invalid snapshot date {value!r}; expected YYYYMMDD or YYYY-MM-DD.")


def select_mover_snapshots(snapshots, before=None, after=None):
    if len(snapshots) < 2:
        raise ValueError("Need at least two snapshots.")
    if before is None and after is None:
        return snapshots[-2:]
    if before is None or after is None:
        raise ValueError("Use --before and --after together.")

    before_date = parse_snapshot_date(before).strftime("%Y%m%d")
    after_date = parse_snapshot_date(after).strftime("%Y%m%d")
    if before_date >= after_date:
        raise ValueError("--before must be earlier than --after.")

    paths_by_date = dict(snapshots)
    missing = [date for date in (before_date, after_date) if date not in paths_by_date]
    if missing:
        raise ValueError(f"No snapshot found for: {', '.join(missing)}.")
    return (before_date, paths_by_date[before_date]), (after_date, paths_by_date[after_date])


def cmd_top(args):
    snapshots = snapshot_paths(args.directory)
    if not snapshots:
        sys.exit("No snapshots found.")
    date, path = snapshots[-1]
    data = load_snapshot(path)
    rows = sorted(data.values(), key=lambda g: g.get("players_2weeks", 0), reverse=True)
    print(f"Top {args.n} games by players_2weeks on {date}:")
    for g in rows[: args.n]:
        print(f"  {g['name']:<50} {g.get('players_2weeks', 0):>12,}")


def cmd_movers(args):
    snapshots = snapshot_paths(args.directory)
    try:
        (prev_date, prev_path), (date, path) = select_mover_snapshots(
            snapshots, args.before, args.after
        )
    except ValueError as exc:
        sys.exit(str(exc))

    gap = (parse_snapshot_date(date) - parse_snapshot_date(prev_date)).days
    gap_label = f"{gap} day" + ("" if gap == 1 else "s")
    interval = f"{prev_date} -> {date} ({gap_label})"
    if gap > SNAPSHOT_GAP_WARNING_DAYS:
        print(
            f"Warning: snapshots are {gap_label} apart; changes cover the whole interval.",
            file=sys.stderr,
        )

    prev = load_snapshot(prev_path)
    curr = load_snapshot(path)
    deltas = []
    for appid, g in curr.items():
        old = prev.get(appid)
        if old is None:
            continue
        delta = g.get("players_2weeks", 0) - old.get("players_2weeks", 0)
        deltas.append((delta, g["name"]))
    deltas.sort()
    print(f"Biggest losers in players_2weeks ({interval}):")
    for delta, name in deltas[: args.n]:
        print(f"  {name:<50} {delta:>+12,}")
    print(f"Biggest gainers in players_2weeks ({interval}):")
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

    p_movers = sub.add_parser("movers", help="Biggest players_2weeks changes between two snapshots.")
    p_movers.add_argument("-n", type=int, default=10)
    p_movers.add_argument(
        "--before",
        help="Earlier snapshot date (YYYYMMDD or YYYY-MM-DD); requires --after.",
    )
    p_movers.add_argument(
        "--after",
        help="Later snapshot date (YYYYMMDD or YYYY-MM-DD); requires --before.",
    )
    p_movers.set_defaults(func=cmd_movers)

    p_track = sub.add_parser("track", help="Track one appid across all snapshots.")
    p_track.add_argument("appid", type=int)
    p_track.set_defaults(func=cmd_track)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
