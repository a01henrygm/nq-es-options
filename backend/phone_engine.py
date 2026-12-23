"""Q DATA's engine inside the iPhone app: the same API the computer app serves, called directly instead of through a web server.

phone/worker.js runs this in the browser's Python (Pyodide). It downloads from Alpaca, passes the JSON in, and sends the page's
/api/... requests here. There are no threads in a browser, so work the server gives to a thread is simply run in place."""
from __future__ import annotations
import json
import os
from datetime import timedelta
from pathlib import Path

NQ_CARRY = 0.0415
LABEL = "Alpaca (free, close to exact)"


class PhoneEngine:
    def __init__(self, folder: str, clock=None, underlyings=("QQQ", "_SPX"), strike_window: float = 0.08):
        os.environ["NQES_DATA_DIR"], os.environ["NQES_STANDALONE"] = folder, "1"
        from .api import create_app
        from .collector import Collector
        from .config import Settings
        from .database import Database
        from .providers.alpaca import AlpacaProvider, front_contract
        from .services.events_seed import seed_events
        from .timeutil import to_et, utcnow
        self.clock = clock or utcnow
        today = to_et(self.clock()).date()
        self.s = Settings(provider="alpaca", underlyings=tuple(underlyings), poll_seconds=120, strike_window=strike_window, extras_enabled=False,
                          retention_snapshots=40, db_path=Path(folder) / "phone.db",
                          futures_contracts={r: front_contract(r, today) for r in ("NQ", "ES")})
        self.db = Database(self.s.db_path)
        self.provider = AlpacaProvider(self.s, self.clock)
        self.col = Collector(self.s, self.provider, self.db, self.clock)
        seed_events(self.db)
        self.px, self.ndx = {}, None
        self.app = create_app(self.s, self.db, self.col, self.clock, source_notes=[{"name": "alpaca", "label": LABEL, "enabled": True, "reason": ""}])

    # ---- downloads ----
    def spot_url(self):
        return self.provider.spot_url()

    def set_prices(self, text: str):
        """QQQ's price now. Stored straight away, so an NQ price typed at this moment is paired with it."""
        self.px.update(self.provider.prices(json.loads(text)))
        if "QQQ" in self.px:
            p, t = self.px["QQQ"]
            self.db.save_price("QQQ", p, "alpaca", t, self.clock())

    # ---- NQ without typing it ----
    def set_index(self, text: str) -> bool:
        """The Nasdaq-100 level now, from Hyperliquid's public XYZ100 market (its oracle is the spot index in the cash session; no key).
        Paired with QQQ's trade of the same moment it gives NQ per QQQ point. The median of recent pairs is used, so one odd print does
        not move the levels. Outside market hours QQQ stops trading, so nothing is paired and the last good value stays."""
        from statistics import median
        meta, ctx = json.loads(text)
        px = next((float(c["oraclePx"]) for a, c in zip(meta["universe"], ctx) if a["name"] == "xyz:XYZ100" and c.get("oraclePx")), None)
        q, qt = self.px.get("QQQ", (None, None))
        now = self.clock()
        if px:
            self.ndx = (px, now)
        if not px or not q or qt is None or abs((now - qt).total_seconds()) > 60:
            return False
        r = px / q
        old = json.loads(self.db.get_meta("nq_pairs") or "[]")
        if not 30 < r < 60 or (len(old) >= 5 and abs(r / median(old) - 1) > 0.01):
            return False
        old = (old + [r])[-30:]
        self.db.set_meta("nq_pairs", json.dumps(old))
        self._save_nq(median(old) * q, qt)
        return True

    def nq_carry(self, now) -> float:
        """NQ / Nasdaq-100: financing minus dividends to the contract's expiry, times your own correction if you matched it to your chart.
        4.15% a year is what NQH27's settlements showed against the index's closes (Dec 18 2026: 28,118.25 vs 27,826.76; Dec 21: 28,177.50 vs
        27,897.92). It is not read from the option quotes: the free ones are altered, and 1% a year of error is about 65 NQ points."""
        import math
        from .services.analytics import year_fraction
        from .services.mapping import contract_expiry
        exp = contract_expiry(self.s.futures_contracts["NQ"], now.date())
        return math.exp(NQ_CARRY * year_fraction(exp, now)) * float(self.db.get_meta("nq_fix") or 1)

    def live(self) -> str:
        """Both prices for the strip at the top: the index itself and NQ futures, and which one the levels use."""
        now = self.clock()
        return json.dumps({"index": round(self.ndx[0], 2), "nq": round(self.ndx[0] * self.nq_carry(now), 2), "units": self.units(),
                           "age": round((now - self.ndx[1]).total_seconds())} if self.ndx else {"units": self.units()})

    def units(self) -> str:
        return "index" if self.db.get_meta("nq_units") == "index" else "nq"

    def use_units(self, which: str) -> None:
        """Levels in NQ futures prices or in Nasdaq-100 index prices. The stored QQQ relationship is rewritten at once."""
        from statistics import median
        self.db.set_meta("nq_units", "index" if which == "index" else "nq")
        old, (q, t) = json.loads(self.db.get_meta("nq_pairs") or "[]"), self.px.get("QQQ", (None, None))
        if old and q:
            self._save_nq(median(old) * q, t)

    def _save_nq(self, index_price, ts):
        now = self.clock()
        k = 1.0 if self.units() == "index" else self.nq_carry(now)
        self.db.save_price("NQ", round(index_price * k, 2), "automatic", ts, now, self.s.futures_contracts["NQ"])

    def match_nq(self, typed: float) -> None:
        """You typed the price on your chart: keep the small difference from the automatic price as a correction."""
        from statistics import median
        old, (q, _t) = json.loads(self.db.get_meta("nq_pairs") or "[]"), self.px.get("QQQ", (None, None))
        if not old or not q or self.units() == "index":
            return
        fix = float(self.db.get_meta("nq_fix") or 1) * typed / (median(old) * q * self.nq_carry(self.clock()))
        if 0.97 < fix < 1.03:
            self.db.set_meta("nq_fix", repr(fix))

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
        if method == "POST" and path == "/api/futures-price" and out["status"] == 200:
            j = json.loads(body)
            if str(j.get("root", "")).upper() == "NQ":
                self.match_nq(float(j["price"]))
        ct = next((v.decode() for k, v in out["headers"] if k == b"content-type"), "application/json")
        return out["status"], ct, out["body"].decode("utf-8", "replace")


def run_in_place():
    """Browser only: replace 'run this in a worker thread' with 'run it now'."""
    import anyio.to_thread

    async def run_sync(func, *args, **_kw):
        return func(*args)
    anyio.to_thread.run_sync = run_sync
