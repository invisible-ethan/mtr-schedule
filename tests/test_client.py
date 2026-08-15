from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from mtr_schedule.client import MtrApiError, get_schedule, next_trains
from mtr_schedule.stations import is_valid_pair, lines_for_station

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class NextTrainParsingTests(unittest.TestCase):
    def test_picks_first_train_each_direction(self) -> None:
        payload = load_fixture("twl_adm.json")
        trains = next_trains(payload, line="TWL", sta="ADM")
        self.assertEqual([train.direction for train in trains], ["UP", "DOWN"])
        self.assertEqual(trains[0].dest, "TSW")
        self.assertEqual(trains[0].minutes, 258)
        self.assertEqual(trains[0].platform, "1")
        self.assertEqual(trains[1].dest, "CEN")
        self.assertEqual(trains[1].minutes, 259)

    def test_empty_directions_yield_no_trains(self) -> None:
        payload = load_fixture("tkl_tko_empty.json")
        self.assertEqual(next_trains(payload, line="TKL", sta="TKO"), [])

    def test_status_zero_raises(self) -> None:
        error_body = json.dumps(
            {
                "status": 0,
                "message": "The contents are empty!",
                "error": {"errorCode": "NT-204", "errorMsg": "The contents are empty!"},
            }
        ).encode()

        class FakeResponse:
            status = 200

            def read(self) -> bytes:
                return error_body

            def __enter__(self) -> FakeResponse:
                return self

            def __exit__(self, *args: object) -> None:
                return None

        with patch("mtr_schedule.client.urllib.request.urlopen", return_value=FakeResponse()):
            with self.assertRaises(MtrApiError) as ctx:
                get_schedule("ISL", "TSW")
        self.assertEqual(ctx.exception.payload["error"]["errorCode"], "NT-204")


class StationCatalogueTests(unittest.TestCase):
    def test_admiralty_is_an_interchange(self) -> None:
        self.assertEqual(lines_for_station("ADM"), ["EAL", "SIL", "TWL", "ISL"])

    def test_valid_pairs(self) -> None:
        self.assertTrue(is_valid_pair("TWL", "ADM"))
        self.assertTrue(is_valid_pair("EAL", "RAC"))
        self.assertFalse(is_valid_pair("ISL", "TSW"))
        self.assertFalse(is_valid_pair("XXX", "ADM"))


if __name__ == "__main__":
    unittest.main()
