"""The iPhone app: Alpaca's free data in, the same API out, nothing private in the published files."""
import asyncio
import json
import math
from datetime import date, timedelta, timezone
from pathlib import Path

import pytest

from backend.providers.alpaca import AlpacaProvider, front_contract, solve_iv, _n
from backend.phone_engine import PhoneEngine
from backend.services.analytics import year_fraction
from backend.timeutil import to_et
from tests.conftest import NOW

ROOT = Path(__file__).resolve().parents[1]


def feed(root="QQQ", spot=600.0, step=5, n=21, iv=0.2, days=(2, 9), stale_bar=False):
    """Alpaca-shaped pages. TEST DATA ONLY."""
    snaps, oi = {}, []
    for d in days:
        e = to_et(NOW).date() + timedelta(days=d)
        t = year_fraction(e, NOW)
        for i in range(n):
            k = spot + (i - n // 2) * step
            d1 = math.log(spot / k) / (iv * t ** .5) + .5 * iv * t ** .5
            c = spot * _n(d1) - k * _n(d1 - iv * t ** .5)
            for r, p in (("C", c), ("P", c - spot + k)):
                s = f"{root}{e:%y%m%d}{r}{int(k * 1000):08d}"
                day = "2026-10-13" if stale_bar and i % 2 else "2026-10-14"
                snaps[s] = {"latestQuote": {"bp": p * .995, "ap": p * 1.005, "t": NOW.isoformat()}, "latestTrade": {"p": p, "t": NOW.isoformat()},
                            "dailyBar": {"v": 50, "t": day + "T04:00:00Z"}}
                oi.append({"symbol": s, "open_interest": "1000" if i != 12 else "9000"})
    return json.dumps({"snapshots": snaps}), json.dumps({"option_contracts": oi})


PRICE = json.dumps({"QQQ": {"latestTrade": {"p": 600.0, "t": NOW.isoformat()}}, "SPY": {"latestTrade": {"p": 670.0, "t": NOW.isoformat()}}})


@pytest.fixture
def eng(tmp_path, monkeypatch):
    monkeypatch.setenv("NQES_DATA_DIR", str(tmp_path)); monkeypatch.setenv("NQES_STANDALONE", "1")
    clock = [NOW]
    e = PhoneEngine(str(tmp_path), clock=lambda: clock[0])
    e.t = clock
    return e


def call(e, url, method="GET", body=None):
    s, _ct, t = asyncio.run(e.request(method, url, json.dumps(body) if body else ""))
    return s, json.loads(t)


def test_iv_solver_recovers_the_volatility():
    for r in "CP":
        d1 = math.log(600 / 610) / (.23 * .1 ** .5) + .5 * .23 * .1 ** .5
        c = 600 * _n(d1) - 610 * _n(d1 - .23 * .1 ** .5)
        assert solve_iv(c if r == "C" else c + 10, 600, 610, .1, r) == pytest.approx(.23, abs=1e-4)
    assert solve_iv(9.99, 600, 610, .1, "P") is None                                       # at or under intrinsic: nothing invented


def test_front_contract_rolls():
    assert front_contract("NQ", date(2026, 12, 9)) == "NQZ26" and front_contract("NQ", date(2026, 12, 23)) == "NQH27"


def test_plan_asks_only_for_free_feeds_and_the_strikes_it_needs(eng):
    eng.set_prices(PRICE)
    q = json.loads(eng.plan("QQQ")); s = json.loads(eng.plan("_SPX"))
    assert [k for k, _ in q] == ["snap", "oi"] and [k for k, _ in s] == ["snap", "snap", "oi"]
    assert all("feed=indicative" in u for k, u in q + s if k == "snap") and "feed=iex" in eng.spot_url()
    assert "strike_price_gte=552.0" in q[0][1] and "snapshots/SPXW?" in s[1][1] and "strike_price_lte=7303.0" in s[0][1]


def test_chain_to_levels_and_nq_prices(eng):
    snaps, oi = feed()
    eng.set_prices(PRICE)
    assert eng.ingest("QQQ", [snaps], [oi]) is True
    c = eng.col.state["QQQ"]["snapshot"].contracts
    assert all(abs(x.iv - .2) < .01 for x in c if x.iv) and sum(1 for x in c if x.iv) > 60 and {x.oi for x in c} == {1000.0, 9000.0}
    s, j = call(eng, "/api/analytics/levels?underlying=QQQ&key=5")
    assert s == 200 and j["meta"]["provider"] == "alpaca" and j["zones"] and not j["mapping"]["available"]
    s, _ = call(eng, "/api/futures-price", "POST", {"root": "NQ", "price": 24600.0})
    assert s == 200
    # price moves on: the QQQ to NQ relationship from the moment of typing (x 41) is kept
    eng.t[0] = NOW + timedelta(minutes=90)
    eng.set_prices(PRICE.replace("600.0", "606.0").replace(NOW.isoformat(), eng.t[0].isoformat()))
    eng.ingest("QQQ", [feed()[0].replace(NOW.isoformat(), eng.t[0].isoformat())], [])
    s, j = call(eng, "/api/analytics/levels?underlying=QQQ&key=5")
    z = j["zones"][0]
    assert j["meta"]["spot"] == 606.0 and z["mapped"]["mapped"] == pytest.approx(z["value"] * 41, rel=1e-6)


def test_yesterdays_volume_is_not_counted_as_todays(eng):
    eng.set_prices(PRICE); eng.ingest("QQQ", [feed(stale_bar=True)[0]], [])
    v = {x.strike: x.volume for x in eng.col.state["QQQ"]["snapshot"].contracts}
    assert set(v.values()) == {0.0, 50.0}


def test_spx_price_comes_from_its_options(eng):
    eng.set_prices(PRICE); eng.ingest("_SPX", [feed("SPXW", 6700.0, 25)[0]], [feed("SPXW", 6700.0, 25)[1]])
    s = eng.col.state["_SPX"]["snapshot"]
    assert s.spot == pytest.approx(6700, abs=1) and "put-call parity" in s.spot_note


def test_bad_keys_are_reported_and_not_hammered(eng):
    assert eng.failed("QQQ", 403, "Alpaca did not accept the keys.") is False
    assert eng.col.state["QQQ"]["last_error"]["kind"] == "auth" and "QQQ" not in json.loads(eng.due())


def test_published_files_hold_no_keys_and_requests_go_only_to_alpaca():
    shim, work = (ROOT / "phone/shim.js").read_text(), (ROOT / "phone/worker.js").read_text()
    assert "PKTEST" not in shim + work and 'type="password"' in shim
    assert work.count("APCA-API-SECRET-KEY") == 1 and "eng.plan(u)" in work
    assert not (ROOT / "render.yaml").exists()
    assert set(__import__("re").findall(r"https://([^/\"]+)", work)) == {"proxy.cors.dev"}
    assert "APCA" not in work[work.index("const nq ="):work.index("const spot")]                 # the public price never sees the keys


def nq_text(px, back=0, n=30, symbol="NQ=F"):
    """Yahoo-shaped minutes ending `back` minutes ago. TEST DATA ONLY."""
    end = int(NOW.timestamp()) // 60 - back
    ts = [(end - i) * 60 for i in range(n)][::-1]
    q = {"open": [px] * n, "high": [px + 5] * n, "low": [px - 5] * n, "close": [px] * n}
    return json.dumps({"chart": {"result": [{"meta": {"symbol": symbol, "regularMarketPrice": px, "regularMarketTime": ts[-1]}, "timestamp": ts, "indicators": {"quote": [q]}}]}})


def test_nq_is_the_traded_price_and_the_ratio_is_measured(eng):
    eng.set_prices(PRICE)
    assert not eng.set_nq(nq_text(24900.0, back=10)) and eng.db.latest_price("NQ") is None               # no shared minute yet: nothing is guessed
    assert json.loads(eng.live())["nq"] == 24900.0
    assert eng.set_nq(nq_text(24900.0))
    eng.ingest("QQQ", [feed()[0]], [feed()[1]])
    z = call(eng, "/api/analytics/levels?underlying=QQQ&key=3")[1]["zones"][0]
    assert z["mapped"]["mapped"] == pytest.approx(z["value"] * 41.5, rel=1e-4)
    assert not eng.set_nq(nq_text(24900.0, symbol="AAPL"))


def test_estimates_from_earlier_versions_are_thrown_away(tmp_path, eng):
    eng.db.set_meta("nq_source", ""); eng.db.save_price("NQ", 28471.0, "automatic", NOW, NOW)
    e = PhoneEngine(str(tmp_path), clock=lambda: NOW)
    assert e.db.latest_price("NQ") is None


def test_faster_gamma_flip_matches_the_plain_formula():
    from dataclasses import replace
    from backend.services import analytics as an
    from tests.conftest import make_chain
    cons = [replace(c, gamma=None, oi=1000.0 + 300 * (c.strike % 15 == 0) + (400 if c.right == "P" and c.strike < 500 else 0)) for c in make_chain()]
    for g in an.gamma_flip(cons, 500.0, NOW)["grid"][::16]:
        S = g["price"]
        want = sum(an.SIGNS["standard"][c.right] * an.bs_gamma(S, c.strike, an.year_fraction(c.expiry, NOW), c.iv) * c.oi * 100 * S * S * .01 for c in cons)
        assert g["total_gex"] == pytest.approx(want, rel=1e-6, abs=1e-3)


def test_garch_levels_and_the_real_high_and_low_on_the_phone(eng):
    import random
    r = random.Random(1)
    bars = [{"t": (NOW - timedelta(days=700 - i)).isoformat(), "o": 600.0, "c": 600 * math.exp(r.gauss(0, .01)), "h": 615.0, "l": 585.0} for i in range(699)]
    assert "feed=sip" in eng.daily_url() and "end=2026-10-13" in eng.daily_url() and "30Min" in eng.half_url()
    eng.set_daily([json.dumps({"bars": {"QQQ": bars, "SPY": bars}})])
    assert eng.daily_url() == ""
    p = json.loads(PRICE); p["QQQ"]["dailyBar"] = {"t": "2026-10-14T04:00:00Z", "o": 598.0, "h": 604.0, "l": 595.0}
    eng.set_prices(json.dumps(p)); eng.set_nq(nq_text(24900.0)); eng.ingest("QQQ", [feed()[0]], [feed()[1]])
    g = call(eng, "/api/analytics/expected-move?underlying=QQQ")[1]["garch"]
    assert g["open"] == 598.0 and g["sd"] == pytest.approx(5.98, rel=.25) and g["root"] == "NQ" and g["levels"][2]["price"] == pytest.approx(598 + g["sd"])
    h = call(eng, "/api/analytics/hodlod?underlying=QQQ")[1]["data"]["hodlod"]
    assert h["high"] == 604.0 and h["low"] == 595.0 and h["open"] == 598.0                        # not just since the app was opened


def minutes(day, base, lowest=None, start=0, n=240):
    from datetime import datetime
    from backend.timeutil import ET
    t0 = datetime(day.year, day.month, day.day, 9, 30, tzinfo=ET)
    out = []
    for i in range(start, start + n):
        p = base + math.sin(i / 9)
        out.append({"t": (t0 + timedelta(minutes=i)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), "o": p, "h": p + .2, "l": lowest if i == 31 and lowest else p - .2, "c": p + .1, "v": 100, "vw": p})
    return out


def test_a_whole_session_is_there_when_the_app_is_opened_late(eng):
    from backend.timeutil import ET, to_et, parse_ts
    from datetime import datetime
    eng.clock = eng.provider.clock = eng.col.clock = lambda: NOW
    eng.set_prices(PRICE); eng.set_nq(nq_text(24900.0)); eng.ingest("QQQ", [feed()[0]], [feed()[1]])
    url = eng.bars_url()
    assert "timeframe=1Min" in url and "feed=sip" in url
    n = int((NOW - datetime(2026, 10, 14, 9, 30, tzinfo=ET)).total_seconds() // 60) - 16
    b = minutes(NOW.date(), 600, 590.0, n=min(n, 390))
    eng.set_bars([json.dumps({"bars": {"QQQ": b, "SPY": b}})])
    eng.bars_at = None; eng.set_bars([json.dumps({"bars": {"QQQ": b, "SPY": b}})])                 # again: nothing doubled
    rows = eng.db.price_history("QQQ", 20000)
    ts = [parse_ts(r["source_ts"]) for r in rows]
    assert ts == sorted(ts) and rows[-1]["source"] == "alpaca" and sum(r["price"] == 590.0 for r in rows) == 1
    j = call(eng, "/api/analytics/playbook?underlying=QQQ&tf=5")[1]
    low = min(j["candles"], key=lambda k: k["l"])
    assert low["l"] == pytest.approx(590 * eng.db.latest_price("NQ")["price"] / 600, abs=.05)
    assert to_et(parse_ts(low["t"])).strftime("%H:%M") == "10:00"                                    # the real time, not when the app was opened
    reach = j["sigma_remaining"]
    for k in j["scenarios"].values():
        assert all(abs(p["c"] - j["spot"]) < reach * 1.15 for p in k["path"])


def test_the_surface_gets_the_whole_chain_and_the_levels_do_not_move(eng):
    eng.set_prices(PRICE); eng.ingest("QQQ", [feed()[0]], [feed()[1]])
    lv = lambda: call(eng, "/api/analytics/levels?underlying=QQQ&key=10")[1]["zones"]
    before, thin = lv(), call(eng, "/api/analytics/surface?underlying=QQQ")[1]["data"]
    urls = json.loads(eng.wide_urls("QQQ"))
    assert len(urls) == 4 and all("feed=indicative" in u and "type=" in u for u in urls)
    eng.set_wide("QQQ", [feed(days=(2, 9, 60, 200, 340), n=61)[0]])
    s = call(eng, "/api/analytics/surface?underlying=QQQ")[1]["data"]
    assert len(s["expiries"]) == 5 > len(thin["expiries"]) and s["strikes"][0] < thin["strikes"][0] and s["strikes"][-1] > thin["strikes"][-1]
    assert [(z["label"], z["value"]) for z in lv()] == [(z["label"], z["value"]) for z in before]
    assert json.loads(eng.wide_urls("QQQ")) == []                                                 # not again for 15 minutes


def test_iv_walls_are_added_without_pushing_anything_out(eng):
    eng.set_prices(PRICE); eng.ingest("QQQ", [feed()[0]], [feed()[1]])
    g = lambda q: call(eng, "/api/analytics/levels?underlying=QQQ&key=10" + q)[1]["zones"]
    a, b = g(""), g("&iv=6")
    assert [z["value"] for z in b if not z["category"].startswith("iv_")] == [z["value"] for z in a] and 0 < len(b) - len(a) <= 6


def test_five_days_of_nq_feed_the_day_sheet_and_other_symbols_are_ignored(eng):
    t = int(NOW.timestamp()) // 300 * 300
    y = lambda sym: json.dumps({"chart": {"result": [{"meta": {"symbol": sym}, "timestamp": [t, t + 300], "indicators": {"quote": [{"open": [1, None], "high": [3, 2], "low": [1, 1], "close": [2, 2]}]}}]}})
    eng.set_nq_days(y("ES=F"))
    assert eng.db.get_meta("nq_5m") is None
    eng.set_nq_days(y("NQ=F"))
    assert json.loads(eng.db.get_meta("nq_5m")) == {str(t // 60): [1, 3, 1, 2]}
