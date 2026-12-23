"""The Models tab's maths on made-up series with known answers."""
import math
import random
from datetime import date, timedelta

import pytest

from backend.database import Database
from backend.services import garch, models


def days(n=700, seed=3):
    r, px, out, d, wild = random.Random(seed), 600.0, [], date(2026, 12, 23) - timedelta(days=n), False
    for _ in range(n):
        wild = (r.random() < .95) if wild else (r.random() < .03)
        s = 0.02 if wild else 0.006
        p = [px]
        for _ in range(40):
            p.append(p[-1] * math.exp(r.gauss(0, s / math.sqrt(40))))
        out.append((d.isoformat(), p[0], p[-1], max(p), min(p)))
        px, d = p[-1], d + timedelta(days=1)
    return out


def test_regimes_are_found():
    r = random.Random(1)
    st, x, truth = 0, [], []
    for _ in range(900):
        if r.random() < .05:
            st = r.choice([0, 1, 2])
        truth.append(st); x.append(r.gauss((-6, -5, -4)[st], .25))
    m = models.hmm(x)
    assert m["mean"] == pytest.approx([-6, -5, -4], abs=.12) and sum(m["next"]) == pytest.approx(1)
    assert sum(max(range(3), key=lambda i: f[i]) == t for f, t in zip(m["filtered"], truth)) > 850


def test_logit_recovers_weights():
    r = random.Random(2)
    X = [[1, r.gauss(0, 1), r.gauss(0, 1)] for _ in range(4000)]
    y = [int(r.random() < models.prob([.3, 1.2, -.7], x)) for x in X]
    assert models.logit(X, y) == pytest.approx([.3, 1.2, -.7], abs=.12)


def test_snap_back_half_life_and_random_walk():
    r = random.Random(5)
    x, rows, w, walk = 0.0, [], 0.0, []
    for i in range(390):
        x = x * .5 ** (1 / 8) + r.gauss(0, .1); rows.append(["10:00", 600 + x, 600.0])
        w += r.gauss(0, .1); walk.append(["10:00", 600 + w, 600.0])
    s = models.snap_back(rows)
    assert s["works"] and 5 < s["half_life"] < 13
    assert not models.snap_back(walk)["works"] and models.snap_back(rows[:20]) is None


def test_daily_models_are_fixed_and_hold_up_on_unseen_days(tmp_path):
    db, day = Database(tmp_path / "a.db"), date(2026, 12, 23)
    garch.save_daily(db, "QQQ", days())
    m = models.daily(db, "QQQ", day)
    assert m == models.daily(db, "_NDX", day)
    for r in m["range"]:
        assert r["check"] == pytest.approx(r["q"], abs=.12)
    assert m["range"][0]["up"] < m["range"][1]["up"] < m["range"][2]["up"] and 0 <= m["index"] <= 100 and m["levels"]["n"] > 200
