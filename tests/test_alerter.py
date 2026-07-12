from __future__ import annotations

import unittest

from elbuzz.alerter import HEADS_UP, LEAVE_NOW, Alerter
from elbuzz.cta import ArrivalsResult, Eta


def make_eta(**overrides) -> Eta:
    fields = dict(
        rn="417",
        rt="Brn",
        destNm="Kimball",
        staNm="Irving Park",
        stpDe="Service toward Kimball",
        prdt="2026-07-12T08:00:00",
        arrT="2026-07-12T08:10:00",
        isApp="0",
        isSch="0",
        isDly="0",
        isFlt="0",
    )
    fields.update(overrides)
    return Eta(**fields)


def arrivals(as_of: str, etas: list) -> ArrivalsResult:
    return ArrivalsResult(as_of=as_of, etas=etas)


class AlerterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.alerter = Alerter(walk_minutes=7, heads_up_minutes=12)

    def test_no_alert_outside_heads_up_horizon(self):
        out = self.alerter.evaluate(arrivals("2026-07-12T08:00:00", [make_eta(arrT="2026-07-12T08:15:00")]))
        self.assertEqual(out, [])

    def test_heads_up_fires_once_then_escalates_to_leave_now_once(self):
        arrT = "2026-07-12T08:11:00"

        out = self.alerter.evaluate(arrivals("2026-07-12T08:00:00", [make_eta(arrT=arrT)]))  # 11 min out
        self.assertEqual([a.tier for a in out], [HEADS_UP])

        out = self.alerter.evaluate(arrivals("2026-07-12T08:00:30", [make_eta(arrT=arrT)]))  # still heads-up range
        self.assertEqual(out, [])

        out = self.alerter.evaluate(arrivals("2026-07-12T08:04:00", [make_eta(arrT=arrT)]))  # 7 min = walk time
        self.assertEqual([a.tier for a in out], [LEAVE_NOW])
        self.assertEqual(out[0].minutes, 7)

        out = self.alerter.evaluate(arrivals("2026-07-12T08:04:30", [make_eta(arrT=arrT)]))
        self.assertEqual(out, [])

    def test_train_first_seen_too_close_to_catch_never_buzzes(self):
        # 3 min away with a 7 min walk: uncatchable
        out = self.alerter.evaluate(arrivals("2026-07-12T08:00:00", [make_eta(arrT="2026-07-12T08:03:00")]))
        self.assertEqual(out, [])

    def test_leave_now_can_fire_a_minute_early(self):
        out = self.alerter.evaluate(arrivals("2026-07-12T08:00:00", [make_eta(arrT="2026-07-12T08:07:45")]))
        self.assertEqual([a.tier for a in out], [LEAVE_NOW])

    def test_schedule_based_and_faulty_predictions_are_ignored(self):
        out = self.alerter.evaluate(
            arrivals(
                "2026-07-12T08:00:00",
                [
                    make_eta(rn="1", arrT="2026-07-12T08:07:00", isSch="1"),
                    make_eta(rn="2", arrT="2026-07-12T08:07:00", isFlt="1"),
                ],
            )
        )
        self.assertEqual(out, [])

    def test_routes_filter_drops_other_lines(self):
        alerter = Alerter(walk_minutes=7, heads_up_minutes=12, routes=("Brn",))
        out = alerter.evaluate(
            arrivals(
                "2026-07-12T08:00:00",
                [
                    make_eta(rn="1", rt="Red", arrT="2026-07-12T08:07:00"),
                    make_eta(rn="2", rt="Brn", arrT="2026-07-12T08:07:00"),
                ],
            )
        )
        self.assertEqual([a.eta.rt for a in out], ["Brn"])

    def test_multiple_trains_alert_independently(self):
        out = self.alerter.evaluate(
            arrivals(
                "2026-07-12T08:00:00",
                [
                    make_eta(rn="1", arrT="2026-07-12T08:07:00"),
                    make_eta(rn="2", arrT="2026-07-12T08:11:00"),
                ],
            )
        )
        self.assertEqual([a.tier for a in out], [LEAVE_NOW, HEADS_UP])

    def test_run_that_leaves_feed_is_forgotten_so_recycled_run_number_can_realert(self):
        out = self.alerter.evaluate(arrivals("2026-07-12T08:00:00", [make_eta(arrT="2026-07-12T08:11:00")]))
        self.assertEqual(len(out), 1)

        self.alerter.evaluate(arrivals("2026-07-12T08:12:00", []))  # train arrived, feed empty

        out = self.alerter.evaluate(arrivals("2026-07-12T17:00:00", [make_eta(arrT="2026-07-12T17:11:00")]))
        self.assertEqual([a.tier for a in out], [HEADS_UP])


if __name__ == "__main__":
    unittest.main()
