"""GARCH expected-move levels: right numbers, fixed for the day, and slimmer zones."""
import math
import random
from datetime import date, timedelta

import pytest

from backend.database import Database
from backend.services import garch, pro_levels as pro


def series(n=1500, w=2e-6, a=0.1, b=0.88, seed=4):
    r, h, out = random.Random(seed), w / (1 - a - b), []
    for _ in range(n):
        x = r.gauss(0, math.sqrt(h)); out.append(x); h = w + a * x * x + b * h
    return out, math.sqrt(h)


def test_fit_recovers_the_process():
    x, nxt = series()
    g = garch.fit(x)
    assert 0.05 < g["alpha"] < 0.16 and 0.80 < g["beta"] < 0.95 and g["sigma"] == pytest.approx(nxt, rel=.12)


def test_it_reacts_to_a_wild_week_and_needs_history():
    calm, _ = series()
    assert garch.fit(calm + [0.04, -0.035, 0.03])["sigma"] > 1.4 * garch.fit(calm)["sigma"]
    assert garch.fit(calm[:100]) is None


def test_the_day_is_fixed_and_todays_session_is_never_used(tmp_path):
    db, day = Database(tmp_path / "a.db"), date(2026, 12, 23)
    x, _ = series(500)
    rows = [((day - timedelta(days=500 - i)).isoformat(), 100.0, 100 * math.exp(v)) for i, v in enumerate(x)]
    garch.save_daily(db, "QQQ", rows + [(day.isoformat(), 100.0, 80.0)])                          # a crash today must not leak in
    a = garch.today(db, "QQQ", day)
    assert a["last"] == "2026-12-22" and a["sigma"] == pytest.approx(garch.fit(x)["sigma"], rel=1e-9)
    garch.save_daily(db, "QQQ", [(d, o, c * 1.05) for d, o, c in rows])
    assert garch.today(db, "_NDX", day)["sigma"] == a["sigma"]                                    # worked out once, same for NDX and QQQ
    assert garch.today(db, "QQQ", day + timedelta(days=30)) is None                                # old history: not used


def test_zones_are_slim_and_stay_on_their_level():
    z = [{"mid": 27700.0, "low": 27680.0, "high": 27730.0}, {"mid": 27700.0, "low": 27698.0, "high": 27702.0}, {"mid": 27700.0, "low": None, "high": None}]
    pro.slim(z, 27700.0)
    assert z[0]["high"] - z[0]["low"] == pytest.approx(13.85) and z[0]["low"] < 27700 < z[0]["high"] and z[1]["low"] == 27698.0 and z[2]["low"] is None
