"""The iPhone app: Alpaca's free data in, the same API out, nothing private in the published files."""
import asyncio
import json
import math
from datetime import date, timedelta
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
    assert set(__import__("re").findall(r"https://([^/\"]+)", work)) == {"api.hyperliquid.xyz"}
    assert "APCA" not in work[work.index("const index"):work.index("const spot")]                 # the public price never sees the keys


def index_text(px):
    return json.dumps([{"universe": [{"name": "xyz:TSLA"}, {"name": "xyz:XYZ100"}]}, [{"oraclePx": "400"}, {"oraclePx": str(px)}]])


def test_nq_is_found_without_typing_it(eng):
    eng.set_prices(PRICE)
    assert eng.set_index(index_text(24600.0)) is True                                             # 41 x QQQ
    eng.ingest("QQQ", [feed()[0]], [feed()[1]])
    s, j = call(eng, "/api/analytics/levels?underlying=QQQ&key=5")
    z, carry = j["zones"][0], eng.nq_carry(NOW)
    assert j["mapping"]["available"] and 1.006 < carry < 1.009                                    # about 2 months to NQZ26
    assert z["mapped"]["mapped"] == pytest.approx(z["value"] * 41 * carry, rel=1e-5)


def test_odd_or_stale_index_prices_are_ignored(eng):
    eng.set_prices(PRICE)
    for _ in range(6):
        assert eng.set_index(index_text(24600.0))
    assert not eng.set_index(index_text(25200.0)) and not eng.set_index(index_text(600.0))         # 2.4% off, wrong scale
    assert eng.db.latest_price("NQ")["price"] == pytest.approx(24600 * eng.nq_carry(NOW), abs=.02)
    eng.t[0] = NOW + timedelta(minutes=10)
    assert not eng.set_index(index_text(24600.0))                                                 # QQQ's last trade is old: market closed


def test_faster_gamma_flip_matches_the_plain_formula():
    from dataclasses import replace
    from backend.services import analytics as an
    from tests.conftest import make_chain
    cons = [replace(c, gamma=None, oi=1000.0 + 300 * (c.strike % 15 == 0) + (400 if c.right == "P" and c.strike < 500 else 0)) for c in make_chain()]
    for g in an.gamma_flip(cons, 500.0, NOW)["grid"][::16]:
        S = g["price"]
        want = sum(an.SIGNS["standard"][c.right] * an.bs_gamma(S, c.strike, an.year_fraction(c.expiry, NOW), c.iv) * c.oi * 100 * S * S * .01 for c in cons)
        assert g["total_gex"] == pytest.approx(want, rel=1e-6, abs=1e-3)


def test_nq_gap_matches_real_settlements(eng):
    from datetime import datetime
    from backend.timeutil import ET
    eng.s.futures_contracts["NQ"] = "NQH27"
    for d, ndx, nq in ((18, 27826.76, 28118.25), (21, 27897.92, 28177.50)):
        assert ndx * eng.nq_carry(datetime(2026, 12, d, 16, 0, tzinfo=ET)) == pytest.approx(nq, abs=6)


def test_matching_to_the_chart_sticks(eng):
    eng.set_prices(PRICE); eng.set_index(index_text(24600.0))
    auto = eng.db.latest_price("NQ")["price"]
    assert call(eng, "/api/futures-price", "POST", {"root": "NQ", "price": auto + 30})[0] == 200
    eng.set_index(index_text(24600.0))                                                            # the next automatic refresh
    assert eng.db.latest_price("NQ")["price"] == pytest.approx(auto + 30, abs=.05)


def test_live_prices_and_choosing_the_index(eng):
    eng.set_prices(PRICE); eng.set_index(index_text(24600.0))
    p = json.loads(eng.live())
    assert p["index"] == 24600.0 and p["nq"] == pytest.approx(24600 * eng.nq_carry(NOW), abs=.01) and p["units"] == "nq"
    eng.ingest("QQQ", [feed()[0]], [feed()[1]])
    eng.use_units("index")
    z = call(eng, "/api/analytics/levels?underlying=QQQ&key=5")[1]["zones"][0]
    assert z["mapped"]["mapped"] == pytest.approx(z["value"] * 41, rel=1e-6)                      # plain index prices, no futures gap
    eng.t[0] = NOW + timedelta(minutes=10)                                                        # QQQ has no fresh trade: the index still updates
    eng.set_index(index_text(24700.0))
    assert json.loads(eng.live())["index"] == 24700.0
