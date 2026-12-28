"""Alpaca as a source of the computer app. Every response is SYNTHETIC TEST DATA scripted here."""
import json
import re
from dataclasses import replace

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import alpaca_feed as af
from backend.alpaca_feed import AlpacaFeed
from backend.api import create_app
from backend.config import Settings, load_sources
from backend.database import Database
from backend.providers.base import ProviderError
from tests.conftest import NOW
from tests.test_phone_app import PRICE, feed, nq_text
from tests.test_sources import make_source

KEY, SECRET = "PKTESTTESTTEST123456", "s" * 40


def server(log, status=200):
    q, qo = feed()
    s, so = feed("SPXW", 6700.0, 25)

    def h(r):
        u = str(r.url)
        log.append(r)
        if "github.io" in r.url.host:
            return httpx.Response(404)
        if "yahoo" in r.url.host:
            return httpx.Response(200, text=nq_text(24600.0))
        if status != 200:
            return httpx.Response(status, json={})
        if "/stocks/snapshots" in u:
            return httpx.Response(200, text=PRICE)
        if "/stocks/bars" in u:
            return httpx.Response(200, json={"bars": {}, "next_page_token": None})
        if "/options/contracts" in u:
            return httpx.Response(200, text=so if "SPX" in u else qo)
        if "/options/snapshots/QQQ" in u:                      # two pages
            d = json.loads(q)["snapshots"]
            ks = list(d)
            half = ks[len(ks) // 2:] if "page_token" in u else ks[:len(ks) // 2]
            return httpx.Response(200, json={"snapshots": {k: d[k] for k in half}, "next_page_token": None if "page_token" in u else "a+b/="})
        return httpx.Response(200, text=s if "/SPXW" in u else '{"snapshots": {}}')
    return httpx.Client(transport=httpx.MockTransport(h))


def make(log, status=200, clock=None):
    st = Settings(provider="alpaca", api_key=KEY, api_secret=SECRET, underlyings=("QQQ", "_SPX"))
    return AlpacaFeed(st, Database(":memory:"), server(log, status), clock or (lambda: NOW), sleep=lambda s: None)


def test_a_round_fills_both_symbols_in_nq_prices_and_keys_go_only_to_alpaca():
    log = []
    f = make(log)
    f.refresh()
    assert f.state["QQQ"]["snapshot"].spot == 600.0 and len(f.state["QQQ"]["snapshot"].contracts) == 84      # both pages
    assert f.state["_SPX"]["snapshot"].spot == pytest.approx(6700, abs=1)
    assert f.db.latest_price("NQ")["source"] == "measured"
    for r in log:
        assert KEY not in str(r.url) and SECRET not in str(r.url)
        has = "APCA-API-SECRET-KEY" in r.headers
        assert has == (r.url.host in ("data.alpaca.markets", "paper-api.alpaca.markets")), r.url.host
    n = len(log)
    f.refresh()
    assert len(log) == n                                                                                    # nothing is due yet
    with pytest.raises(ProviderError):
        af._get(f.client, "https://data.alpaca.markets.evil.test/x", KEY, SECRET)


def test_refused_keys_are_reported_and_new_ones_are_tried_at_once():
    log = []
    f = make(log, 401)
    f.refresh()
    assert f.state["QQQ"]["last_error"]["kind"] == "auth" and SECRET not in str(f.state)
    f.client = server(log)
    f.refresh()
    assert f.state["QQQ"]["snapshot"] is None                    # still waiting after the refusal
    f.set_keys("PKOTHER0000000", "x" * 40)
    f.refresh()
    assert f.state["QQQ"]["snapshot"].spot == 600.0 and log[-1].headers["APCA-API-KEY-ID"] == "PKOTHER0000000"


def test_far_chain_is_downloaded_only_when_the_surface_was_opened():
    log = []
    f = make(log)
    f.refresh()
    assert not any("type=put" in str(r.url) for r in log)
    assert f.wide.get("QQQ") is None
    f.refresh()
    assert any("type=put" in str(r.url) for r in log) and dict.get(f.wide, "QQQ")


def test_settings_old_env_files_and_separate_history():
    d, src, notes = load_sources({"PROVIDERS": "cboe,massive"})
    a = next(n for n in notes if n["name"] == "alpaca")
    assert d == "cboe" and list(src) == ["cboe"] and not a["enabled"] and "Data status" in a["reason"]
    d, src, _ = load_sources({"PROVIDERS": "cboe,massive", "ALPACA_KEY_ID": KEY, "ALPACA_SECRET_KEY": SECRET})
    assert d == "cboe" and set(src) == {"cboe", "alpaca"} and src["alpaca"].db_path != src["cboe"].db_path
    assert src["alpaca"].underlyings == ("QQQ", "_SPX") and SECRET not in repr(src["alpaca"]) and KEY not in repr(src["alpaca"])
    assert src["alpaca"].futures_contracts["NQ"].startswith("NQ")
    assert "alpaca" not in load_sources({"ALPACA_KEY_ID": KEY})[1]                                           # half a pair is not a key


def test_the_source_serves_the_same_api_and_the_day_sheet_works():
    cs, cdb, ccol = make_source("cboe", "_NDX", 25000.0)
    f = make([])
    f.refresh()
    c = TestClient(create_app(cs, cdb, ccol, lambda: NOW, extra_sources={"alpaca": (f.s, f.db, f)},
                              source_notes=[{"name": n, "label": n, "enabled": True, "reason": ""} for n in ("cboe", "alpaca")]))
    j = c.get("/api/analytics/levels", params={"underlying": "QQQ", "source": "alpaca"}).json()
    lv = [x for x in j["levels"] if (x.get("mapped") or {}).get("mapped")]
    assert j["meta"]["provider"] == "alpaca" and lv and all(20000 < x["mapped"]["mapped"] < 30000 for x in lv)
    assert c.get("/api/analytics/levels", params={"underlying": "_NDX"}).json()["meta"]["provider"] == "cboe"
    assert c.get("/api/status", params={"source": "alpaca"}).json()["requires_key"] is True
    paths = [r.path for r in c.app.routes if "GET" in getattr(r, "methods", ()) and re.match(r"/api/(analytics|day|tv|options)", r.path) and "{" not in r.path]
    bad = {}
    for p in paths:
        for u in ("QQQ", "_SPX"):
            r = c.get(p, params={"underlying": u, "source": "alpaca", "ticker": u.lstrip("_"), "ind": "gex"})
            if r.status_code >= 500 and r.status_code != 503:
                bad[p, u] = r.text[:200]
    assert len(paths) > 20 and not bad


def test_keys_from_the_status_tab(tmp_path, monkeypatch):
    import backend.config as cfg
    monkeypatch.setattr(cfg, "DATA", tmp_path)
    for k in ("ALPACA_KEY_ID", "ALPACA_SECRET_KEY"):
        monkeypatch.setenv(k, "")
    (tmp_path / ".env").write_text("POLL_SECONDS=120\n")
    cs, cdb, ccol = make_source("cboe", "_NDX", 25000.0)
    app = create_app(cs, cdb, ccol, lambda: NOW)
    c, body, got = TestClient(app), {"key": f" {KEY} ", "secret": SECRET}, []
    assert c.get("/api/status").json()["can_connect_alpaca"] is False and c.post("/api/alpaca/keys", json=body).status_code == 404
    app.state.connect_alpaca = lambda *a: got.append(a)

    def refuse(*a):
        raise ProviderError("auth", "Alpaca did not accept the keys.")
    monkeypatch.setattr(af, "check_keys", refuse)
    assert c.post("/api/alpaca/keys", json=body).status_code == 422 and "ALPACA" not in (tmp_path / ".env").read_text() and not got
    monkeypatch.setattr(af, "check_keys", lambda *a: None)
    assert c.post("/api/alpaca/keys", json={"key": "a\nB=1", "secret": SECRET}).status_code == 422
    r = c.post("/api/alpaca/keys", json=body)
    assert r.json() == {"saved": True} and got == [(KEY, SECRET)]
    assert f"ALPACA_KEY_ID={KEY}\nALPACA_SECRET_KEY={SECRET}" in (tmp_path / ".env").read_text()


def test_two_sources_with_the_same_symbol_do_not_mix():
    """QQQ is in Cboe and in Alpaca. Each keeps its own tables, and nothing cached for one answers for the other."""
    cs, cdb, ccol = make_source("cboe", "QQQ", 500.0)
    f = make([])
    f.refresh()
    c = TestClient(create_app(cs, cdb, ccol, lambda: NOW, extra_sources={"alpaca": (f.s, f.db, f)},
                              source_notes=[{"name": n, "label": n, "enabled": True, "reason": ""} for n in ("cboe", "alpaca")]))
    for p in ("/api/tv/days", "/api/tv/levels", "/api/tv/pro/levels"):
        for _ in range(2):
            for src in ("cboe", "alpaca"):
                q = {"underlying": "QQQ", "ind": "gex", "ticker": "QQQ", "source": src}
                r = c.get(p, params=q) if p.endswith("days") else c.post(p, params=q, json={})
                assert r.status_code == 200, (p, src, r.text[:200])
    spots = [c.get("/api/analytics/gex", params={"underlying": "QQQ", "source": s}).json()["meta"]["spot"] for s in ("cboe", "alpaca", "cboe")]
    assert spots == [500.0, 600.0, 500.0]
