import { readFileSync } from "node:fs";
import type { AlertWindow } from "./time.ts";
import type { NtfyConfig } from "./notify.ts";

export interface Config {
  ctaApiKey: string;
  ntfy: NtfyConfig;
  stopId: string;
  routes?: string[];
  walkMinutes: number;
  headsUpMinutes: number;
  pollSeconds: number;
  windows: AlertWindow[];
}

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const HHMM = /^([01]\d|2[0-3]):[0-5]\d$/;

export function loadConfig(path = new URL("../config.json", import.meta.url)): Config {
  let raw: string;
  try {
    raw = readFileSync(path, "utf8");
  } catch {
    throw new Error("config.json not found — copy config.example.json to config.json and fill it in");
  }
  const cfg = JSON.parse(raw) as Config;
  cfg.ctaApiKey = process.env.CTA_API_KEY ?? cfg.ctaApiKey;
  if (cfg.ntfy != null && process.env.NTFY_TOPIC != null) cfg.ntfy.topic = process.env.NTFY_TOPIC;
  validate(cfg);
  return cfg;
}

function validate(cfg: Config): void {
  const fail = (msg: string) => {
    throw new Error(`config: ${msg}`);
  };
  if (!cfg.ctaApiKey || cfg.ctaApiKey.startsWith("YOUR_")) {
    fail("ctaApiKey missing — apply for a key at https://www.transitchicago.com/developers/traintrackerapply/");
  }
  if (!cfg.ntfy?.server || !cfg.ntfy?.topic || cfg.ntfy.topic.includes("CHANGE")) {
    fail("ntfy.server and ntfy.topic required — pick a long, unguessable topic name");
  }
  if (!/^3\d{4}$/.test(cfg.stopId ?? "")) {
    fail("stopId must be a 5-digit platform stop ID (30xxx, direction-specific), not a 4xxxx station ID");
  }
  if (!(cfg.walkMinutes > 0)) fail("walkMinutes must be > 0");
  if (!(cfg.headsUpMinutes > cfg.walkMinutes)) fail("headsUpMinutes must be greater than walkMinutes");
  if (!(cfg.pollSeconds >= 15)) fail("pollSeconds must be >= 15 (CTA predictions refresh ~once a minute)");
  if (!Array.isArray(cfg.windows) || cfg.windows.length === 0) fail("at least one alert window is required");
  for (const w of cfg.windows) {
    if (!Array.isArray(w.days) || w.days.length === 0 || !w.days.every((d) => DAYS.includes(d))) {
      fail(`window days must be among: ${DAYS.join(", ")}`);
    }
    if (!HHMM.test(w.start) || !HHMM.test(w.end) || w.start >= w.end) {
      fail("window start/end must be HH:MM (24h, Chicago time) with start before end");
    }
  }
}
