from __future__ import annotations

import unittest
from datetime import datetime, timezone

from elbuzz.timeutil import AlertWindow, LocalTime, chicago_now, in_window, minutes_between


class MinutesBetweenTest(unittest.TestCase):
    def test_handles_both_cta_timestamp_formats(self):
        self.assertEqual(minutes_between("2026-07-12T08:00:00", "2026-07-12T08:10:30"), 10.5)
        self.assertEqual(minutes_between("20260712 08:00:00", "2026-07-12T08:07:00"), 7)

    def test_raises_on_garbage(self):
        with self.assertRaises(ValueError):
            minutes_between("not-a-time", "2026-07-12T08:07:00")


class InWindowTest(unittest.TestCase):
    WINDOWS = (AlertWindow(days=("Mon", "Fri"), start="07:30", end="09:00"),)

    def test_matches_day_and_time_range_end_exclusive(self):
        self.assertTrue(in_window(self.WINDOWS, LocalTime(day="Mon", hhmm="08:00")))
        self.assertTrue(in_window(self.WINDOWS, LocalTime(day="Mon", hhmm="07:30")))
        self.assertFalse(in_window(self.WINDOWS, LocalTime(day="Mon", hhmm="07:29")))
        self.assertFalse(in_window(self.WINDOWS, LocalTime(day="Mon", hhmm="09:00")))
        self.assertFalse(in_window(self.WINDOWS, LocalTime(day="Tue", hhmm="08:00")))


class ChicagoNowTest(unittest.TestCase):
    def test_returns_short_weekday_and_zero_padded_hhmm_in_chicago_time(self):
        # 2026-07-12 12:00 UTC is a Sunday, 07:00 CDT
        now = chicago_now(datetime(2026, 7, 12, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(now, LocalTime(day="Sun", hhmm="07:00"))


if __name__ == "__main__":
    unittest.main()
