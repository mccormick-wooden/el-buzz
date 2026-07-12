export interface AlertWindow {
  days: string[]; // short weekday names: Mon, Tue, ...
  start: string; // "HH:MM", 24h, Chicago time
  end: string;
}

export interface LocalTime {
  day: string;
  hhmm: string;
}

const CHICAGO_FMT = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/Chicago",
  weekday: "short",
  hourCycle: "h23",
  hour: "2-digit",
  minute: "2-digit",
});

export function chicagoNow(date = new Date()): LocalTime {
  const parts = Object.fromEntries(
    CHICAGO_FMT.formatToParts(date).map((p) => [p.type, p.value]),
  );
  return { day: parts.weekday, hhmm: `${parts.hour}:${parts.minute}` };
}

export function inWindow(windows: AlertWindow[], now: LocalTime): boolean {
  return windows.some(
    (w) => w.days.includes(now.day) && w.start <= now.hhmm && now.hhmm < w.end,
  );
}

export function minutesBetween(fromLocal: string, toLocal: string): number {
  return (parseNaive(toLocal) - parseNaive(fromLocal)) / 60_000;
}

// CTA timestamps are naive Chicago local time with no zone/offset. Both operands
// of an ETA share the same zone, so parse against a fixed reference (UTC) and
// subtract. Two formats appear in the wild: "2026-07-12T08:15:30" and
// "20260712 08:15:30".
function parseNaive(s: string): number {
  const iso = /^\d{8} /.test(s)
    ? `${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6, 8)}T${s.slice(9)}`
    : s.replace(" ", "T");
  const ms = Date.parse(`${iso}Z`);
  if (Number.isNaN(ms)) throw new Error(`Unparseable CTA timestamp: ${s}`);
  return ms;
}
