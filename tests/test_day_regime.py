"""Market type during the day. SYNTHETIC TEST DATA with known quiet, trending and expanding stretches."""
import random
from datetime import datetime, timedelta

from backend import nq_bars as nb
from backend.services import day_regime as dr
from backend.timeutil import ET
from tests.test_session_features import simulated_day


def minutes(day, seed, plan):
    """plan: [(minutes, step per minute, noise)] from 7:00 ET."""
    r, p, out = random.Random(seed), 30200.0, []
    m = int(datetime(day.year, day.month, day.day, 7, 0, tzinfo=ET).timestamp()) // 60
    for n, step, noise in plan:
        for _ in range(n):
            c = p + step + r.gauss(0, noise)
            out.append((m, p, max(p, c) + noise / 3, min(p, c) - noise / 3, c))
            p, m = c, m + 1
    return out


PLAN = [(180, 0, 2), (90, 1.2, 2), (90, 0, 2), (60, 0, 9), (120, 0, 2)]           # 10:00 trend, 11:30 quiet, 1:00 PM wild
DAY = datetime(2026, 10, 14)


def week():
    rows = []
    for i in range(5):                                                          # the same stretches at other times of day on the earlier days
        d = DAY - timedelta(days=i + 1)
        if d.weekday() < 5:
            q = PLAN[:]
            random.Random(i).shuffle(q)
            rows += minutes(d, i, q)
    return rows + minutes(DAY, 99, PLAN)


def state_at(rd, h, m):
    k = int(datetime(2026, 10, 14, h, m, tzinfo=ET).timestamp()) // 300
    return dr.NAMES[next(s for q, s, _p in rd if q == k)]


def test_it_tells_the_three_apart_and_never_recolors_the_past():
    r = dr.readings(dr.five(sorted(week())))
    ds = sorted(r)
    m = dr.fit([r[d] for d in ds[:-1]])
    rd = dr.read(m, r[ds[-1]])
    assert state_at(rd, 11, 0) == "Trending" and state_at(rd, 12, 30) == "Quiet" and state_at(rd, 13, 40) == "Expanding"
    cut = len(rd) // 2
    assert dr.read(m, r[ds[-1]][:cut]) == rd[:cut]
    sp = dr.spans(rd)
    assert all(a < b for a, b, _s in sp) and all(x[1] <= y[0] and x[2] != y[2] for x, y in zip(sp, sp[1:]))


def test_too_few_days_give_no_model():
    r = dr.readings(dr.five(minutes(DAY, 1, PLAN)))
    assert dr.fit(list(r.values())) is None


def test_drift_carries_it_and_says_why_when_it_cannot():
    c, db, now = simulated_day()
    nb.save(db, minutes(DAY, 99, PLAN))
    g = lambda: c.get("/api/charts/drift", params={"underlying": "_NDX"}).json()["market"]
    assert g()["spans"] == [] and "3 earlier sessions" in g()["reason"]
    nb.save(db, sorted(week()))
    j = g()
    assert j["names"] == dr.NAMES and len(j["spans"]) >= 3 and j["days"] >= 3
