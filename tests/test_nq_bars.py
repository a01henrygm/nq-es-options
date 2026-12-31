"""Real NQ candles from Yahoo, for Level drift. Answers are SYNTHETIC TEST DATA."""
import json
from datetime import datetime

import httpx

from backend import nq_bars as nb
from backend.database import Database
from backend.timeutil import ET
from tests.test_session_features import simulated_day


def text(rows, symbol="NQ=F"):
    k = list(zip(*rows))
    return json.dumps({"chart": {"result": [{"meta": {"symbol": symbol}, "timestamp": k[0], "indicators": {"quote": [{"open": k[1], "high": k[2], "low": k[3], "close": k[4]}]}}]}})


def test_empty_minutes_are_skipped_and_the_last_trade_joins_its_candle():
    r = nb.parse(text([(600, 20000, 20010, 19990, 20005), (660, None, None, None, None), (720, 20005, 20008, 20001, 20002), (745, 20012, 20012, 20012, 20012)]))
    assert r == [(10, 20000, 20010, 19990, 20005), (12, 20005, 20012, 20001, 20012)]


def test_the_first_download_fills_five_days_and_a_bad_answer_changes_nothing():
    seen, reply = [], [text([(600, 20000, 20010, 19990, 20005)])]
    c = httpx.Client(transport=httpx.MockTransport(lambda r: (seen.append(str(r.url)), httpx.Response(200, text=reply[0]))[1]))
    db = Database(":memory:"); f = nb.NQBars(db, c)
    assert f.refresh() and "range=5d" in seen[0]
    for bad in ("<html>", text([(600, 1, 1, 1, 1)], "ES=F")):
        reply[0] = bad
        assert not f.refresh()
    assert "range=1d" in seen[-1]
    with db.conn() as cn:
        assert [tuple(r) for r in cn.execute("SELECT * FROM nq_minutes")] == [(10, 20000, 20010, 19990, 20005)]


def test_drift_shows_traded_candles_and_puts_the_levels_on_the_same_scale():
    c, db, now = simulated_day()
    before = c.get("/api/charts/drift", params={"underlying": "_NDX"}).json()
    assert before["candles"] == []
    t0 = int(datetime(2026, 10, 14, 8, 0, tzinfo=ET).timestamp()) // 60
    spot = lambda m: 30000 + 0.6 * max(m - 90, 0)                       # the simulated index, NQ trading exactly 200 points over it
    nb.save(db, [(t0 + m, spot(m) + 200, spot(m) + 204, spot(m) + 196, spot(m + 1) + 200) for m in range(560)])
    j = c.get("/api/charts/drift", params={"underlying": "_NDX"}).json()
    assert j["units"] == "NQ" and j["price"]["traded"] and j["candle_minutes"] == 1 and "measured" in j["method"]
    assert j["candles"][0][0] < before["times"][0] and j["candles"][-1][0] > j["as_of"]
    raw = db.metric_series("_NDX", "gex0_call_wall")[-1]["value"]
    wall = [x for x in j["lines"] if x["name"] == "0DTE call wall"][0]
    assert abs(wall["now"] - raw - 200) < 3


def test_too_few_shared_minutes_measure_nothing():
    assert nb.measured_ratio([(1, 10, 10, 10, 10)], 1, [(60, 5.0)]) is None


def test_candles_for_the_other_maps():
    c, db, now = simulated_day()
    g = lambda **k: c.get("/api/charts/candles", params={"underlying": "_NDX", **k}).json()
    assert not g()["available"]                                            # no NQ stored: the maps keep their line
    t0 = int(datetime(2026, 10, 14, 8, 0, tzinfo=ET).timestamp()) // 60
    spot = lambda m: 30000 + 0.6 * max(m - 90, 0)
    nb.save(db, [(t0 + m, spot(m) * 1.007, spot(m) * 1.007 + 4, spot(m) * 1.007 - 4, spot(m + 1) * 1.007) for m in range(560)])
    j = g()
    assert j["available"] and abs(j["ratio"] - 1.007) < 1e-5 and len(j["candles"]) > 300
    assert not g(day="2026-10-12")["available"]


def test_every_map_draws_levels_at_the_data_time():
    from datetime import timedelta
    from backend.collector import Collector
    from backend.config import Settings
    from backend.timeutil import UTC
    from tests.test_session_features import FakeProvider, chain_at
    c, db, now = simulated_day()

    class Late(FakeProvider):
        def fetch_chain(self, u, max_dte=30, strike_window=0.12):
            return chain_at(30300.0, self.clock() - timedelta(minutes=15))
    now["t"] = datetime(2026, 10, 14, 15, 58, tzinfo=ET).astimezone(UTC)
    Collector(Settings(provider="cboe", underlyings=("_NDX",)), Late(lambda: now["t"]), db, lambda: now["t"]).run_once("_NDX")
    want = datetime(2026, 10, 14, 15, 43, tzinfo=ET).astimezone(UTC).isoformat()[:16]
    g = lambda path, **k: c.get(path, params={"underlying": "_NDX", **k}).json()
    assert g("/api/charts/session")["gex_map"]["times"][-1][:16] == want
    assert g("/api/charts/intervalmap", measure="charm")["times"][-1][:16] == want
    f = g("/api/charts/replay")["frames"][-1]
    assert f["t"][:16] == want and f["price"] == 30300.0
