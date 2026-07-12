"""Chicago-local time handling."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Sequence
from zoneinfo import ZoneInfo

CHICAGO = ZoneInfo("America/Chicago")
DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")  # aligned with datetime.weekday()

# CTA timestamps are naive Chicago local time with no zone/offset. Both operands
# of an ETA share the same zone, so naive datetimes subtract correctly. Two
# formats appear in the wild: "2026-07-12T08:15:30" and "20260712 08:15:30".
_CTA_FORMATS = ("%Y-%m-%dT%H:%M:%S", "%Y%m%d %H:%M:%S", "%Y-%m-%d %H:%M:%S")


@dataclass(frozen=True)
class AlertWindow:
    days: tuple[str, ...]  # short weekday names: Mon, Tue, ...
    start: str  # "HH:MM", 24h, Chicago time
    end: str


@dataclass(frozen=True)
class LocalTime:
    day: str
    hhmm: str


def chicago_now(now: Optional[datetime] = None) -> LocalTime:
    local = (now or datetime.now(tz=CHICAGO)).astimezone(CHICAGO)
    return LocalTime(day=DAY_NAMES[local.weekday()], hhmm=local.strftime("%H:%M"))


def in_window(windows: Sequence[AlertWindow], now: LocalTime) -> bool:
    return any(now.day in w.days and w.start <= now.hhmm < w.end for w in windows)


def minutes_between(from_local: str, to_local: str) -> float:
    return (_parse_naive(to_local) - _parse_naive(from_local)).total_seconds() / 60


def _parse_naive(s: str) -> datetime:
    for fmt in _CTA_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unparseable CTA timestamp: {s}")
