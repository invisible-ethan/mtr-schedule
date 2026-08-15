from __future__ import annotations

import unittest

from mtr_schedule.client import get_schedule, next_trains


class LiveNextTrainApiTests(unittest.TestCase):
    def test_tsuen_wan_line_admiralty(self) -> None:
        payload = get_schedule("TWL", "ADM")
        self.assertEqual(payload["status"], 1)
        self.assertIn("TWL-ADM", payload["data"])
        trains = next_trains(payload, line="TWL", sta="ADM")
        for train in trains:
            self.assertEqual(train.seq, "1")
            self.assertEqual(len(train.dest), 3)
            self.assertTrue(train.time)

    def test_invalid_pair_is_status_zero(self) -> None:
        from mtr_schedule.client import MtrApiError

        with self.assertRaises(MtrApiError) as ctx:
            get_schedule("ISL", "TSW")
        self.assertEqual(ctx.exception.payload.get("status"), 0)
        self.assertEqual(ctx.exception.payload.get("error", {}).get("errorCode"), "NT-204")


if __name__ == "__main__":
    unittest.main()
