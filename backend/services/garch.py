"""GARCH(1,1): today's volatility from the index ETF's past sessions, fixed for the whole day.

r = ln(close / open) of each past regular session (QQQ for the Nasdaq-100, SPY for the S&P 500).
    var[t] = w + a * r[t-1]^2 + b * var[t-1],   w = V (1 - a - b),   V = the sample variance (variance targeting)
a and b are the maximum-likelihood values on about three years of sessions. The forecast uses sessions up to YESTERDAY only, so the
levels (9:30 open +/- 1, 2, 3 SD) do not move during the day. It knows past swings, not today's news: on a Fed or CPI day the options'
own expected move can be wider."""
from __future__ import annotations
import json
import math

PROXY = {"_NDX": "QQQ", "QQQ": "QQQ", "I:NDX": "QQQ", "_SPX": "SPY", "SPY": "SPY", "I:SPX": "SPY"}
MIN_N = 250


def _nll(r2, v, a, b):
    w, h, s, log = v * (1 - a - b), v, 0.0, math.log
    for x in r2:
        s += log(h) + x / h
        h = w + a * x + b * h
    return s, h


def fit(returns):
    """{sigma, alpha, beta, long_run, n} or None. sigma is the next session's one standard deviation (0.012 = 1.2%)."""
    r2 = [x * x for x in returns]
    n = len(r2)
    if n < MIN_N:
        return None
    v = sum(r2) / n
    if v <= 0:
        return None
    best = (float("inf"), 0.08, 0.9)
    for a in (0.02, 0.05, 0.08, 0.12, 0.17, 0.23):
        for b in (0.6, 0.7, 0.78, 0.84, 0.88, 0.91, 0.94, 0.97):
            if a + b < 0.998:
                best = min(best, (_nll(r2, v, a, b)[0], a, b))
    step = 0.02
    while step > 0.002:
        _, a0, b0 = best
        for da in (-step, 0, step):
            for db in (-step, 0, step):
                a, b = a0 + da, b0 + db
                if a > 0.001 and b > 0.3 and a + b < 0.999:
                    best = min(best, (_nll(r2, v, a, b)[0], a, b))
        if best[1:] == (a0, b0):
            step /= 2
    _, a, b = best
    return {"sigma": math.sqrt(_nll(r2, v, a, b)[1]), "alpha": round(a, 4), "beta": round(b, 4), "long_run": math.sqrt(v), "n": n}


def save_daily(db, symbol, rows):
    """rows: [(iso date, open, close[, high, low])] of finished sessions."""
    rows = sorted({r[0]: (r[0], *map(float, r[1:])) for r in rows if all(r[1:]) and min(map(float, r[1:])) > 0}.values())[-800:]
    if len(rows) >= MIN_N:
        db.set_meta(f"daily:{symbol}", json.dumps(rows))


def today(db, underlying, day):
    """The day's fixed forecast, worked out once and kept. day: a date. None without enough history or when it is over a week old."""
    p = PROXY.get(underlying)
    if not p:
        return None
    from datetime import date
    key, iso = f"garch:{p}", day.isoformat()
    try:
        got = json.loads(db.get_meta(key) or "{}")
        if got.get("day") == iso:
            return got
        rows = [x for x in json.loads(db.get_meta(f"daily:{p}") or "[]") if x[0] < iso]
    except (ValueError, TypeError):
        return None
    if not rows or (day - date.fromisoformat(rows[-1][0])).days > 7:
        return None
    g = fit([math.log(c / o) for _d, o, c, *_ in rows])
    if g:
        g.update(day=iso, proxy=p, last=rows[-1][0])
        db.set_meta(key, json.dumps(g))
    return g
