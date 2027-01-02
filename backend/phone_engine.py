"""Q DATA's engine inside the iPhone app: the same API the computer app serves, called directly instead of through a web server.

phone/worker.js runs this in the browser's Python (Pyodide). It downloads from Alpaca, passes the JSON in, and sends the page's
/api/... requests here. There are no threads in a browser, so work the server gives to a thread is simply run in place."""
from __future__ import annotations
import json
import os
from datetime import timedelta
from pathlib import Path

LABEL = "Alpaca (free, close to exact)"


class PhoneEngine:
    def __init__(self, folder: str, clock=None, underlyings=("QQQ", "_SPX"), strike_window: float = 0.08):
        os.environ["NQES_DATA_DIR"], os.environ["NQES_STANDALONE"] = folder, "1"
        from .api import create_app
        from .config import Settings
        from .database import Database
        from .providers.alpaca import front_contract
        from .services.events_seed import seed_events
        from .timeutil import to_et, utcnow
        self.clock = clock or utcnow
        today = to_et(self.clock()).date()
        self.s = Settings(provider="alpaca", underlyings=tuple(underlyings), poll_seconds=120, strike_window=strike_window, extras_enabled=False,
                          retention_snapshots=40, db_path=Path(folder) / "phone.db",
                          futures_contracts={r: front_contract(r, today) for r in ("NQ", "ES")})
        self.db = Database(self.s.db_path)
        self._setup()
        seed_events(self.db)
        if self.db.get_meta("nq_source") != "traded":             # earlier versions estimated NQ from the index: none of that is kept
            with self.db.conn() as c:
                c.execute("DELETE FROM prices WHERE symbol='NQ'")
            self.db.set_meta("nq_source", "traded")
        self.app = create_app(self.s, self.db, self.col, self.clock, source_notes=[{"name": "alpaca", "label": LABEL, "enabled": True, "reason": ""}])
        from .globe import Globe
        self.app.state.globe = self.globe = Globe(lambda: self.clock().timestamp(), phone=True)

    def _setup(self):
        """Everything after settings and database; the computer app's Alpaca feed (alpaca_feed.py) starts here too."""
        from .collector import Collector
        from .providers.alpaca import AlpacaProvider
        self.provider = AlpacaProvider(self.s, self.clock)
        self.col = Collector(self.s, self.provider, self.db, self.clock)
        self.col.wide = {}                                       # {symbol: (time, contracts)} for the surface only
        self.px, self.bars_at = {}, None
        self.qmin = {}                                            # QQQ's traded price by minute, to set beside NQ's

    # ---- downloads ----
    def spot_url(self):
        return self.provider.spot_url()

    def set_prices(self, text: str):
        """QQQ's price now. Stored straight away, so an NQ price typed at this moment is paired with it."""
        self.px.update(self.provider.prices(json.loads(text)))
        self._day_bars(json.loads(text))
        if "QQQ" in self.px:
            p, t = self.px["QQQ"]
            self.db.save_price("QQQ", p, "alpaca", t, self.clock())
            if t:
                self.qmin[int(t.timestamp()) // 60] = p

    def _day_bars(self, j):
        """The session's real open, high and low: QQQ's own, and SPY's scaled to SPX."""
        from .timeutil import ET, parse_ts, to_et
        now = to_et(self.clock())
        if now.weekday() > 4 or (now.hour, now.minute) < (9, 30):
            return
        for sym, u in (("QQQ", "QQQ"), ("SPY", "_SPX")):
            b = ((j.get("snapshots") or j).get(sym) or {}).get("dailyBar") or {}
            t, k = parse_ts(b.get("t")), self._scale(u, now.date())
            if t and t.astimezone(ET).date() == now.date() and k and all(b.get(i) for i in "ohl"):
                self.db.set_meta(f"daybar:{u}", json.dumps({"day": now.date().isoformat(), **{i: b[i] * k for i in "ohl"}}))

    def _scale(self, u, day):
        """SPX per SPY, set once a day so the open stays put. 1 for QQQ, None until SPX has been read."""
        if u == "QQQ":
            return 1.0
        old = json.loads(self.db.get_meta("spx_scale") or "{}")
        if old.get("day") == day.isoformat():
            return old["k"]
        snap = self.col.state.get(u, {}).get("snapshot")
        if not snap or not snap.spot or "SPY" not in self.px:
            return None
        k = snap.spot / self.px["SPY"][0]
        self.db.set_meta("spx_scale", json.dumps({"day": day.isoformat(), "k": k}))
        return k

    def bars_url(self) -> str:
        """Every minute of the regular session, so the charts are complete even when the app was closed. The free plan gives them 15 minutes
        late; the app's own live prices cover the rest. The first load takes the last five days, later ones only today."""
        from urllib.parse import urlencode
        from .timeutil import iso
        now = self.clock()
        if self.bars_at and (now - self.bars_at).total_seconds() < 600:
            return ""
        end = now - timedelta(minutes=16)
        first = self.db.get_meta("bars_day") != end.date().isoformat()
        return "https://data.alpaca.markets/v2/stocks/bars?" + urlencode({
            "symbols": "QQQ,SPY", "timeframe": "1Min", "feed": "sip", "limit": 10000,
            "start": iso(end - timedelta(days=5) if first else end.replace(hour=5, minute=0, second=0, microsecond=0)), "end": iso(end)})

    def set_bars(self, texts) -> None:
        from datetime import time
        from .services import models
        from .timeutil import parse_ts, to_et
        now, rows = self.clock(), {}
        for x in texts:
            for s, bars in (json.loads(x).get("bars") or {}).items():
                rows.setdefault(s, []).extend((parse_ts(b["t"]), b) for b in bars)
        done = True
        for sym, u in (("QQQ", "QQQ"), ("SPY", "_SPX")):
            bars = sorted(((t, b) for t, b in rows.get(sym, []) if time(9, 30) <= to_et(t).time() < time(16, 0)), key=lambda x: x[0])
            if bars and sym == "QQQ":
                self.qmin = {**{int(t.timestamp()) // 60: b["c"] for t, b in bars[-390:]}, **{m: p for m, p in self.qmin.items() if m * 60 > bars[-1][0].timestamp()}}
                self._pair()
            if bars:
                models.save_minutes(self.db, sym, [b for _, b in bars])
            k = self._scale(u, to_et(now).date())
            if not bars or not k:
                done = done and not bars
                continue
            blocks, last = {}, {}
            for t, b in bars:
                blocks.setdefault(int(t.timestamp()) // 300, []).append((t, b))
                last[to_et(t).date()] = t + timedelta(minutes=1)
            pts, seen = [], set()
            for block in blocks.values():                         # a price a minute, with each 5 minutes' true high and low among them
                hi, lo = max(block, key=lambda x: x[1]["h"])[0], min(block, key=lambda x: x[1]["l"])[0]
                for t, b in block:
                    if to_et(t).date() not in seen or t == block[0][0]:
                        seen.add(to_et(t).date())
                        pts.append((t, b["o"] * k))
                    for at, p in ((10, b["l"]), (20, b["h"])) if b["c"] >= b["o"] else ((10, b["h"]), (20, b["l"])):
                        if t == (lo if p == b["l"] else hi):
                            pts.append((t + timedelta(seconds=at), p * k))
                    pts.append((t + timedelta(seconds=50), b["c"] * k))
            covered = lambda t: to_et(t).date() in last and time(9, 30) <= to_et(t).time() and t < last[to_et(t).date()]
            self.db.fill_prices(u, sorted(pts), "alpaca bars", now, covered)
        if rows and done:
            self.bars_at = now
            self.db.set_meta("bars_day", (now - timedelta(minutes=16)).date().isoformat())

    def daily_url(self) -> str:
        """Past sessions for GARCH, once a day. Empty when today's are already here."""
        from urllib.parse import urlencode
        from .timeutil import to_et
        today = to_et(self.clock()).date()
        if self.db.get_meta("daily_day") == today.isoformat():
            return ""
        return "https://data.alpaca.markets/v2/stocks/bars?" + urlencode({
            "symbols": "QQQ,SPY", "timeframe": "1Day", "adjustment": "split", "feed": "sip", "limit": 10000,
            "start": (today - timedelta(days=1150)).isoformat(), "end": (today - timedelta(days=1)).isoformat()})

    def half_url(self) -> str:
        """Half-hour bars of the last weeks for the volatility map, asked for together with daily_url()."""
        from urllib.parse import urlencode
        from .timeutil import iso
        end = self.clock() - timedelta(minutes=16)
        return "https://data.alpaca.markets/v2/stocks/bars?" + urlencode({"symbols": "QQQ,SPY", "timeframe": "30Min", "adjustment": "split", "feed": "sip",
                                                                         "limit": 10000, "start": iso(end - timedelta(days=45)), "end": iso(end)})

    def set_half(self, texts) -> None:
        from .services import models
        for x in texts:
            for s, bars in (json.loads(x).get("bars") or {}).items():
                models.save_half(self.db, s, bars)

    def set_daily(self, texts) -> None:
        from .services import garch
        from .timeutil import to_et
        rows = {}
        for x in texts:
            for s, bars in (json.loads(x).get("bars") or {}).items():
                rows.setdefault(s, []).extend((b["t"][:10], b["o"], b["c"], b["h"], b["l"]) for b in bars)
        for s, r in rows.items():
            garch.save_daily(self.db, s, r)
        if rows:
            self.db.set_meta("daily_day", to_et(self.clock()).date().isoformat())

    # ---- NQ without typing it ----
    def set_nq(self, text: str) -> bool:
        """NQ futures as traded, from Yahoo's chart of NQ=F (about ten minutes late, a bar a minute). Nothing is worked out from the index:
        NQ per QQQ point is MEASURED, NQ's traded price against QQQ's in the same minute, median of the last 15 shared minutes."""
        r = json.loads(text)["chart"]["result"][0]
        meta, q = r["meta"], r["indicators"]["quote"][0]
        if not str(meta.get("symbol", "")).startswith("NQ") or not 5000 < float(meta["regularMarketPrice"]) < 200000:
            return False
        bars = {int(t) // 60: [o, h, lo, c] for t, o, h, lo, c in zip(r.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"]) if None not in (o, h, lo, c)}
        if bars:
            self.db.set_meta("nq_bars", json.dumps(bars))
        self.db.set_meta("nq_quote", json.dumps({"price": float(meta["regularMarketPrice"]), "t": int(meta["regularMarketTime"])}))
        return self._pair(bars)

    def set_nq_days(self, text: str) -> None:
        """Five days of NQ in 5-minute bars, nights included: the real overnight, London, Asia and prior-day highs and lows for the Day sheet."""
        r = json.loads(text)["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        if not str(r["meta"].get("symbol", "")).startswith("NQ"):
            return
        bars = {int(t) // 60: [o, h, lo, c] for t, o, h, lo, c in zip(r.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"]) if None not in (o, h, lo, c)}
        if bars:
            self.db.set_meta("nq_5m", json.dumps(bars))

    def set_companies(self, text: str) -> bool:
        from .services import companies
        return companies.save(self.db, text)

    def _pair(self, bars=None) -> bool:
        from statistics import median
        bars = bars if bars is not None else {int(k): v for k, v in json.loads(self.db.get_meta("nq_bars") or "{}").items()}
        both = sorted(set(bars) & set(self.qmin))[-15:]
        if both:
            k = median(bars[m][3] / self.qmin[m] for m in both)
            if 30 < k < 60:
                self.db.set_meta("nq_ratio", json.dumps({"k": k, "minutes": len(both), "t": both[-1] * 60}))
        got = json.loads(self.db.get_meta("nq_ratio") or "null")
        q, qt = self.px.get("QQQ", (None, None))
        if not got or not q or self.clock().timestamp() - got["t"] > 4 * 86400:
            return False
        self.db.save_price("NQ", round(got["k"] * q, 2), "measured", qt, self.clock(), self.s.futures_contracts["NQ"])
        return True

    def live(self) -> str:
        """The strip at the top: NQ's last real quote and when it traded."""
        x = json.loads(self.db.get_meta("nq_quote") or "null")
        return json.dumps({"nq": x["price"], "t": x["t"], "age": round(self.clock().timestamp() - x["t"])} if x else {})

    def due(self) -> str:
        now = self.clock()
        return json.dumps([u for u in self.s.underlyings if self.col.state[u]["next_try"] is None or now >= self.col.state[u]["next_try"]])

    def plan(self, u: str) -> str:
        return json.dumps(self.provider.plan(u, {k: v[0] for k, v in self.px.items()}))

    def ingest(self, u: str, snap_texts, oi_texts) -> bool:
        p, t = self.px.get("QQQ", (None, None)) if u == "QQQ" else (None, None)
        self.provider.ingest(u, [json.loads(x) for x in snap_texts], [json.loads(x) for x in oi_texts], p, t)
        return self._run(u)

    def failed(self, u: str, status: int, message: str) -> bool:
        kind = "auth" if status in (401, 403) else "rate_limit" if status == 429 else "network" if not status else "server"
        self.provider.fail(u, kind, message, status or None)
        return self._run(u)

    def _run(self, u):
        new = self.col.run_once(u)
        self.col.state[u]["next_try"] = self.clock() + timedelta(seconds=self.col._interval(u))
        return new

    def wide_urls(self, u: str) -> str:
        """The rest of the chain, asked for only when the surface or IV by strike is opened, at most every 15 minutes."""
        snap, got = self.col.state.get(u, {}).get("snapshot"), self.col.wide.get(u)
        if not snap or not snap.spot or (got and (self.clock() - got[0]).total_seconds() < 900):
            return "[]"
        return json.dumps(self.provider.wide_plan(u, snap.spot))

    def set_wide(self, u: str, texts) -> None:
        snap = self.col.state[u]["snapshot"]
        cons = self.provider.wide([json.loads(x) for x in texts], snap.spot)
        if cons:
            self.col.wide[u] = (self.clock(), cons)

    # ---- the Globe tab: the worker downloads what is due and hands each answer back ----
    def globe_due(self) -> str:
        return json.dumps(self.globe.due())

    def globe_give(self, name: str, body) -> bool:
        return self.globe.give(name, bytes(body.to_py() if hasattr(body, "to_py") else body))

    def globe_fail(self, name: str, why: str) -> None:
        self.globe.fail(name, why)

    # ---- the page's requests ----
    async def request(self, method: str, url: str, body: str = "") -> tuple:
        path, _, query = url.partition("?")
        raw, sent, out = body.encode(), False, {"status": 500, "headers": [], "body": b""}
        scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"}, "http_version": "1.1", "method": method, "scheme": "https",
                 "path": path, "raw_path": path.encode(), "query_string": query.encode(), "root_path": "", "server": ("phone", 443), "client": ("127.0.0.1", 1),
                 "headers": [(b"host", b"phone"), (b"content-type", b"application/json"), (b"content-length", str(len(raw)).encode())]}

        async def receive():
            nonlocal sent
            if sent:
                return {"type": "http.disconnect"}
            sent = True
            return {"type": "http.request", "body": raw, "more_body": False}

        async def send(m):
            if m["type"] == "http.response.start":
                out["status"], out["headers"] = m["status"], m["headers"]
            elif m["type"] == "http.response.body":
                out["body"] += m.get("body", b"")
        await self.app(scope, receive, send)
        ct = next((v.decode() for k, v in out["headers"] if k == b"content-type"), "application/json")
        return out["status"], ct, out["body"].decode("utf-8", "replace")


def run_in_place():
    """Browser only: replace 'run this in a worker thread' with 'run it now'."""
    import anyio.to_thread

    async def run_sync(func, *args, **_kw):
        return func(*args)
    anyio.to_thread.run_sync = run_sync
