"""Day sheet: the side, the lines, the day's range, NQ's own traded levels, and the page's data. TEST DATA ONLY."""
import json
from datetime import date, datetime, timedelta

import pytest

from backend.database import Database
from backend.services import day_sheet as ds
from backend.services import garch
from backend.timeutil import ET, UTC
from tests.test_models import days
from tests.test_session_features import simulated_day

DAY = date(2026, 12, 24)


def test_the_sheet_is_for_today_until_the_close_then_the_next_session():
    at = lambda h, m=0: datetime(2026, 12, 24, h, m, tzinfo=ET)
    assert ds.target_day(at(7)) == DAY and ds.target_day(at(12, 59)) == DAY
    assert ds.target_day(at(13)) == date(2026, 12, 28)                                      # early close, then Christmas and the weekend
    assert ds.day_scale(DAY) == pytest.approx((210 / 390) ** .5) and ds.day_scale(date(2026, 12, 23)) == 1


def test_range_holds_on_unseen_days_and_100_is_the_furthest_day():
    db = Database(":memory:")
    garch.save_daily(db, "QQQ", days())
    h = ds.history(db, "QQQ", DAY)
    assert h == ds.history(db, "_NDX", DAY)
    r = ds.day_range(h)
    assert [x["q"] for x in r] == [.8, .9, .95, 1.0] and all(x["check"] == pytest.approx(x["q"], abs=.1) for x in r)
    assert r[0]["up"] < r[1]["up"] < r[2]["up"] < r[3]["up"] == pytest.approx(max(d[0] for d in h["days"]) * h["sigma"])
    b = ds.after_break(h, .5 * h["sigma"], 1)
    want = [d for d in h["days"] if d[0] >= .5]
    assert b["n"] == len(want) and b["held"] == pytest.approx(sum(d[2] >= .5 for d in want) / len(want))
    assert ds.history(db, "QQQ", DAY + timedelta(days=30)) is None                         # old history is not used


def bars():
    out, t = {}, datetime(2026, 12, 23, 9, 30, tzinfo=ET)
    while t < datetime(2026, 12, 24, 9, 0, tzinfo=ET):
        out[str(int(t.timestamp()) // 60)] = [100.0, 101.0, 99.0, 100.0]
        t += timedelta(minutes=5)
    for (d, h, m), v in {(23, 11, 0): [100, 120, 100, 110], (23, 14, 0): [100, 100, 80, 90], (23, 16, 30): [100, 500, 1, 100], (23, 21, 0): [100, 105, 100, 100],
                         (24, 0, 0): [102, 102, 101, 101], (24, 3, 0): [100, 110, 100, 100], (24, 6, 0): [100, 100, 95, 97], (24, 8, 30): [98, 99, 97, 98]}.items():
        out[str(int(datetime(2026, 12, d, h, m, tzinfo=ET).timestamp()) // 60)] = v
    return out


def test_traded_levels_come_from_the_right_hours():
    lv = ds.traded_levels(bars(), DAY, datetime(2026, 12, 24, 9, 0, tzinfo=ET))
    t = {n: p for n, p, _a in lv}
    when = {n: a[:16] for n, _p, a in lv}
    assert when["Overnight high"] == "2026-12-24T03:00" and when["Yesterday's low"] == "2026-12-23T14:00" and when["Yesterday's close"] == "2026-12-23T16:00"
    assert t == {"Overnight high": 110, "Overnight low": 95, "Asia high": 105, "Asia low": 99, "London high": 110, "London low": 99, "Midnight open": 102, "8:30 open": 98,
                 "Yesterday's high": 120, "Yesterday's low": 80, "Yesterday's close": 100}
    assert ds.traded_levels({}, DAY, datetime(2026, 12, 24, 9, tzinfo=ET)) == []


def test_watch_merges_ranks_and_keeps_each_side():
    w, up, dn = ds.watch([("Overnight high", 25100.0, "a"), ("London high", 25102.0, "b"), ("Overnight low", 24900.0, "c"), ("8:30 open", 24990.0, "d")],
                         [{"name": "Call wall", "price": 25150.0, "strength": .9, "call": "RESPECT"}, {"name": "Far", "price": 27000.0, "strength": 1, "call": "CHOP"}], 25000.0, 300.0, "short")
    assert [x["price"] for x in w["above"]] == [25100.0, 25150.0] and w["above"][0]["names"] == ["Overnight high", "London high"]
    assert w["above"][0]["main"] and up["price"] == 25100.0 and dn["price"] == 24900.0
    assert w["above"][0]["call"] == "BREAK" and w["above"][1]["call"] == "HOLD"


def test_side_strength_ties_and_overnight_needs_agreement():
    f = lambda *a, **k: ds.side_of(*a, **k)
    assert f(99, 100, 2, -1e9, 90, 91, 100, 10)["side"] == "BULL" and f(99, 100, 2, -1e9, 90, 91, 100, 10)["strength"] == "Strong"
    assert f(101, 100, -1, 1e9)["side"] == "BEAR" and f(99, 100, 0, 0)["side"] == "BULL" and f(99, 100, 0, 0)["strength"] == "Weak" and f(99, 100, -1, 0)["side"] == "NONE"
    assert f(None, 100, 0, None, 90, 110, 100, 10)["votes"][3]["vote"] == 0


def test_call_locks_at_the_open_and_is_scored():
    db, at = Database(":memory:"), lambda h, m=0: datetime(2026, 12, 23, h, m, tzinfo=ET)
    d = date(2026, 12, 23)
    ds.keep(db, "QQQ", d, at(8), {"side": "BEAR"})
    assert ds.keep(db, "QQQ", d, at(9, 29), {"side": "BULL"})[1] is False
    got, locked = ds.keep(db, "QQQ", d, at(11), {"side": "BEAR"})
    assert locked and got["side"] == "BULL" and got["on_time"]
    db.set_meta("daily:QQQ", json.dumps([["2026-12-23", 100, 101, 102, 99]]))
    assert ds.record(db, "QQQ", DAY)["n"] == ds.record(db, "QQQ", DAY)["right"] == 1
    late = Database(":memory:")
    ds.keep(late, "QQQ", d, at(12), {"side": "BULL"})
    late.set_meta("daily:QQQ", json.dumps([["2026-12-23", 100, 101, 102, 99]]))
    assert ds.record(late, "QQQ", DAY)["n"] == 0                                           # made after the fact: never scored


def test_late_sheet_does_not_claim_an_earlier_break():
    call = {"bull": {"price": 110}, "bear": {"price": 90}, "on_time": False}
    assert ds.status(call, 112, 95, 100) == "between" and ds.status({**call, "on_time": True}, 112, 95, 100) == "back"
    assert ds.status(call, 112, 95, 111) == "above" and ds.status(call, 112, 85, 90) == "below"


def test_page_data():
    c, db, now = simulated_day()
    g = lambda: c.get("/api/analytics/day-sheet", params={"underlying": "_NDX"})
    r = g()
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["live"] and j["open_is_real"] and j["day"] == "2026-10-14" and j["range"] is None and len(j["call"]["votes"]) == 4 and j["sessions"] == []
    if j["setup"]:
        s = j["setup"]
        assert s["risk"] == abs(s["entry"] - s["stop"]) and s["r"] == pytest.approx(s["reward"] / s["risk"])
        assert (s["target"] - s["entry"]) * (1 if s["side"] == "LONG" else -1) > 0 > (s["stop"] - s["entry"]) * (1 if s["side"] == "LONG" else -1)
    first = j["call"]
    now["t"] += timedelta(minutes=5)
    assert g().json()["call"] == first and g().json()["locked"]
    now["t"] = datetime(2026, 10, 14, 17, 0, tzinfo=ET).astimezone(UTC)
    k = g().json()
    assert k["day"] == "2026-10-15" and not k["live"] and k["status"] is None


def test_the_sheet_is_black_and_white():
    from pathlib import Path
    import re
    f = Path(__file__).resolve().parents[1] / "frontend"
    js, css = (f / "day.js").read_text(), (f / "style.css").read_text().split("/* Day sheet */")[1]
    assert "--ok" not in js + css and "--bad" not in js + css
    for h in re.findall(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", js + css):                       # greys only
        p = [h[i:i + 2] for i in (0, 2, 4)] if len(h) == 6 else list(h)
        assert len(set(x.lower() for x in p)) == 1, h


def test_regime_reads_trend_and_wildness():
    db = Database(":memory:")
    garch.save_daily(db, "QQQ", [(d, 100 + i / 10, 100.1 + i / 10, 101 + i / 10, 99 + i / 10) for i, (d, *_x) in enumerate(days(300))])
    m = lambda now: {"regime": {"now": now, "names": ["Calm", "Normal", "Wild"], "stay": [.9, .8, .7]}, "index": 10, "last": "x"}
    r = ds.regime(db, "QQQ", DAY, "long", m([.7, .2, .1]))
    assert (r["trend"], r["vol"], r["stay"]) == ("up", 0, .9) and r["gap50"] > 0 and r["gap200"] > r["gap50"]
    assert ds.regime(db, "QQQ", DAY, "long", m([.1, .2, .7]))["vol"] == 2 and ds.regime(db, "QQQ", DAY, "long", None) is None


def test_nothing_on_screen_says_delayed():
    from pathlib import Path
    f = Path(__file__).resolve().parents[1] / "frontend"
    for n in ("index.html", "app.js", "tv.js", "day.js", "quant.js", "extras.js", "more.js", "models.js", "playbook.js", "strat.js"):
        assert "delayed" not in (f / n).read_text().replace('["live", "delayed"].includes(ds)', "").lower(), n
    c, db, now = simulated_day()
    assert "delayed" not in c.get("/api/analytics/bias", params={"underlying": "_NDX"}).json()["data"]["cautions"].__str__()
