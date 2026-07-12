import assert from "node:assert/strict";
import { test } from "node:test";
import { Alerter } from "./alerter.ts";
import type { ArrivalsResult, Eta } from "./cta.ts";

const CFG = { walkMinutes: 7, headsUpMinutes: 12 };

function eta(overrides: Partial<Eta> = {}): Eta {
  return {
    rn: "417",
    rt: "Brn",
    destNm: "Kimball",
    staNm: "Southport",
    stpDe: "Service toward Kimball",
    prdt: "2026-07-12T08:00:00",
    arrT: "2026-07-12T08:10:00",
    isApp: "0",
    isSch: "0",
    isDly: "0",
    isFlt: "0",
    ...overrides,
  };
}

function arrivals(asOf: string, etas: Eta[]): ArrivalsResult {
  return { asOf, etas };
}

test("no alert outside the heads-up horizon", () => {
  const a = new Alerter(CFG);
  const out = a.evaluate(arrivals("2026-07-12T08:00:00", [eta({ arrT: "2026-07-12T08:15:00" })]));
  assert.equal(out.length, 0);
});

test("heads-up fires once, then escalates to leave-now once", () => {
  const a = new Alerter(CFG);
  const arrT = "2026-07-12T08:11:00";

  let out = a.evaluate(arrivals("2026-07-12T08:00:00", [eta({ arrT })])); // 11 min out
  assert.equal(out.length, 1);
  assert.equal(out[0].tier, "heads-up");

  out = a.evaluate(arrivals("2026-07-12T08:00:30", [eta({ arrT })])); // still heads-up range
  assert.equal(out.length, 0);

  out = a.evaluate(arrivals("2026-07-12T08:04:00", [eta({ arrT })])); // 7 min = walk time
  assert.equal(out.length, 1);
  assert.equal(out[0].tier, "leave-now");
  assert.equal(out[0].minutes, 7);

  out = a.evaluate(arrivals("2026-07-12T08:04:30", [eta({ arrT })]));
  assert.equal(out.length, 0);
});

test("a train first seen too close to catch never buzzes", () => {
  const a = new Alerter(CFG);
  // 3 min away with a 7 min walk: uncatchable
  const out = a.evaluate(arrivals("2026-07-12T08:00:00", [eta({ arrT: "2026-07-12T08:03:00" })]));
  assert.equal(out.length, 0);
});

test("leave-now can fire a minute early", () => {
  const a = new Alerter(CFG);
  const out = a.evaluate(arrivals("2026-07-12T08:00:00", [eta({ arrT: "2026-07-12T08:07:45" })])); // 7.75 min
  assert.equal(out.length, 1);
  assert.equal(out[0].tier, "leave-now");
});

test("schedule-based and faulty predictions are ignored", () => {
  const a = new Alerter(CFG);
  const out = a.evaluate(
    arrivals("2026-07-12T08:00:00", [
      eta({ rn: "1", arrT: "2026-07-12T08:07:00", isSch: "1" }),
      eta({ rn: "2", arrT: "2026-07-12T08:07:00", isFlt: "1" }),
    ]),
  );
  assert.equal(out.length, 0);
});

test("routes filter drops other lines", () => {
  const a = new Alerter({ ...CFG, routes: ["Brn"] });
  const out = a.evaluate(
    arrivals("2026-07-12T08:00:00", [
      eta({ rn: "1", rt: "Red", arrT: "2026-07-12T08:07:00" }),
      eta({ rn: "2", rt: "Brn", arrT: "2026-07-12T08:07:00" }),
    ]),
  );
  assert.equal(out.length, 1);
  assert.equal(out[0].eta.rt, "Brn");
});

test("multiple trains alert independently", () => {
  const a = new Alerter(CFG);
  const out = a.evaluate(
    arrivals("2026-07-12T08:00:00", [
      eta({ rn: "1", arrT: "2026-07-12T08:07:00" }),
      eta({ rn: "2", arrT: "2026-07-12T08:11:00" }),
    ]),
  );
  assert.equal(out.length, 2);
  assert.equal(out[0].tier, "leave-now");
  assert.equal(out[1].tier, "heads-up");
});

test("a run that leaves the feed is forgotten, so a recycled run number can re-alert", () => {
  const a = new Alerter(CFG);
  let out = a.evaluate(arrivals("2026-07-12T08:00:00", [eta({ arrT: "2026-07-12T08:11:00" })]));
  assert.equal(out.length, 1);

  a.evaluate(arrivals("2026-07-12T08:12:00", [])); // train arrived, feed empty

  out = a.evaluate(arrivals("2026-07-12T17:00:00", [eta({ arrT: "2026-07-12T17:11:00" })]));
  assert.equal(out.length, 1);
  assert.equal(out[0].tier, "heads-up");
});
