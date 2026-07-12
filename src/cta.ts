export interface Eta {
  rn: string; // run number — unique per train, recycled across the day
  rt: string; // route code: Red, Blue, Brn, G, Org, P, Pink, Y
  destNm: string; // destination, e.g. "Kimball"
  staNm: string; // station name, e.g. "Southport"
  stpDe: string; // platform description, e.g. "Service toward Loop"
  prdt: string; // when the prediction was generated (naive Chicago local time)
  arrT: string; // predicted arrival (naive Chicago local time)
  isApp: string; // "1" = approaching/due
  isSch: string; // "1" = schedule-based, no live train being tracked
  isDly: string; // "1" = running delayed
  isFlt: string; // "1" = prediction flagged faulty
}

export interface ArrivalsResult {
  asOf: string; // CTA server time (tmst) — the only clock ETAs may be compared to
  etas: Eta[];
}

interface CtattEnvelope {
  tmst: string;
  errCd: string;
  errNm: string | null;
  eta?: Eta | Eta[];
}

const ARRIVALS_URL = "https://lapi.transitchicago.com/api/1.0/ttarrivals.aspx";

export async function fetchArrivals(apiKey: string, stopId: string): Promise<ArrivalsResult> {
  const url = new URL(ARRIVALS_URL);
  url.searchParams.set("key", apiKey);
  url.searchParams.set("stpid", stopId);
  url.searchParams.set("outputType", "JSON");

  const res = await fetch(url);
  if (!res.ok) throw new Error(`CTA API returned HTTP ${res.status}`);

  const body = (await res.json()) as { ctatt?: CtattEnvelope };
  const ctatt = body.ctatt;
  // API errors come back as HTTP 200 with a nonzero errCd
  if (ctatt == null || ctatt.errCd !== "0") {
    throw new Error(`CTA API error ${ctatt?.errCd ?? "?"}: ${ctatt?.errNm ?? "malformed response"}`);
  }

  // eta is absent when no trains are due, and may decode as a bare object for a single arrival
  const raw = ctatt.eta ?? [];
  return { asOf: ctatt.tmst, etas: Array.isArray(raw) ? raw : [raw] };
}
