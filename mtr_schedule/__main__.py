from __future__ import annotations

import argparse
import json
import sys

from .client import MtrApiError, get_schedule, next_trains
from .stations import is_valid_pair, line_map, lines_for_station, station_map


def _pairs_from_args(tokens: list[str]) -> list[tuple[str, str]]:
    if len(tokens) == 1:
        sta = tokens[0].upper()
        lines = lines_for_station(sta)
        if not lines:
            raise SystemExit(f"Unknown station code: {sta}")
        return [(line, sta) for line in lines]
    if len(tokens) == 2:
        line, sta = tokens[0].upper(), tokens[1].upper()
        if line in station_map() and sta in line_map() and line not in line_map():
            line, sta = sta, line
        if not is_valid_pair(line, sta):
            raise SystemExit(f"Invalid line/station pair: {line} {sta}")
        return [(line, sta)]
    raise SystemExit("Usage: python -m mtr_schedule [LINE] STATION")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capture the next Hong Kong MTR train from the public Next Train API.")
    parser.add_argument("codes", nargs="+", help="LINE STA, or a station code to query every line there")
    parser.add_argument("--lang", default="EN", choices=["EN", "TC", "en", "tc"])
    parser.add_argument("--json", action="store_true", help="Print JSON instead of a table")
    parser.add_argument("--raw", action="store_true", help="Print the raw API payload(s)")
    args = parser.parse_args(argv)

    pairs = _pairs_from_args(args.codes)
    stations = station_map()
    lines = line_map()
    captured: list[dict] = []
    raw_payloads: list[dict] = []

    for line, sta in pairs:
        try:
            payload = get_schedule(line, sta, lang=args.lang.upper())
        except MtrApiError as exc:
            print(f"{line}-{sta}: {exc}", file=sys.stderr)
            raw_payloads.append({"line": line, "sta": sta, "error": exc.payload})
            continue
        raw_payloads.append({"line": line, "sta": sta, "payload": payload})
        trains = next_trains(payload, line=line, sta=sta)
        if not trains:
            captured.append(
                {
                    "line": line,
                    "station": sta,
                    "direction": None,
                    "message": "No upcoming trains published",
                    "isdelay": payload.get("isdelay"),
                }
            )
            continue
        for train in trains:
            dest = stations.get(train.dest, {})
            captured.append(
                {
                    "line": line,
                    "line_name": lines[line]["name_en"],
                    "station": sta,
                    "station_name": stations[sta]["name_en"],
                    "direction": train.direction,
                    "dest": train.dest,
                    "dest_name": dest.get("name_en", train.dest),
                    "platform": train.platform,
                    "time": train.time,
                    "minutes": train.minutes,
                }
            )

    if args.raw:
        json.dump(raw_payloads, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0
    if args.json:
        json.dump(captured, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0

    if not captured:
        return 1
    for row in captured:
        if row.get("direction") is None:
            print(f"{row['line']}-{row['station']}: no upcoming trains published")
            continue
        minutes = "now" if row["minutes"] == 0 else f"{row['minutes']} min" if row["minutes"] is not None else "?"
        print(
            f"{row['line']} {row['station_name']} {row['direction']:>4}  "
            f"plat {row['platform']:<4}  {minutes:<8}  {row['time']}  → {row['dest_name']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
