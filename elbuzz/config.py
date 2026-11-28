"""config.json loading and validation.

JSON keys stay camelCase to match config.example.json; CTA_API_KEY and
NTFY_TOPIC env vars override the file.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .notify import NtfyConfig
from .timeutil import DAY_NAMES, AlertWindow

_ROOT = Path(__file__).resolve().parent.parent
_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_STOP_ID = re.compile(r"^3\d{4}$")


@dataclass(frozen=True)
class Config:
    cta_api_key: str
    ntfy: NtfyConfig
    stop_id: str
    routes: tuple[str, ...]
    walk_minutes: float
    heads_up_minutes: float
    poll_seconds: float
    windows: tuple[AlertWindow, ...]


def load_config(path: Optional[Path] = None) -> Config:
    path = path or _ROOT / "config.json"
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError:
        raise SystemExit("config.json not found — copy config.example.json to config.json and fill it in")

    ntfy_raw = data.get("ntfy") or {}
    cfg = Config(
        cta_api_key=os.environ.get("CTA_API_KEY") or data.get("ctaApiKey") or "",
        ntfy=NtfyConfig(
            server=ntfy_raw.get("server") or "",
            topic=os.environ.get("NTFY_TOPIC") or ntfy_raw.get("topic") or "",
        ),
        stop_id=data.get("stopId") or "",
        routes=tuple(data.get("routes") or ()),
        walk_minutes=data.get("walkMinutes") or 0,
        heads_up_minutes=data.get("headsUpMinutes") or 0,
        poll_seconds=data.get("pollSeconds") or 0,
        windows=tuple(
            AlertWindow(days=tuple(w.get("days") or ()), start=w.get("start") or "", end=w.get("end") or "")
            for w in data.get("windows") or ()
        ),
    )
    _validate(cfg)
    return cfg


def _validate(cfg: Config) -> None:
    def fail(msg: str) -> None:
        raise SystemExit(f"config: {msg}")

    if not cfg.cta_api_key or cfg.cta_api_key.startswith("YOUR_"):
        fail("ctaApiKey missing — apply for a key at https://www.transitchicago.com/developers/traintrackerapply/")
    # if not cfg.ntfy.server or not cfg.ntfy.topic or "CHANGE" in cfg.ntfy.topic:
        # fail("ntfy.server and ntfy.topic required — pick a long, unguessable topic name")
    if not _STOP_ID.match(cfg.stop_id):
        fail("stopId must be a 5-digit platform stop ID (30xxx, direction-specific), not a 4xxxx station ID")
    if not cfg.walk_minutes > 0:
        fail("walkMinutes must be > 0")
    if not cfg.heads_up_minutes > cfg.walk_minutes:
        fail("headsUpMinutes must be greater than walkMinutes")
    # if not cfg.poll_seconds >= 15:
        # fail("pollSeconds must be >= 15 (CTA predictions refresh ~once a minute)")
    if not cfg.windows:
        fail("at least one alert window is required")
    for w in cfg.windows:
        if not w.days or not all(d in DAY_NAMES for d in w.days):
            fail("window days must be among: " + ", ".join(DAY_NAMES))
        if not _HHMM.match(w.start) or not _HHMM.match(w.end) or w.start >= w.end:
            fail("window start/end must be HH:MM (24h, Chicago time) with start before end")
