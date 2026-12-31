"""NQ futures as traded, one-minute candles from Yahoo's chart of NQ=F (1.54.0). About ten minutes late, nights included.

Runs next to every data source of the computer app, so Cboe has real NQ candles too. Yahoo only gives the last few days, so every minute is
kept (120 days) in the main database. Nothing is worked out from the index. A failed download changes nothing and is tried again."""
from __future__ import annotations
import json
import logging
import threading
import time
from bisect import bisect_left
from statistics import median

import httpx

from .alpaca_feed import UA, YAHOO

log = logging.getLogger("nq")
SCHEMA = "CREATE TABLE IF NOT EXISTS nq_minutes(m INTEGER PRIMARY KEY, o REAL, h REAL, l REAL, c REAL)"
KEEP = 120 * 1440


def parse(text: str) -> list:
    """[(minute since 1970, open, high, low, close)] from a Yahoo chart answer, oldest first. Raises ValueError when it is not NQ."""
    r = json.loads(text)["chart"]["result"][0]
    if not str(r["meta"].get("symbol", "")).startswith("NQ"):
        raise ValueError("not NQ")
    q, out = r["indicators"]["quote"][0], {}
    for t, o, h, lo, c in zip(r.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"]):
        if None in (o, h, lo, c) or not 5000 < lo <= h < 200000:
            continue
        m = int(t) // 60
        if m in out:                                       # Yahoo ends with the last trade as a row of its own: it belongs to that minute's candle
            a = out[m]
            out[m] = (a[0], max(a[1], h), min(a[2], lo), c)
        else:
            out[m] = (o, h, lo, c)
    return [(m, *(round(x * 4) / 4 for x in v)) for m, v in sorted(out.items())]


def save(db, rows) -> None:
    if not rows:
        return
    with db.conn() as c:
        c.execute(SCHEMA)
        c.executemany("INSERT OR REPLACE INTO nq_minutes VALUES(?,?,?,?,?)", rows)
        c.execute("DELETE FROM nq_minutes WHERE m<?", (rows[-1][0] - KEEP,))


def load(dbs, a: int, b: int) -> tuple[list, int]:
    """(candles from minute a up to b, minutes per candle). The kept minutes first; the iPhone app has today's minutes, or five days of 5-minute candles."""
    rows = {}
    for db in dbs:
        for m, *v in map(lambda kv: (int(kv[0]), *kv[1]), json.loads(db.get_meta("nq_bars") or "{}").items()):
            if a <= m < b:
                rows[m] = tuple(v)
    with dbs[0].conn() as c:
        c.execute(SCHEMA)
        rows.update({r[0]: tuple(r)[1:] for r in c.execute("SELECT m,o,h,l,c FROM nq_minutes WHERE m>=? AND m<?", (a, b))})
    if len(rows) >= 10:
        return [(m, *v) for m, v in sorted(rows.items())], 1
    for db in dbs:
        five = sorted((int(m), *v) for m, v in json.loads(db.get_meta("nq_5m") or "{}").items() if a <= int(m) < b)
        if len(five) >= 3:
            return five, 5
    return [], 1


def fives(dbs, a: int, b: int) -> dict:
    """{5-minute slot: [o, h, l, c]} over several days: the kept minutes, and on the iPhone app its five days of 5-minute candles under today's minutes.
    The newest candle is left out, it may still be forming."""
    from .services.day_regime import five
    out = {}
    for db in dbs:
        out.update(five(sorted((int(m), *v) for m, v in json.loads(db.get_meta("nq_5m") or "{}").items() if a <= int(m) < b)))
    for db in dbs:
        out.update(five(sorted((int(m), *v) for m, v in json.loads(db.get_meta("nq_bars") or "{}").items() if a <= int(m) < b)))
    with dbs[0].conn() as c:
        c.execute(SCHEMA)
        out.update(five([tuple(r) for r in c.execute("SELECT m,o,h,l,c FROM nq_minutes WHERE m>=? AND m<? ORDER BY m", (a, b))]))
    if out:
        out.pop(max(out))
    return out


def measured_ratio(bars, step, prices, last=15, least=5):
    """NQ per index point, MEASURED: NQ's traded price against the index price of the same minute, median of the last shared ones. None with too few.
    prices: [(seconds since 1970, index price)] from the regular session only (the index does not move outside it)."""
    if step != 1:
        return None
    at, out = [b[0] for b in bars], []
    for t, p in prices:
        m = int(t // 60)
        i = bisect_left(at, m)
        if p and i < len(at) and at[i] == m:
            o, c = bars[i][1], bars[i][4]
            out.append((o + (c - o) * (t % 60) / 60) / p)
    return median(out[-last:]) if len(out) >= least else None


class NQBars:
    label = "NQ candles"

    def __init__(self, db, client: httpx.Client | None = None, clock=time.time):
        self.db, self.clock = db, clock
        self.client = client or httpx.Client(timeout=30.0)
        self.full = False                                  # the first download fills the days the app was closed
        self._stop, self._thread = threading.Event(), None

    def refresh(self) -> bool:
        q = "range=1d&interval=1m" if self.full else "range=5d&interval=1m"
        for host in ("query1", "query2"):
            try:
                r = self.client.get(YAHOO.format(host, q), headers=UA)
                rows = parse(r.text) if r.status_code == 200 else []
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as e:
                log.info("NQ candles: %s", type(e).__name__)
                continue
            if rows:
                save(self.db, rows)
                self.full = True
                self.last = rows[-1][0]
                return True
        return False

    def _loop(self):
        while not self._stop.is_set():
            ok = False
            try:
                ok = self.refresh()
            except Exception:
                log.exception("NQ candles failed")
            quiet = ok and self.clock() / 60 - self.last > 45          # market closed: no need to ask every minute
            self._stop.wait(300 if quiet else 60)

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="nq-candles", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
