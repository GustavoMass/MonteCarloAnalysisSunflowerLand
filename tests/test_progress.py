"""Chapter goal progress: track bonus stays out of the daily rate; the auction week keeps only deliveries."""
import unittest

from sflmc import progress as P

TRACK = {"start": "2026-11-02T00:00:00Z", "tasks_begin": "2026-11-09T00:00:00Z", "end": "2026-12-01T00:00:00Z",
         "auction_week": "2026-11-23", "bounty_bonus": 70,
         "task_points": {"delivery": 5, "bounty": 5, "chore": 3, "coin_delivery": 10, "flower_delivery": 10},
         "milestones": [{"points": 100, "free_caps": 10, "premium_caps": 10},
                        {"points": 1000, "free_caps": 0, "premium_caps": 10},
                        {"points": 5000, "free_caps": 10, "premium_caps": 0}]}
NPCS = [{"per_delivery": 5, "freq": 1.0}, {"per_delivery": 15, "freq": 1.0}, {"per_delivery": 99, "freq": 1.0, "exclude": True}]


def rows(n, caps_day, pts_day, deliv_day, free=1, premium=1):
    # local time UTC-3, 12:00 every day from 9 Nov
    return {"rows": [{"at": f"2026-11-{9 + d:02d} 09:00", "caps": 100 + caps_day * d, "points": 1000 + pts_day * d,
                      "free": free, "premium": premium, "deliveries": deliv_day * d} for d in range(n)]}


class ProgressTest(unittest.TestCase):
    def test_track_bonus_not_in_rate_and_counted_in_total(self):
        r = P.evaluate(rows(10, 100, 500, 4), TRACK, {"caps": 5000, "points": 99999}, NPCS, tz_h=-3)
        self.assertAlmostEqual(r["caps"]["rate"], 100)
        self.assertEqual(r["caps"]["track_bonus"], 20)              # first milestone, both tracks
        self.assertEqual(r["caps"]["total"], 100 + 900 + 20)

    def test_auction_week_keeps_only_deliveries(self):
        r = P.evaluate(rows(10, 100, 500, 4), TRACK, {"caps": 99999, "points": 99999}, NPCS, tz_h=-3)
        self.assertAlmostEqual(r["caps"]["per_delivery"], 10)       # excluded NPC left out
        self.assertAlmostEqual(r["caps"]["delivery_rate"], 40)
        # lost board caps (100 - 40 - 70/7 = 50 a day) gave 5 points each
        self.assertAlmostEqual(r["points"]["delivery_rate"], 500 - 50 * 5)
        days, off = r["days_left"], r["auction_days_left"]
        self.assertAlmostEqual(off, 7)
        caps_end = 1000 + 100 * (days - off) + 40 * off
        pts_end = 1900 * 0 + 5500 + 500 * (days - off) + 250 * off
        self.assertAlmostEqual(r["points"]["projected"], pts_end, delta=1)
        self.assertAlmostEqual(r["caps"]["projected"], caps_end + 40, delta=1)  # all three milestones by then

    def test_goal_date_and_needed_rate(self):
        r = P.evaluate(rows(10, 100, 500, 4), TRACK, {"caps": 1500, "points": 99999}, NPCS, tz_h=-3)
        self.assertIsNotNone(r["caps"]["hit"])
        self.assertIsNone(r["points"]["hit"])
        self.assertLess(r["caps"]["need_rate"], r["caps"]["rate"])

    def test_add_row_one_per_day(self):
        h = rows(2, 10, 10, 1)
        farm = {"fetched": "2026-11-10 20:00", "activity": {"Duende Cap Collected": 500}}
        h = P.add_row(h, farm, {"caps": "Duende Cap Collected", "points": "Cave Dwellers Points Earned"})
        self.assertEqual(len(h["rows"]), 2)
        self.assertEqual(h["rows"][-1]["caps"], 500)


if __name__ == "__main__":
    unittest.main()
