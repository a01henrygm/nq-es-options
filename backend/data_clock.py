"""When a stored measurement really belongs (1.54.0): the time of the options data, not the time it was calculated, which is about 15 minutes later.
Charts that draw measurements next to price need this, or every level sits 15 minutes to the right of the candles."""
from __future__ import annotations
from bisect import bisect_left

from .timeutil import iso, parse_ts


def norm(t):
    return iso(parse_ts(t))


def clock(db, u: str, a: str):
    """f(snapshot id, calculated at) -> data time (ISO, UTC) for measurements from `a` on. Uses the stored snapshot, the futures ratio saved with it,
    or the price saved with it. The calculation time stays when none is left."""
    when = {}
    with db.conn() as c:
        for r in c.execute("SELECT snapshot_id, calculated_at FROM analytics WHERE underlying=? AND name='fut_ratio' AND calculated_at>=?", (u, a)):
            when[r[0]] = r[1]
        for r in c.execute("SELECT id, source_ts FROM snapshots WHERE underlying=?", (u,)):
            if r[1]:
                when[r[0]] = r[1]
        got = sorted((norm(r[0]), norm(r[1])) for r in c.execute("SELECT retrieved_at, source_ts FROM prices WHERE symbol=? AND retrieved_at>=? AND source_ts IS NOT NULL", (u, a)))
    keys = [x[0] for x in got]

    def f(sid, calc):
        t = when.get(sid)
        if t is None:                                      # a snapshot's price is saved right after it is calculated
            i = bisect_left(keys, norm(calc))
            if i < len(keys) and (parse_ts(keys[i]) - parse_ts(calc)).total_seconds() < 90:
                t = got[i][1]
        return norm(t or calc)
    return f


def day_series(db, u: str, name: str, a: str, b: str) -> list:
    """One day's stored series of a measurement at data times, oldest first: [{value, detail, t}]."""
    rows = [r for r in db.metric_series(u, name, since=a) if r["t"] < b]
    if name != "fut_ratio" and rows:                       # that one is stored with its data time already
        f = clock(db, u, a)
        rows = sorted(({**r, "t": f(r["sid"], r["t"])} for r in rows), key=lambda r: r["t"])
        rows = [r for r in rows if a <= r["t"] < b]
    return rows
