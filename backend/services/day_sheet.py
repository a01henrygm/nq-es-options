"""Day sheet: one page before the open. Bull or bear, the price that changes it, the high and low of the day, the best setup, the levels to watch.

Side: four votes, each up, down or none.
  Gamma flip   price above the 0DTE flip is up, below is down
  Options      the Bias page's score (room to the walls, put/call volume, skew, term structure)
  Dealers      the hedging that time decay forces into the close: buying is up, selling is down
  Overnight    NQ against yesterday's close and the midnight open: both have to agree
The side with more votes is the call: one ahead is weak, two fair, three good, four strong. A tie is no side yet. Long gamma makes it a range day, short gamma a trend day.

Lines: the bull line is the strongest watch level above price, the bear line the strongest one below, each at least a fifth of the day's forecast away.

Lock: the whole plan (side, lines, levels to watch, high and low, setups) is made once, the first time it is opened with fresh data from 8:35 AM ET on, after the
8:30 news. It then stays the same all day. The one update is at 9:30, when the high and low move to the real open. Before 8:35 it is a draft.

High and low of the day: the open plus how far past days ran, each divided by the GARCH forecast it had, times today's forecast.
80% = eight days in ten stayed inside. 100% = the furthest any day in the history went, which a new day can still beat. An early close shrinks the
forecast by the square root of the hours that are left out.

Watch levels: traded levels first (overnight, London, Asia, yesterday, midnight, 8:30), then the option levels. Levels within 0.04% are one level. Closer and
stronger ranks higher. My own rules; the side is scored against what the day really did."""
from __future__ import annotations
import json
import math
from datetime import date, datetime, time, timedelta

from ..timeutil import ET
from . import garch, market
from .models import garch_path, quantile

RULE = __doc__
QS = (0.8, 0.9, 0.95, 1.0)
WEIGHT = {"Overnight high": 1.0, "Overnight low": 1.0, "Yesterday's high": 1.0, "Yesterday's low": 1.0, "London high": 0.75, "London low": 0.75, "Asia high": 0.6,
          "Asia low": 0.6, "Midnight open": 0.6, "8:30 open": 0.5, "Yesterday's close": 0.5}


def target_day(now):
    """The session this sheet is for: today until the close, then the next trading day."""
    n = now.astimezone(ET)
    s = market.session(n.date())
    return n.date() if s and n < s[1] else market.next_open(now).date()


# ---- high and low of the day -----------------------------------------------------------------------------------------
def history(db, underlying, day):
    """Past days in units of their own forecast, fitted once a day. None without enough history or when it is over a week old."""
    p = garch.PROXY.get(underlying)
    if not p:
        return None
    iso = day.isoformat()
    rows = [r for r in json.loads(db.get_meta(f"daily:{p}") or "[]") if r[0] < iso]
    if not rows or any(len(r) < 5 for r in rows) or (day - date.fromisoformat(rows[-1][0])).days > 7:
        return None
    got = json.loads(db.get_meta(f"daysheet:{p}") or "{}")
    if got.get("day") == iso and got.get("last") == rows[-1][0]:
        return got
    ret = [math.log(r[2] / r[1]) for r in rows]
    g = garch.fit(ret)
    if not g:
        return None
    x = [[round((h - o) / o / s, 4), round((o - lo) / o / s, 4), round((c - o) / o / s, 4)] for (_, o, c, h, lo), s in zip(rows, garch_path(ret, g))]
    out = {"day": iso, "last": rows[-1][0], "proxy": p, "sigma": g["sigma"], "n": len(x), "days": x}
    db.set_meta(f"daysheet:{p}", json.dumps(out))
    return out


def day_scale(day):
    return math.sqrt(210 / 390) if market.early_close(day) else 1.0


def day_range(h, scale=1.0):
    """[{q, up, down, check}] as shares of the open. check: how often days the numbers had not seen stayed inside."""
    up, dn, s = [d[0] for d in h["days"]], [d[1] for d in h["days"]], h["sigma"] * scale
    cut, out = int(len(up) * 0.7), []
    for q in QS:
        ok = sum(sum(x <= quantile(v[:cut], q) for x in v[cut:]) / len(v[cut:]) for v in (up, dn)) / 2
        out.append({"q": q, "up": quantile(up, q) * s, "down": quantile(dn, q) * s, "check": ok})
    return out


def after_break(h, dist, side, scale=1.0):
    """Of the days that got `dist` (a share of the open) past the open on this side, how many closed beyond it."""
    k = dist / (h["sigma"] * scale)
    got = [d for d in h["days"] if d[0 if side > 0 else 1] >= k]
    return {"n": len(got), "held": sum(side * d[2] >= k for d in got) / len(got)} if k > 0 and len(got) >= 30 else None


# ---- NQ's own traded levels ------------------------------------------------------------------------------------------
def traded_levels(bars, day, now):
    """bars: {minute since 1970: [o, h, l, c]} of NQ, five minutes each. Real traded prices only; a session with no bars is left out."""
    rows = sorted((datetime.fromtimestamp(int(m) * 60, ET), v) for m, v in bars.items())
    at = lambda d, h, m=0: datetime.combine(d, time(h, m), tzinfo=ET)
    prev = day - timedelta(days=1)
    span = lambda a, b: [(*v, t.isoformat()) for t, v in rows if a <= t < min(b, now)]
    out = []

    def hl(name, a, b):
        v = span(a, b)
        if v:
            hi, lo = max(v, key=lambda x: x[1]), min(v, key=lambda x: x[2])
            out.extend([(name + " high", hi[1], hi[4]), (name + " low", lo[2], lo[4])])
    hl("Overnight", at(prev, 18), at(day, 9, 30))
    hl("Asia", at(prev, 20), at(day, 0))
    hl("London", at(day, 2), at(day, 5))
    for name, h, m in (("Midnight open", 0, 0), ("8:30 open", 8, 30)):
        v = span(at(day, h, m), at(day, h, m) + timedelta(minutes=5))
        if v:
            out.append((name, v[0][0], v[0][4]))
    d = prev
    while not market.is_trading_day(d):
        d -= timedelta(days=1)
    v = span(*market.session(d))
    if v:
        hi, lo = max(v, key=lambda x: x[1]), min(v, key=lambda x: x[2])
        out.extend([("Yesterday's high", hi[1], hi[4]), ("Yesterday's low", lo[2], lo[4]), ("Yesterday's close", v[-1][3], market.session(d)[1].isoformat())])
    return out


# ---- the levels to watch ---------------------------------------------------------------------------------------------
def watch(traded, options, spot, sigma, state, each=3):
    """traded: [(name, price, time)], options: [{name, price, strength, call}], all in the prices shown. The best few on each side, nearest first."""
    pool = [{"price": p, "names": [n], "w": WEIGHT.get(n, 0.5), "call": None, "traded": True, "at": at} for n, p, at in traded]
    pool += [{"price": o["price"], "names": [o["name"]], "w": 0.35 + 0.5 * o["strength"], "call": o["call"], "traded": False, "at": o.get("at")} for o in options]
    merged = []
    for x in sorted(pool, key=lambda x: (not x["traded"], -x["w"])):
        twin = next((y for y in merged if abs(y["price"] - x["price"]) <= 0.0004 * spot), None)
        if twin:
            twin["names"] += [n for n in x["names"] if n not in twin["names"]]
            twin["w"] += 0.5 * x["w"]
            twin["call"] = twin["call"] or x["call"]
        else:
            merged.append(dict(x, names=list(x["names"])))
    for x in merged:
        d = abs(x["price"] - spot) / sigma
        x["score"] = x["w"] * math.exp(-d / 0.6) if 0.04 <= d <= 1.3 else 0.0
        x["call"] = {"RESPECT": "HOLD", "DISRESPECT": "BREAK", "CHOP": "CHOP"}.get(x["call"]) or ("HOLD" if state == "long" else "BREAK" if state == "short" else "CHOP")
    out = {}
    for name, side in (("above", 1), ("below", -1)):
        best = sorted((x for x in merged if x["score"] > 0 and side * (x["price"] - spot) > 0), key=lambda x: -x["score"])[:each]
        out[name] = sorted(best, key=lambda x: side * x["price"])
    every = out["above"] + out["below"]
    top = max(every, key=lambda x: x["score"], default=None)
    for x in every:
        x["main"] = x is top
    line = lambda a: max((x for x in a if abs(x["price"] - spot) >= 0.2 * sigma), key=lambda x: x["score"], default=None)
    return out, line(out["above"]), line(out["below"])


# ---- the side --------------------------------------------------------------------------------------------------------
def side_of(flip, spot, options_score, drift, close=None, midnight=None, now=None, sigma=None):
    """flip and spot in index units; close, midnight, now and sigma in the prices shown."""
    v = []
    sgn = lambda x: (x > 0) - (x < 0)
    v.append(("Gamma flip", sgn(spot - flip) if flip else 0, "Price is above the flip" if flip and spot > flip else "Price is below the flip" if flip else "No flip found"))
    v.append(("Options", sgn(options_score), ["Leans down", "Even", "Leans up"][sgn(options_score) + 1]))
    d = -sgn(drift or 0)
    v.append(("Dealers", d, ["Selling into the close", "No reading", "Buying into the close"][d + 1]))
    refs = [r for r in (close, midnight) if r]
    s = {sgn(now - r) if abs(now - r) > 0.05 * sigma else 0 for r in refs} if refs and now and sigma else {0}
    o = s.pop() if len(s) == 1 else 0
    v.append(("Overnight", o, ["Trading lower", "Mixed" if refs else "No NQ data yet", "Trading higher"][o + 1]))
    t = sum(x[1] for x in v)
    return {"side": "BULL" if t > 0 else "BEAR" if t < 0 else "NONE", "score": t, "strength": {4: "Strong", 3: "Good", 2: "Fair", 1: "Weak"}.get(abs(t), "None"),
            "votes": [{"name": n, "vote": x, "why": w} for n, x, w in v]}


def regime(db, underlying, day, gamma, m):
    """Two questions quants ask first: which way is the trend, and how wild is it? Trend: the last close against its 50 and 200-day averages.
    Wildness: the hidden Markov model on the Models tab (m = models.daily()). The 200-day needs 200 sessions."""
    p = garch.PROXY.get(underlying)
    cl = [r[2] for r in json.loads(db.get_meta(f"daily:{p}") or "[]") if r[0] < day.isoformat()] if p else []
    if len(cl) < 200 or not m:
        return None
    a50, a200, last = sum(cl[-50:]) / 50, sum(cl[-200:]) / 200, cl[-1]
    trend = "up" if last > a50 and last > a200 else "down" if last < a50 and last < a200 else "mixed"
    g = m["regime"]
    top = max(range(3), key=lambda i: g["now"][i])
    say = {("up", 0): "Quiet uptrend. Dips tend to get bought.", ("up", 1): "Steady uptrend. Buy pullbacks, normal size.", ("up", 2): "Wild uptrend. Big swings both ways, trade smaller.",
           ("mixed", 0): "Quiet and undecided. Expect ranges and slow breaks.", ("mixed", 1): "No clear trend. Trade level to level.", ("mixed", 2): "Wild with no trend. The hardest one: trade small.",
           ("down", 0): "Slow downtrend. Rallies tend to fade.", ("down", 1): "Steady downtrend. Sell failed rallies.", ("down", 2): "Panic mode. Fast drops and sharp squeezes, trade small."}[(trend, top)]
    return {"trend": trend, "vol": top, "names": g["names"], "odds": g["now"], "stay": g["stay"][top], "index": m["index"], "gamma": gamma, "say": say,
            "gap50": last / a50 - 1, "gap200": last / a200 - 1, "last": m["last"]}


LOCK = time(8, 35)


def lock_at(day):
    return datetime.combine(day, LOCK, tzinfo=ET)


def keep(db, u, day, now, made, ready=False):
    """The plan is a draft until 8:35 AM ET, then the first one made from fresh, complete data (ready) stays for the day. From 9:30 whatever is there
    stays, except a draft from before 8:35 when a ready one can replace it. on_time: made before 10:00, so it can be scored."""
    key, iso, op = f"daycall:{u}", day.isoformat(), datetime.combine(day, time(9, 30), tzinfo=ET)
    all_ = json.loads(db.get_meta(key) or "{}")
    old = all_.get(iso)
    if old and old.get("locked"):
        return old, True
    if old and now >= op and not (ready and datetime.fromisoformat(old["at"]) < lock_at(day)):
        if "plan" in old or "plan" not in made:
            return old, True
        old["plan"] = made["plan"]                              # locked by a version that did not keep the setups
        db.set_meta(key, json.dumps(all_))
        return old, True
    lock = now >= op or (ready and now >= lock_at(day))
    row = {**made, "locked": lock, "at": now.isoformat(), "on_time": now < op + timedelta(minutes=30)}
    all_[iso] = row
    db.set_meta(key, json.dumps({d: all_[d] if d == iso else {k: v for k, v in all_[d].items() if k != "plan"} for d in sorted(all_)[-90:]}))
    return row, lock


def record(db, u, day):
    """How the BULL and BEAR calls did: did the day close on that side of its open?"""
    rows = {r[0]: r for r in json.loads(db.get_meta(f"daily:{garch.PROXY.get(u)}") or "[]")}
    got = [(d, c["side"], (rows[d][2] - rows[d][1]) * (1 if c["side"] == "BULL" else -1) > 0) for d, c in json.loads(db.get_meta(f"daycall:{u}") or "{}").items()
           if d < day.isoformat() and d in rows and c.get("on_time") and c["side"] != "NONE"]
    return {"n": len(got), "right": sum(x[2] for x in got), "last": [{"day": d, "side": s, "right": r} for d, s, r in got[-20:]]}


def status(call, hi, lo, spot):
    """Where price is against the two lines now."""
    b, s = call.get("bull"), call.get("bear")
    if b and spot >= b["price"]:
        return "above"
    if s and spot <= s["price"]:
        return "below"
    if not call.get("on_time"):                         # drawn late: an earlier break of these lines means nothing
        return "between"
    return "back" if (b and hi and hi >= b["price"]) or (s and lo and lo <= s["price"]) else "between"
