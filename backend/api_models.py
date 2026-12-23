"""The Models tab: volatility map, volatility index, regimes, day range, prior-day levels and snap-back (services/models.py)."""
from __future__ import annotations
import json

from .services import garch, models


def register(app, h, q):
    @app.get("/api/analytics/models")
    def model_page(underlying: str):
        u = h.underlying_ok(underlying)
        c = q.context(u)
        snap, conv = c["snap"], c["conv"]
        d = models.daily(h.db, u, c["day"])
        p = garch.PROXY.get(u)
        out = {"meta": c["m"], "available": bool(d), "root": c["root"], "proxy": p, "spot": snap.spot, "spot_futures": c["spot_f"], "map": models.vol_map(h.db, p) if p else None}
        if not d:
            out["reason"] = "The models need about a year of daily sessions. They load by themselves, once a day; try again in a minute."
            return out
        o = c["open"] or snap.spot
        both = lambda v: {"price": v, "futures": conv(v)}
        out.update({k: d[k] for k in ("n", "last", "index", "annual", "sigma", "long_run", "path", "regime")})
        out["open"], out["open_is_real"] = both(o), c["open"] is not None
        out["em"] = [dict(k=k, **both(o * (1 + k * d["sigma"]))) for k in (3, 2, 1, -1, -2, -3)]
        out["range"] = [{"q": r["q"], "check": r["check"], "high": both(o * (1 + r["up"])), "low": both(o * (1 - r["down"]))} for r in d["range"]]
        out["so_far"] = {"high": both(c["hi"]) if c["hi"] else None, "low": both(c["lo"]) if c["lo"] else None}
        lv, cards = d["levels"], []
        # yesterday's ETF levels, moved to this index by where price sits against the ETF
        px = h.db.latest_price(p) if p == u else None
        scale = 1.0 if p == u else (json.loads(h.db.get_meta("spx_scale") or "{}").get("k") if p == "SPY" else None)
        if lv and scale and (px or p != u):
            _, _, _, ph, pl = d["prev"]
            for side, name, v, seen in ((1, "Yesterday's high", ph * scale, c["hi"]), (-1, "Yesterday's low", pl * scale, c["lo"])):
                through = side * (o - v) >= 0
                pr = None if through else models.prob(lv["w"], models._feat(side, o / scale, d["prev"], d["sigma"], d["long_run"]))
                cards.append({"name": name, **both(v), "break": pr, "opened_through": through, "touched": bool(seen and side * (seen - v) >= 0)})
        out["levels"] = {"cards": cards, "n": lv["n"], "base": lv["base"], "skill": lv["skill"], "tested": lv["tested"]} if lv and cards else None
        mins = json.loads(h.db.get_meta(f"minutes:{p}") or "{}")
        s = models.snap_back(mins["rows"]) if mins.get("day") == c["day"].isoformat() else None
        if s:
            k = scale or 1.0
            f = c["ratio"] or 1.0
            s = {**s, "vwap": both(mins["rows"][-1][2] * k), "at": mins["rows"][-1][0], **{x: s[x] * k * f for x in ("gap", "sd", "mean") if x in s}}
        out["snap"] = s
        return out
