"""Q DATA Pro (1.43.0, merged zones + HOD / LOD + quant targets in 1.44.0): one clean paste-in TradingView indicator with a part for every symbol (NDX, QQQ, SPX).

Each part only draws on its own chart: the text says which chart roots it belongs to (NQ / MNQ when the levels were converted to
NQ points, NDX when they are still index points), and the indicator checks the chart before drawing anything.

Only the layers asked for, each its own switch in the indicator:
  FL  gamma flip                         EM  expected move 1 / 2 / 3 SD (no straddle)
  CW  call wall zone   PW  put wall zone C0 / P0  0DTE call / put wall
  GZ  GEX zones (+ / -)                  GS  the biggest GEX strikes, the only strikes that get a zone (the labeled ones)
  CH  charm            VA  vanna         AS  activity stacks (5+ measures piled up)
  SZ  stack zones (Stack map)            VH  heaviest volume strikes   VR  where the most volume came in lately
  HL  projected HOD / LOD 50/80/95%      PT  playbook targets          MC  Monte Carlo HOD / LOD 50/80/95%   (1.44.0)
The indicator merges every zone that overlaps another (across the NDX and QQQ boxes too) into one zone with one label, and draws
the live high / low of day from the chart itself.

The text (one record per line, fields split by |):
  P|3|<ticker>|<chart roots, comma list>|<units>|<made ET>|<data time ms>
  Z|<layer>|<mid>|<low>|<high>|<start ms>|<read H C B ->|<strength>|<label>|<hover>
  R|<name>|<value>                                                     info box rows
strength: EM = signed SD (+1..+3 / -1..-3), HL / MC = signed percent (+50 HOD .. -95 LOD), PT = +1 long / -1 short / 0 either, GS = signed % of the biggest strike, AS = how many measures, VH / VR = rank,
GZ / CH / VA = +1 or -1 (side), everything else 0.
"""
from __future__ import annotations

import re

VERSION = "1.44.0"
LAYERS = {
    "FL": "Gamma flip", "EM": "Expected move", "CW": "Call wall", "PW": "Put wall", "C0": "0DTE call wall", "P0": "0DTE put wall",
    "GZ": "GEX zones", "GS": "GEX strikes", "CH": "Charm", "VA": "Vanna", "AS": "Activity stack", "SZ": "Stack zones",
    "VH": "Heavy volume", "VR": "Recent volume", "HL": "Projected HOD / LOD", "PT": "Playbook targets", "MC": "Monte Carlo HOD / LOD",
}
TICKERS = {"NDX": "_NDX", "QQQ": "QQQ", "SPX": "_SPX"}
INDEX_ROOT = {"NDX": "NDX", "QQQ": "QQQ", "SPX": "SPX"}
MICRO = {"NQ": "MNQ", "ES": "MES", "RTY": "M2K", "YM": "MYM"}
MAX_CHARS = 36000
TIP_CHARS = 140
STACK_MIN = 5            # activity stacks: only 5+ measures piled up
GEX_STRIKES = 30         # biggest GEX strikes sent (the indicator labels and zones its own top N of these)
HEAVY_N = 6              # heaviest volume strikes
RECENT_N = 8             # strikes where the most volume came in lately
STRIKE_FRAC = 0.35       # 1.44.0: a strike's zone is 60% of the strike spacing, so next-door strikes leave a gap (no wall of color)

MAX_ZONE = 0.0005


def f(text, n=None) -> str:
    t = re.sub(r"\s+", " ", str(text if text is not None else "").replace("|", "/")).strip()
    t = "".join(ch if ord(ch) < 128 else " " for ch in t)
    return t[:n] if n else t


def chart_roots(ticker: str, root: str | None, mapped: bool) -> str:
    """Which charts a part may draw on. Converted to futures points: that future and its micro. Else the index itself."""
    if mapped and root:
        return ",".join([root] + ([MICRO[root]] if root in MICRO else []))
    return INDEX_ROOT.get(ticker, ticker)


def build_text(ticker: str, roots: str, units: str, made: str, data_ms: int, zones: list, rows: list) -> dict:
    """zones: [{layer, mid, low, high, start, read, strength, label, tip}] in chart prices. Returns {text, levels, chars, cut, counts}."""
    good = [z for z in zones if z.get("layer") in LAYERS and z.get("mid") and z["mid"] > 0]
    for z in good:
        lo, hi = z.get("low"), z.get("high")
        if lo is None or hi is None or hi <= lo:
            z["low"] = z["high"] = 0.0
    good.sort(key=lambda z: -z["mid"])

    def render(zs, tips=True):
        o = [f"P|3|{f(ticker, 10)}|{f(roots, 30)}|{f(units, 90)}|{f(made, 30)}|{int(data_ms)}"]
        o += [f"Z|{z['layer']}|{z['mid']:.2f}|{z['low']:.2f}|{z['high']:.2f}|{int(z.get('start') or data_ms)}|{z.get('read') or '-'}|"
              f"{float(z.get('strength') or 0):.1f}|{f(z.get('label'), 34)}|" + (f(z.get('tip'), TIP_CHARS) if tips else "") for z in zs]
        o += [f"R|{f(k, 24)}|{f(v, 60)}" for k, v in rows if v not in (None, "")]
        return "\n".join(o) + "\n"

    text, cut = render(good), 0
    if len(text) > MAX_CHARS:
        text = render(good, False)
    while len(text) > MAX_CHARS and good:                     # far from the biggest: drop the smallest GEX strikes first, then the farthest
        drop = max(1, len(good) // 10)
        good = sorted(good, key=lambda z: (z["layer"] != "GS", abs(z.get("strength") or 0)))[drop:]
        good.sort(key=lambda z: -z["mid"])
        cut += drop
        text = render(good, False)
    counts = {}
    for z in good:
        counts[z["layer"]] = counts.get(z["layer"], 0) + 1
    return {"text": text, "levels": len(good), "chars": len(text), "cut": cut, "counts": counts}


def recent_volume(now_contracts, old_contracts) -> dict:
    """Volume per strike that came in between an older snapshot of the same day and now (contracts matched by ticker)."""
    old = {c.ticker: (c.volume or 0.0) for c in old_contracts or []}
    out = {}
    for c in now_contracts or []:
        add = (c.volume or 0.0) - old.get(c.ticker, 0.0)
        if add > 0:
            out[c.strike] = out.get(c.strike, 0.0) + add
    return out


def recent_by_trade_time(contracts, since) -> dict:
    """Fallback with no older snapshot: today's volume of contracts that last traded since `since`."""
    out = {}
    for c in contracts or []:
        t = getattr(c, "trade_ts", None)
        if t is not None and since is not None and t >= since and c.volume:
            out[c.strike] = out.get(c.strike, 0.0) + c.volume
    return out


def volume_by_strike(contracts) -> dict:
    out = {}
    for c in contracts or []:
        if c.volume:
            out[c.strike] = out.get(c.strike, 0.0) + c.volume
    return out


def short_count(v: float) -> str:
    a = abs(v)
    return f"{a / 1e6:.1f}M" if a >= 1e6 else f"{a / 1e3:.1f}K" if a >= 1e3 else f"{a:.0f}"


def slim(zones: list, spot: float) -> None:
    """No zone taller than 0.05% of price (about 14 NQ points), kept around its own level and inside its original band."""
    top = spot * MAX_ZONE
    for z in zones:
        lo, hi, m = z.get("low"), z.get("high"), z["mid"]
        if lo is None or hi is None or hi - lo <= top:
            continue
        a = min(max(m - top / 2, lo), hi - top)
        z["low"], z["high"] = a, a + top


def strike_band(k: float, ks: list, frac: float = 1.0) -> tuple:
    """Half a strike step each side of a strike, times frac (1.44.0: strikes use 0.6 so next-door strikes no longer touch)."""
    i = min(range(len(ks)), key=lambda j: abs(ks[j] - k)) if ks else None
    if i is None or len(ks) < 2:
        return k, k
    dn = (ks[i] - ks[i - 1]) / 2 if i > 0 else (ks[1] - ks[0]) / 2
    up = (ks[i + 1] - ks[i]) / 2 if i < len(ks) - 1 else dn
    return k - dn * frac, k + up * frac
