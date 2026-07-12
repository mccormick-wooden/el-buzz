# el-buzz 🚈

Buzzes your wrist when it's time to leave for the CTA train.

A tiny zero-dependency Python server polls the [CTA Train Tracker API](https://www.transitchicago.com/developers/) for your stop during your commute windows and pushes two alerts per train via [ntfy](https://ntfy.sh):

- **heads-up** — train is `headsUpMinutes` away (default 12)
- **leave-now** — train is `walkMinutes` away, i.e. leave right now and you'll make it

With the ntfy app on your iPhone, your Apple Watch taps your wrist automatically (notifications mirror to the Watch while the phone is locked). No iOS app to build or install from Xcode.

## Setup

1. **CTA API key** — apply at [transitchicago.com/developers/traintrackerapply](https://www.transitchicago.com/developers/traintrackerapply/) (free, takes a day or two).
2. **ntfy** — install the [ntfy iOS app](https://apps.apple.com/us/app/ntfy/id1625396347), subscribe to a topic with a long unguessable name (topics are effectively public — anyone who knows the name can read/post), and allow notifications. For leave-now alerts to break through Focus modes, enable critical/time-sensitive notifications for the app.
3. **Config:**

   ```sh
   cp config.example.json config.json
   ```

   Fill in your key and ntfy topic. The example is preconfigured for **Brown Line Irving Park, Loop-bound** (`stopId` 30282; Kimball-bound is 30281). Adjust `walkMinutes` and the alert windows (24h, Chicago time) to your commute.

4. **Run:**

   ```sh
   python3 -m elbuzz
   ```

Requires Python ≥ 3.9. Stdlib only — nothing to install, no venv needed.

## Finding your stop ID

Use the **platform-level stop ID** (`stpid`, five digits starting with 3) — it's direction-specific, so you only get alerts for trains going your way. Look yours up in the ["CTA System Information — List of 'L' Stops"](https://data.cityofchicago.org/Transportation/CTA-System-Information-List-of-L-Stops/8pix-ypme) dataset on the Chicago Data Portal (the `STOP_ID` column, with `STOP_NAME` like "Irving Park (Loop-bound)"). Station-level IDs (`4xxxx`) cover both directions and won't work here.

## Deploying

It's a single long-running process with no inbound ports and no dependencies — copy the directory anywhere Python 3.9+ runs and start it: a Raspberry Pi under `systemd` (Python comes preinstalled), a Mac mini under `launchd`, or Fly.io/Railway. Set `CTA_API_KEY` / `NTFY_TOPIC` as env vars to keep secrets out of the config file on shared machines.

## Development

```sh
python3 -m unittest        # unit tests (stdlib unittest)
python3 -m unittest -v     # verbose
```

## Roadmap

- **Phase 2** — custom BLE wearable (e.g. nRF52 + vibration motor, Bangle.js, PineTime) receiving alerts via ANCS
- **Phase 3** — CTA Bus Tracker support
