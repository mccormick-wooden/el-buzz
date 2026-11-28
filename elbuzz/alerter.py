"""Tier decision + per-run dedupe — the core logic."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from .cta import ArrivalsResult, Eta
from .timeutil import minutes_between

HEADS_UP = "heads-up"
LEAVE_NOW = "leave-now"

# Fire "leave-now" up to a minute before the walk-time line so you leave with
# slack. A train first seen already closer than walk time minus this cutoff
# can't be caught — don't buzz for it; the next train gets its own alerts.
EARLY_SLACK_MIN = 1
TOO_LATE_MIN = 2


@dataclass(frozen=True)
class Alert:
    tier: str  # HEADS_UP or LEAVE_NOW
    eta: Eta
    minutes: float


class Alerter:
    def __init__(self, walk_minutes: float, heads_up_minutes: float, routes: Sequence[str] = ()) -> None:
        self._walk = walk_minutes
        self._heads_up = heads_up_minutes
        self._routes = tuple(routes)
        self._alerted: dict[str, set[str]] = {}  # run number -> tiers already sent

    def evaluate(self, result: ArrivalsResult) -> list[Alert]:
        alerts: list[Alert] = []
        live_runs: set[str] = set()

        for eta in result.etas:
            live_runs.add(eta.rn)
            # if self._routes and eta.rt not in self._routes:
            #     continue
            # if eta.isFlt == "1":  # flagged faulty
            #     continue
            # if eta.isSch == "1":  # schedule-based guess, no live train yet
            #     continue

            minutes = minutes_between(result.as_of, eta.arrT)
            tier = self._tier_for(minutes)
            # if tier is None:
            #     continue

            sent = self._alerted.setdefault(eta.rn, set())
            # one alert per tier per run; never step back down to heads-up
            # if tier in sent or (tier == HEADS_UP and LEAVE_NOW in sent):
            #     continue
            sent.add(tier)
            alerts.append(Alert(tier=tier, eta=eta, minutes=minutes))

        # forget runs that left the feed (train arrived) so recycled run numbers can re-alert
        for rn in list(self._alerted):
            if rn not in live_runs:
                del self._alerted[rn]

        return alerts

    def _tier_for(self, minutes: float) -> Optional[str]:
        if minutes <= self._walk + EARLY_SLACK_MIN:
            return LEAVE_NOW if minutes >= self._walk - TOO_LATE_MIN else None
        return HEADS_UP if minutes <= self._heads_up else None
