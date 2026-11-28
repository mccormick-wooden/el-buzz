"""CTA Train Tracker API client."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

ARRIVALS_URL = "https://lapi.transitchicago.com/api/1.0/ttarrivals.aspx"

# Field names mirror the CTA wire format verbatim — deliberately not snake_case.
_ETA_FIELDS = ("rn", "rt", "destNm", "staNm", "stpDe", "prdt", "arrT", "isApp", "isSch", "isDly", "isFlt")


@dataclass(frozen=True)
class Eta:
    rn: str  # run number — unique per train, recycled across the day
    rt: str  # route code: Red, Blue, Brn, G, Org, P, Pink, Y
    destNm: str  # destination, e.g. "Kimball"
    staNm: str  # station name, e.g. "Southport"
    stpDe: str  # platform description, e.g. "Service toward Loop"
    prdt: str  # when the prediction was generated (naive Chicago local time)
    arrT: str  # predicted arrival (naive Chicago local time)
    isApp: str  # "1" = approaching/due
    isSch: str  # "1" = schedule-based, no live train being tracked
    isDly: str  # "1" = running delayed
    isFlt: str  # "1" = prediction flagged faulty


@dataclass(frozen=True)
class ArrivalsResult:
    as_of: str  # CTA server time (tmst) — the only clock ETAs may be compared to
    etas: list[Eta]


def fetch_arrivals(api_key: str, stop_id: str) -> ArrivalsResult:
    query = urllib.parse.urlencode({"key": api_key, "stpid": stop_id, "outputType": "JSON"})
    with urllib.request.urlopen(f"{ARRIVALS_URL}?{query}", timeout=30) as res:
        print(f"cta request res!!!!! {res}")
        body = json.load(res)

    ctatt = body.get("ctatt") if isinstance(body, dict) else None
    # API errors come back as HTTP 200 with a nonzero errCd
    if not ctatt or ctatt.get("errCd") != "0":
        code = (ctatt or {}).get("errCd", "?")
        name = (ctatt or {}).get("errNm") or "malformed response"
        raise RuntimeError(f"CTA API error {code}: {name}")

    # eta is absent when no trains are due, and may decode as a bare object for a single arrival
    raw = ctatt.get("eta") or []
    if isinstance(raw, dict):
        raw = [raw]
    etas = [Eta(**{f: item.get(f, "") for f in _ETA_FIELDS}) for item in raw]
    return ArrivalsResult(as_of=ctatt["tmst"], etas=etas)