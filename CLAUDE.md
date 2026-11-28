# el-buzz

Personal CTA "leave now" alerter. A small server polls the CTA Train Tracker API for one preconfigured stop and pushes a notification via [ntfy](https://ntfy.sh) when it's time to walk to the train. The buzz lands on an iPhone + Apple Watch through the ntfy app — there is deliberately no custom iOS app.

## Design decisions

- **Alert at "leave now", not at arrival.** The trigger is predicted arrival minus configured walk time. A buzz when the train is at the platform isn't actionable.
- **Two tiers per train:** `heads-up` (at `headsUpMinutes`) and `leave-now` (at `walkMinutes`, fired up to 1 min early). Each fires at most once per run number. A train first seen already inside the walk window (uncatchable) never buzzes.
- **ntfy instead of APNs:** no Apple developer account, certs, or iOS client needed. The Apple Watch mirrors iPhone notifications whenever the phone is locked — ideal for the commute case. Later phases (APNs, custom BLE wearable via ANCS) swap only `notify.py`.
- **Zero dependencies — stdlib only** (`urllib`, `zoneinfo`, `dataclasses`, `unittest`). There is nothing to pip install, no venv needed. Keep it that way unless something clearly earns a dependency.

## Architecture

- `elbuzz/__main__.py` — poll loop; only polls inside configured alert windows (Chicago time). Run with `python3 -m elbuzz`.
- `elbuzz/cta.py` — Train Tracker `ttarrivals` client
- `elbuzz/alerter.py` — tier decision + per-run dedupe. The core logic; keep it unit-tested.
- `elbuzz/notify.py` — ntfy publisher
- `elbuzz/timeutil.py` — Chicago-local time handling
- `elbuzz/config.py` — loads/validates `config.json` (gitignored; `config.example.json` is the template). `CTA_API_KEY` and `NTFY_TOPIC` env vars override the file.
- `deploy/` — Raspberry Pi (DietPi) systemd units. Pull-based: `el-buzz-update.timer` runs `update.sh` every 5 min, which resets to `origin/main`, runs tests, and restarts — but never inside an alert window, since dedupe state is in-memory. Paths assume a checkout at `/opt/el-buzz`.

## CTA API quirks (important)

- **Timestamps (`tmst`, `arrT`, `prdt`) are naive Chicago local time** — no zone, no offset. Never compare them to the server's clock; compute ETAs as `arrT − tmst` using values from the same response. Two formats appear in the wild: `2026-07-12T08:15:30` and `20260712 08:15:30`; `_parse_naive` in `elbuzz/timeutil.py` handles both.
- **Boolean flags are the strings "0"/"1":** `isSch` (schedule-based, no live train — skipped), `isFlt` (faulty — skipped), `isDly` (delayed — annotated in the notification), `isApp` (approaching).
- `eta` may be **absent** (no upcoming trains) or a **bare object** instead of an array for a single arrival.
- Errors come back **HTTP 200 with a nonzero `errCd`**; success is `errCd === "0"`.
- Predictions refresh roughly once a minute; polling faster than ~15s is pointless (config enforces this).
- Stop IDs: platform-level `stpid` is `30xxx` and direction-specific (what we use); station-level `mapid` is `4xxxx`. Our stop is **Brown Line Irving Park**: `30282` Loop-bound (configured), `30281` Kimball-bound.

## Commands

- `python3 -m unittest` — unit tests (stdlib `unittest`, no framework)
- `python3 -m elbuzz` — run the poller (requires a filled-in `config.json`)

## Conventions

- Python ≥ 3.9, stdlib only — no runtime or dev dependencies. `from __future__ import annotations` in every module keeps modern type syntax working on 3.9.
- `Eta` field names mirror the CTA wire format verbatim (`destNm`, `isSch`, …) — deliberately not snake_case, so they can be grepped against the API docs. Everything else is PEP 8.
- `config.json` keys stay camelCase (matching `config.example.json` and the original schema).
- No secrets in git: `config.json` is gitignored.

## TODO

Setup (manual, user-only):

- [ ] Apply for a CTA Train Tracker API key (https://www.transitchicago.com/developers/traintrackerapply/)
- [ ] Install the ntfy iOS app, subscribe to a long random topic, enable time-sensitive notifications
- [ ] Create `config.json` (stop ID, walk time, windows)
- [x] Push repo to GitHub

Phase 1 hardening:

- [ ] First live run during a commute window; sanity-check ETAs against the Train Tracker app / platform signs
- [ ] Tune `walkMinutes` / `headsUpMinutes` after a week of real use
- [ ] Deploy somewhere always-on (launchd on a Mac, Raspberry Pi systemd, or Fly.io)

## Roadmap

1. ✅ **Phase 1:** server → ntfy → iPhone/Apple Watch
2. **Phase 2:** custom BLE wearable via ANCS (Apple Notification Center Service) — the wearable subscribes to iOS notifications directly, so the server stays unchanged
3. **Phase 3:** CTA Bus Tracker (separate API key, near-identical response shape)

Future ideas: multiple stops (home/work directions), per-window route filters, snooze topic.

## History

Originally scaffolded in TypeScript/Node (zero-dependency there too); ported to Python 2026-07-12 for team familiarity. The port is 1:1 — same module boundaries, same test cases.
