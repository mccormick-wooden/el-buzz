import type { ArrivalsResult, Eta } from "./cta.ts";
import { minutesBetween } from "./time.ts";

export type Tier = "heads-up" | "leave-now";

export interface Alert {
  tier: Tier;
  eta: Eta;
  minutes: number;
}

export interface AlerterConfig {
  walkMinutes: number; // walk time to the platform — the "leave now" line
  headsUpMinutes: number; // early-warning horizon
  routes?: string[]; // route codes to watch; empty/absent = all
}

// Fire "leave-now" up to a minute before the walk-time line so you leave with
// slack. A train first seen already closer than walk time minus this cutoff
// can't be caught — don't buzz for it; the next train gets its own alerts.
const EARLY_SLACK_MIN = 1;
const TOO_LATE_MIN = 2;

export class Alerter {
  #cfg: AlerterConfig;
  #alerted = new Map<string, Set<Tier>>(); // run number -> tiers already sent

  constructor(cfg: AlerterConfig) {
    this.#cfg = cfg;
  }

  evaluate(result: ArrivalsResult): Alert[] {
    const alerts: Alert[] = [];
    const liveRuns = new Set<string>();

    for (const eta of result.etas) {
      liveRuns.add(eta.rn);
      if (this.#cfg.routes?.length && !this.#cfg.routes.includes(eta.rt)) continue;
      if (eta.isFlt === "1") continue; // flagged faulty
      if (eta.isSch === "1") continue; // schedule-based guess, no live train yet

      const minutes = minutesBetween(result.asOf, eta.arrT);
      const tier = this.#tierFor(minutes);
      if (tier === null) continue;

      const sent = this.#alerted.get(eta.rn) ?? new Set<Tier>();
      // one alert per tier per run; never step back down to heads-up
      if (sent.has(tier) || (tier === "heads-up" && sent.has("leave-now"))) continue;
      sent.add(tier);
      this.#alerted.set(eta.rn, sent);
      alerts.push({ tier, eta, minutes });
    }

    // forget runs that left the feed (train arrived) so recycled run numbers can re-alert
    for (const rn of this.#alerted.keys()) {
      if (!liveRuns.has(rn)) this.#alerted.delete(rn);
    }

    return alerts;
  }

  #tierFor(minutes: number): Tier | null {
    const { walkMinutes, headsUpMinutes } = this.#cfg;
    if (minutes <= walkMinutes + EARLY_SLACK_MIN) {
      return minutes >= walkMinutes - TOO_LATE_MIN ? "leave-now" : null;
    }
    return minutes <= headsUpMinutes ? "heads-up" : null;
  }
}
