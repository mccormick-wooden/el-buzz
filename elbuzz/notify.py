"""ntfy publisher."""
from __future__ import annotations

import urllib.parse
import urllib.request
from dataclasses import dataclass

from .alerter import LEAVE_NOW, Alert

ROUTE_NAMES = {
    "Red": "Red",
    "Blue": "Blue",
    "Brn": "Brown",
    "G": "Green",
    "Org": "Orange",
    "P": "Purple",
    "Pink": "Pink",
    "Y": "Yellow",
}


@dataclass(frozen=True)
class NtfyConfig:
    server: str
    topic: str


def notify(cfg: NtfyConfig, alert: Alert) -> None:
    eta = alert.eta
    route = ROUTE_NAMES.get(eta.rt, eta.rt)
    delayed = " (running delayed)" if eta.isDly == "1" else ""
    body = f"{route} Line to {eta.destNm}: {round(alert.minutes)} min from {eta.staNm}{delayed}"
    leave_now = alert.tier == LEAVE_NOW
    req = urllib.request.Request(
        f"{cfg.server}/{urllib.parse.quote(cfg.topic)}",
        data=body.encode("utf-8"),
        headers={
            "Title": "Leave now" if leave_now else "Train heads-up",
            "Priority": "urgent" if leave_now else "default",
            "Tags": "rotating_light,train" if leave_now else "train",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30):
        pass  # non-2xx raises HTTPError
