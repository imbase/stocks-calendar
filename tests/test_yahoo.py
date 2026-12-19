import datetime as dt
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from scripts import generate_calendar as gen


class YahooTests(unittest.TestCase):
    @patch("yfinance.Ticker")
    def test_partial_failure_and_window(self, ticker):
        end = dt.date(2027, 3, 19)
        later = end + dt.timedelta(days=1)
        ticker.side_effect = [
            TimeoutError(), SimpleNamespace(calendar={}),
            SimpleNamespace(calendar={"Earnings Date": [end, later]}),
            SimpleNamespace(calendar={"Earnings Date": [later]}),
        ]
        warnings, dates = [], {}
        rows = gen.load_earnings_rows(
            config={"earnings": {"provider": "yahoo"}},
            symbols=["X", "Y", "Z", "W"], start_date=end - dt.timedelta(days=90),
            end_date=end, fixture=None, warnings=warnings, dates=dates,
        )
        self.assertEqual(rows, [{"symbol": "Z", "date": end.isoformat()}])
        self.assertEqual(dates["W"], later.isoformat())
        self.assertEqual(len(warnings), 2)

    @patch("sys.argv", ["generate_calendar.py"])
    @patch("pathlib.Path.write_text")
    @patch("yfinance.Ticker", side_effect=TimeoutError)
    def test_outage_prevents_writes(self, ticker, write):
        with self.assertRaisesRegex(RuntimeError, "No Yahoo"):
            gen.main()
        write.assert_not_called()
