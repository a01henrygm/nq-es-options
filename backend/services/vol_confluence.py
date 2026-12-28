"""Vol surface confluence (1.52.0): which of today's levels does the volatility surface agree with?

From the surface come four kinds of price, each found without looking at the levels:
  spike   a strike whose implied volatility stands above its neighbours (somebody pays up for that price)      iv_walls.iv_spikes
  vega    the strikes holding the most vega                                                                   iv_walls.vega_walls
  skew    the bottom of the smile                                                                             iv_walls.skew_flips
  edge    1 and 2 SD of the nearest expiry, priced with the IV AT that strike, so the skew makes the two sides differ
They are set beside the Stack map's areas (three or more different kinds of level in one place). An area with one kind of surface price
within the tolerance is Confirmed, with two or more kinds Strong. Nothing counts twice: a vega wall is left out where the
area is already built on open interest, and a vol edge where it is already built on the expected move. My own rule, not backtested: more reasons to react, not a promise."""
from __future__ import annotations
import math

from . import analytics as an
from . import iv_walls as iw

RULE = __doc__.split("\n\n", 1)[1].strip()
NAME = {"spike": "IV spike", "vega": "Vega wall", "skew": "Skew flip", "edge": "Vol edge"}


def _at(ks, vs, k):
    return an._interp(min(max(k, ks[0]), ks[-1]), ks, vs)


def edges(sm, spot):
    """{+-1, +-2: price} where |ln(K/S)| = n x IV(K) x sqrt(T) on this smile. An edge outside the quoted strikes is left out."""
    ks, vs, rt, out = sm["ks"], sm["vs"], math.sqrt(sm["dte"] / 365.25), {}
    for n in (1, 2):
        for s in (1, -1):
            k = spot
            for _ in range(40):
                k = 0.5 * k + 0.5 * spot * math.exp(s * n * _at(ks, vs, k) * rt)
            if ks[0] <= k <= ks[-1]:
                out[s * n] = k
    return out


def signals(contracts, spot, now):
    """(every surface price: {price, kind, label, detail}, the smoothed smiles they were read from)."""
    sms = iw._smiles(contracts, spot, now, smooth=True)
    out = []
    for x in iw.iv_spikes(contracts, spot, now):
        out.append({"price": x["strike"], "kind": "spike", "label": f"IV spike {x['expiry'][5:]}", "detail": f"IV {x['iv'] * 100:.1f}%, {x['bump'] * 100:.1f} points above the strikes beside it"})
    for z in iw.vega_walls(contracts, spot, now)[0]:
        out.append({"price": z.get("center", z.get("peak")), "kind": "vega", "label": f"{z['side'].capitalize()} vega wall", "detail": "among the strikes with the most vega: hedging reacts most here when IV moves"})
    for x in iw.skew_flips(contracts, spot, now):
        out.append({"price": x["strike"], "kind": "skew", "label": f"Skew flip {x['expiry'][5:]}", "detail": f"the bottom of the smile, IV {x['iv'] * 100:.1f}%"})
    if sms:
        for n, k in edges(sms[0], spot).items():
            out.append({"price": k, "kind": "edge", "label": f"Vol edge {n:+d} SD", "detail": f"{abs(n)} SD to {sms[0]['expiry'][5:]} with the IV at that strike"})
    return [x for x in out if x["price"]], sms


def day_read(sms, spot):
    """What the surface's shape says about the day, in words. Descriptions of prices paid, not a direction call."""
    if not sms:
        return None
    a = sms[0]
    iv = lambda s, k: _at(s["ks"], s["vs"], k)
    e, atm = edges(a, spot), iv(a, spot)
    out = {"expiry": a["expiry"], "atm": atm, "edges": {str(k): v for k, v in e.items()}, "term": None, "skew": None}
    later = next((s for s in sms[1:] if s["dte"] >= a["dte"] + 4), None)
    if later:
        b = iv(later, spot)
        r = atm / b
        out["term"] = {"near": atm, "later": b, "later_expiry": later["expiry"], "state": "stressed" if r > 1.05 else "calm" if r < 0.95 else "flat",
                       "text": "Near IV is above later IV: a bigger, faster day is being priced, so breaks deserve more respect." if r > 1.05 else
                               "Near IV is below later IV: a quieter day is being priced, so levels are more likely to matter." if r < 0.95 else
                               "Near and later IV are about the same: no special day is priced."}
    if 1 in e and -1 in e:
        d = iv(a, e[-1]) - iv(a, e[1])
        out["skew"] = {"gap": d, "down": spot - e[-1], "up": e[1] - spot, "state": "puts" if d > 0.01 else "calls" if d < -0.01 else "even",
                       "text": "Downside costs more than upside: the lower edge is farther away." if d > 0.01 else
                               "Upside costs more than downside: the upper edge is farther away." if d < -0.01 else "Both sides cost about the same."}
    return out


def confluence(stacks, sigs, tol):
    """The stacked areas with the surface prices that agree, strongest first, and the surface prices no area matched."""
    out, used = [], set()
    for st in stacks:
        near = [x for x in sigs if st["low"] - tol <= x["price"] <= st["high"] + tol]
        kinds = {x["kind"] for x in near}
        same = {k for k, f in (("vega", "oi"), ("edge", "move")) if f in st["families"]}      # the same evidence under another name
        kinds -= same
        near = [x for x in near if x["kind"] in kinds]
        used |= {id(x) for x in near}
        out.append({**{k: st.get(k) for k in ("center", "low", "high", "score", "tier", "side", "points", "chance", "call", "why", "families", "family_names", "futures", "futures_low", "futures_high")},
                    "surface": sorted(near, key=lambda x: x["kind"]), "kinds": sorted(kinds), "grade": "Strong" if len(kinds) > 1 else "Confirmed" if kinds else "Levels only"})
    out.sort(key=lambda x: (-len(x["kinds"]), -(x["score"] or 0)))
    return out, [x for x in sigs if id(x) not in used]
