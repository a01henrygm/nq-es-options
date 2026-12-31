"""Level drift (1.53.0): every kind of level as its own moving line through the day, next to price.

Two sources, both already stored with every new snapshot:
  - strike profiles (GEX, dealer delta, charm, vanna, volume, open interest). Each snapshot's zones are built with the app's own zone rule, and the
    line is the SIZE-WEIGHTED CENTER of the zone. The biggest strike alone only jumps strike to strike; the center moves as size builds or fades.
  - single levels (flips, walls, expected move, stacks, HOD / LOD and so on): their value at each snapshot.
Zones of neighbouring snapshots are joined into one line when they are close; a zone that shows up somewhere else starts a new line.

Pure functions, no web or database code.
"""
from __future__ import annotations
from bisect import bisect_left, bisect_right
from datetime import datetime
from statistics import median

from . import flows as fl
from .intraday import IMAP_MEASURES, IMAP_WINDOW

TOP = 2                # zones per side in each snapshot
JOIN = 0.0025          # a zone within 0.25% of where the line was (about 70 NQ points) is the same line
GAP = 3                # a line may miss this many snapshots in a row and still go on
MIN_POINTS = 3         # shorter lines are flicker, unless they are still showing
EDGE = 0.92            # zones near the edge of the stored strikes are left out: that edge moves with price, so they would only seem to move

# family: (name, positive side, its color, negative side, its color)
PROFILES = {"gex": ("GEX", "GEX +", "#4da3ff", "GEX -", "#b06bff"), "dex": ("DEX", "DEX +", "#00c2d6", "DEX -", "#ff7ab8"),
            "charm": ("Charm", "Charm sell", "#ff5a5f", "Charm buy", "#2ee6a6"),
            "vanna": ("Vanna", "Vanna +", "#ffd84d", "Vanna -", "#ff9f1c"),
            "volume": ("Volume", "Volume", "#9be564", "", ""), "oi": ("Open interest", "Open interest", "#c9a27a", "", "")}
# stored metric -> (family, name, color); with "0DTE only" the second table is used
SINGLES = {"gamma_flip": ("flip", "Gamma flip", "#ffa028"), "call_wall": ("walls", "Call wall", "#00d26a"), "put_wall": ("walls", "Put wall", "#ff4d4d"),
           "gex0_flip": ("flip", "0DTE flip", "#ffcf70"), "gex0_call_wall": ("walls", "0DTE call wall", "#7dffb8"), "gex0_put_wall": ("walls", "0DTE put wall", "#ff9b9b"),
           "em_high": ("em", "Expected move high", "#8fb4ff"), "em_low": ("em", "Expected move low", "#8fb4ff")}
# section of the tracked levels (tv_levels.LV_SECTIONS) -> (family, color)
SECTIONS = {2: ("em", "#8fb4ff"), 5: ("new", "#b5e48c"), 6: ("hodlod", "#e0e0e0"), 7: ("stack", "#ff6ad5"), 8: ("plan", "#a0c4ff"), 9: ("vix", "#d0a5ff"),
            10: ("quant", "#66e0c8"), 12: ("iv", "#a3e635")}
FAMILIES = [("gex", "GEX"), ("walls", "Walls"), ("flip", "Gamma flip"), ("charm", "Charm"), ("vanna", "Vanna"), ("dex", "DEX"), ("volume", "Volume"),
            ("oi", "Open interest"), ("em", "Expected move"), ("iv", "IV walls"), ("new", "New positions"), ("stack", "Stack zones"), ("hodlod", "HOD / LOD"),
            ("quant", "Quant targets"), ("vix", "VIX day"), ("plan", "Game plan")]


def profile_rows(measure, detail, zero=False):
    """[{strike, v}] of one measure from a stored profile. GEX profiles hold strike, net, call, put; the others are strike_measures rows."""
    col = 1 if measure == "gex" else 1 + IMAP_MEASURES.index(measure) + (5 if zero else 0)
    return [{"strike": r[0], "v": r[col]} for r in detail or [] if len(r) > col and r[col]]


def centers(rows, spot, top=TOP):
    """[(side, center, biggest strike, size, height)] of one snapshot's zones."""
    if not rows or not spot:
        return []
    out = []
    for z in fl.signed_zones(rows, "v", spot, top):
        mine = [m for m in z["members"] if m["side"] == z["side"]]
        w = sum(m["gex"] for m in mine)
        c = sum(m["strike"] * m["gex"] for m in mine) / w
        if abs(c / spot - 1) <= IMAP_WINDOW * EDGE:
            out.append((z["side"], c, z["center"], z["magnitude"], z["high"] - z["low"]))
    return out


def join(frames):
    """frames: [(t, [(side, center, strike, size)])], oldest first -> lines [{side, pts: [(t, center, strike, height)], active}]."""
    lines, last = [], len(frames) - 1
    for i, (t, zs) in enumerate(frames):
        live = [x for x in lines if i - x["i"] <= GAP]
        pairs = sorted((abs(x["pts"][-1][1] - z[1]), a, b) for a, x in enumerate(live) for b, z in enumerate(zs)
                       if x["side"] == z[0] and abs(x["pts"][-1][1] - z[1]) <= JOIN * z[1])
        ua, ub = set(), set()
        for _d, a, b in pairs:
            if a in ua or b in ub:
                continue
            ua.add(a); ub.add(b)
            live[a]["pts"].append((t, zs[b][1], zs[b][2], *zs[b][4:]))
            live[a]["i"] = i
        lines += [{"side": z[0], "pts": [(t, z[1], z[2], *z[4:])], "i": i} for b, z in enumerate(zs) if b not in ub]
    return [{"side": x["side"], "pts": x["pts"], "active": x["i"] == last} for x in lines if len(x["pts"]) >= MIN_POINTS or x["i"] == last]


def chain_runs(runs, paths):
    """Tracked runs ({id, kind, label, value, prev, first_ts, last_ts, end_ts, active, live}) and their stored values ({run id: [(t, value)]})
    -> lines. A run that began where another ended, close by, carries that line on. A level that follows price or the clock and has no stored
    values is left out: only its last value is known, and a flat line would not be what it did."""
    lines, open_ = [], {}
    for r in sorted(runs, key=lambda r: (r["first_ts"], r["id"])):
        p = sorted(paths.get(r["id"]) or [])
        if not p:
            if r["live"]:
                continue
            p = [(r["first_ts"], r["value"])]
        until = r["last_ts"]
        if until and until > p[-1][0]:
            p.append((until, p[-1][1]))
        key = (r["kind"], r["prev"], r["first_ts"])
        x = open_.pop(key, None) if r["prev"] is not None and abs(r["prev"] - r["value"]) <= JOIN * r["value"] else None
        if x:
            x["pts"] += p
            x.update(label=r["label"], active=bool(r["active"]))
        else:
            x = {"kind": r["kind"], "label": r["label"], "sec": r["sec"], "pts": p, "active": bool(r["active"])}
            lines.append(x)
        if r["end_ts"]:
            open_[(r["kind"], r["value"], r["end_ts"])] = x
    return lines


MIN_H, MAX_H = 0.0006, 0.0018          # a zone is 0.06% to 0.18% of price tall (about 16 to 50 NQ points), whatever its strikes span
SMOOTH, EVERY = 450, 300               # the band is the middle reading of the 7.5 minutes on each side, one point every 5 minutes


def band(t, v, heights=None):
    """A line as a flowing zone (1.54.0): {t, lo, hi}. The middle reading takes out one-reading spikes, so the band moves when the level really moves.
    The first and last points are the readings themselves, so the band ends where the level is now. A single price has no strikes of its own: it gets the smallest height."""
    s = [datetime.fromisoformat(x).timestamp() for x in t]
    h = [min(MAX_H * p, max(MIN_H * p, (heights[i] if heights else 0) or 0)) for i, p in enumerate(v)]
    out, last = {"t": [], "lo": [], "hi": []}, None
    for i in range(len(t)):
        end = i in (0, len(t) - 1)
        if not end and s[i] - last < EVERY:
            continue
        a, b = bisect_left(s, s[i] - SMOOTH), bisect_right(s, s[i] + SMOOTH)
        c, k = (v[i] if end else median(v[a:b])), median(h[a:b])
        last = s[i]
        out["t"].append(t[i]); out["lo"].append(round(c - k / 2, 2)); out["hi"].append(round(c + k / 2, 2))
    return out


SHIFT, HOLD = 0.0005, 600              # a box moves once the level has been 0.05% of price (about 14 NQ points) away for 10 minutes


def boxes(t, v, heights=None):
    """A line as boxes (1.55.0): [{a, b, lo, hi, moved}]. A box stays put until the level has really shifted, then a new one starts at the time the
    shift began; moved = points from the box before (None for the first). A shift newer than 10 minutes is not a new box yet."""
    s = [datetime.fromisoformat(x).timestamp() for x in t]
    groups, ref, away = [[0]], v[0], []
    for i in range(1, len(v)):
        off = v[i] - ref
        if abs(off) < SHIFT * ref:
            groups[-1] += away + [i]                       # it came back: the readings in between were noise
            away = []
            continue
        if away and (v[away[-1]] - ref) * off < 0:         # jumped to the other side: start counting again
            groups[-1] += away
            away = []
        away.append(i)
        if s[i] - s[away[0]] >= HOLD:
            ref = median(v[j] for j in away[len(away) // 2:])
            groups.append(away)
            away = []
    groups[-1] += away
    out = []
    for n, g in enumerate(groups):
        near = g[len(g) // 2:] if n and len(g) < 4 else g
        c = median(v[j] for j in near)
        k = median(min(MAX_H * v[j], max(MIN_H * v[j], (heights[j] if heights else 0) or 0)) for j in g)
        end = t[groups[n + 1][0]] if n + 1 < len(groups) else t[-1]
        if out and abs(c - (out[-1]["lo"] + out[-1]["hi"]) / 2) < SHIFT * c:       # slow drift that adds up to less than a shift: same box
            out[-1]["b"] = end
            continue
        out.append({"a": t[g[0]], "b": end, "lo": round(c - k / 2, 2), "hi": round(c + k / 2, 2), "moved": None if not n else round(c - (out[-1]["lo"] + out[-1]["hi"]) / 2, 2)})
    return out


def _asof(ts, vs, t):
    i = bisect_right(ts, t)
    return vs[i - 1] if i else None


def finish(line, price, hour_ago):
    """Adds what the table shows: moved since the start and in the last hour, points from price, and whether that distance is closing.
    line: {t, v, active}. price: ([t], [price]). hour_ago: ISO time."""
    t, v = line["t"], line["v"]
    out = {**line, "now": v[-1], "moved": v[-1] - v[0], "moved_1h": None, "gap": None, "gap_change": None}
    was = _asof(t, v, hour_ago)
    if was is not None:
        out["moved_1h"] = v[-1] - was
    if price[0]:
        out["gap"] = v[-1] - price[1][-1]
        p0 = _asof(price[0], price[1], hour_ago)
        if was is not None and p0 is not None:
            out["gap_change"] = abs(out["gap"]) - abs(was - p0)
    return out
