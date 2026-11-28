"""Poll loop: only polls inside configured alert windows (Chicago time)."""
from __future__ import annotations

import sys
import time

# from .alerter import Alerter
from .config import load_config
from .cta import fetch_arrivals
from .notify import notify
from .timeutil import chicago_now, in_window


def main() -> None:
    cfg = load_config()
    # alerter = Alerter(walk_minutes=cfg.walk_minutes, heads_up_minutes=cfg.heads_up_minutes, routes=cfg.routes)

    windows = "; ".join(f"{'/'.join(w.days)} {w.start}-{w.end}" for w in cfg.windows)
    print(
        f"el-buzz: stop {cfg.stop_id}, heads-up at {cfg.heads_up_minutes} min, "
        f"leave-now at {cfg.walk_minutes} min, polling every {cfg.poll_seconds}s "
        f"during {windows} (Chicago time)",
        flush=True,
    )

    while True:
        now = chicago_now()
        if in_window(cfg.windows, now):
            try:
                arrivals = fetch_arrivals(cfg.cta_api_key, cfg.stop_id)
                print(f"arrivals! {arrivals}")
                # for alert in alerter.evaluate(arrivals):
                #     print(
                #         f"[{now.day} {now.hhmm}] {alert.tier}: {alert.eta.rt} to "
                #         f"{alert.eta.destNm} in {alert.minutes:.1f} min",
                #         flush=True,
                #     )
                #     notify(cfg.ntfy, alert)
            except Exception as err:
                print(f"[{now.day} {now.hhmm}] poll failed: {err}", file=sys.stderr, flush=True)
        time.sleep(cfg.poll_seconds)


if __name__ == "__main__":
    main()
