"""Statistical models on the index ETF's own history (QQQ for the Nasdaq-100, SPY for the S&P 500). Plain Python, so it runs on the phone.

Everything daily is fitted once a day on sessions up to yesterday, so it does not move while you trade:
  volatility index   GARCH(1,1) forecast for today, ranked 0-100 against every forecast of the last three years
  regimes            a hidden Markov model with three states on the size of each day's range (calm, normal, wild)
  day range          quantile regression of (high - open) and (open - low) on the GARCH forecast: 25%, 50%, 90% of days
  prior-day levels   logistic regression: when yesterday's high or low is reached, does the day close beyond it (break) or back inside (hold)?
  snap-back          an Ornstein-Uhlenbeck fit to today's distance from VWAP, minute by minute
The volatility map is how big each half hour's range was against that half hour's usual size.
The range and level models are scored on the last 30% of days after fitting on the first 70%, and the score is shown."""
from __future__ import annotations
import json
import math
from datetime import datetime
from statistics import median

from ..timeutil import parse_ts, to_et
from . import garch

NAMES = ["Calm", "Normal", "Wild"]


# ---- stored bars ----
def _slot(t):
    e = to_et(t)
    m = (e.hour * 60 + e.minute - 570) // 30
    return (e.date().isoformat(), m) if 0 <= m < 13 else None


def _merge(db, sym, new):
    old = json.loads(db.get_meta(f"half:{sym}") or "{}")
    for (d, s), v in new.items():
        old.setdefault(d, {})[str(s)] = v
    db.set_meta(f"half:{sym}", json.dumps({d: old[d] for d in sorted(old)[-30:]}))


def save_half(db, sym, bars):
    _merge(db, sym, {k: (b["h"] - b["l"]) / b["o"] for b in bars if (k := _slot(parse_ts(b["t"]))) and b["o"]})


def save_minutes(db, sym, bars):
    """The newest session's minutes (close and VWAP so far) and the half hours those bars complete."""
    days, half = {}, {}
    for b in bars:
        t = parse_ts(b["t"])
        k = _slot(t)
        if k:
            days.setdefault(k[0], []).append((t, b))
            half.setdefault(k, []).append((t, b))
    if not days:
        return
    pv = vol = 0.0
    out = []
    for t, b in days[max(days)]:
        v = b.get("v") or 1
        pv, vol = pv + (b.get("vw") or (b["h"] + b["l"] + b["c"]) / 3) * v, vol + v
        out.append([to_et(t).strftime("%H:%M"), b["c"], round(pv / vol, 4)])
    db.set_meta(f"minutes:{sym}", json.dumps({"day": max(days), "rows": out}))
    _merge(db, sym, {k: (max(b["h"] for _, b in x) - min(b["l"] for _, b in x)) / x[0][1]["o"] for k, x in half.items()
                     if to_et(x[-1][0]).minute % 30 == 29 and to_et(x[0][0]).minute % 30 == 0})


# ---- models ----
def garch_path(ret, g):
    """The forecast each past day had before it started, with today's coefficients."""
    v = g["long_run"] ** 2
    h, out = v, []
    for r in ret:
        out.append(math.sqrt(h))
        h = v * (1 - g["alpha"] - g["beta"]) + g["alpha"] * r * r + g["beta"] * h
    return out


def hmm(x, k=3, rounds=40):
    """Gaussian hidden Markov model by expectation-maximisation. States are ordered from small to large."""
    n, s = len(x), sorted(x)
    mu = [s[int(n * (2 * i + 1) / (2 * k))] for i in range(k)]
    m0 = sum(x) / n
    var0 = sum((a - m0) ** 2 for a in x) / n
    var, pi = [var0 / 3] * k, [1 / k] * k
    A = [[0.9 if i == j else 0.1 / (k - 1) for j in range(k)] for i in range(k)]
    K, last = range(k), -1e300
    for _ in range(rounds):
        B = [[math.exp(-(a - mu[i]) ** 2 / (2 * var[i])) / math.sqrt(var[i]) + 1e-12 for i in K] for a in x]
        al, c = [], []
        p = [pi[i] * B[0][i] for i in K]
        for t in range(n):
            if t:
                q = al[-1]
                p = [sum(q[i] * A[i][j] for i in K) * B[t][j] for j in K]
            z = sum(p)
            c.append(z)
            al.append([a / z for a in p])
        be = [1.0] * k
        gam, xi = [None] * n, [[0.0] * k for _ in K]
        gam[-1] = al[-1]
        for t in range(n - 2, -1, -1):
            w = [B[t + 1][j] * be[j] / c[t + 1] for j in K]
            for i in K:
                for j in K:
                    xi[i][j] += al[t][i] * A[i][j] * w[j]
            be = [sum(A[i][j] * w[j] for j in K) for i in K]
            gam[t] = [al[t][i] * be[i] for i in K]
        ll = sum(math.log(a) for a in c)
        for i in K:
            w = sum(g[i] for g in gam) + 1e-9
            mu[i] = sum(g[i] * a for g, a in zip(gam, x)) / w
            var[i] = max(sum(g[i] * (a - mu[i]) ** 2 for g, a in zip(gam, x)) / w, var0 / 50)
            r = sum(xi[i]) + 1e-9
            A[i] = [a / r for a in xi[i]]
        pi = gam[0][:]
        if ll - last < 1e-3:
            break
        last = ll
    o = sorted(K, key=lambda i: mu[i])
    A = [[A[i][j] for j in o] for i in o]
    now = [al[-1][i] for i in o]
    return {"mean": [mu[i] for i in o], "trans": A, "filtered": [[a[i] for i in o] for a in al],
            "next": [sum(now[i] * A[i][j] for i in K) for j in K]}


def quantile(v, q):
    s = sorted(v)
    i = (len(s) - 1) * q
    a = int(i)
    return s[a] + (s[min(a + 1, len(s) - 1)] - s[a]) * (i - a)


def day_range(rows, sig, sigma):
    """high - open = q x forecast and the same down. Dividing each day by its forecast makes the regression line's slope the plain quantile."""
    up = [(h - o) / o / s for (_, o, _, h, _), s in zip(rows, sig)]
    dn = [(o - lo) / o / s for (_, o, _, _, lo), s in zip(rows, sig)]
    cut, out = int(len(up) * 0.7), []
    for q in (0.25, 0.5, 0.9):
        a, b = quantile(up, q), quantile(dn, q)
        score = [sum(x <= quantile(v[:cut], q) for x in v[cut:]) / len(v[cut:]) for v in (up, dn)]
        out.append({"q": q, "up": a * sigma, "down": b * sigma, "check": sum(score) / 2})
    return out


def _solve(M, y):
    n = len(y)
    M = [r[:] + [v] for r, v in zip(M, y)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * b for a, b in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def logit(X, y, ridge=1.0, rounds=25):
    k = len(X[0])
    w = [0.0] * k
    for _ in range(rounds):
        g, H = [ridge * a if i else 0.0 for i, a in enumerate(w)], [[(ridge if i and i == j else 1e-9 if i == j else 0.0) for j in range(k)] for i in range(k)]
        for x, t in zip(X, y):
            p = prob(w, x)
            for i in range(k):
                g[i] += (p - t) * x[i]
                for j in range(k):
                    H[i][j] += p * (1 - p) * x[i] * x[j]
        d = _solve(H, g)
        w = [a - b for a, b in zip(w, d)]
        if max(map(abs, d)) < 1e-6:
            break
    return w


def prob(w, x):
    return 1 / (1 + math.exp(-max(-30, min(30, sum(a * b for a, b in zip(w, x))))))


def _feat(side, o, prev, s, long_run):
    """side +1 = yesterday's high, -1 = its low. Known at the open: how far the level is, how strong yesterday closed toward it, how wild today should be."""
    _, _, pc, ph, pl = prev
    lv = ph if side > 0 else pl
    loc = (pc - pl) / (ph - pl) if ph > pl else 0.5
    return [1.0, side * (lv - o) / o / s, (loc if side > 0 else 1 - loc) - 0.5, s / long_run - 1, side * 0.5]


def prior_levels(rows, sig, g):
    X, y = [], []
    for i in range(1, len(rows)):
        _, o, c, h, lo = rows[i]
        _, _, _, ph, pl = rows[i - 1]
        for side, lv, hit in ((1, ph, o < ph <= h), (-1, pl, o > pl >= lo)):
            if hit:
                X.append(_feat(side, o, rows[i - 1], sig[i], g["long_run"]))
                y.append(1 if side * (c - lv) > 0 else 0)
    if len(y) < 120:
        return None
    cut = int(len(y) * 0.7)
    w, base = logit(X[:cut], y[:cut]), sum(y[:cut]) / cut
    te = list(zip(X[cut:], y[cut:]))
    brier = lambda f: sum((f(x) - t) ** 2 for x, t in te) / len(te)
    b0, b1 = brier(lambda _x: base), brier(lambda x: prob(w, x))
    return {"w": logit(X, y), "n": len(y), "base": sum(y) / len(y), "skill": 1 - b1 / b0, "tested": len(te)}


def snap_back(rows):
    """dX = -k X dt + noise on X = price - VWAP, read off an AR(1). None until 45 minutes are in."""
    x = [c - v for _, c, v in rows][5:]
    n = len(x) - 1
    if n < 40:
        return None
    a, b = x[:-1], x[1:]
    ma, mb = sum(a) / n, sum(b) / n
    sxx = sum((i - ma) ** 2 for i in a)
    if sxx <= 0:
        return None
    phi = sum((i - ma) * (j - mb) for i, j in zip(a, b)) / sxx
    c = mb - phi * ma
    s2 = sum((j - c - phi * i) ** 2 for i, j in zip(a, b)) / (n - 2)
    t = (phi - 1) / math.sqrt(s2 / sxx) if s2 > 0 else 0
    if not 0 < phi < 1:
        return {"works": False, "t": t, "minutes": n}
    mean, sd = c / (1 - phi), math.sqrt(s2 / (1 - phi * phi))
    return {"works": t < -2.86, "t": t, "half_life": math.log(2) / -math.log(phi), "mean": mean, "sd": sd, "z": (x[-1] - mean) / sd, "gap": x[-1], "minutes": n}


def daily(db, underlying, day):
    """Everything fitted once a day; None without enough history."""
    g = garch.today(db, underlying, day)
    if not g:
        return None
    p, iso = g["proxy"], day.isoformat()
    got = json.loads(db.get_meta(f"models:{p}") or "{}")
    if got.get("day") == iso and got.get("n") == g["n"]:
        return got
    rows = [r for r in json.loads(db.get_meta(f"daily:{p}") or "[]") if r[0] < iso]
    if any(len(r) < 5 for r in rows):
        return None
    sig = garch_path([math.log(r[2] / r[1]) for r in rows], g)
    m = hmm([math.log((r[3] - r[4]) / r[1]) for r in rows])
    top = [max(range(3), key=lambda i: f[i]) for f in m["filtered"]]
    avg = [100 * math.exp(a) for a in m["mean"]]
    out = {"day": iso, "n": g["n"], "proxy": p, "last": rows[-1][0], "prev": rows[-1], "sigma": g["sigma"], "long_run": g["long_run"],
           "index": round(100 * sum(s < g["sigma"] for s in sig) / len(sig)), "annual": 100 * g["sigma"] * math.sqrt(252),
           "path": [[r[0], round(100 * s, 4), t] for r, s, t in list(zip(rows, sig, top))[-250:]] + [[iso, round(100 * g["sigma"], 4), max(range(3), key=lambda i: m["next"][i])]],
           "regime": {"names": NAMES, "now": [round(v, 4) for v in m["next"]], "range": avg, "stay": [round(m["trans"][i][i], 4) for i in range(3)], "trans": m["trans"]},
           "range": day_range(rows, sig, g["sigma"]), "levels": prior_levels(rows, sig, g)}
    db.set_meta(f"models:{p}", json.dumps(out))
    return out


def vol_map(db, sym):
    """Rows: sessions, newest first. Columns: the 13 half hours. z: range / that half hour's median; x: the range in %."""
    h = {d: v for d, v in json.loads(db.get_meta(f"half:{sym}") or "{}").items() if v}
    if len(h) < 6:
        return None
    med = [median(x) if (x := [v[str(s)] for v in h.values() if str(s) in v]) else None for s in range(13)]
    days = sorted(h, reverse=True)[:22]
    cell = lambda d, s: h[d].get(str(s))
    return {"days": days, "slots": [datetime(2000, 1, 1, 9 + (30 + 30 * s) // 60, (30 + 30 * s) % 60).strftime("%I:%M").lstrip("0") for s in range(13)],
            "z": [[round(cell(d, s) / med[s], 3) if cell(d, s) and med[s] else None for s in range(13)] for d in days],
            "pct": [[round(100 * cell(d, s), 3) if cell(d, s) else None for s in range(13)] for d in days], "usual": [round(100 * m, 3) if m else None for m in med]}
