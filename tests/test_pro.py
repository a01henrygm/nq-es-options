"""Q DATA Pro (1.43.0): one paste-in indicator, a box per symbol, each box only draws on its own chart. TEST DATA ONLY."""
from types import SimpleNamespace

from backend.services import pro_levels as pro
from backend.services import pro_pine
from tests.test_session_features import simulated_day


def rows(text, tag):
    return [x.split("|") for x in text.splitlines() if x.startswith(tag + "|")]


def test_script_is_plain_ascii_with_four_boxes_and_a_chart_check():
    code = pro_pine.CODE
    assert code.startswith("//@version=6") and all(ord(ch) < 128 for ch in code)
    assert 'indicator("Q DATA Pro"' in code and code.count("input.text_area(") == 4
    assert "chartOK(roots)" in code and "syminfo.root" in code
    assert 'asMin = input.int(5' in code and 'vrN  = input.int(8' in code       # stacks of 5+ and the 8 newest volume strikes
    assert "straddle" not in code.lower().replace("no straddle", "")
    assert pro.VERSION in code
    assert "mergeOn" in code and "drawAll(all" in code and "onDay" in code and "onHL" in code and "onPT" in code and "onMC" in code


def test_chart_roots():
    assert pro.chart_roots("NDX", "NQ", True) == "NQ,MNQ"
    assert pro.chart_roots("QQQ", "NQ", True) == "NQ,MNQ"
    assert pro.chart_roots("SPX", "ES", True) == "ES,MES"
    assert pro.chart_roots("SPX", "ES", False) == "SPX"


def test_recent_volume_is_what_came_in_since_the_older_snapshot():
    c = lambda t, k, v: SimpleNamespace(ticker=t, strike=k, volume=v)
    now = [c("a", 100, 500), c("b", 100, 50), c("x", 105, 900)]
    old = [c("a", 100, 400), c("b", 100, 50), c("x", 105, 100)]
    assert pro.recent_volume(now, old) == {100: 100, 105: 800}


def test_pro_levels_have_only_the_asked_layers():
    cl, db, now = simulated_day()
    j = cl.post("/api/tv/pro/levels", params={"ticker": "NDX"}, json={}).json()
    p = rows(j["text"], "P")[0]
    assert p[1] == "3" and p[2] == "NDX" and p[3] == j["roots"] and j["roots"] in ("NQ,MNQ", "NDX")
    zs = rows(j["text"], "Z")
    lays = {z[1] for z in zs}
    assert lays <= set(pro.LAYERS) and {"EM", "FL", "GS", "VH"} <= lays
    em = sorted(float(z[7]) for z in zs if z[1] == "EM")
    assert em == [-3, -2, -1, 1, 2, 3]                               # 1 / 2 / 3 SD both sides, nothing else
    assert not any("straddle" in z[8].lower() for z in zs)
    assert all(int(z[8].split("x")[1].split()[0]) >= 5 for z in zs if z[1] == "AS")
    assert len([z for z in zs if z[1] == "VR"]) <= 8 and len([z for z in zs if z[1] == "VH"]) <= pro.HEAVY_N
    for z in zs:
        mid, lo, hi = float(z[2]), float(z[3]), float(z[4])
        assert mid > 0 and (lo == hi == 0 or lo <= mid <= hi)
    assert j["chars"] < pro.MAX_CHARS
    hl = sorted(float(z[7]) for z in zs if z[1] == "HL")
    assert hl == [-95, -80, -50, 50, 80, 95]                          # projected HOD / LOD 50 / 80 / 95%
    mc = sorted(float(z[7]) for z in zs if z[1] == "MC")
    assert mc == [-95, -80, -50, 50, 80, 95]                          # Monte Carlo HOD / LOD
    assert any(z[1] == "PT" for z in zs)                              # playbook targets
    assert cl.post("/api/tv/pro/levels", params={"ticker": "SPY"}, json={}).status_code == 422
    assert cl.post("/api/tv/pro/levels", params={"ticker": "SPX"}, json={}).status_code == 404     # not in this test's symbol list
    s = cl.get("/api/tv/pro/script").json()
    assert s["code"] == pro_pine.CODE and s["filename"].endswith(".pine")
