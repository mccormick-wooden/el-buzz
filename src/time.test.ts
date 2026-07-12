import assert from "node:assert/strict";
import { test } from "node:test";
import { chicagoNow, inWindow, minutesBetween } from "./time.ts";

test("minutesBetween handles both CTA timestamp formats", () => {
  assert.equal(minutesBetween("2026-07-12T08:00:00", "2026-07-12T08:10:30"), 10.5);
  assert.equal(minutesBetween("20260712 08:00:00", "2026-07-12T08:07:00"), 7);
});

test("minutesBetween throws on garbage", () => {
  assert.throws(() => minutesBetween("not-a-time", "2026-07-12T08:07:00"));
});

test("inWindow matches day and time range, end-exclusive", () => {
  const windows = [{ days: ["Mon", "Fri"], start: "07:30", end: "09:00" }];
  assert.equal(inWindow(windows, { day: "Mon", hhmm: "08:00" }), true);
  assert.equal(inWindow(windows, { day: "Mon", hhmm: "07:30" }), true);
  assert.equal(inWindow(windows, { day: "Mon", hhmm: "07:29" }), false);
  assert.equal(inWindow(windows, { day: "Mon", hhmm: "09:00" }), false);
  assert.equal(inWindow(windows, { day: "Tue", hhmm: "08:00" }), false);
});

test("chicagoNow returns short weekday and zero-padded 24h HH:MM in Chicago time", () => {
  // 2026-07-12 12:00 UTC is a Sunday, 07:00 CDT
  const now = chicagoNow(new Date("2026-07-12T12:00:00Z"));
  assert.equal(now.day, "Sun");
  assert.equal(now.hhmm, "07:00");
});
