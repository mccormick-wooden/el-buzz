import type { Alert } from "./alerter.ts";

export interface NtfyConfig {
  server: string;
  topic: string;
}

const ROUTE_NAMES: Record<string, string> = {
  Red: "Red",
  Blue: "Blue",
  Brn: "Brown",
  G: "Green",
  Org: "Orange",
  P: "Purple",
  Pink: "Pink",
  Y: "Yellow",
};

export async function notify(cfg: NtfyConfig, alert: Alert): Promise<void> {
  const { eta, tier, minutes } = alert;
  const route = ROUTE_NAMES[eta.rt] ?? eta.rt;
  const delayed = eta.isDly === "1" ? " (running delayed)" : "";
  const body = `${route} Line to ${eta.destNm}: ${Math.round(minutes)} min from ${eta.staNm}${delayed}`;

  const res = await fetch(`${cfg.server}/${encodeURIComponent(cfg.topic)}`, {
    method: "POST",
    headers: {
      Title: tier === "leave-now" ? "Leave now" : "Train heads-up",
      Priority: tier === "leave-now" ? "urgent" : "default",
      Tags: tier === "leave-now" ? "rotating_light,train" : "train",
    },
    body,
  });
  if (!res.ok) throw new Error(`ntfy returned HTTP ${res.status}`);
}
