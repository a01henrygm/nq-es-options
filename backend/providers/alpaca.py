"""Alpaca options provider for the iPhone app (free Basic plan: an email-only paper account and its API keys).

The app on the phone downloads the pages itself (browser fetch, keys never leave the phone except to Alpaca) and hands the JSON to
this module, so nothing here touches the network:
  data.alpaca.markets   /v1beta1/options/snapshots/{root}   quotes, trades, IV, greeks, day volume (feed=indicative)
  data.alpaca.markets   /v2/stocks/snapshots                QQQ price (feed=iex); SPY is used only to guess the SPX strike range
  paper-api.alpaca.markets /v2/options/contracts            open interest (previous session)

THE FREE FEED IS NOT EXACT. Indicative quotes are modified versions of the real ones and trades are 15 minutes late, so levels come
out close to, not identical with, Cboe's. Alpaca has no NDX options. SPX has no index price in the free plan: it is worked out from
the options themselves (put-call parity). Implied volatility is Alpaca's when given, otherwise solved from the quote mid. Gamma is
left empty, as for Cboe, so analytics computes it one way for every source.
"""
from __future__ import annotations
import math
import re
from datetime import date, timedelta
from urllib.parse import urlencode

from ..models import ChainSnapshot, OptionContract, drop_expired
from ..services.analytics import bs_delta, year_fraction
from ..timeutil import parse_ts, to_et, utcnow
from .base import OptionsProvider, ProviderError
from .cboe import parity_spot
from .massive import _num, content_hash

DATA, TRADE = "https://data.alpaca.markets", "https://paper-api.alpaca.markets"
ROOTS = {"_SPX": ("SPX", "SPXW"), "QQQ": ("QQQ",)}
OCC = re.compile(r"^([A-Z]+)(\d{6})([CP])(\d{8})$")


def _n(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def solve_iv(price, fwd, k, t, right):
    """Black-76 implied volatility (no discounting) by bisection. None when the price holds no time value."""
    if not price or min(fwd, k, t) <= 0:
        return None
    intrinsic = max(0.0, fwd - k if right == "C" else k - fwd)
    if price <= intrinsic + 1e-4 or price >= (fwd if right == "C" else k):
        return None
    lo, hi, rt, x = 0.005, 5.0, math.sqrt(t), math.log(fwd / k)
    for _ in range(40):
        v = (lo + hi) / 2
        d1 = x / (v * rt) + 0.5 * v * rt
        c = fwd * _n(d1) - k * _n(d1 - v * rt)
        if (c if right == "C" else c - fwd + k) > price:
            hi = v
        else:
            lo = v
    v = (lo + hi) / 2
    return v if 0.006 < v < 4.9 else None


def forwards(contracts):
    """Forward price per expiry from put-call parity at the strikes where call and put cost about the same."""
    by, out = {}, {}
    for c in contracts:
        if c.mid:
            by.setdefault(c.expiry, {}).setdefault(c.strike, {})[c.right] = c.mid
    for e, rows in by.items():
        p = sorted((abs(v["C"] - v["P"]), k + v["C"] - v["P"]) for k, v in rows.items() if len(v) == 2)[:3]
        if p:
            out[e] = sorted(x[1] for x in p)[len(p) // 2]
    return out


def front_contract(root: str, today: date) -> str:
    """The quarterly futures contract that is trading now, rolling 8 days before expiry."""
    from ..services.mapping import _third_friday
    for y in (today.year, today.year + 1):
        for code, m in (("H", 3), ("M", 6), ("U", 9), ("Z", 12)):
            if (_third_friday(y, m) - today).days > 8:
                return f"{root}{code}{y % 100}"


class AlpacaProvider(OptionsProvider):
    name = "alpaca"

    def __init__(self, settings, clock=utcnow):
        self.s, self.clock = settings, clock
        self.oi, self.oi_at, self.pending = {}, {}, {}

    # ---- what the phone must download ----
    def spot_url(self):
        return f"{DATA}/v2/stocks/snapshots?" + urlencode({"symbols": "QQQ,SPY", "feed": "iex"})

    def plan(self, u, prices):
        """[(kind, url)] for one refresh. Each url is paged by the phone with page_token until next_page_token is empty."""
        today, near = to_et(self.clock()).date(), None
        if u == "QQQ":
            near = prices.get("QQQ")
        elif u == "_SPX" and prices.get("SPY"):
            near = prices["SPY"] * 10
        q = {"expiration_date_gte": today.isoformat(), "expiration_date_lte": (today + timedelta(days=self.s.max_dte)).isoformat()}
        if near:
            w = self.s.strike_window + (0.01 if u == "_SPX" else 0)            # SPY x 10 is only roughly SPX
            q.update(strike_price_gte=round(near * (1 - w), 2), strike_price_lte=round(near * (1 + w), 2))
        out = [("snap", f"{DATA}/v1beta1/options/snapshots/{r}?" + urlencode({"feed": "indicative", "limit": 1000, **q})) for r in ROOTS[u]]
        at = self.oi_at.get(u)
        if at is None or (self.clock() - at) > timedelta(hours=1) or to_et(at).date() != today:
            out.append(("oi", f"{TRADE}/v2/options/contracts?" + urlencode({"underlying_symbols": u.lstrip("_"), "status": "active", "limit": 10000, **q})))
        return out

    def wide_plan(self, u, price):
        """The rest of the chain for the volatility surface and IV by strike: the far strikes of the next month and every later expiry out
        to a year. Only out-of-the-money contracts, the ones the surface uses. Kept apart from the levels, which stay on the next month."""
        today, w = to_et(self.clock()).date(), self.s.strike_window
        near, far = today + timedelta(days=self.s.max_dte), today + timedelta(days=370)
        out = []
        for r in ROOTS[u]:
            for kind, a, b, d0, d1 in (("put", 0.70, 1 - w, today, near), ("call", 1 + w, 1.25, today, near), ("put", 0.70, 1.0, near + timedelta(days=1), far),
                                       ("call", 1.0, 1.25, near + timedelta(days=1), far)):
                out.append(f"{DATA}/v1beta1/options/snapshots/{r}?" + urlencode({"feed": "indicative", "limit": 1000, "type": kind, "strike_price_gte": round(price * a, 2),
                                                                               "strike_price_lte": round(price * b, 2), "expiration_date_gte": d0.isoformat(), "expiration_date_lte": d1.isoformat()}))
        return out

    def wide(self, pages, price):
        raw = {}
        for p in pages:
            raw.update(p.get("snapshots") or {})
        cons = drop_expired([c for s, x in raw.items() if (c := self._contract(s, x, {}, False))], self.clock())
        self._fill(cons, price, self.clock())
        return cons

    @staticmethod
    def prices(j):
        """{symbol: (price, time)} from the stock snapshots."""
        out = {}
        for s, x in (j.get("snapshots") or j or {}).items():
            t = (x or {}).get("latestTrade") or {}
            if _num(t.get("p")):
                out[s] = (float(t["p"]), parse_ts(t.get("t")))
        return out

    # ---- what came back ----
    def fail(self, u, kind, message, status=None):
        self.pending[u] = ProviderError(kind, message, status)

    @staticmethod
    def _contract(sym, x, oi, traded_today):
        m = OCC.match(sym)
        if not m:
            return None
        _root, ymd, right, k = m.groups()
        q, t, g = x.get("latestQuote") or {}, x.get("latestTrade") or {}, x.get("greeks") or {}
        iv = _num(x.get("impliedVolatility"))
        return OptionContract(
            ticker=sym, right=right, strike=int(k) / 1000, expiry=date(2000 + int(ymd[:2]), int(ymd[2:4]), int(ymd[4:])),
            bid=_num(q.get("bp")), ask=_num(q.get("ap")), last=_num(t.get("p")),
            volume=(_num((x.get("dailyBar") or {}).get("v")) or 0.0) if traded_today else 0.0,
            oi=oi.get(sym), iv=iv if iv and iv > 0 else None, delta=_num(g.get("delta")), theta=_num(g.get("theta")), vega=_num(g.get("vega")),
            quote_ts=parse_ts(q.get("t")), trade_ts=parse_ts(t.get("t")))

    @staticmethod
    def _fill(cons, price, now):
        fwd = forwards(cons)
        for c in cons:
            T = year_fraction(c.expiry, now)
            if c.iv is None and c.mid:
                c.iv = solve_iv(c.mid, fwd.get(c.expiry, price), c.strike, T, c.right)
            if c.delta is None and c.iv:
                c.delta = bs_delta(price, c.strike, T, c.iv, c.right)

    def ingest(self, u, snap_pages, oi_pages, price=None, price_ts=None):
        now = self.clock()
        oi = {c["symbol"]: float(c["open_interest"]) for p in oi_pages for c in (p.get("option_contracts") or p.get("contracts") or [])
              if c.get("symbol") and c.get("open_interest") not in (None, "")}
        if oi:
            self.oi[u], self.oi_at[u] = oi, now
        oi, raw = self.oi.get(u, {}), {}
        for p in snap_pages:
            raw.update(p.get("snapshots") or {})
        # the day bar keeps the last day the contract traded: only bars of the chain's newest day are today's volume
        days = {s: str((x.get("dailyBar") or {}).get("t") or "")[:10] for s, x in raw.items()}
        newest = max(days.values(), default="")
        cons = [c for s, x in raw.items() if (c := self._contract(s, x, oi, bool(newest) and days[s] == newest))]
        cons = drop_expired(cons, now)
        if not cons:
            self.fail(u, "schema", f"Alpaca sent no {u.lstrip('_')} options.")
            return
        note = None
        if not price:
            price, note = parity_spot(cons), "Alpaca's free plan has no index price, so it was worked out from option prices (put-call parity)"
        if not price:
            self.fail(u, "schema", f"No usable {u.lstrip('_')} price in Alpaca's data.")
            return
        cons = [c for c in cons if abs(c.strike / price - 1) <= self.s.strike_window]
        self._fill(cons, price, now)
        s = ChainSnapshot(self.name, u, now, price, price_ts, cons, content_hash(cons))
        s.spot_note = note
        self.pending[u] = s

    def fetch_chain(self, underlying, *, max_dte, strike_window):
        x = self.pending.pop(underlying, None)
        if isinstance(x, ProviderError):
            raise x
        if x is None:
            raise ProviderError("network", "Nothing has been downloaded yet.")
        return x
