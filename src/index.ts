import { setTimeout as sleep } from "node:timers/promises";
import { Alerter } from "./alerter.ts";
import { loadConfig } from "./config.ts";
import { fetchArrivals } from "./cta.ts";
import { notify } from "./notify.ts";
import { chicagoNow, inWindow } from "./time.ts";

const cfg = loadConfig();
const alerter = new Alerter(cfg);

const windows = cfg.windows.map((w) => `${w.days.join("/")} ${w.start}-${w.end}`).join("; ");
console.log(
  `el-buzz: stop ${cfg.stopId}, heads-up at ${cfg.headsUpMinutes} min, leave-now at ${cfg.walkMinutes} min, ` +
    `polling every ${cfg.pollSeconds}s during ${windows} (Chicago time)`,
);

while (true) {
  const now = chicagoNow();
  if (inWindow(cfg.windows, now)) {
    try {
      const arrivals = await fetchArrivals(cfg.ctaApiKey, cfg.stopId);
      for (const alert of alerter.evaluate(arrivals)) {
        console.log(
          `[${now.day} ${now.hhmm}] ${alert.tier}: ${alert.eta.rt} to ${alert.eta.destNm} in ${alert.minutes.toFixed(1)} min`,
        );
        await notify(cfg.ntfy, alert);
      }
    } catch (err) {
      console.error(`[${now.day} ${now.hhmm}] poll failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  }
  await sleep(cfg.pollSeconds * 1_000);
}
