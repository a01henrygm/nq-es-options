"""The vol surface set beside the stacked areas. SYNTHETIC TEST DATA."""
import math
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.services import vol_confluence as vc
from backend.timeutil import to_et
from tests.conftest import NOW, make_chain
from tests.test_sources import make_source


def smile(slope=0.0, base=0.2, dte=1.0):
    ks = [500.0 + i for i in range(-40, 41)]
    return {"expiry": "2026-10-15", "dte": dte, "ks": ks, "vs": [base - slope * (k - 500) / 500 for k in ks]}


def test_edges_follow_the_skew():
    rt = math.sqrt(1 / 365.25)
    e = vc.edges(smile(), 500.0)
    assert e[1] == pytest.approx(500 * math.exp(.2 * rt)) and e[-2] == pytest.approx(500 * math.exp(-.4 * rt))
    s = vc.edges(smile(slope=3.0), 500.0)
    assert 500 - s[-1] > s[1] - 500                                   # puts cost more: the lower edge is farther
    assert vc.day_read([smile(slope=3.0), smile(base=.15, dte=20)], 500.0)["skew"]["state"] == "puts"
    assert vc.day_read([smile(), smile(base=.15, dte=20)], 500.0)["term"]["state"] == "stressed"
    assert vc.day_read([], 500.0) is None


def test_grades_count_kinds_and_vega_does_not_confirm_its_own_open_interest():
    st = lambda p, fam: {"center": p, "low": p - 1, "high": p + 1, "score": 3.0, "families": fam}
    sig = lambda p, k: {"price": p, "kind": k, "label": k, "detail": ""}
    sigs = [sig(510, "spike"), sig(510.5, "edge"), sig(490, "vega"), sig(480, "vega"), sig(505, "skew")]
    a, alone = vc.confluence([st(490, ["gex", "oi", "vol"]), st(480, ["gex", "vol", "move"]), st(510, ["gex", "oi", "vol"])], sigs, 0.5)
    assert [(x["center"], x["grade"]) for x in a] == [(510, "Strong"), (480, "Confirmed"), (490, "Levels only")]
    assert [x["price"] for x in alone] == [490, 505]
    b, _ = vc.confluence([st(510, ["gex", "move", "vol"])], sigs, 0.5)
    assert b[0]["kinds"] == ["spike"] and b[0]["grade"] == "Confirmed"                       # the edge is the expected move again


def test_endpoint_gives_the_day_read_and_nothing_breaks_without_a_smile():
    s, db, col = make_source("cboe", "QQQ", 500.0)
    c = TestClient(create_app(s, db, col, lambda: NOW))
    assert c.get("/api/analytics/vol-confluence", params={"underlying": "QQQ"}).status_code == 200
    d = to_et(NOW).date()
    col.state["QQQ"]["snapshot"].contracts = [x for n in (2, 9) for x in make_chain(n_strikes=81, step=1.0, expiry=d + timedelta(days=n))]
    j = c.get("/api/analytics/vol-confluence", params={"underlying": "QQQ"}).json()
    assert j["available"] and j["day"]["edges"]["-1"] < 500 < j["day"]["edges"]["1"] and j["day"]["atm"] == pytest.approx(.2, abs=.01)
    for x in col.state["QQQ"]["snapshot"].contracts:
        x.iv = None
    r = c.get("/api/analytics/vol-confluence", params={"underlying": "QQQ"})
    assert r.status_code == 200 and r.json()["available"] is False and r.json()["reason"]
