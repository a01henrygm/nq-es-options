"""The two paste-in TradingView indicators (Q DATA GEX and Q DATA Levels), the level tracker behind them, and level-change alerts.

Why start times now work (they never did before):
  - every time is the OPTIONS DATA time of the snapshot (source_ts), not when the delayed data arrived (about 15 minutes later);
  - the levels you copy ARE the tracked levels (one list), so every level has its own start time;
  - any move of a strike level (even one strike) ends its run and starts a new one, so moves show on the chart;
  - the times travel in the pasted text as epoch milliseconds, TradingView's own bar-time clock.

The tracker runs on every new snapshot: from a background thread while the app runs, and also whenever the app asks for levels or
events (so nothing is missed when the thread is not running, as in tests).
"""
from __future__ import annotations
import json
import logging
import math
import threading
import time
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone
from datetime import time as dtime

from fastapi import Body, HTTPException, Query

from . import notify, nq_bars
from .config import DATA
from .data_clock import clock, norm
from .services import analytics as an
from .services import behavior as bh
from .services import flows as fl
from .services import quant as qt
from .services import garch, strat_qs
from .services import level_moves as lm
from .services import day_regime as dreg
from .services import tv_levels as tv
from .services.level_kinds import CAT, help_for
from .services.tv_pine import ALL_LV_OFFSET, COMBO_ACT, COMBO_TICKERS, build_script, combo_sec_all, combo_sec_kl
from .services import tv_daymap
from .services import pro_levels as pro
from .services import pro_pine
from .services import market
from .services.mapping import FUTURES_FOR, SAME_SCALE, contract_expiry, implied_forward_ratio
from .timeutil import ET, iso, parse_ts, to_et

log = logging.getLogger("tv")
NAMES = {"gex": "Q DATA GEX", "lv": "Q DATA Levels", "all": "Q DATA All Tabs"}
FILES = {"gex": "qdata_gex_paste_in.pine", "lv": "qdata_levels_paste_in.pine", "all": "qdata_all_tabs_paste_in.pine"}
KL_NAME, KL_FILE = "Q DATA Key Levels", "qdata_key_levels_paste_in.pine"
HEAVY_TABS = ("gameplan", "quant")   # Monte Carlo based and recomputed every snapshot anyway: skipped when replaying older snapshots
CARRY = 0.037                # NQ / ES carry over the index (rates minus dividends, a year), only for days with no saved ratio
REPLAY_VERSION = 1           # bump to rebuild today's levels from the stored snapshots (for example after a change to the matching)
SCHEMA = """
CREATE TABLE IF NOT EXISTS tv_runs(id INTEGER PRIMARY KEY, underlying TEXT, day TEXT, ind TEXT, sec INTEGER, kind TEXT, label TEXT, value REAL,
  low REAL, high REAL, first_ts TEXT, last_ts TEXT, end_ts TEXT, prev REAL, active INTEGER, live INTEGER, read TEXT, tip TEXT, short TEXT, style TEXT);
CREATE INDEX IF NOT EXISTS ix_tvr ON tv_runs(underlying, day, ind, active);
CREATE TABLE IF NOT EXISTS tv_events(id INTEGER PRIMARY KEY, underlying TEXT, day TEXT, ts TEXT, data_ts TEXT, ind TEXT, tier INTEGER, kind TEXT,
  label TEXT, action TEXT, old REAL, new REAL, text TEXT);
CREATE INDEX IF NOT EXISTS ix_tve ON tv_events(underlying, id);
CREATE TABLE IF NOT EXISTS tv_state(underlying TEXT PRIMARY KEY, snapshot_id INTEGER, data_ts TEXT);
CREATE TABLE IF NOT EXISTS tv_meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS tv_path(run_id INTEGER, ts TEXT, value REAL);
CREATE INDEX IF NOT EXISTS ix_tvp ON tv_path(run_id);
"""
ALERT_FILE = DATA / "tv_alerts.json"
KIND_ALIAS = {"0DTE gamma flip": "0DTE flip"}           # the same level under two names on two tabs
LABEL_SHORT = [("Large positive modeled GEX", "+GEX strike"), ("Large negative modeled GEX", "-GEX strike")]
ALERT_DEFAULT = {"on": True, "sound": True, "notify": True, "which": "all"}       # which: all, important, gex


def ms(t: str | None) -> int:
    if not t:
        return 0
    d = datetime.fromisoformat(t)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return int(d.timestamp() * 1000)


def load_alert_settings() -> dict:
    try:
        return {**ALERT_DEFAULT, **json.loads(ALERT_FILE.read_text())}
    except Exception:
        return dict(ALERT_DEFAULT)


def tier_of(ind: str, kind: str) -> int:
    """2 = GEX, 1 = other important (key) kinds, 0 = everything else. Each tier has its own sound."""
    return 2 if ind == "gex" else 1 if tv.is_key(kind) else 0


def register(app, h, q, tab_parts):
    lock = threading.Lock()
    running = {"thread": False}
    ready = set()                                          # each data source has its own database

    def db_init():
        if h.settings.provider not in ready:
            with h.db.conn() as c:
                c.executescript(SCHEMA)
            ready.add(h.settings.provider)

    # ---- gathering one snapshot's levels, in index units -------------------------------------------------------------
    def gather(u, c, light=False):
        snap, now, z = c["snap"], c["now"], c["z"]
        raw = dict(c, spot_f=None)                                    # index units: the futures basis drifts, the levels should not
        pb = qt.gamma_playbook(z, snap.spot, c["open"], c["sig_open"], c["gamma_series"], c["sig_rem"])
        gf = an.gamma_flip(snap.contracts, snap.spot, now, "standard")
        flips = [z.get("flip") if z.get("available") else None, gf["flip"] if gf["found"] else None]
        strikes = an.gex_by_strike(snap.contracts, snap.spot, now, "standard")["strikes"]
        near = [s for s in strikes if abs(s["strike"] - snap.spot) <= 0.03 * snap.spot]
        scale = max((abs(bh.local_gex(near, s["strike"], snap.spot)) for s in near), default=0.0)
        out, seen = [], set()
        for tab in tv.GEX_TABS + tuple(tv.LV_TABS):
            if light and tab in HEAVY_TABS:
                continue
            try:
                groups, levels, _table, _cone, _about = tab_parts(tab, u, "standard", raw)
            except HTTPException:
                continue
            except Exception:
                log.exception("tv: tab %s failed", tab)
                continue
            ind = "gex" if tab in tv.GEX_TABS else "lv"
            for x in levels:
                g = groups[x["group"]]
                name = KIND_ALIAS.get(g["name"], g["name"])
                if ind == "lv" and any(k in name.lower() for k in ("gamma flip", "0dte flip", "call wall", "put wall")) and "zone" not in name.lower():
                    continue                                          # GEX levels live in the GEX indicator only
                v = x["price"]
                if v is None or v <= 0:
                    continue
                key = (ind, name, round(v, 2))
                if key in seen:
                    continue
                seen.add(key)
                rd = tv.fixed_read(name)
                why = ""
                if rd is None:
                    call, why, _s, _g = bh.call_for({"value": v, "category": tv.call_category(name), "members": []}, pb["state"], snap.spot, flips, strikes, scale)
                    rd = tv.READ.get(call, "-")
                tip = why or (x.get("tip") or x["label"])
                lab = x["label"]
                for a_, b_ in LABEL_SHORT:
                    lab = lab.replace(a_, b_)
                lo_, hi_ = x.get("low"), x.get("high")
                if ind == "gex" and (lo_ is None or hi_ is None or hi_ <= lo_):     # 1.40.0: GEX zones sized by the strikes that hold the gamma
                    bd = tv.gex_band(v, strikes)
                    if bd:
                        lo_, hi_ = bd
                if ind == "gex" and tv.gex_section(name) in (2, 3):                    # 1.41.0: GEX zones a bit bigger
                    lo_, hi_ = tv.gex_widen(v, lo_, hi_, strikes)
                out.append({"ind": ind, "sec": tv.gex_section(name) if ind == "gex" else tv.LV_TABS[tab], "kind": name, "label": lab, "value": float(v),
                            "low": lo_, "high": hi_, "read": rd, "tip": tip, "short": g.get("short") or "", "style": g.get("style") or "solid"})
        return out

    def act_all(u, snap, now, hot=8):
        """The Activity heatmap's "All measures (combined)" view, same defaults as the tab (calls + puts, strikes within 4%, next 8
        expirations): every measure (new positions, volume, open interest, GEX, charm, vanna, dealer delta) blended into one heat."""
        try:
            poi, _t = h.prev_oi_for(u, snap) if hasattr(h, "prev_oi_for") else ({}, None)
        except Exception:
            poi = {}
        per = {}
        for key in fl.ALL_ORDER:
            if key == "oi_change" and not poi:
                continue
            per[key] = fl.activity_map(snap.contracts, snap.spot, now, key, "total", 0.04, 8, "standard", poi if key == "oi_change" else None, hot)
        return fl.combined_activity(per, snap.spot, hot)

    def heat_rows(c, u=None):
        snap, now = c["snap"], c["now"]
        try:
            comb = act_all(u, snap, now, 5) if u else fl.combined_activity(
                {k: fl.activity_map(snap.contracts, snap.spot, now, k, "total", 0.03, 8, "standard", None, 5) for k in ("volume", "oi", "gex")}, snap.spot, 5)
        except Exception:
            log.exception("tv: activity heat failed")
            return []
        ks, pr = comb.get("strikes") or [], comb.get("profile") or []
        top = max(pr + [0.0]) or 1.0
        rows = []
        step = min((abs(a - b) for a, b in zip(ks, ks[1:]) if a != b), default=5.0)
        for k, v in zip(ks, pr):
            hv = round(v / top * 100)
            if hv >= 15:
                rows.append({"price": k, "low": k - step / 2, "high": k + step / 2, "heat": hv})
        return rows

    # ---- the tracker -------------------------------------------------------------------------------------------------
    def process(u, snap, light=False):
        """Match one snapshot's levels to the runs (call with h.as_of set for a stored snapshot). Returns its events."""
        sid = getattr(snap, "snapshot_id", None)
        data_t = snap.source_ts or snap.retrieved_at
        if True:
            c = q.context(u, "standard")
            levels = gather(u, c, light)
            to_f, _finfo = h.futures_converter(u, snap, c["now"])
            if not light and to_f and snap.spot:
                try:
                    fv = to_f(snap.spot)
                    if fv:
                        h.db.save_metric(sid, u, "fut_ratio", fv / snap.spot, {"root": _finfo.get("root"), "method": _finfo.get("method")}, data_t)
                except Exception:
                    log.exception("tv: could not save the futures ratio")
            px = (lambda v: f"{to_f(v):,.2f}" if to_f and to_f(v) is not None else f"{v:,.2f}")
            day = to_et(data_t).date().isoformat()
            ts = iso(data_t)
            events = []
            with h.db.conn() as cn:
                runs = [dict(r) for r in cn.execute("SELECT * FROM tv_runs WHERE underlying=? AND day=? AND active=1", (u, day))]
                first = cn.execute("SELECT COUNT(*) FROM tv_runs WHERE underlying=? AND day=?", (u, day)).fetchone()[0] == 0
                seen_kinds = {(r[0], r[1]) for r in cn.execute("SELECT DISTINCT ind, kind FROM tv_runs WHERE underlying=? AND day=?", (u, day))}
                byk = {}
                for r in runs:
                    byk.setdefault((r["ind"], r["kind"]), [[], []])[0].append(r)
                for lv in levels:
                    byk.setdefault((lv["ind"], lv["kind"]), [[], []])[1].append(lv)

                def start(lv, prev=None):
                    rid = cn.execute("INSERT INTO tv_runs(underlying,day,ind,sec,kind,label,value,low,high,first_ts,last_ts,end_ts,prev,active,live,read,tip,short,style)"
                               " VALUES(?,?,?,?,?,?,?,?,?,?,?,NULL,?,1,?,?,?,?,?)",
                               (u, day, lv["ind"], lv["sec"], lv["kind"], lv["label"], lv["value"], lv["low"], lv["high"], ts, ts, prev,
                                1 if tv.is_live(lv["kind"]) else 0, lv["read"], lv["tip"], lv["short"], lv["style"])).lastrowid
                    cn.execute("INSERT INTO tv_path(run_id, ts, value) VALUES(?,?,?)", (rid, ts, lv["value"]))

                def end(r):
                    cn.execute("UPDATE tv_runs SET active=0, end_ts=? WHERE id=?", (ts, r["id"]))

                def event(ind, kind, label, action, old, new, text):
                    events.append({"underlying": u, "day": day, "ts": iso(c["now"]), "data_ts": ts, "ind": ind, "tier": tier_of(ind, kind), "kind": kind,
                                   "label": label, "action": action, "old": old, "new": new, "text": text})

                for (ind, kind), (old, new) in byk.items():
                    same, moved, fresh, gone = tv.match(old, new)
                    for r, lv in same:
                        if abs(lv["value"] - r["value"]) > 0.005:                  # 1.53.0: the way there, for the Level drift tab
                            cn.execute("INSERT INTO tv_path(run_id, ts, value) VALUES(?,?,?)", (r["id"], ts, lv["value"]))
                        cn.execute("UPDATE tv_runs SET value=?, low=?, high=?, last_ts=?, read=?, tip=?, label=? WHERE id=?",
                                   (lv["value"], lv["low"], lv["high"], ts, lv["read"], lv["tip"], lv["label"], r["id"]))
                    live = tv.is_live(kind)
                    for r, lv in moved:
                        end(r)
                        start(lv, r["value"])
                        if not live:
                            event(ind, kind, lv["label"], "moved", r["value"], lv["value"], f"{lv['label']} moved {px(r['value'])} -> {px(lv['value'])}")
                    for lv in fresh:
                        start(lv)
                        if not live and not first and (ind, kind) in seen_kinds:    # a kind showing up for the first time today is not a change
                            event(ind, kind, lv["label"], "new", None, lv["value"], f"New {lv['label']} at {px(lv['value'])}")
                    for r in gone:
                        end(r)
                        if not live:
                            event(ind, kind, r["label"], "gone", r["value"], None, f"{r['label']} at {px(r['value'])} is gone")
                if first and levels:
                    ng = sum(1 for lv in levels if lv["ind"] == "gex")
                    event("gex", "session", "Today's levels", "session", None, None, f"Today's levels are in: {ng} GEX levels, {len(levels) - ng} other levels")
                for e in events:
                    cn.execute("INSERT INTO tv_events(underlying,day,ts,data_ts,ind,tier,kind,label,action,old,new,text) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                               (e["underlying"], e["day"], e["ts"], e["data_ts"], e["ind"], e["tier"], e["kind"], e["label"], e["action"], e["old"], e["new"], e["text"]))
                cn.execute("INSERT OR REPLACE INTO tv_state(underlying, snapshot_id, data_ts) VALUES(?,?,?)", (u, sid, ts))
            return events

    def track(u, force=False):
        """Bring the runs up to date. Every stored snapshot of the day that has not been processed yet is replayed in order, each
        "as of" its own time, so a level's start is the data time it REALLY first appeared, even if the tracker was not running then
        (the app keeps the day's snapshots). Returns the events of the newest snapshot only (older ones go to the log, not to alerts)."""
        db_init()
        with lock:
            latest = h.snapshot(u)
            if not latest.spot:
                return []
            data_t = latest.source_ts or latest.retrieved_at
            day = to_et(data_t).date().isoformat()
            with h.db.conn() as cn:
                st = cn.execute("SELECT * FROM tv_state WHERE underlying=?", (u,)).fetchone()
                done = cn.execute("SELECT v FROM tv_meta WHERE k=?", (f"replayed:{REPLAY_VERSION}:{u}:{day}",)).fetchone()
                if not done:                                     # first look at this day (or levels made before replay existed): rebuild it
                    cn.execute("DELETE FROM tv_path WHERE run_id IN (SELECT id FROM tv_runs WHERE underlying=? AND day=?)", (u, day))
                    cn.execute("DELETE FROM tv_runs WHERE underlying=? AND day=?", (u, day))
                    cn.execute("DELETE FROM tv_events WHERE underlying=? AND day=?", (u, day))
                    cn.execute("INSERT OR REPLACE INTO tv_meta(k, v) VALUES(?, '1')", (f"replayed:{REPLAY_VERSION}:{u}:{day}",))
                    st = None
            if st and not force and st["snapshot_id"] == getattr(latest, "snapshot_id", None) and st["data_ts"] == iso(data_t):
                return []
            if force:
                return process(u, latest)
            last_ts = st["data_ts"] if st else None
            older = []
            for r in sorted(h.db.list_snapshots(u, 500), key=lambda r: r["id"]):
                t_ = r["source_ts"] or r["retrieved_at"]
                if not t_ or r["id"] == getattr(latest, "snapshot_id", None):
                    continue
                dt = datetime.fromisoformat(t_)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if to_et(dt).date().isoformat() == day and dt < data_t and (last_ts is None or iso(dt) > last_ts):
                    older.append(r["id"])
            for sid in older:
                snap = h.db.load_snapshot(u, sid)
                if not snap or not snap.spot:
                    continue
                tok = h.as_of.set((snap, snap.retrieved_at or snap.source_ts))
                try:
                    process(u, snap, light=True)
                except HTTPException:
                    pass
                except Exception:
                    log.exception("tv replay %s snapshot %s", u, sid)
                finally:
                    h.as_of.reset(tok)
            return process(u, latest)

    def alert(u, events):
        """Desktop notification + sound for one batch of changes (one notification per batch, not per level)."""
        a = load_alert_settings()
        if not a["on"] or not events:
            return
        want = [e for e in events if a["which"] == "all" or (a["which"] == "important" and e["tier"] >= 1) or (a["which"] == "gex" and e["tier"] == 2)]
        if not want:
            return
        tier = max(e["tier"] for e in want)
        ng = sum(1 for e in want if e["ind"] == "gex")
        title = (f"Q DATA {u.lstrip('_')}: GEX levels changed" if ng else f"Q DATA {u.lstrip('_')}: levels changed") + f" ({len(want)})"
        body = "; ".join(e["text"] for e in sorted(want, key=lambda e: -e["tier"])[:3]) + (f"; +{len(want) - 3} more" if len(want) > 3 else "")
        body += ". Copy " + ("GEX" if ng and ng == len(want) else "GEX and Levels" if ng else "Levels") + " in Q DATA and paste."
        notify.send(title, body, tier, sound=a["sound"], popup=a["notify"])

    def loop():
        while True:
            for u in list(h.settings.underlyings):
                try:
                    alert(u, track(u))
                except HTTPException:
                    pass
                except Exception:
                    log.exception("tv tracker %s", u)
            time.sleep(20)

    def start_thread():
        running["thread"], running["provider"] = True, h.settings.provider          # it follows the default data source only
        threading.Thread(target=loop, name="tv-tracker", daemon=True).start()

    def sync(u):
        """Pages bring the tracker up to date themselves only when the background tracker is not running (tests, plain server);
        otherwise they read what it has stored, so a long first replay of the day never makes a page wait."""
        if not running["thread"] or h.settings.provider != running.get("provider"):
            track(u)

    app.state.start_tv_tracker = start_thread              # started by main.py and the desktop app next to the collectors

    # ---- levels of an earlier day, for backtesting on TradingView (1.29.0) ---------------------------------------------
    GEX_CATS = {"gamma_flip": "Gamma flip", "gex0_flip": "0DTE flip", "call_wall": "Call wall", "put_wall": "Put wall",
                "gex0_call_wall": "0DTE call wall", "gex0_put_wall": "0DTE put wall", "gex_concentration": "Large modeled GEX",
                "gex_call_zone": "Call wall zones", "gex_put_zone": "Put wall zones", "gex_pos_zone": "GEX zones", "gex_neg_zone": "GEX zones"}

    def day_bounds(day):
        d = date.fromisoformat(day)
        a = datetime.combine(d, dtime(0, 0), tzinfo=ET)
        return iso(a), iso(a + timedelta(days=1)), a

    def runs_from_history(u, day):
        """Days from before the tracker existed (before 1.24.0): the GEX levels the collector logged every snapshot, with the time each
        one first and last showed. No zone bands or HOLD / BREAK reads were saved back then."""
        with h.db.conn() as cn:
            rows = [dict(r) for r in cn.execute("SELECT * FROM level_runs WHERE underlying=? AND session_date=? ORDER BY first_seen", (u, day))]
        out = []
        for r in rows:
            cat = r["category"] or ""
            if cat not in GEX_CATS and not cat.startswith("gex"):
                continue
            kind = GEX_CATS.get(cat) or r["label"]
            out.append({"ind": "gex", "sec": tv.gex_section(kind), "kind": kind, "label": r["label"], "value": r["value"], "low": None, "high": None,
                        "first_ts": r["first_seen"], "last_ts": r["last_seen"], "end_ts": None if r["active"] else r["last_seen"], "prev": None,
                        "active": 1 if r["active"] else 0, "live": 0, "read": "-", "tip": r["label"], "short": "", "style": "solid"})
        return out

    def day_runs(u, ind, day):
        """(runs, exact). exact = the very runs the indicator got that day."""
        db_init()
        if ind == "all":
            runs = runs_today(u, "gex", day) + [dict(r, sec=int(r["sec"]) + ALL_LV_OFFSET) for r in runs_today(u, "lv", day)]
        else:
            runs = runs_today(u, ind, day)
        if runs:
            return runs, True
        if ind in ("gex", "all"):
            runs = runs_from_history(u, day)
            for r in runs:
                r["first_ts_ms"], r["end_ts_ms"] = ms(r["first_ts"]), ms(r["end_ts"])
            return runs, False
        return [], False

    def day_converter(u, day):
        """(convert, method, mapped, root): index price -> that day's futures price."""
        snap = h.snapshot(u)
        _m, _, now = h.meta(snap, {"convention": "standard"})
        to_f, finfo = h.futures_converter(u, snap, now)
        root = finfo.get("root")
        a, b, _ = day_bounds(day)
        saved = [r for r in h.db.metric_series(u, "fut_ratio", since=a) if r["t"] < b]
        if saved:
            k = saved[-1]["value"]
            return (lambda v: v * k), f"{root} ratio Q DATA saved that day", True, root
        if u in SAME_SCALE and root:                               # an option chain of that day is still stored: the implied fair value
            for r in sorted(h.db.list_snapshots(u, 500), key=lambda r: -r["id"]):
                t_ = r["source_ts"] or r["retrieved_at"]
                if t_ and a <= iso(parse_ts(t_)) < b:
                    s = h.db.load_snapshot(u, r["id"])
                    if s and s.spot:
                        st = parse_ts(t_)
                        iv = implied_forward_ratio(s.contracts, s.spot, st, contract_expiry(h.settings.futures_contracts.get(root, ""), st.date()))
                        if iv:
                            k = iv["ratio"]
                            return (lambda v: v * k), f"{root} fair value from that day's options (estimated)", True, root
                    break
        if not (to_f and snap.spot and to_f(snap.spot)):
            return (lambda v: v), f"{u.lstrip('_')} units: no {root or 'futures'} price saved, use Shift", False, root
        k_now = to_f(snap.spot) / snap.spot                       # today's ratio, with the carry that has run off since that day put back
        days = (to_et(snap.source_ts or snap.retrieved_at).date() - date.fromisoformat(day)).days
        k = k_now * math.exp(CARRY * days / 365.0)
        return (lambda v: v * k), f"{root} estimated from today's basis (check one level, use Shift if off)", True, root

    BT_HIST_PER_KIND = 200   # a backtest copy keeps every run of the day (size is still capped by MAX_CHARS)

    def past_levels(u, ind, prefs, day):
        runs, exact = day_runs(u, ind, day)
        if not runs:
            raise HTTPException(404, {"reason": f"Q DATA has no stored levels for {day}. It only has days it was running for."})
        conv, method, mapped, root = day_converter(u, day)
        _a, _b, start = day_bounds(day)
        last = max((ms(r.get("last_ts")) or r["first_ts_ms"] for r in runs), default=0)
        bt_end = int((start + timedelta(hours=17)).timestamp() * 1000)    # the end of that day's CME session (5 pm ET)
        rows = [("Backtest", f"levels from {day}"), ("Prices", method),
                ("Saved", "exact, as Q DATA showed them that day" if exact else "older day: no zones or reads saved")]
        made = "backtest " + day
        sym = f"{u.lstrip('_')} -> {root}" if mapped else u.lstrip("_")
        j = tv.build_text(ind, runs, conv, made, day, sym, method, last, rows, [], prefs, bt_end_ms=bt_end, hist_per_kind=BT_HIST_PER_KIND)
        j.update({"ind": ind, "title": NAMES[ind], "mapped": mapped, "data_as_of": datetime.fromtimestamp(last / 1000, timezone.utc).isoformat() if last else None,
                  "made": made, "heat": 0, "day": day, "exact": exact, "backtest": True, "prices": method, "catching_up": False})
        return j

    @app.get("/api/tv/days")
    def tv_days(underlying: str, ind: str = "gex"):
        """Days with stored levels, newest first: exact (tracker runs, 1.24.0+) or from the collector's level log (older)."""
        u = h.underlying_ok(underlying)
        db_init()
        with h.db.conn() as cn:
            exact = {r[0]: r[1] for r in cn.execute("SELECT day, COUNT(*) FROM tv_runs WHERE underlying=? AND ind=? GROUP BY day", (u, ind if ind != "all" else "gex"))}
            older = {}
            if ind in ("gex", "all"):
                for r in cn.execute("SELECT session_date, category FROM level_runs WHERE underlying=?", (u,)):
                    if (r[1] or "").startswith("gex") or r[1] in GEX_CATS:
                        older[r[0]] = older.get(r[0], 0) + 1
        snap = h.snapshot(u)
        cur = to_et(snap.source_ts or snap.retrieved_at).date().isoformat() if snap else None
        days = sorted((set(exact) | set(older)) - {cur}, reverse=True)       # the current day is the normal copy button
        return {"current": cur, "days": [{"day": d, "exact": d in exact, "levels": exact.get(d) or older.get(d, 0),
                                          "weekday": date.fromisoformat(d).strftime("%a")} for d in days]}

    # ---- Level drift (1.53.0): every level as a moving line through the day, on the same clock as price --------------------
    def nq_candles(u, d, px, first, end):
        """(candles, minutes per candle, NQ per index point or None) for one day, from an hour before `first` or 9:30 to half an hour after `end`."""
        _a, b, start = day_bounds(d)
        sec = lambda t: parse_ts(t).timestamp()
        lo, hi = min(sec(first), sec(iso(start + timedelta(hours=9, minutes=30)))) - 3600, min(sec(end) + 1800, sec(b))
        bars, step = nq_bars.load([getattr(h, "primary_db", None) or h.db, h.db], int(lo // 60), int(hi // 60) + 1)
        a_, z_ = iso(start + timedelta(hours=9, minutes=31)), iso(datetime.combine(date.fromisoformat(d), market.close_time(date.fromisoformat(d)), tzinfo=ET) - timedelta(minutes=1))
        return bars, step, nq_bars.measured_ratio(bars, step, [(sec(t), p) for t, p in px if a_ <= t < z_ and t <= end])

    fits = {}                                              # the market-type model of a day is fitted once: it only uses the days before it

    def market_type(d):
        """Quiet / trending / expanding through one day (1.56.0): {"names", "spans": [[start, end, state]], "days"} or {"reason"}."""
        _a, _b, start = day_bounds(d)
        m0 = int(start.timestamp() // 60)
        slots = nq_bars.fives([getattr(h, "primary_db", None) or h.db, h.db], m0 - 16 * 1440, m0 + 1440)
        rd = dreg.readings(slots)
        before = [rd[x] for x in sorted(rd) if x < d]
        key = (d, sum(len(x) for x in before))
        if key not in fits:
            fits.clear()
            fits[key] = dreg.fit(before)
        if not fits[key]:
            return {"spans": [], "reason": f"it needs {dreg.MIN_DAYS} earlier sessions of NQ candles, and Q DATA has {len(before)}"}
        at = lambda m: iso(datetime.fromtimestamp(m * 60, timezone.utc))
        return {"names": dreg.NAMES, "days": fits[key]["days"], "spans": [[at(x), at(y), s_] for x, y, s_ in dreg.spans(dreg.read(fits[key], rd.get(d, [])))]}

    def candle_rows(bars):
        return [[iso(datetime.fromtimestamp(m * 60, timezone.utc)), o_, h_, l_, c_] for m, o_, h_, l_, c_ in bars]

    @app.get("/api/charts/candles")
    def candles(underlying: str, day: str | None = None):
        """NQ as traded for the map charts, and the measured NQ-per-index-point ratio that puts their levels on the same scale."""
        u = h.underlying_ok(underlying)
        none = {"available": False, "candles": [], "candle_minutes": 1, "ratio": None}
        if FUTURES_FOR.get(u) != "NQ":
            return none
        rows = [(iso(t), r["price"]) for r in h.db.price_history(u, 20000) if (t := parse_ts(r["source_ts"] or r["retrieved_at"]))]
        if not rows:
            return none
        try:
            d = date.fromisoformat(day).isoformat() if day else to_et(parse_ts(max(rows)[0])).date().isoformat()
        except ValueError:
            raise HTTPException(422, "day must be YYYY-MM-DD")
        a, b, _s = day_bounds(d)
        px = sorted(x for x in rows if a <= x[0] < b)
        if not px:
            return none
        bars, step, k = nq_candles(u, d, px, px[0][0], px[-1][0])
        return {"available": True, "day": d, "candles": candle_rows(bars), "candle_minutes": step, "ratio": k} if bars and k else none

    @app.get("/api/charts/drift")
    def drift(underlying: str, day: str | None = None, scope: str = "all"):
        u = h.underlying_ok(underlying)
        if scope not in ("all", "0dte"):
            raise HTTPException(422, "scope must be all or 0dte")
        zero = scope == "0dte"
        db_init()
        with h.db.conn() as cn:
            stamps = [r[0] for r in cn.execute("SELECT DISTINCT substr(calculated_at,1,13) FROM analytics WHERE underlying=? AND name='gex_profile'", (u,))]
        days = sorted({to_et(parse_ts(x + ":00:00+00:00")).date().isoformat() for x in stamps}, reverse=True)[:40]
        if not days:
            return {"available": False, "days": [], "reason": "Nothing stored yet. The lines start with the first data Q DATA collects."}
        try:
            d = date.fromisoformat(day).isoformat() if day else days[0]
        except ValueError:
            raise HTTPException(422, "day must be YYYY-MM-DD")
        try:
            if d == days[0]:
                sync(u)
        except HTTPException:
            pass
        a, b, start = day_bounds(d)
        with h.db.conn() as cn:
            names = ["gex0_profile" if zero else "gex_profile", "imap_profile", *lm.SINGLES]
            recs = [dict(r) for r in cn.execute(f"SELECT snapshot_id, name, value, detail, calculated_at FROM analytics WHERE underlying=? AND calculated_at>=? AND calculated_at<? "
                                                f"AND name IN ({','.join('?' * len(names))}) ORDER BY id", (u, a, iso(start + timedelta(days=1, hours=1)), *names))]
            prices = [dict(r) for r in cn.execute("SELECT price, COALESCE(source_ts, retrieved_at) t, retrieved_at r FROM prices WHERE symbol=? AND retrieved_at>=? ORDER BY id", (u, a))]
            runs = [dict(r) for r in cn.execute("SELECT * FROM tv_runs WHERE underlying=? AND day=? AND ind='lv'", (u, d)) if r["sec"] in lm.SECTIONS]
            paths = {}
            for r in cn.execute("SELECT p.* FROM tv_path p JOIN tv_runs r ON r.id=p.run_id WHERE r.underlying=? AND r.day=? AND r.ind='lv'", (u, d)):
                paths.setdefault(r["run_id"], []).append((r["ts"], r["value"]))
        at = clock(h.db, u, a)
        px = sorted({norm(p["t"]): p["price"] for p in prices if p["t"] and a <= norm(p["t"]) < b}.items())
        pt = [x[0] for x in px]
        spot_at = lambda t: px[max(0, bisect_right(pt, t) - 1)][1] if px else None
        frames, singles, seen = {m: {} for m in lm.PROFILES}, {}, set()
        for r in recs:
            t = at(r["snapshot_id"], r["calculated_at"])
            if not a <= t < b:
                continue
            seen.add(t)
            if r["name"].endswith("_profile"):
                det = json.loads(r["detail"]) if r["detail"] else []
                for m in (["gex"] if r["name"] != "imap_profile" else [x for x in lm.PROFILES if x != "gex"]):
                    frames[m][t] = lm.centers(lm.profile_rows(m, det, zero), spot_at(t))
            elif r["value"] is not None:
                singles.setdefault(r["name"], {})[t] = r["value"]
        if not seen:
            return {"available": False, "days": days, "day": d, "reason": f"No levels stored for {d}. Q DATA only has days it was running for."}
        lines = []
        for m, fr in frames.items():
            _n, pos, pc, neg, nc = lm.PROFILES[m]
            for x in lm.join(sorted(fr.items())):
                up = x["side"] == "positive"
                lines.append({"fam": m, "name": pos if up else neg, "color": pc if up else nc, "active": x["active"], "dash": "solid",
                              "t": [p[0] for p in x["pts"]], "v": [p[1] for p in x["pts"]], "k": [p[2] for p in x["pts"]], "h": [p[3] for p in x["pts"]]})
        end = max(seen)
        for k, vals in singles.items():
            if zero and k in ("gamma_flip", "call_wall", "put_wall"):
                continue
            fam, name, col = lm.SINGLES[k]
            it = sorted(vals.items())
            lines.append({"fam": fam, "name": name, "color": col, "active": it[-1][0] >= end, "dash": "dash" if fam == "em" else "solid",
                          "t": [x[0] for x in it], "v": [x[1] for x in it], "k": None})
        for x in lm.chain_runs([r for r in runs if "straddle (nearest" not in r["kind"].lower()], paths):
            fam, col = lm.SECTIONS[x["sec"]]
            lines.append({"fam": fam, "name": x["label"], "color": col, "active": x["active"], "dash": "dash", "t": [norm(p[0]) for p in x["pts"]], "v": [p[1] for p in x["pts"]], "k": None})
        # futures prices, and the price line stops where the levels stop, so both are on one clock
        try:
            conv, method, mapped, root = day_converter(u, d)
        except HTTPException:
            conv, method, mapped, root = (lambda v: v), f"{u.lstrip('_')} units", False, None
        price, bars, step = [(t, conv(p)) for t, p in px if t <= end], [], 1
        if FUTURES_FOR.get(u) == "NQ":                          # 1.54.0: real NQ candles, and the levels moved to NQ by what the two traded at in the same minutes
            bars, step, k = nq_candles(u, d, px, min(seen), end)
            if k and (not mapped or abs(k / conv(1.0) - 1) < 0.02):
                conv, method, mapped, root = (lambda v: v * k), "NQ measured against the index in the same minutes", True, "NQ"
                price = [(t, conv(p)) for t, p in px if t <= end]
            if not mapped:
                bars = []                                      # levels in index points and candles in NQ points do not belong on one chart
        if bars:
            price = [(iso(datetime.fromtimestamp((m + step) * 60, timezone.utc)), c_) for m, _o, _h, _l, c_ in bars]
        pser = ([x[0] for x in price], [x[1] for x in price])
        ago = iso(parse_ts(end) - timedelta(hours=1))
        out = []
        for x in lines:
            x["v"] = [round(conv(v), 2) for v in x["v"]]
            x["k"] = [round(conv(v), 2) for v in x["k"]] if x["k"] else None
            hs = [conv(q) - conv(0.0) for q in x.pop("h")] if x.get("h") else None
            x["band"], x["boxes"] = lm.band(x["t"], x["v"], hs), lm.boxes(x["t"], x["v"], hs)
            out.append(lm.finish(x, pser, ago))
        have = {x["fam"] for x in out}
        unit = root if mapped else u.lstrip("_")
        return {"available": True, "days": days, "day": d, "scope": scope, "units": unit, "mapped": mapped, "method": method, "as_of": end, "times": sorted(seen),
                "price": {"t": pser[0], "v": [round(v, 2) for v in pser[1]], "traded": bool(bars)},
                "candles": candle_rows(bars), "candle_minutes": step, "market": market_type(d) if bars else {"spans": [], "reason": ""},
                "families": [{"key": k, "name": n, "lines": sum(1 for x in out if x["fam"] == k)} for k, n in lm.FAMILIES if k in have],
                "missing": [n for k, n in lm.FAMILIES if k not in have], "lines": out}

    # ---- endpoints ---------------------------------------------------------------------------------------------------
    def runs_today(u, ind, day):
        with h.db.conn() as cn:
            rows = [dict(r) for r in cn.execute("SELECT * FROM tv_runs WHERE underlying=? AND day=? AND ind=?", (u, day, ind))]
        for r in rows:
            r["first_ts_ms"], r["end_ts_ms"] = ms(r["first_ts"]), ms(r["end_ts"])
        return rows

    def levels(u, ind, prefs=None, history=True, day=None, extra=None, tag=None, extra_rows=None, sec_map=None):
        """extra: more runs (the Key levels, for a combined indicator) added to All Tabs, minus any already there. tag: the ind written in the text."""
        if ind not in NAMES:
            raise HTTPException(422, "ind must be gex, lv or all")
        u = h.underlying_ok(u)
        if day:
            try:
                day = date.fromisoformat(day).isoformat()
            except ValueError:
                raise HTTPException(422, "day must be YYYY-MM-DD")
            snap0 = h.snapshot(u)
            if day != to_et(snap0.source_ts or snap0.retrieved_at).date().isoformat():
                return past_levels(u, ind, prefs, day)
        sync(u)
        snap = h.snapshot(u)
        m, _, now = h.meta(snap, {"convention": "standard"})
        data_t = snap.source_ts or snap.retrieved_at
        day = to_et(data_t).date().isoformat()
        to_f, finfo = h.futures_converter(u, snap, now)
        mapped = bool(to_f and to_f(snap.spot) is not None)
        conv = (lambda v: None if v is None else to_f(v)) if mapped else (lambda v: v)
        if ind == "all":                                      # All Tabs: the GEX runs, then the Levels runs with their sections moved past GEX's
            runs = runs_today(u, "gex", day) + [dict(r, sec=int(r["sec"]) + ALL_LV_OFFSET) for r in runs_today(u, "lv", day)]
        else:
            runs = runs_today(u, ind, day)
        if sec_map:                                           # the combined indicators number their sections their own way
            runs = [dict(r, sec=sec_map(int(r["sec"]))) for r in runs]
        if not history:
            runs = [r for r in runs if r["active"]]
        if extra:
            cur = [r for r in runs if r["active"]]
            runs = runs + [x for x in extra if not any(int(r["sec"]) == int(x["sec"]) and tv.same_level(float(r["value"]), float(x["value"])) for r in cur)]
        root = finfo.get("root")
        units = f"ESTIMATED {root} points (from {m['underlying']})" if mapped else f"{m['underlying']} units: no {root or 'futures'} price or basis saved, use the offset"
        made = to_et(now).strftime("%Y-%m-%d %H:%M ET")
        rows = [("Data as of", to_et(data_t).strftime("%b %d, %I:%M %p ET")), ("Copied", to_et(now).strftime("%b %d, %I:%M %p ET")),
                ("Prices", f"{root} (estimated)" if mapped else m["underlying"])] + list(extra_rows or [])
        heat = []
        if ind in ("lv", "all"):
            c = q.context(u, "standard")
            heat = [{**x, "price": conv(x["price"]), "low": conv(x["low"]), "high": conv(x["high"])} for x in heat_rows(c, u)]
            heat = [x for x in heat if x["price"] is not None]
        gexp = []
        if ind in ("gex", "all"):                             # every strike's GEX, not just the biggest few (1.37.0)
            gexp = tv.gex_profile(an.gex_by_strike(snap.contracts, snap.spot, now, "standard")["strikes"], snap.spot, conv)
            if gexp:
                rows = rows + [("GEX by strike", f"{len(gexp)} strikes, {gexp[0]['price']:,.0f} to {gexp[-1]['price']:,.0f}")]
        j = tv.build_text(tag or ind, runs, conv, made, day, f"{u.lstrip('_')} -> {root}" if mapped else u.lstrip("_"), units, ms(iso(data_t)), rows, heat, prefs,
                          gexp=gexp)
        with h.db.conn() as cn:
            st = cn.execute("SELECT snapshot_id FROM tv_state WHERE underlying=?", (u,)).fetchone()
        j["catching_up"] = not st or st["snapshot_id"] != getattr(snap, "snapshot_id", None)
        j.update({"ind": ind, "title": NAMES[ind], "mapped": mapped, "data_as_of": iso(data_t), "made": made, "heat": len(heat)})
        return j

    @app.get("/api/tv/levels")
    def tv_levels_get(underlying: str, ind: str = "gex", history: bool = True, day: str | None = None):
        return levels(underlying, ind, None, history, day)

    @app.post("/api/tv/levels")
    def tv_levels_post(underlying: str, ind: str = "gex", history: bool = True, day: str | None = None, body: dict = Body(default={})):
        return levels(underlying, ind, (body or {}).get("prefs"), history, day)

    @app.get("/api/tv/script")
    def tv_script(ind: str = "gex"):
        if ind not in NAMES:
            raise HTTPException(422, "ind must be gex, lv or all")
        return {"code": build_script(ind), "title": NAMES[ind], "filename": FILES[ind]}

    # Q DATA All Tabs (1.25.0): built on the same script as GEX and Levels, with every section of both in one indicator
    @app.get("/api/tv/alltabs/script")
    def alltabs_script():
        return {"code": build_script("all"), "title": NAMES["all"], "filename": FILES["all"],
                "note": "Add this to TradingView once (Pine Editor > new script > select all > paste > Save > Add to chart). Then paste the levels from Q DATA into its first setting."}

    @app.post("/api/tv/alltabs/levels")
    def alltabs_levels(underlying: str, history: bool = True, body: dict = Body(default={})):
        return levels(underlying, "all", (body or {}).get("prefs"), history)

    # ---- Q DATA Key Levels (1.28.0): exactly what the Key levels tab shows, as paste-in text for its own indicator ------------
    # ---- Strat QS (1.31.0): the Q DATA Gamma Strategy, a Pine strategy fed by the GEX and Levels copies ---------------------
    @app.get("/api/tv/strat/script")
    def strat_script():
        return {"code": strat_qs.CODE, "title": strat_qs.NAME, "filename": strat_qs.FILE,
                "note": "Add this to TradingView once (Pine Editor > new script > select all > paste > Save > Add to chart). "
                        "Then on the Strat QS tab copy the GEX levels and the Levels into its two paste boxes."}

    @app.get("/api/tv/keylevels/script")
    def keylevels_script():
        return {"code": build_script("kl"), "title": KL_NAME, "filename": KL_FILE,
                "note": "Add this to TradingView once (Pine Editor > new script > select all > paste > Save > Add to chart). "
                        "Then on the Key levels tab click Copy Key levels and paste into its first setting."}

    def kl_runs(u, convention="standard", method="auto", categories=None, top=2, expiration=None, by_expiry=0, mid=0, moves=0, key=0, near=0, quota=None, iv=0):
        """The Key levels tab's levels as runs (index prices, with their reads), and what the selection shows."""
        j = h.levels_payload(u, convention, method, None, top, expiration, by_expiry, mid, moves, key, near, quota, iv)
        key_mode = j["selection"]["mode"] != "all"
        rows_in = j["zones"] if key_mode else j["levels"]
        if categories and not key_mode:                                   # the families switched on in the tab
            keep = set(categories.split(","))
            rows_in = [x for x in rows_in if x["category"] in keep]
        snap = h.snapshot(u)
        m, _, now = h.meta(snap, {"convention": convention})
        data_t = snap.source_ts or snap.retrieved_at
        data_ms = ms(iso(data_t))
        # what price should do at each level: the same reads as the other indicators (gamma regime + dealer gamma at the level)
        c = q.context(u, convention)
        z = c["z"]
        pb = qt.gamma_playbook(z, snap.spot, c["open"], c["sig_open"], c["gamma_series"], c["sig_rem"])
        gf = an.gamma_flip(snap.contracts, snap.spot, now, convention)
        flips = [z.get("flip") if z.get("available") else None, gf["flip"] if gf["found"] else None]
        strikes = an.gex_by_strike(snap.contracts, snap.spot, now, convention)["strikes"]
        near_s = [s for s in strikes if abs(s["strike"] - snap.spot) <= 0.03 * snap.spot]
        scale = max((abs(bh.local_gex(near_s, s["strike"], snap.spot)) for s in near_s), default=0.0)
        runs = []
        for x in rows_in:
            v = x.get("value")
            if v is None or v <= 0:
                continue
            cat = x.get("category") or "custom"
            name = CAT.get(cat, (x.get("label") or "Level",))[0]
            members = [mm.get("category") for mm in (x.get("inputs") or {}).get("members", []) if mm.get("category")]
            call, why, _s, _g = bh.call_for({"value": v, "category": tv.call_category(name) if cat not in ("gamma_flip", "gex0_flip") else "gamma_flip",
                                             "members": members}, pb["state"], snap.spot, flips, strikes, scale)
            mem = "; ".join(f"{mm.get('label')} {mm.get('value', 0):,.0f}" for mm in (x.get("inputs") or {}).get("members", [])[:4]) if key_mode else ""
            tip = (why or "") + (f" Lines up here: {mem}." if mem else "")
            short, _long = help_for(name)
            sec_ = tv.kl_section(cat, name)
            lo_, hi_ = x.get("low"), x.get("high")
            if sec_ < len(tv.GEX_SECTIONS) and (lo_ is None or hi_ is None or hi_ <= lo_):      # 1.40.0: GEX zones from the GEX profile
                bd = tv.gex_band(v, strikes)
                if bd:
                    lo_, hi_ = bd
            if sec_ in (2, 3):          # 1.41.0: GEX zones a bit bigger
                lo_, hi_ = tv.gex_widen(v, lo_, hi_, strikes)
            runs.append({"active": 1, "live": 0, "kind": name, "sec": sec_, "label": x.get("label") or name, "value": float(v),
                         "low": lo_, "high": hi_, "first_ts_ms": ms(x.get("first_seen")) or data_ms, "end_ts_ms": 0,
                         "read": tv.READ.get(call, "-"), "prev": None, "tip": tip.strip() or x.get("label") or name, "short": short or "",
                         "style": CAT.get(cat, ("", "", "solid"))[2]})
        sel = j["selection"]
        shown = ("All levels" if sel["mode"] == "all" else f"Key levels: top {sel['n']}" if sel["mode"] == "key" else
                 f"Nearest {sel['n']}" if sel["mode"] == "nearest" else "Per-type counts")
        return runs, shown

    @app.post("/api/tv/keylevels/levels")
    def keylevels_levels(underlying: str, convention: str = "standard", method: str = "auto", categories: str | None = None,
                         top: int = Query(2, ge=1, le=10), expiration: str | None = None, by_expiry: int = Query(0, ge=0, le=8),
                         mid: int = Query(0, ge=0, le=3), moves: int = Query(0, ge=0, le=8), key: int = Query(0, ge=0, le=25),
                         near: int = Query(0, ge=0, le=60), quota: str | None = None, iv: int = Query(0, ge=0, le=20), body: dict = Body(default={})):
        u = h.underlying_ok(underlying)
        runs, shown = kl_runs(u, convention, method, categories, top, expiration, by_expiry, mid, moves, key, near, quota, iv)
        snap = h.snapshot(u)
        m, _, now = h.meta(snap, {"convention": convention})
        data_t = snap.source_ts or snap.retrieved_at
        data_ms = ms(iso(data_t))
        to_f, finfo = h.futures_converter(u, snap, now)
        mapped = bool(to_f and to_f(snap.spot) is not None)
        conv = (lambda v: None if v is None else to_f(v)) if mapped else (lambda v: v)
        root = finfo.get("root")
        units = f"ESTIMATED {root} points (from {m['underlying']})" if mapped else f"{m['underlying']} units: no {root or 'futures'} price or basis saved, use the offset"
        made = to_et(now).strftime("%Y-%m-%d %H:%M ET")
        info = [("Data as of", to_et(data_t).strftime("%b %d, %I:%M %p ET")), ("Copied", to_et(now).strftime("%b %d, %I:%M %p ET")),
                ("Prices", f"{root} (estimated)" if mapped else m["underlying"]), ("Showing", shown)]
        day = to_et(data_t).date().isoformat()
        gexp = tv.gex_profile(an.gex_by_strike(snap.contracts, snap.spot, now, convention)["strikes"], snap.spot, conv)
        if gexp:
            info.append(("GEX by strike", f"{len(gexp)} strikes, {gexp[0]['price']:,.0f} to {gexp[-1]['price']:,.0f}"))
        out = tv.build_text("kl", runs, conv, made, day, f"{u.lstrip('_')} -> {root}" if mapped else u.lstrip("_"), units, data_ms, info, None,
                            (body or {}).get("prefs"), gexp=gexp)
        out.update({"ind": "kl", "title": KL_NAME, "mapped": mapped, "data_as_of": iso(data_t), "made": made, "heat": 0, "showing": shown})
        return out

    # ---- Combined per-ticker indicators (1.34.0): Q DATA NDX, Q DATA QQQ, Q DATA SPX -----------------------------------------
    # One paste-in each: every All Tabs section (GEX + every tab's levels) plus the Key levels tab's levels, minus duplicates.
    def combo_ticker(ticker: str) -> str:
        t = (ticker or "").upper().lstrip("_")
        if t not in COMBO_TICKERS:
            raise HTTPException(422, "ticker must be NDX, QQQ or SPX")
        return t

    @app.get("/api/tv/combo/script")
    def combo_script(ticker: str = "NDX"):
        t = combo_ticker(ticker)
        return {"code": build_script("combo", t), "title": f"Q DATA {t}", "filename": f"qdata_{t.lower()}_combined_paste_in.pine", "ticker": t,
                "note": f"Add this to TradingView once (Pine Editor > new script > select all > paste > Save > Add to chart). "
                        f"Then in Q DATA click Copy {t} combined and paste into its first setting. It only accepts {t} levels."}

    @app.get("/api/tv/daymap/script")
    def daymap_script():
        """Q DATA Day Map (1.38.0): every GEX strike, the key levels of the day and the straddle. Takes the combined copy."""
        return {"code": tv_daymap.build_daymap_script(), "title": tv_daymap.NAME, "filename": tv_daymap.FILE}

    def act_stack_runs(u, convention="standard"):
        """Stacked levels from the Activity heatmap's All measures (combined) view (1.40.0): each hot spot where the measures pile up,
        as a zone over its strikes, with how many measures have their own hot spot or center there. Index prices."""
        snap = h.snapshot(u)
        _m, _, now = h.meta(snap, {"convention": convention})
        data_ms = ms(iso(snap.source_ts or snap.retrieved_at))
        try:
            comb = act_all(u, snap, now, 8)
        except Exception:
            log.exception("tv: activity stack failed")
            return []
        c = q.context(u, convention)
        pb = qt.gamma_playbook(c["z"], snap.spot, c["open"], c["sig_open"], c["gamma_series"], c["sig_rem"])
        gf = an.gamma_flip(snap.contracts, snap.spot, now, convention)
        flips = [c["z"].get("flip") if c["z"].get("available") else None, gf["flip"] if gf["found"] else None]
        strikes = an.gex_by_strike(snap.contracts, snap.spot, now, convention)["strikes"]
        near_s = [s_ for s_ in strikes if abs(s_["strike"] - snap.spot) <= 0.03 * snap.spot]
        scale = max((abs(bh.local_gex(near_s, s_["strike"], snap.spot)) for s_ in near_s), default=0.0)
        prof = dict(zip(comb.get("strikes") or [], comb.get("profile") or []))
        ks = sorted(prof)
        step = min((b - a for a, b in zip(ks, ks[1:]) if b > a), default=5.0)

        def core(k):
            """The tight core of a hot spot: its peak strike, plus up to 2 strikes each side that still hold 85% of the peak's heat."""
            pk = prof.get(k) or 0.0
            i = ks.index(k) if k in prof else None
            if i is None or pk <= 0:
                return k, k
            a = b = i
            while a > 0 and i - a < 2 and prof[ks[a - 1]] >= 0.85 * pk:
                a -= 1
            while b < len(ks) - 1 and b - i < 2 and prof[ks[b + 1]] >= 0.85 * pk:
                b += 1
            return ks[a], ks[b]

        out = []
        for i, hs in enumerate(sorted(comb.get("hot_spots") or [], key=lambda x: -x["value"])):
            lo, hi = core(hs["price"])
            here = sorted({L["name"] for L in comb.get("levels") or [] if lo - step <= L["price"] <= hi + step})
            n_ = len(here)
            call, why, _s, _g = bh.call_for({"value": hs["price"], "category": "other", "members": []}, pb["state"], snap.spot, flips, strikes, scale)
            tip = (f"Activity stack #{i + 1}: heat {hs.get('heat', 0)}/100, {hs['share'] * 100:.0f}% of all activity in view, {hs['meaning']}. "
                   + (f"{n_} measures have a level here" if n_ != 1 else "1 measure has a level here") + (f" ({', '.join(here)})" if here else "") + ". " + (why or ""))
            out.append({"active": 1, "live": 0, "kind": "Activity stack", "sec": COMBO_ACT, "label": f"Stack x{n_}" if n_ else "Stack",
                        "value": float(hs["price"]), "low": float(lo - step / 2), "high": float(hi + step / 2), "first_ts_ms": data_ms, "end_ts_ms": 0,
                        "read": tv.READ.get(call, "-"), "prev": None, "tip": tip.strip(), "short": "where every measure of the Activity heatmap piles up",
                        "style": "solid", "n": n_})
        return out

    @app.post("/api/tv/combo/levels")
    def combo_levels(ticker: str, history: bool = True, convention: str = "standard", method: str = "auto", categories: str | None = None,
                     top: int = Query(2, ge=1, le=10), expiration: str | None = None, by_expiry: int = Query(0, ge=0, le=8),
                     mid: int = Query(0, ge=0, le=3), moves: int = Query(0, ge=0, le=8), key: int = Query(0, ge=0, le=25),
                     near: int = Query(0, ge=0, le=60), quota: str | None = None, body: dict = Body(default={})):
        t = combo_ticker(ticker)
        u = COMBO_TICKERS[t]
        try:
            h.underlying_ok(u)
        except HTTPException:
            raise HTTPException(404, {"reason": f"{t} options are not in Q DATA's symbol list. Add {u} to CBOE_UNDERLYINGS in the settings file."})
        try:
            kl, shown = kl_runs(u, convention, method, categories, top, expiration, by_expiry, mid, moves, key, near, quota)
        except HTTPException:
            kl, shown = [], "none (no Key levels yet)"
        kl = [dict(x, sec=combo_sec_kl(int(x["sec"]))) for x in kl]
        act = act_stack_runs(u, convention)
        j = levels(u, "all", (body or {}).get("prefs"), history, extra=kl + act, tag="combo",
                   extra_rows=[("Key levels", shown), ("Activity stack", f"{len(act)} areas (all measures combined)")], sec_map=combo_sec_all)
        j.update({"ind": "combo", "title": f"Q DATA {t}", "ticker": t, "key_levels": len(kl), "activity_stack": len(act)})
        return j

    # ---- Q DATA Pro (1.43.0): one clean indicator, a part per symbol, each part only draws on its own chart -------------------
    pro_cache = {}

    def pro_ticker(ticker: str) -> str:
        t = (ticker or "").upper().lstrip("_")
        if t not in pro.TICKERS:
            raise HTTPException(422, "ticker must be NDX, QQQ or SPX")
        return t

    @app.get("/api/tv/pro/script")
    def pro_script():
        return {"code": pro_pine.CODE, "title": pro_pine.NAME, "filename": pro_pine.FILE, "version": pro.VERSION,
                "note": "Add this to TradingView once (Pine Editor > new script > select all > paste > Save > Add to chart). "
                        "Then copy each symbol's levels from Q DATA into its own box. Each box only draws on its own chart."}

    def older_snapshot(u, snap, minutes):
        """The newest stored snapshot of the same day that is at least `minutes` older than snap (cached by id)."""
        ref = snap.source_ts or snap.retrieved_at
        day = to_et(ref).date()
        cut = ref - timedelta(minutes=minutes)
        try:
            rows = h.db.list_snapshots(u, 400)
        except Exception:
            return None
        for r in rows:
            t = parse_ts(r.get("source_ts") or r.get("retrieved_at"))
            if t is None or to_et(t).date() != day or t > cut or r["id"] == getattr(snap, "snapshot_id", None):
                continue
            key = (h.settings.provider, u, r["id"])          # QQQ and SPX come from Cboe and Alpaca, with ids of their own
            if key not in pro_cache:
                if len(pro_cache) > 6:
                    pro_cache.clear()
                pro_cache[key] = h.db.load_snapshot(u, r["id"])
            return pro_cache[key]
        return None

    def pro_zones(u, t, convention="standard", recent_min=30, stack_min=pro.STACK_MIN):
        """Every layer of Q DATA Pro for one symbol, in INDEX prices, plus the info rows."""
        snap = h.snapshot(u)
        _m, _, now = h.meta(snap, {"convention": convention})
        data_t = snap.source_ts or snap.retrieved_at
        data_ms = ms(iso(data_t))
        spot = snap.spot
        c = q.context(u, convention)
        z0 = c["z"]
        pb = qt.gamma_playbook(z0, spot, c["open"], c["sig_open"], c["gamma_series"], c["sig_rem"])
        gf = an.gamma_flip(snap.contracts, spot, now, convention)
        flips = [z0.get("flip") if z0.get("available") else None, gf["flip"] if gf["found"] else None]
        strikes = an.gex_by_strike(snap.contracts, spot, now, convention)["strikes"]
        near_s = [s for s in strikes if abs(s["strike"] - spot) <= 0.03 * spot]
        scale = max((abs(bh.local_gex(near_s, s["strike"], spot)) for s in near_s), default=0.0)
        ks = sorted({s["strike"] for s in strikes if s.get("strike")})
        out, info = [], []

        def read(v, cat="other", members=()):
            call, why, _s, _g = bh.call_for({"value": v, "category": cat, "members": list(members)}, pb["state"], spot, flips, strikes, scale)
            return tv.READ.get(call, "-"), why or ""

        def add(layer, v, lo, hi, label, tip="", strength=0.0, cat="other", rd=None):
            if v is None or v <= 0:
                return
            r_, why = (rd, "") if rd else read(v, cat)
            out.append({"layer": layer, "mid": float(v), "low": lo, "high": hi, "read": r_, "strength": strength, "label": label,
                        "tip": (tip + (" " + why if why else "")).strip(), "start": data_ms})

        def gexz(v, lo=None, hi=None, reach=1):
            if lo is None or hi is None or hi <= lo:
                bd = tv.gex_band(v, strikes, reach=reach)
                lo, hi = bd if bd else (None, None)
            return tv.gex_widen(v, lo, hi, strikes)

        # gamma flip
        if gf["found"] and gf.get("flip"):
            add("FL", gf["flip"], None, None, "GAMMA FLIP", "Where total dealer gamma flips sign. Above: range-type trade. Below: trend-type trade.", 0, "gamma_flip")
        # expected move: the 9:30 open +/- 1, 2, 3 SD of the day (spot before the open); no straddle
        # GARCH: one SD forecast from past sessions, fixed for the day; the options' own move is the fallback
        anchor = c.get("open") or spot
        gv = garch.today(h.db, u, to_et(data_t).date())
        sig = anchor * gv["sigma"] if gv else c.get("sig_open")
        if not sig:
            mt = an.moves_table(snap.contracts, spot, now, 1)
            sig = (mt[0].get("sd1") if mt else None)
            anchor = spot
        if sig:
            src = "9:30 open" if c.get("open") else "price now (before the open)"
            for k in (1, 2, 3):
                for sg in (1, -1):
                    add("EM", anchor + sg * k * sig, None, None, f"EM {'+' if sg > 0 else '-'}{k} SD",
                        f"{'GARCH expected move, fixed for the day' if gv else 'Expected move'}: {src} {'+' if sg > 0 else '-'} {k} x {sig:,.1f} (1 SD of the day). About {['68', '95', '99.7'][k - 1]}% of days stay inside.",
                        sg * k, "expected_move")
            info.append(("1 SD of the day" + (" (GARCH, fixed)" if gv else ""), f"{sig:,.1f} index pts from the {src}"))
        # 1.44.0: projected HOD / LOD (50 / 80 / 95% of random-walk paths from here, with the move left in the day)
        try:
            hl = qt.hodlod(c.get("open"), c.get("hi"), c.get("lo"), spot, c.get("sig_open"), c.get("sig_rem"))
            pr = hl.get("projection") if hl.get("available") else None
            for side, sg in (("hod", 1), ("lod", -1)):
                for key in ("p50", "p80", "p95"):
                    v = (pr or {}).get(side, {}).get(key)
                    w = key[1:]
                    add("HL", v, None, None, f"PROJ {side.upper()} {w}%",
                        f"Projected {'high' if sg > 0 else 'low'} of the day: {w}% of random-walk paths from here {'top out at or below' if sg > 0 else 'bottom out at or above'} this price.",
                        sg * int(w), "hod" if sg > 0 else "lod", "-")
            if pr:
                info.append(("Move left today", f"{c['sig_rem']:,.1f} index pts (1 SD)"))
        except Exception:
            log.exception("pro: hod / lod failed")
        # 1.44.0: quant targets - the gamma playbook's targets and the Monte Carlo high / low of the day
        try:
            qj = q.quant(u, convention, None, "auto")["data"]
            pbq = qj.get("playbook") or {}
            for tg in pbq.get("targets") or []:
                side = tg.get("side")
                ch = tg.get("chance")
                add("PT", tg.get("price"), None, None, "TARGET " + (tg.get("label") or "").split(" (")[0].upper(),
                    f"{pbq.get('title', 'Playbook')} target: {tg.get('label')}." + (f" Chance today {ch * 100:.0f}%." if ch is not None else ""),
                    1 if side == "long" else -1 if side == "short" else 0, "playbook")
            mc = qj.get("monte_carlo") or {}
            if mc.get("available"):
                for side, sg, keys in (("hod", 1, (("p50", 50), ("p80", 80), ("p95", 95))), ("lod", -1, (("p50", 50), ("p20", 80), ("p05", 95)))):
                    for key, w in keys:
                        add("MC", (mc.get(side) or {}).get(key), None, None, f"MC {side.upper()} {w}%",
                            f"Monte Carlo: {w}% of simulated paths make their {'high at or below' if sg > 0 else 'low at or above'} this by the close.",
                            sg * w, "monte_carlo", "-")
        except Exception:
            log.exception("pro: quant targets failed")
        # call / put wall zones, GEX zones, charm, vanna, heaviest volume: the app's own level list
        try:
            j = h.levels_payload(u, convention, "auto", "gex_call_zone,gex_put_zone,gex_pos_zone,gex_neg_zone,charm_sell_zone,charm_buy_zone,vanna_pos_zone,vanna_neg_zone",
                                 6, None, 0, 0, 0, 0, 0, "gex:12,charm:6,vanna:6")
            lv = j["levels"] + j.get("zones", [])
        except HTTPException:
            lv = []
        seen = set()
        for x in lv:
            cat, v = x.get("category"), x.get("value")
            key = (cat, round(v or 0, 2))
            if not v or key in seen:
                continue
            seen.add(key)
            lab = x.get("label") or cat
            if cat == "gex_call_zone":
                lo, hi = gexz(v, x.get("low"), x.get("high"))
                add("CW", v, lo, hi, "CALL WALL", "Call-side gamma wall: the ceiling while gamma is positive. Accepted above it, the ceiling is gone.", 0, "gex_call_zone")
            elif cat == "gex_put_zone":
                lo, hi = gexz(v, x.get("low"), x.get("high"))
                add("PW", v, lo, hi, "PUT WALL", "Put-side gamma wall: the floor. Weaker if gamma turns negative.", 0, "gex_put_zone")
            elif cat in ("gex_pos_zone", "gex_neg_zone"):
                lo, hi = gexz(v, x.get("low"), x.get("high"))
                pos = cat == "gex_pos_zone"
                add("GZ", v, lo, hi, "+GEX ZONE" if pos else "-GEX ZONE", "Dealers long gamma here: moves get dampened." if pos else "Dealers short gamma here: moves speed up.",
                    1 if pos else -1, cat)
            elif cat in ("charm_sell_zone", "charm_buy_zone"):
                sell = cat == "charm_sell_zone"
                add("CH", v, x.get("low"), x.get("high"), "CHARM SELL" if sell else "CHARM BUY",
                    f"{lab}. Charm makes dealers {'sell' if sell else 'buy'} here as time passes (drift into the close).", -1 if sell else 1, cat)
            elif cat in ("vanna_pos_zone", "vanna_neg_zone"):
                pos = cat == "vanna_pos_zone"
                add("VA", v, x.get("low"), x.get("high"), "VANNA +" if pos else "VANNA -",
                    f"{lab}. If volatility {'falls, dealers buy' if pos else 'rises, dealers sell'} here.", 1 if pos else -1, cat)
        # 0DTE walls
        if z0.get("available"):
            for k_, lay, nm in ((z0.get("call_wall"), "C0", "0DTE CALL WALL"), (z0.get("put_wall"), "P0", "0DTE PUT WALL")):
                if k_:
                    lo, hi = gexz(k_, reach=0)
                    add(lay, k_, lo, hi, nm, f"Today's-expiry strike with the most {'positive' if lay == 'C0' else 'negative'} gamma ({z0.get('expiry')}).", 0,
                        "gex0_call_wall" if lay == "C0" else "gex0_put_wall")
        # the biggest GEX strikes: only these get a zone and a label (strikes inside a GEX / wall zone are merged into it)
        big = sorted((s for s in strikes if s.get("net_gex")), key=lambda s: -abs(s["net_gex"]))[:pro.GEX_STRIKES]
        mx = max((abs(s["net_gex"]) for s in big), default=0.0) or 1.0
        boxes = [z for z in out if z["layer"] in ("GZ", "CW", "PW", "C0", "P0") and z["low"] is not None]
        for s in big:
            k_, g = s["strike"], s["net_gex"]
            host = next((z for z in boxes if z["low"] <= k_ <= z["high"]), None)
            txt = tv.money(g)
            if host:
                host["label"] = f"{host['label']} {txt}"
                host["tip"] = f"{host['tip']} Strike {k_:,.0f} inside holds {txt} GEX."
                continue
            lo, hi = pro.strike_band(k_, ks, pro.STRIKE_FRAC)
            add("GS", k_, lo, hi, f"GEX {txt}", f"Strike {k_:,.0f}: net dealer gamma {txt} ({abs(g) / mx * 100:.0f}% of the biggest strike). "
                + ("Positive: price tends to stick." if g > 0 else "Negative: price can speed up through it."), g / mx * 100, "gex_concentration")
        # activity stacks: only 5+ measures piled up
        for a in act_stack_runs(u, convention):
            n_ = int(a.get("n") or 0)
            if n_ >= stack_min:
                out.append({"layer": "AS", "mid": a["value"], "low": a["low"], "high": a["high"], "read": a["read"], "strength": n_,
                            "label": f"STACK x{n_}", "tip": a["tip"], "start": data_ms})
        # stack zones (Stack map: 3+ different kinds of level in one area)
        try:
            sm = q.stack_map(u, convention, 3, 0.05)
            for st in sm.get("stacks") or []:
                n_ = len(st.get("families") or [])
                lo, hi = (st["low"], st["high"]) if st.get("high", 0) > st.get("low", 0) else (None, None)
                out.append({"layer": "SZ", "mid": st["center"], "low": lo, "high": hi, "read": tv.READ.get(st.get("call"), "-"), "strength": n_,
                            "label": f"STACK ZONE {n_}K", "tip": f"{st.get('tier', '')}: {n_} kinds ({', '.join(st.get('family_names') or [])}). {st.get('headline') or ''}",
                            "start": data_ms})
        except Exception:
            log.exception("pro: stack map failed")
        # volume: the heaviest strikes today, and where the most volume came in lately
        vol = pro.volume_by_strike(snap.contracts)
        for i, (k_, v_) in enumerate(sorted(vol.items(), key=lambda kv: -kv[1])[:pro.HEAVY_N]):
            lo, hi = pro.strike_band(k_, ks, pro.STRIKE_FRAC)
            add("VH", k_, lo, hi, f"VOL #{i + 1} {pro.short_count(v_)}", f"Strike {k_:,.0f}: {v_:,.0f} contracts today, #{i + 1} by volume.", i + 1, "volume")
        old = older_snapshot(u, snap, recent_min)
        if old is not None:
            rec = pro.recent_volume(snap.contracts, old.contracts)
            since = to_et(old.source_ts or old.retrieved_at).strftime("%H:%M ET")
        else:
            rec = pro.recent_by_trade_time(snap.contracts, data_t - timedelta(minutes=recent_min))
            since = f"the last {recent_min} min (by last trade time)"
        for i, (k_, v_) in enumerate(sorted(rec.items(), key=lambda kv: -kv[1])[:pro.RECENT_N]):
            lo, hi = pro.strike_band(k_, ks, pro.STRIKE_FRAC)
            add("VR", k_, lo, hi, f"NEW VOL #{i + 1} +{pro.short_count(v_)}", f"Strike {k_:,.0f}: +{v_:,.0f} contracts since {since}, #{i + 1} of the newest volume.",
                i + 1, "volume")
        if rec:
            info.append(("Recent volume", f"since {since}"))
        # each level starts when the tracker first saw it today (else the data time)
        try:
            sync(u)
            day = to_et(data_t).date().isoformat()
            runs = [r for r in runs_today(u, "gex", day) + runs_today(u, "lv", day) if r["active"]]
            for z in out:
                hit = [r["first_ts_ms"] for r in runs if r["first_ts_ms"] and tv.same_level(float(r["value"]), z["mid"])]
                if hit:
                    z["start"] = min(hit)
        except Exception:
            log.exception("pro: start times failed")
        pro.slim(out, spot)
        return out, info, snap, now, data_t

    @app.post("/api/tv/pro/levels")
    def pro_levels(ticker: str, convention: str = "standard", recent: int = Query(30, ge=5, le=240), stack_min: int = Query(pro.STACK_MIN, ge=2, le=8),
                   body: dict = Body(default={})):
        t = pro_ticker(ticker)
        u = pro.TICKERS[t]
        try:
            h.underlying_ok(u)
        except HTTPException:
            raise HTTPException(404, {"reason": f"{t} options are not in Q DATA's symbol list. Add {u} to CBOE_UNDERLYINGS in the settings file."})
        zs, info, snap, now, data_t = pro_zones(u, t, convention, recent, stack_min)
        to_f, finfo = h.futures_converter(u, snap, now)
        mapped = bool(to_f and to_f(snap.spot) is not None)
        conv = (lambda v: None if v is None else to_f(v)) if mapped else (lambda v: v)
        for z in zs:
            z["mid"] = conv(z["mid"])
            z["low"] = conv(z["low"]) if z.get("low") is not None else None
            z["high"] = conv(z["high"]) if z.get("high") is not None else None
        zs = [z for z in zs if z["mid"] is not None]
        root = finfo.get("root")
        roots = pro.chart_roots(t, root, mapped)
        units = f"{root} points (estimated from {t})" if mapped else f"{t} index points"
        made = to_et(now).strftime("%Y-%m-%d %H:%M ET")
        rows = [("Data", to_et(data_t).strftime("%b %d, %I:%M %p ET")), ("Copied", to_et(now).strftime("%b %d, %I:%M %p ET")),
                ("Prices", units)] + info
        j = pro.build_text(t, roots, units, made, ms(iso(data_t)), zs, rows)
        j.update({"ticker": t, "title": pro_pine.NAME, "roots": roots, "mapped": mapped, "data_as_of": iso(data_t), "made": made,
                  "layers": {k: pro.LAYERS[k] for k in j["counts"]}})
        return j

    @app.post("/api/tv/track")
    def tv_track(underlying: str, force: bool = False):
        u = h.underlying_ok(underlying)
        ev = track(u, force)
        return {"events": ev}

    @app.get("/api/tv/events")
    def tv_events(underlying: str | None = None, since: int = 0, limit: int = 200):
        db_init()
        us = [h.underlying_ok(underlying)] if underlying else list(h.settings.underlyings)
        for u in us:
            try:
                sync(u)
            except HTTPException:
                pass
        with h.db.conn() as cn:
            last = cn.execute("SELECT COALESCE(MAX(id), 0) FROM tv_events").fetchone()[0]
            if since <= 0:
                return {"events": [], "last": last}
            qm = ",".join("?" * len(us))
            rows = [dict(r) for r in cn.execute(f"SELECT * FROM tv_events WHERE id>? AND underlying IN ({qm}) ORDER BY id LIMIT ?", (since, *us, limit))]
        return {"events": rows, "last": last}

    @app.get("/api/tv/log")
    def tv_log(underlying: str, day: str | None = None):
        u = h.underlying_ok(underlying)
        db_init()
        sync(u)
        snap = h.snapshot(u)
        d = day or to_et(snap.source_ts or snap.retrieved_at).date().isoformat()
        with h.db.conn() as cn:
            ev = [dict(r) for r in cn.execute("SELECT * FROM tv_events WHERE underlying=? AND day=? ORDER BY id DESC LIMIT 400", (u, d))]
            nrun = cn.execute("SELECT COUNT(*) FROM tv_runs WHERE underlying=? AND day=? AND active=1", (u, d)).fetchone()[0]
        for e in ev:
            e["time_et"] = to_et(datetime.fromisoformat(e["data_ts"])).strftime("%H:%M") if e.get("data_ts") else ""
        return {"day": d, "events": ev, "active_levels": nrun,
                "note": "Times are the options data time (the data reaches Q DATA about 15 minutes later). Open interest updates once a day."}

    @app.get("/api/tv/alerts")
    def tv_alerts_get():
        return load_alert_settings()

    @app.post("/api/tv/alerts")
    def tv_alerts_post(body: dict = Body(default={})):
        a = load_alert_settings()
        for k in ("on", "sound", "notify"):
            if isinstance(body.get(k), bool):
                a[k] = body[k]
        if body.get("which") in ("all", "important", "gex"):
            a["which"] = body["which"]
        try:
            ALERT_FILE.write_text(json.dumps(a))
        except OSError:
            raise HTTPException(500, "Could not save the alert settings")
        return a

    @app.post("/api/tv/alerts/test")
    def tv_alerts_test(tier: int = 2):
        notify.send("Q DATA: test alert", {2: "This is the GEX sound.", 1: "This is the important-level sound.", 0: "This is the sound for other levels."}.get(tier, ""),
                    max(0, min(2, tier)), sound=True, popup=True)
        return {"ok": True, "desktop": notify.available()}

    return track
