"""Level drift: levels as moving lines on the same clock as price. TEST DATA ONLY."""
from datetime import datetime, timedelta

from backend.collector import Collector
from backend.services import level_moves as lm
from backend.timeutil import ET, UTC
from tests.test_session_features import FakeProvider, chain_at, simulated_day


def test_the_line_follows_the_weighted_center_not_the_biggest_strike():
    rows = lambda b: [{"strike": 100.0, "v": 10.0}, {"strike": 100.2, "v": b}]
    a, b = lm.centers(rows(4.0), 100.0)[0], lm.centers(rows(9.0), 100.0)[0]
    assert a[2] == b[2] == 100.0 and 100.0 < a[1] < b[1] < 100.2


def test_a_jump_starts_a_new_line_and_a_small_move_does_not():
    f = [(str(i), [("positive", 20000.0 + 5 * i, 20000.0, 1.0)]) for i in range(5)] + [(str(i), [("positive", 20400.0, 20400.0, 1.0)]) for i in range(5, 9)]
    ls = lm.join(f)
    assert [len(x["pts"]) for x in ls] == [5, 4] and [x["active"] for x in ls] == [False, True]


def test_runs_are_chained_and_unknown_history_is_not_drawn_flat():
    r = lambda i, v, a, b, prev=None, live=0, end=True: {"id": i, "kind": "K", "label": "K", "sec": 7, "value": v, "prev": prev, "first_ts": a, "last_ts": b, "end_ts": b if end else None, "active": not end, "live": live}
    ls = lm.chain_runs([r(1, 20000.0, "1", "3"), r(2, 20010.0, "3", "5", prev=20000.0, end=False)], {})
    assert len(ls) == 1 and [p[1] for p in ls[0]["pts"]] == [20000.0, 20000.0, 20010.0, 20010.0] and ls[0]["active"]
    assert lm.chain_runs([r(3, 1.0, "1", "2", live=1)], {}) == []


def test_distance_to_price_closing():
    x = lm.finish({"t": ["1", "3"], "v": [100.0, 98.0], "active": True}, (["1", "3"], [90.0, 95.0]), "2")
    assert x["moved"] == -2 and x["gap"] == 3 and x["gap_change"] == -7


def test_drift_endpoint_has_every_family_and_stops_price_with_the_levels():
    c, db, now = simulated_day()
    j = c.get("/api/charts/drift", params={"underlying": "_NDX"}).json()
    assert j["available"] and j["day"] == "2026-10-14" and len(j["times"]) == 25
    keys = {f["key"] for f in j["families"]}
    assert {"gex", "dex", "charm", "vanna", "volume", "oi", "flip", "walls", "em"} <= keys
    assert j["price"]["t"][-1] <= j["as_of"] and all(l["t"] == sorted(l["t"]) and len(l["t"]) == len(l["v"]) for l in j["lines"])
    z = c.get("/api/charts/drift", params={"underlying": "_NDX", "scope": "0dte"}).json()
    assert z["available"] and not any(l["name"] == "Gamma flip" for l in z["lines"])
    assert c.get("/api/charts/drift", params={"underlying": "_NDX", "scope": "x"}).status_code == 422
    assert not c.get("/api/charts/drift", params={"underlying": "_NDX", "day": "2026-01-05"}).json()["available"]


def test_levels_sit_at_the_data_time_when_the_data_is_15_minutes_old():
    c, db, now = simulated_day()

    class Late(FakeProvider):
        def fetch_chain(self, u, max_dte=30, strike_window=0.12):
            s = chain_at(30300.0, self.clock() - timedelta(minutes=15))
            s.retrieved_at = self.clock() + timedelta(seconds=2)
            return s
    from backend.config import Settings
    now["t"] = datetime(2026, 10, 14, 15, 58, tzinfo=ET).astimezone(UTC)
    Collector(Settings(provider="cboe", underlyings=("_NDX",)), Late(lambda: now["t"]), db, lambda: now["t"]).run_once("_NDX")
    want = datetime(2026, 10, 14, 15, 43, tzinfo=ET).astimezone(UTC).isoformat()[:16]
    assert c.get("/api/charts/drift", params={"underlying": "_NDX"}).json()["as_of"][:16] == want
    with db.conn() as cn:                                     # the full chain is gone later: the price saved with it still knows the time
        cn.execute("DELETE FROM snapshots"); cn.execute("DELETE FROM analytics WHERE name='fut_ratio'")
    assert c.get("/api/charts/drift", params={"underlying": "_NDX"}).json()["as_of"][:16] == want


def test_a_zone_flows_ignores_one_bad_reading_and_ends_where_the_level_is():
    t = [datetime(2026, 10, 14, 14, 0, tzinfo=UTC) + timedelta(minutes=2 * i) for i in range(40)]
    v = [30000.0] * 20 + [30100.0] * 20
    v[8] = 29700.0                                                # one reading somewhere else
    b = lm.band([x.isoformat() for x in t], v, [500.0] * 40)
    mid = [(lo + hi) / 2 for lo, hi in zip(b["lo"], b["hi"])]
    assert min(mid) == 30000.0 and mid[0] == 30000.0 and mid[-1] == 30100.0 and len(mid) < 20
    assert abs(b["hi"][0] - b["lo"][0] - 30000 * lm.MAX_H) < 0.1    # wide zones are capped
    one = lm.band([t[0].isoformat()], [30000.0])
    assert abs(one["hi"][0] - one["lo"][0] - 30000 * lm.MIN_H) < 0.1


def test_a_box_holds_through_noise_and_a_real_shift_starts_a_new_one():
    t = [(datetime(2026, 10, 14, 14, 0, tzinfo=UTC) + timedelta(minutes=2 * i)).isoformat() for i in range(40)]
    v = [30000.0 + (i % 3) for i in range(20)] + [30100.0] * 20
    v[8] = 29700.0
    b = lm.boxes(t, v)
    assert len(b) == 2 and b[0]["moved"] is None and b[0]["b"] == b[1]["a"] == t[20] and b[1]["b"] == t[-1]
    assert abs(b[1]["moved"] - 99) <= 1 and b[1]["lo"] < 30100 < b[1]["hi"]
    assert len(lm.boxes(t[:23], v[:23])) == 1                      # 4 minutes old: not a shift yet
    assert len(lm.boxes(t[:1], v[:1])) == 1
