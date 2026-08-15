from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

STATIONS_PATH = Path(__file__).with_name("stations.json")

LINE_ORDER = ("AEL", "TCL", "TML", "TKL", "EAL", "SIL", "TWL", "ISL", "KTL", "DRL")


@lru_cache(maxsize=1)
def catalogue() -> dict[str, Any]:
    return json.loads(STATIONS_PATH.read_text(encoding="utf-8"))


def lines() -> list[dict[str, Any]]:
    return catalogue()["lines"]


def line_map() -> dict[str, dict[str, Any]]:
    return {line["code"]: line for line in lines()}


def station_map() -> dict[str, dict[str, Any]]:
    return {station["code"]: station for station in catalogue()["stations"]}


def lines_for_station(sta: str) -> list[str]:
    station = station_map().get(sta.upper())
    if not station:
        return []
    return [code for code in LINE_ORDER if code in station["lines"]]


def is_valid_pair(line: str, sta: str) -> bool:
    info = line_map().get(line.upper())
    if not info:
        return False
    return any(stop["code"] == sta.upper() for stop in info["stations"])
