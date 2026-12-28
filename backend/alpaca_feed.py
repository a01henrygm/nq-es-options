"""Alpaca as a data source of the computer app (1.51.0): the iPhone app's engine, with the downloads done here instead of in the phone's browser.

It stands where a Collector stands (state, start, stop). One thread downloads, in the same order as phone/worker.js: QQQ's price, NQ's traded
price from Yahoo, past sessions, today's minutes, then each option chain. The keys go to Alpaca only, in headers, never in a URL or a log."""
from __future__ import annotations
import json
import logging
import threading
import time
from dataclasses import replace
from urllib.parse import quote

import httpx

from .config import Settings
from .database import Database
from .phone_engine import PhoneEngine
from .providers.alpaca import DATA, TRADE
from .providers.base import ProviderError
from .timeutil import utcnow

log = logging.getLogger("alpaca")
YAHOO = "https://{}.finance.yahoo.com/v8/finance/chart/NQ%3DF?{}"
UA = {"User-Agent": "Mozilla/5.0 (personal analytics dashboard)"}


def _get(client, url, key, secret, sleep=time.sleep) -> str:
    if not url.startswith((DATA + "/", TRADE + "/")):
        raise ProviderError("schema", "Refused to send the Alpaca keys anywhere but Alpaca.")
    for i in range(3):
        try:
            r = client.get(url, headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})
        except httpx.HTTPError:
            if i < 1:
                continue
            raise ProviderError("network", "Could not reach Alpaca. Check your connection.") from None
        if r.status_code == 429 and i < 2:
            sleep(5 * (i + 1))
            continue
        break
    if r.status_code == 200:
        return r.text
    if r.status_code in (401, 403):
        raise ProviderError("auth", "Alpaca did not accept the keys. Check that they are the Paper trading keys.", r.status_code)
    raise ProviderError("rate_limit" if r.status_code == 429 else "server", f"Alpaca answered with error {r.status_code}.", r.status_code)


def check_keys(key: str, secret: str, client: httpx.Client | None = None) -> None:
    """One small request to each Alpaca address the feed uses. Raises ProviderError when the pair does not work."""
    c = client or httpx.Client(timeout=20.0)
    try:
        _get(c, f"{DATA}/v2/stocks/snapshots?symbols=QQQ&feed=iex", key, secret)
        _get(c, f"{TRADE}/v2/options/contracts?underlying_symbols=QQQ&limit=1", key, secret)
    finally:
        if client is None:
            c.close()


class _Wide(dict):
    """The far chain for the surface. Reading it notes that somebody is looking, so it is only downloaded when wanted."""

    def __init__(self):
        super().__init__()
        self.wanted = set()

    def get(self, u, default=None):
        self.wanted.add(u)
        return super().get(u, default)


class AlpacaFeed(PhoneEngine):
    def __init__(self, settings: Settings, db: Database, client: httpx.Client | None = None, clock=utcnow, sleep=time.sleep):
        self.s, self.db, self.clock, self.sleep = settings, db, clock, sleep
        self.client = client or httpx.Client(timeout=30.0)
        self._setup()
        self.wide = self.col.wide = _Wide()
        self.state = self.col.state
        self.nq_at = self.nights_at = self.reports_at = None
        self._stop, self._thread = threading.Event(), None

    label = "alpaca"

    def set_keys(self, key, secret):
        self.s = self.col.s = self.provider.s = replace(self.s, api_key=key, api_secret=secret)
        for st in self.state.values():                  # try the new pair now, not after the wait that follows a refused one
            st["next_try"] = None

    # ---- downloads ----
    def get(self, url):
        return _get(self.client, url, self.s.api_key, self.s.api_secret, self.sleep)

    def pages(self, url, most=40):
        out, tok = [], None
        while len(out) < most:
            t = self.get(url + ("&page_token=" + quote(tok, safe="") if tok else ""))
            out.append(t)
            tok = json.loads(t).get("next_page_token")
            if not tok:
                break
        return out

    def yahoo(self, query):
        for host in ("query1", "query2"):
            try:
                r = self.client.get(YAHOO.format(host, query), headers=UA)
                if r.status_code == 200:
                    return r.text
            except httpx.HTTPError:
                pass
        return None

    def _due(self, name, seconds):
        at, now = getattr(self, name), self.clock()
        if at and (now - at).total_seconds() < seconds:
            return False
        setattr(self, name, now)
        return True

    def _try(self, what, fn):
        """Extras must never stop the levels: what was stored stays until the next try."""
        try:
            fn()
        except ProviderError as e:
            log.info("%s: %s", what, e)
        except Exception:
            log.exception("%s failed", what)

    def nq(self):
        if self._due("nq_at", 55):
            t = self.yahoo("range=1d&interval=1m")
            if t:
                self.set_nq(t)
        if self._due("nights_at", 600):
            t = self.yahoo("range=5d&interval=5m")
            if t:
                self.set_nq_days(t)

    def reports(self):
        """QQQ's biggest companies, from the app's own file (no keys sent)."""
        from .services import companies
        if self._due("reports_at", 3600):
            r = self.client.get(companies.URL, headers={"User-Agent": "Q DATA"})
            if r.status_code == 200:
                self.set_companies(r.text)

    def _daily(self):
        d = self.daily_url()
        if d:
            self.set_half(self.pages(self.half_url()))
            self.set_daily(self.pages(d))

    def _bars(self):
        d = self.bars_url()
        if d:
            self.set_bars(self.pages(d))

    def _chain(self, u):
        snaps, oi, bad = [], [], None
        for kind, url in json.loads(self.plan(u)):
            try:
                (oi if kind == "oi" else snaps).extend(self.pages(url))
            except ProviderError as e:
                bad = bad or e
                if e.kind == "auth":
                    raise
        if not snaps:
            raise bad or ProviderError("schema", "Alpaca sent nothing.")
        return self.ingest(u, snaps, oi)

    def refresh(self):
        """One round: everything that is due. Safe to call as often as you like."""
        due = json.loads(self.due())
        if due:
            try:
                self.set_prices(self.get(self.spot_url()))
            except ProviderError as e:
                for u in due:
                    self._fail(u, e)
                return
            self._try("NQ price", self.nq)
            self._try("past sessions", self._daily)
            self._try("minutes", self._bars)
            for u in due:
                if self._stop.is_set():
                    return
                try:
                    self._chain(u)
                except ProviderError as e:
                    self._fail(u, e)
                except Exception as e:
                    log.exception("alpaca %s", u)
                    self._fail(u, ProviderError("schema", f"The data could not be read ({type(e).__name__})."))
            self._try("company reports", self.reports)
            self._try("minutes", self._bars)               # once more on the first load, now that SPX has a price
        else:
            self._try("NQ price", self.nq)
        for u in list(self.wide.wanted):
            self.wide.wanted.discard(u)
            self._try("surface", lambda u=u: self._widen(u))

    def _widen(self, u):
        snap, got = self.state.get(u, {}).get("snapshot"), dict.get(self.wide, u)
        if not snap or not snap.spot or (got and (self.clock() - got[0]).total_seconds() < 900):
            return
        texts = [t for url in self.provider.wide_plan(u, snap.spot) for t in self.pages(url, 10)]
        if texts:
            self.set_wide(u, texts)

    def _fail(self, u, e):
        self.provider.pending[u] = e
        self._run(u)

    # ---- the thread ----
    def _loop(self):
        while not self._stop.is_set():
            self._try("refresh", self.refresh)
            self._stop.wait(5)

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="alpaca", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
