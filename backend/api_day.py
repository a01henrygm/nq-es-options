"""The Day sheet tab (services/day_sheet.py)."""
from __future__ import annotations
import json
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException

from .services import analytics as an
from .services import companies
from .services import day_sheet as ds
from .services import flows as fl
from .services import market
from .services import models
from .timeutil import iso, to_et


def register(app, h, q):
    @app.get("/api/analytics/day-sheet")
    def day_sheet(underlying: str, convention: str = "standard"):
        if convention not in an.SIGNS:
            raise HTTPException(422, "invalid convention")
        u = h.underlying_ok(underlying)
        c = q.context(u, convention)
        snap, now = c["snap"], c["now"]
        day = ds.target_day(now)
        op, cl = market.session(day)
        live, same = now >= op, c["day"] == day
        mapped = c["spot_f"] is not None
        F = (lambda v: None if v is None else round(c["conv"](v) * 4) / 4) if mapped else (lambda v: None if v is None else round(v, 2))
        ratio = c["ratio"] or 1.0
        out = {"meta": c["m"], "day": day.isoformat(), "live": live, "opens": iso(op), "early_close": market.early_close(day), "root": c["root"] if mapped else None,
               "unit": (c["root"] or "futures") if mapped else u.lstrip("_"), "spot": F(snap.spot), "options_day": c["day"].isoformat(), "rule": ds.RULE}
        quote = json.loads(h.db.get_meta("nq_quote") or "null") if c["root"] == "NQ" and mapped else None
        out["times"] = {"options": c["m"]["source_timestamp"], "made": iso(now), "nq": iso(datetime.fromtimestamp(quote["t"], timezone.utc)) if quote else c["m"].get("spot_timestamp") or c["m"]["source_timestamp"]}
        # the high and low of the day, from the real open once there is one
        opened = live and same and c["open"] is not None
        base = c["open"] if opened else snap.spot
        hi, lo = (c["hi"], c["lo"]) if opened else (None, None)
        hist, k = ds.history(h.db, u, day), ds.day_scale(day)
        out.update(open=F(base), open_is_real=opened, high=F(hi), low=F(lo))
        if hist:
            sigma = base * hist["sigma"] * k
            out["range"] = {"n": hist["n"], "last": hist["last"], "rows": [{"q": r["q"], "check": r["check"], "high": F(base * (1 + r["up"])), "low": F(base * (1 - r["down"]))}
                                                                          for r in ds.day_range(hist, k)]}
        else:
            sigma, out["range"] = (c["sig_open"] or 0.01 * base) * k, None
        S = sigma * ratio
        out["sigma"], out["ratio"] = round(S, 1), ratio
        # the levels
        lm = q.level_map(u, convention, 40)
        state = lm["regime"]["state"]
        bars = json.loads(h.db.get_meta("nq_5m") or "{}") if c["root"] == "NQ" and mapped else {}
        traded = ds.traded_levels(bars, day, now)
        opt_at = c["m"]["source_timestamp"]
        opts = [{"name": l["label"].split(" / ")[0], "price": F(l["value"]), "strength": min(1.0, max(0.0, l["strength"])), "call": l["call"], "at": opt_at} for l in lm["levels"]]
        w, up, dn = ds.watch(traded, opts, F(snap.spot), S, state)
        pick = lambda x: {i: x[i] for i in ("price", "names", "call", "main", "traded", "at")}
        tr = {n: p for n, p, _t in traded}
        # the side, and what changes it
        z = c["z"]
        flip = z.get("flip") if z.get("available") else None
        if flip is None:
            g = an.gamma_flip(snap.contracts, snap.spot, now, convention)
            flip = g["flip"] if g["found"] else None
        bias = h.bias_for(u, convention, h.upcoming_events(2))[4]
        drift = fl.greek_exposure(snap.contracts, snap.spot, now, convention).get("drift_to_close")
        made = ds.side_of(flip, snap.spot, bias["score"], drift, tr.get("Yesterday's close"), tr.get("Midnight open"), F(snap.spot), S)

        def line(x, side):
            if not x:
                return None
            b = ds.after_break(hist, abs(x["price"] - F(base)) / F(base), side, k) if hist and side * (x["price"] - F(base)) > 0 else None
            return {"price": x["price"], "names": x["names"], "past": b}
        made.update(bull=line(up, 1), bear=line(dn, -1), type={"long": "range", "short": "trend"}.get(state, "either"), watch={s: [pick(x) for x in a] for s, a in w.items()},
                    unit=out["unit"], conv=convention, ratio=ratio)
        # the setups, then the lock: from here on a locked plan is shown as it was made
        gp = q.game_plan(u, convention)
        cards = (gp.get("cards") or []) + (gp.get("more") or [])
        if live and not same:
            cards = []

        def setups(side):
            want = {"BULL": "LONG", "BEAR": "SHORT"}.get(side)
            good = [x for x in cards if x["grade"] in ("A", "B")]
            best = next((x for x in good if x["side"] == want), None) or (good or cards or [None])[0]
            got = {"setup": None, "no_setup": gp.get("no_trade") or gp.get("reason") or "Nothing has more for it than against it.",
                   "setups": [{"side": x["side"], "label": x["label"], "entry": F(x["entry"]), "stop": F(x["stop"]), "target": F(x["target"]), "r": x["r"], "chance": x["chance"], "grade": x["grade"]}
                              for x in cards[:5]], "range": out["range"], "open": out["open"]}
            if best:
                e, s, t = F(best["entry"]), F(best["stop"]), F(best["target"])
                rows = {r["q"]: r for r in (out["range"] or {}).get("rows", [])}
                far = 0.8 in rows and (t > rows[0.8]["high"] or t < rows[0.8]["low"])
                got["setup"] = {"side": best["side"], "kind": best["kind"], "grade": best["grade"], "label": best["label"], "entry": e, "stop": s, "target": t, "risk": abs(e - s),
                                "reward": abs(t - e), "r": abs(t - e) / abs(e - s) if e != s else None, "chance": best["chance"], "p_win": best["p_win"], "ev_r": best["ev_r"],
                                "yes": best["yes"], "no": best["no"], "against": want is not None and best["side"] != want, "far": far}
            return got
        made["plan"] = setups(made["side"])
        # never lock on half-loaded data: the past sessions and an NQ price are in, and on the iPhone the options and NQ's own night are fresh too
        ready = bool(hist) and mapped and gp.get("available", False)
        if c["m"]["provider"] == "alpaca":
            ready = ready and snap.retrieved_at >= ds.lock_at(day) - timedelta(minutes=5) and (c["root"] != "NQ" or max((int(m) for m in bars), default=0) * 60 > now.timestamp() - 3600)
        call, locked = ds.keep(h.db, u, day, now, made, ready) if same or not live else (made, False)
        if call.get("unit") != out["unit"] or call.get("conv") != convention:     # locked in other prices (no NQ quote then) or with the other dealer setting
            call, locked = made, False
        plan = call.get("plan") or made["plan"]
        call = {i: v for i, v in call.items() if i != "plan"}
        out.update(call=call, locked=locked, status=ds.status(call, F(hi), F(lo), F(snap.spot)) if live else None, record=ds.record(h.db, u, day), traded=bool(traded),
                   setup=plan["setup"], setups=plan["setups"], no_setup=plan["no_setup"])
        if locked and not live and plan["range"]:                      # until the real open is known
            out.update(range=plan["range"], open=plan["open"])
        out["times"]["plan"] = call["at"] if locked else iso(now)
        out["sessions"] = [{"name": n, "price": p, "at": t} for n, p, t in traded]
        ev = [e for e in h.upcoming_events(4) if e["date"] == day.isoformat()]
        try:
            m = models.daily(h.db, u, day if same else c["day"])
        except (ValueError, IndexError):
            m = None
        out["regime"] = ds.regime(h.db, u, day, state, m)
        if out["regime"]:
            out["regime"]["at"] = iso(market.session(date.fromisoformat(out["regime"]["last"]))[1]) if market.session(date.fromisoformat(out["regime"]["last"])) else None
        out["companies"] = companies.summary(h.db) if c["root"] == "NQ" else None
        out["events"] = [{"name": e["name"], "time": e.get("time"), "importance": e.get("importance")} for e in ev]
        return out
