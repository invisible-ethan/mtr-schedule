from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any

DEFAULT_BASE_URL = "https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php"
USER_AGENT = "mtr-schedule/0.1 (+https://github.com/invisible-ethan/mtr-schedule)"


class MtrApiError(RuntimeError):
    """The Next Train API returned an application-level error or alert."""

    def __init__(self, payload: dict[str, Any], *, http_status: int = 200) -> None:
        self.payload = payload
        self.http_status = http_status
        super().__init__(payload.get("message") or payload.get("error", {}).get("errorMsg") or "MTR API error")


@dataclass(frozen=True)
class NextTrain:
    line: str
    station: str
    direction: str
    dest: str
    platform: str
    time: str
    minutes: int | None
    seq: str
    raw: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        return data


def get_schedule(
    line: str,
    sta: str,
    *,
    lang: str = "EN",
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Fetch the raw Next Train JSON for one line/station pair."""
    query = urllib.parse.urlencode({"line": line.upper(), "sta": sta.upper(), "lang": lang})
    request = urllib.request.Request(
        f"{base_url}?{query}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
            http_status = response.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as json_exc:
            raise MtrApiError({"message": body or str(exc)}, http_status=exc.code) from json_exc
        raise MtrApiError(payload, http_status=exc.code) from exc

    if not isinstance(payload, dict):
        raise MtrApiError({"message": "Unexpected MTR API payload"}, http_status=http_status)
    if payload.get("status") != 1:
        raise MtrApiError(payload, http_status=http_status)
    return payload


def _minutes(value: Any) -> int | None:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def next_trains(payload: dict[str, Any], *, line: str, sta: str) -> list[NextTrain]:
    """Return the first published train in each direction."""
    key = f"{line.upper()}-{sta.upper()}"
    block = (payload.get("data") or {}).get(key) or {}
    results: list[NextTrain] = []
    for direction in ("UP", "DOWN"):
        trains = block.get(direction) or []
        if not trains:
            continue
        first = min(trains, key=lambda item: int(str(item.get("seq") or "99")))
        results.append(
            NextTrain(
                line=line.upper(),
                station=sta.upper(),
                direction=direction,
                dest=str(first.get("dest") or ""),
                platform=str(first.get("plat") or ""),
                time=str(first.get("time") or ""),
                minutes=_minutes(first.get("ttnt")),
                seq=str(first.get("seq") or ""),
                raw=first,
            )
        )
    return results
