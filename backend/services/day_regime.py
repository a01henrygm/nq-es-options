"""Market type during the day (1.56.0): quiet, trending or expanding, candle by candle, for the background of Level drift.

A hidden Markov model with three states on two readings of each 5-minute NQ candle, 8:00 to 16:00 ET:
  size       the last 3 candles' average range against what that half hour usually has (so 9:30 is not called wild just for being 9:30)
  direction  how straight the last 30 minutes went: net move / everything it travelled (1 = one way, 0 = went nowhere)
Expanding = candles well above their usual size, whichever way they go. Trending = normal candles going mostly one way. Quiet = the rest.

It learns from the sessions BEFORE the day shown, and each candle is read with only what was known when it closed. So colors already drawn never
change. A new color needs two candles in a row, which makes it 10 minutes late on purpose. It describes the market, it does not forecast it.
Plain Python, no web or database code."""
from __future__ import annotations
import math
from datetime import datetime, timezone
from statistics import median

from ..timeutil import to_et

NAMES = ["Quiet", "Trending", "Expanding"]
TF, SMALL, WINDOW = 5, 3, 6
START, END = 480, 960              # minutes after midnight ET
MIN_DAYS, MAX_DAYS = 3, 8


def five(bars):
    """{5-minute slot since 1970: [o, h, l, c]} from (minute, o, h, l, c) candles of any smaller or equal size."""
    out = {}
    for m, o, h, lo, c in bars:
        k = m // TF
        if k in out:
            a = out[k]
            a[1], a[2], a[3] = max(a[1], h), min(a[2], lo), c
        else:
            out[k] = [o, h, lo, c]
    return out


def readings(slots):
    """{ET day: [(slot, half hour, average range, straightness)]} for candles with a full window behind them and no gap in it."""
    out = {}
    for k in sorted(slots):
        w = [slots.get(k - i) for i in range(WINDOW, -1, -1)]
        if None in w:
            continue
        e = to_et(datetime.fromtimestamp(k * TF * 60, timezone.utc))
        m = e.hour * 60 + e.minute
        if not START <= m < END or e.weekday() > 4:
            continue
        path = sum(abs(b[3] - a[3]) for a, b in zip(w, w[1:]))
        size = sum(b[1] - b[2] for b in w[-SMALL:]) / SMALL
        if size > 0:
            out.setdefault(e.date().isoformat(), []).append((k, m // 30, size / w[-1][3], abs(w[-1][3] - w[0][3]) / path if path else 0.0))
    return out


# what the three words mean: (log size against usual, straightness). Fitting starts here and is held near it with the weight of PULL of the candles,
# so a week with hardly any wild stretches cannot turn "expanding" into something else.
MEANING, PULL = [(-0.15, 0.25), (-0.1, 0.75), (0.6, 0.45)], 0.15


def _emit(x, mu, var):
    if x[0] > mu[2][0]:                                    # candles even bigger than expanding usually has are not evidence against it
        big = _emit((mu[2][0], x[1]), mu, var)[2]
        return [math.exp(-sum((a - m) ** 2 / (2 * v) for a, m, v in zip(x, mu[i], var[i]))) / math.sqrt(var[i][0] * var[i][1]) + 1e-12 for i in (0, 1)] + [big]
    return [math.exp(-sum((a - m) ** 2 / (2 * v) for a, m, v in zip(x, mu[i], var[i]))) / math.sqrt(var[i][0] * var[i][1]) + 1e-12 for i in range(3)]


def fit(days):
    """days: the readings of earlier sessions, a list per day. None with too few."""
    days = [d for d in days if len(d) >= 40][-MAX_DAYS:]
    if len(days) < MIN_DAYS:
        return None
    by = {}
    for d in days:
        for _k, hh, size, _s in d:
            by.setdefault(hh, []).append(size)
    usual = {hh: median(v) for hh, v in by.items()}
    seqs = [[(math.log(size / usual[hh]), s) for _k, hh, size, s in d] for d in days]
    flat = [x for q in seqs for x in q]
    n, K = len(flat), range(3)
    mean = [sum(x[j] for x in flat) / n for j in (0, 1)]
    v0 = [sum((x[j] - mean[j]) ** 2 for x in flat) / n + 1e-6 for j in (0, 1)]
    mu, hold = [list(m) for m in MEANING], PULL * n / 3
    var = [[v / 2 for v in v0] for _ in K]
    A = [[0.92 if i == j else 0.04 for j in K] for i in K]
    pi = [1 / 3] * 3
    for _ in range(25):
        G, X = [], [[0.5 * (8 if i == j else 1) for j in K] for i in K]          # a little weight on staying, so few days cannot make it flicker
        for q in seqs:
            B = [_emit(x, mu, var) for x in q]
            al, c = [], []
            for t in range(len(q)):
                p = [(sum(al[-1][i] * A[i][j] for i in K) if t else pi[j]) * B[t][j] for j in K]
                z = sum(p)
                c.append(z); al.append([a / z for a in p])
            be, g = [1.0] * 3, [None] * len(q)
            g[-1] = al[-1]
            for t in range(len(q) - 2, -1, -1):
                w = [B[t + 1][j] * be[j] / c[t + 1] for j in K]
                for i in K:
                    for j in K:
                        X[i][j] += al[t][i] * A[i][j] * w[j]
                be = [sum(A[i][j] * w[j] for j in K) for i in K]
                g[t] = [al[t][i] * be[i] for i in K]
            G += g
        old = [m[:] for m in mu]
        for i in K:
            w = sum(g[i] for g in G) + 1e-9
            mu[i] = [(sum(g[i] * x[j] for g, x in zip(G, flat)) + hold * MEANING[i][j]) / (w + hold) for j in (0, 1)]
            var[i] = [max(sum(g[i] * (x[j] - mu[i][j]) ** 2 for g, x in zip(G, flat)) / w, v0[j] / 20) for j in (0, 1)]
            A[i] = [a / sum(X[i]) for a in X[i]]
        if max(abs(a[j] - b[j]) for a, b in zip(mu, old) for j in (0, 1)) < 1e-3:
            break
    return {"usual": {str(k): v for k, v in usual.items()}, "mu": mu, "var": var, "A": A, "days": len(days)}


def read(model, day):
    """[(slot, state, probability)] of one session, each candle with only the candles before it."""
    out, al, state, wait = [], None, None, 0
    for k, hh, size, s in day:
        u = model["usual"].get(str(hh)) or model["usual"].get(hh)
        if not u:
            continue
        b = _emit((math.log(size / u), s), model["mu"], model["var"])
        p = [(sum(al[i] * model["A"][i][j] for i in range(3)) if al else 1 / 3) * b[j] for j in range(3)]
        z = sum(p)
        al = [a / z for a in p]
        top = max(range(3), key=lambda i: al[i])
        wait = wait + 1 if top != state else 0
        if state is None or wait >= 2:
            state, wait = top, 0
        out.append((k, state, al[state]))
    return out


def spans(rows):
    """[(first minute, end minute, state)] - neighbouring candles of one state joined. A candle's color starts when it closes."""
    out = []
    for k, s, _p in rows:
        a = (k + 1) * TF
        if out and out[-1][2] == s and out[-1][1] >= a:
            out[-1][1] = a + TF
        else:
            if out and out[-1][1] > a:
                out[-1][1] = a
            out.append([a, a + TF, s])
    return out
