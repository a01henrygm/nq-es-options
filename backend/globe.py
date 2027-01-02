"""The Globe tab (1.58.0): ships, military aircraft, news, earthquakes, oil prices and strait counts, each from a free public feed.

  feed        what it gives                                          how often (while the tab is open)
  hormuznow   every ship seen around Hormuz (hormuz.now)             1 minute
  hormuz, bab ships around Hormuz and in the Red Sea (data-tracking)  30 minutes, as its owner asks
  baltic      ships in the Baltic (Fintraffic / digitraffic.fi)      1 minute
  ow:*        cargo ships and tankers in ten more sea areas (Open Waters)  each area every 3 minutes
  track:*     the last 24 hours of a moving tanker near Hormuz or the Red Sea (data-tracking), one at a time, once per ship
  planes      military aircraft sending their position (adsb.lol)    15 seconds
  rss:*       headlines, pinned where the headline says              1 minute
  gdelt       world events with a place, from GDELT                  15 minutes
  quakes, prices, straits                                            1 minute, 1 minute, 6 hours
  the 1.59.0 feeds (storms, fires, floods, volcanoes, tsunamis, US weather alerts and airspace limits, attacks on ships, the US fleet, pipelines and ports): globe_feeds.py

Nothing here is estimated. A ship is drawn where it last reported, with the time of that report; a move is only ever drawn between two reports that
were received. A feed that fails says so and keeps its last answer with its time. When the tab is closed only the ship feeds run, every 30 minutes,
so the last 24 hours can be replayed. Globe itself does no downloading: GlobeFeed (computer) and phone/worker.js (iPhone) fetch and hand the answers in."""
from __future__ import annotations
import html
import io
import json
import logging
import re
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import asin, cos, radians, sin, sqrt
from urllib.parse import quote

import httpx

from . import globe_feeds as gf
from .services.places import find

log = logging.getLogger("globe")
UA = {"User-Agent": "Q-DATA/1.58 (personal market dashboard; github.com/a01henrygm/nq-es-options)", "Accept": "*/*", "Digitraffic-User": "QDATA/Globe"}
OW = {"malacca": (0, 98, 7, 106), "gibraltar": (34, -9, 38, 0), "channel": (49, -2, 54, 6), "denmark": (54, 8, 60, 15), "bosporus": (38, 24, 43, 32), "suez": (29, 31, 33, 36),
      "houston": (26, -98, 31, -87), "newyork": (37, -77, 42, -69), "losangeles": (31, -122, 36, -116), "panama": (6, -83, 12, -76)}
RSS = {"BBC": "https://feeds.bbci.co.uk/news/world/rss.xml", "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml", "Guardian": "https://www.theguardian.com/world/rss",
       "NYT": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml", "CNBC": "https://www.cnbc.com/id/100003114/device/rss/rss.html"}
PRICES = {"CL=F": "WTI", "BZ=F": "BRENT", "NG=F": "NAT GAS", "GC=F": "GOLD"}
STRAITS = [("Hormuz", 26.57, 56.25, "hormuz"), ("Bab el-Mandeb", 12.6, 43.35, "mandeb"), ("Suez Canal", 30.5, 32.34, "suez"), ("Malacca", 2.5, 101.4, "malacca"), ("Turkish Straits", 41.1, 29.07, "bosp"), ("Danish Straits", 55.9, 12.7, "oresund|danish"),
           ("Panama Canal", 9.1, -79.7, "panama"), ("Taiwan Strait", 24.5, 119.5, "taiwan"), ("Gibraltar", 35.95, -5.6, "gibraltar"), ("Cape of Good Hope", -34.8, 18.4, "good hope")]
GROUPS = {"Headlines": ("rss:",), "World events": ("gdelt",), "Ships, Hormuz": ("hormuznow", "hormuz"), "Ships, Red Sea": ("bab",), "Ships, Baltic": ("baltic", "vessels"), "Ships, other areas": ("ow:",),
          "Military aircraft": ("planes",), "Earthquakes": ("quakes",), "Oil and gold prices": ("prices:",), "Strait counts": ("straits",), "Storms, fires, floods": ("eonet", "gdacs", "nhc"), "US weather alerts": ("nws",), "Tsunami alerts": ("tsunami:",),
          "Volcano reports": ("volcano",), "US airspace limits": ("tfr",), "Attacks on ships": ("ukmto",), "US fleet": ("usni",), "Warships on AIS": ("owm:",), "Pipelines, LNG, ports": ("infra",)}
SHIPS = ("hormuznow", "hormuz", "bab", "baltic", "vessels", "ow:", "owm:")
DAY, OPEN = 86400, 180                                    # OPEN: the tab counts as open this long after it last asked
_W = lambda words: re.compile(r"\b(?:" + words + r")\b", re.I)
KINDS = [("energy", _W(r"oil|crude|brent|opec\+?|lng|natural gas|gas (?:field|pipeline|prices?|plant)|refiner(?:y|ies)|tankers?|pipelines?|petrol|diesel|gasoline|barrels?|power grid|blackouts?|nuclear plant|aramco|energy")),
         ("conflict", _W(r"war|wars|wartime|attack(?:s|ed)?|strikes? (?:on|hits?|kills?)|air ?strikes?|missiles?|drones?|troops?|military|army|navy|naval|warships?|cease-?fire|truce|invasion|rockets?|shelling|bomb(?:s|ing|ed|ings)?|explosions?|blasts?|hostages?|militants?|rebels?|insurgents?|houthis?|hezbollah|hamas|idf|irgc|nato|nuclear|coup|seiz(?:e|es|ed|ure)|killed|fighting|offensive|blockade")),
         ("disaster", _W(r"earthquakes?|quake|tsunami|hurricanes?|typhoons?|cyclones?|floods?|flooding|wildfires?|volcan\w+|eruption|landslides?|tornado(?:es)?|storms?|evacuat\w+|drought|outbreak")),
         ("policy", _W(r"fed|federal reserve|ecb|central bank|interest rates?|rate (?:cut|hike)s?|inflation|cpi|tariffs?|sanctions?|trade (?:deal|war|talks)|econom(?:y|ic)|gdp|recession|stocks?|markets?|treasury|debt|currency|dollar|yuan|yen|elections?|president|prime minister|parliament|senate|congress|summit|minister|chips?|semiconductors?|nvidia|export (?:controls?|ban)|supreme court|shutdown|budget"))]
GAS = re.compile(r"\b(?:LNG|LPG)\b|gas", re.I)


def iso_s(t) -> int | None:
    """Seconds since 1970 from an ISO text or a number (seconds or milliseconds)."""
    try:
        if isinstance(t, str) and not t.replace(".", "", 1).isdigit():
            d = datetime.fromisoformat(t.replace("Z", "+00:00"))
            return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())
        t = float(t)
        return int(t / 1000 if t > 1e11 else t)
    except (TypeError, ValueError):
        return None


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def spot_ok(a, b) -> bool:
    return a is not None and b is not None and -90 <= a <= 90 and -180 <= b <= 180 and not (abs(a) < 0.01 and abs(b) < 0.01)


def far(a, b, c, d) -> float:
    """Nautical miles between two positions."""
    a, b, c, d = map(radians, (a, b, c, d))
    return 3440.1 * 2 * asin(min(1, sqrt(sin((c - a) / 2) ** 2 + cos(a) * cos(c) * sin((d - b) / 2) ** 2)))


def kind_of(text: str) -> str | None:
    return next((k for k, rx in KINDS if rx.search(text)), None)


def ais_kind(code) -> str | None:
    """oil stands for a tanker of any cargo: the ship's own signal only says tanker (80 to 89), cargo (70 to 79) or military (35)."""
    c = num(code) or 0
    return "oil" if 80 <= c < 90 else "cargo" if 70 <= c < 80 else "navy" if c == 35 else None


def name_kind(cat: str) -> str | None:
    c = (cat or "").lower()
    if GAS.search(c) and ("tank" in c or "carrier" in c or "lng" in c or "lpg" in c):
        return "gas"
    if "tanker" in c or "oil" in c or "fso" in c or "fpso" in c:
        return "oil"
    if "container" in c:
        return "box"
    if "bulk" in c or "ore carrier" in c:
        return "bulk"
    if any(w in c for w in ("naval", "navy", "warship", "military", "patrol")):
        return "navy"
    return "cargo" if any(w in c for w in ("cargo", "carrier", "ro-ro", "roro", "vehicle")) else None


def ship(i, a, b, t, kind, **x):
    return {"id": str(i), "lat": round(a, 4), "lon": round(b, 4), "t": t, "kind": kind, **{k: v for k, v in x.items() if v not in (None, "")}}


# ---- what each feed answers, read into plain rows. Every reader raises when the answer is not what it should be. ----
def read_tracking(text: str) -> list:
    out = []
    for r in json.loads(text):
        a, b, t, k = num(r.get("latitude")), num(r.get("longitude")), iso_s(r.get("timestamp")), name_kind(r.get("ship_category"))
        if k and t and spot_ok(a, b):
            c = num(r.get("hdg"))
            out.append(ship(r.get("ais_mmsi") or "x" + str(r["mmsi"]), a, b, t, k, name=r.get("name"), type=r.get("ship_category"), flag=r.get("flag"), sog=num(r.get("speed")),
                            hdg=c if c is not None and c < 360 else num(r.get("course")), to=r.get("destination"), draft=num(r.get("draught")), dwt=num(r.get("dwt")), length=num(r.get("length")), src="hormuz.data-tracking.net"))
    return out


def _pick(r: dict, *names):
    return next((r[n] for n in names if r.get(n) not in (None, "")), None)


def read_hormuznow(text: str) -> list:
    """hormuz.now publishes this answer for maps but not its layout, so names are matched (also when the rows come with a list of column names).
    Rows outside its own area mean it was misread, and then nothing is used."""
    j = json.loads(text)
    stack, rows, when = [j], [], None
    while stack:                                            # the biggest list in the answer is the ships
        x = stack.pop()
        if isinstance(x, dict):
            when = when or iso_s(_pick(x, "updatedAt", "updated_at", "generatedAt", "generated_at", "asOf", "as_of", "ts", "time", "timestamp"))
            cols = next((x[c] for c in ("fields", "columns", "cols", "keys") if isinstance(x.get(c), list) and all(isinstance(i, str) for i in x[c])), None)
            for v in x.values():
                if isinstance(v, list) and len(v) > len(rows) and v is not cols and v:
                    if all(isinstance(i, dict) for i in v):
                        rows = v
                    elif cols and all(isinstance(i, list) for i in v):
                        rows = [dict(zip(cols, i)) for i in v]
                if isinstance(v, dict):
                    stack.append(v)
        elif isinstance(x, list) and x and all(isinstance(i, dict) for i in x):
            rows = x
    out, near = [], 0
    for r in rows:
        r = {**r, **(r.get("position") or {})} if isinstance(r.get("position"), dict) else r
        a, b, i = num(_pick(r, "lat", "latitude", "y")), num(_pick(r, "lon", "lng", "longitude", "x")), _pick(r, "mmsi", "id")
        t = iso_s(_pick(r, "lastSeen", "last_seen", "updatedAt", "seenAt", "seen_at", "positionAt", "position_at", "timestamp", "ts", "time", "t")) or when
        if not i or not t or not spot_ok(a, b):
            continue
        near += 20 < a < 32 and 46 < b < 63
        ty = _pick(r, "category", "typeName", "type_name", "vesselType", "vessel_type", "shipType", "ship_type", "type")
        k = ais_kind(ty) if num(ty) is not None else name_kind(str(ty or ""))
        if k:
            h = num(_pick(r, "heading", "hdg"))
            out.append(ship(i, a, b, t, k, name=_pick(r, "name", "shipName", "vessel"), type=None if num(ty) is not None else str(ty), flag=_pick(r, "flag", "flagCode", "country"), sog=num(_pick(r, "sog", "speed")),
                            hdg=h if h is not None and h < 360 else num(_pick(r, "cog", "course")), to=_pick(r, "destination", "dest"), draft=num(_pick(r, "draught", "draft")), src="hormuz.now"))
    if not out or near < 0.9 * len(rows):
        raise ValueError("layout not recognised")
    return out


def read_openwaters(text: str) -> list:
    out = []
    for f in json.loads(text)["features"]:
        p, (b, a) = f["properties"], f["geometry"]["coordinates"][:2]
        t, k, h = iso_s(p.get("position_at") or p.get("seen")), ais_kind(p.get("type")), num(p.get("heading"))
        if k and t and spot_ok(a, b):
            out.append(ship(p.get("mmsi") or f["id"], a, b, t, k, name=p.get("name"), sog=num(p.get("sog")), hdg=h if h is not None and h < 360 else num(p.get("cog")), src="Open Waters AIS"))
    return out


def read_planes(text: str) -> list:
    out, j = [], json.loads(text)
    now = iso_s(j.get("now")) or int(time.time())
    for p in j["ac"]:
        a, b = num(p.get("lat")), num(p.get("lon"))
        if spot_ok(a, b) and (num(p.get("seen_pos")) or 0) < 300 and p.get("alt_baro") != "ground":
            out.append({"id": p["hex"], "lat": round(a, 4), "lon": round(b, 4), "hdg": num(p.get("track")) or num(p.get("true_heading")), "name": (p.get("flight") or "").strip() or p.get("r") or p["hex"],
                        "type": p.get("desc") or p.get("t") or "", "alt": num(p.get("alt_baro")), "gs": num(p.get("gs")), "t": int(now - (num(p.get("seen_pos")) or 0))})
    return out


_TAG = re.compile(r"<[^>]+>")


def _xml(block: str, tag: str) -> str:
    m = re.search(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", block, re.S | re.I)
    s = m[1].strip() if m else ""
    return html.unescape(_TAG.sub(" ", html.unescape(re.sub(r"^<!\[CDATA\[|\]\]>$", "", s)))).strip()


def read_rss(text: str, source: str, now: float) -> list:
    if "<item" not in text:
        raise ValueError("no stories in the answer")
    out = []
    for it in re.findall(r"<item[\s>].*?</item>", text, re.S | re.I):
        title, url = re.sub(r"\s+", " ", _xml(it, "title")), _xml(it, "link") or _xml(it, "guid")
        try:
            t = int(parsedate_to_datetime(_xml(it, "pubDate")).timestamp())
        except (TypeError, ValueError, IndexError):
            continue
        k, at = kind_of(title) or "world", find(title, _xml(it, "description")[:300])
        if at and url.startswith("http") and now - DAY < t < now + 600:
            out.append({"title": title[:200], "url": url, "t": t, "kind": k, "place": at[0], "lat": at[1], "lon": at[2], "area": at[3], "source": source})
    return out


def gdelt_place(full: str) -> str:
    """Mashhad, Khorasan, Iran -> Mashhad, Iran. Codes and notes in brackets go."""
    p = [x for x in (re.sub(r"\s*\([^)]*\)", "", x).strip() for x in full.split(",")) if x]
    return ", ".join(p[:2] if p[-1] == "United States" else [p[0]] + p[-1:] * (len(p) > 1)) if p else ""


def read_gdelt(events: bytes, articles: bytes) -> list:
    """Events give the place (only towns and cities: whole countries are left out), the articles file gives each page's own title."""
    def lines(b):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            return z.read(z.namelist()[0]).decode("utf-8", "replace").split("\n")
    title = {}
    for ln in lines(articles):
        c = ln.split("\t")
        if len(c) > 26:
            m = re.search(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", c[26])
            if m:
                title[c[4]] = re.sub(r"\s+", " ", html.unescape(html.unescape(m[1]))).strip()
    best = {}
    for ln in lines(events):
        c = ln.split("\t")
        if len(c) < 61 or c[51] not in ("3", "4") or c[60].strip() not in title:
            continue
        u, a, b = c[60].strip(), num(c[56]), num(c[57])
        k = kind_of(title[u])
        if not k or not spot_ok(a, b):
            continue
        n = int(num(c[31]) or 0)
        if u not in best or n > best[u]["n"]:
            d = datetime.strptime(c[59].strip(), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
            best[u] = {"title": title[u][:200], "url": u, "t": int(d.timestamp()), "kind": k, "place": gdelt_place(c[52]), "lat": a, "lon": b, "area": False,
                       "source": re.sub(r"^www\.", "", u.split("/")[2]), "n": n}
    seen, out = set(), []
    for r in sorted(best.values(), key=lambda r: -r["n"]):
        key = re.sub(r"\W+", "", r["title"].lower())[:50]
        if key not in seen:
            seen.add(key)
            out.append({k: v for k, v in r.items() if k != "n"})
    return out[:45]


def read_quakes(text: str) -> list:
    return [{"id": f["id"], "lat": f["geometry"]["coordinates"][1], "lon": f["geometry"]["coordinates"][0], "mag": f["properties"]["mag"], "place": f["properties"]["place"] or "", "t": iso_s(f["properties"]["time"]),
             "url": f["properties"]["url"]} for f in json.loads(text)["features"]]


def read_price(text: str) -> dict:
    m = json.loads(text)["chart"]["result"][0]["meta"]
    p, c = float(m["regularMarketPrice"]), num(m.get("chartPreviousClose") or m.get("previousClose"))
    return {"price": p, "change": round(100 * (p / c - 1), 2) if c else None, "t": int(m["regularMarketTime"])}


def read_straits(text: str) -> list:
    """Ships a day, average of the last seven days counted, next to the same seven dates a year earlier. Danish Straits is PortWatch's Oresund count."""
    days, cols = {}, ("n_tanker", "n_total", "n_container", "n_dry_bulk")
    for f in json.loads(text)["features"]:
        r = f["attributes"]
        d = r["date"][:10] if isinstance(r["date"], str) else datetime.fromtimestamp(r["date"] / 1000, timezone.utc).strftime("%Y-%m-%d")
        days.setdefault(str(r.get("portname")), {})[d] = [r.get(c) or 0 for c in cols]
    out = []
    for name, a, b, rx in STRAITS:
        d = next((v for k, v in days.items() if re.search(rx, k, re.I)), {})
        last = sorted(d)[-7:]
        if len(last) < 7:
            continue
        old = [d[x] for x in (str(int(y[:4]) - 1) + y[4:] for y in last) if x in d]
        now = [sum(d[x][i] for x in last) / 7 for i in range(4)]
        then = sum(x[0] for x in old) / len(old) if len(old) >= 5 else None
        out.append({"name": name, "lat": a, "lon": b, "tankers": round(now[0], 1), "ships": round(now[1], 1), "container": round(now[2], 1), "bulk": round(now[3], 1), "day": last[-1], "year": round(100 * (now[0] / then - 1)) if then else None})
    if not out:
        raise ValueError("no strait counts")
    return out


class Globe:
    """Everything the tab shows. due() says what to download now, give() and fail() take the answers."""

    def __init__(self, clock=time.time, phone=False, db=None):
        self.clock, self.phone, self.db, self.lock = clock, phone, db, threading.RLock()
        self.asked, self.data, self.state, self.trails, self.extra, self.flown = 0.0, {}, {}, {}, {}, {}
        self.zoned, self.gdelt_done, self.tracked, self.pick, self.cleaned, self.plane_site = (None, []), [], set(), None, clock(), 0
        if db:
            try:
                old = json.loads(db.get_meta("globe:trails") or "{}")
                self.trails = {k: [tuple(p) for p in v] for k, v in old.items()}
            except (ValueError, TypeError, AttributeError):
                pass
            try:
                self.data["infra"] = json.loads(db.get_meta("globe:infra") or "null") or {}
            except ValueError:
                pass

    # ---- what to fetch ----
    def feeds(self) -> dict:
        """{name: (address, seconds between downloads, may a web page read it directly)}"""
        now = self.clock()
        y, m = time.gmtime(now)[:2]
        when = " OR ".join(f"(year={a} AND month={b})" for yy in (y, y - 1) for a, b in ((yy, m), (yy if m > 1 else yy - 1, m - 1 or 12)))
        f = {"hormuznow": ("https://hormuz.now/api/snapshot", 60, True), "hormuz": ("https://hormuz.data-tracking.net/api/ships", 1800, False),
             "bab": ("https://hormuz.data-tracking.net/api/bab/ships", 1800, False),
             "vessels": ("https://meri.digitraffic.fi/api/ais/v1/vessels", 3600, True), "baltic": (f"https://meri.digitraffic.fi/api/ais/v1/locations?from={int(now - 1800) * 1000}", 60, True),
             "planes": ("https://api.adsb.lol/v2/mil", 15 if not self.phone else 30, False), "quakes": ("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson", 60, True),
             "straits": ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query?f=json&outFields=date,portname,n_tanker,n_total,n_container,n_dry_bulk&returnGeometry=false"
                         "&resultRecordCount=5000&maxRecordCountFactor=5&where=" + quote(when), 21600, True)}
        if self.plane_site % 2:
            f["planes"] = ("https://opendata.adsb.fi/api/v2/mil", *f["planes"][1:])
        for k, (a, b, c, d) in OW.items():
            f["ow:" + k] = (f"https://ais.openwaters.io/v1/vessels?bbox={a},{b},{c},{d}&type=70-89&max_age=60m", 180, False)
        for k, u in RSS.items():
            f["rss:" + k] = (u, 60, False)
        for k in PRICES:
            f["prices:" + k] = (f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(k)}?range=1d&interval=5m", 60, False)
        for k in OW:
            f["owm:" + k] = (f["ow:" + k][0].replace("type=70-89", "type=35"), 900, False)
        f.update(gf.feeds(now))
        if not self.phone:
            f["gdelt"] = ("http://data.gdeltproject.org/gdeltv2/lastupdate.txt", 300, False)
        return f

    def open(self) -> bool:
        return self.clock() - self.asked < OPEN

    def due(self) -> list:
        """[(name, address, direct)] that should be downloaded now. Marks them as asked."""
        out = []
        with self.lock:
            now, on = self.clock(), self.open()
            for k, (url, every, direct) in self.feeds().items():
                s = self.state.setdefault(k, {"at": None, "tried": 0, "bad": 0, "error": None, "busy": False})
                if k == "baltic" and not self.extra:
                    continue
                if not on:
                    if self.phone or not k.startswith(SHIPS):
                        continue
                    every = max(every, 1800)
                wait = min(1800, max(every, 30) * 2 ** min(s["bad"], 5)) if s["bad"] else every
                if s["busy"] and now - s["tried"] < 90 or now - s["tried"] < wait:
                    continue
                s.update(tried=now, busy=True)
                out.append((k, url, direct))
            if on:
                out += self._tracks()
        return out

    def _tracks(self) -> list:
        """The next ship whose last 24 hours are worth asking for: the one you tapped, then moving tankers closest to the straits. One at a time, at most 60."""
        todo = []
        for f, sub, a, b in (("hormuz", "", 26.57, 56.25), ("bab", "bab/", 12.6, 43.35)):
            for s in self.data.get(f, []):
                mine = s["id"] == self.pick
                if s["id"] not in self.tracked and (mine or len(self.tracked) < 60 and s["kind"] in ("oil", "gas") and (s.get("sog") or 0) > 3):
                    todo.append((not mine, far(a, b, s["lat"], s["lon"]), s["id"], sub))
        if not todo:
            return []
        _, _, i, sub = min(todo)
        self.tracked.add(i)
        return [("track:" + i, f"https://hormuz.data-tracking.net/api/{sub}ship/history?mmsi={quote(i.lstrip('x'))}&hours=24", False)]

    # ---- answers ----
    def fail(self, name: str, why: str) -> None:
        if name.startswith("track:"):
            return
        with self.lock:
            self.plane_site += name == "planes"
            s = self.state.setdefault(name, {"at": None, "tried": self.clock(), "bad": 0, "error": None, "busy": False})
            s.update(bad=s["bad"] + 1, error=why[:120], busy=False)

    def give(self, name: str, body: bytes) -> bool:
        try:
            if name.startswith("track:"):
                self._past(name[6:], json.loads(body))
                return True
            self._read(name, body)
        except Exception as e:
            log.info("globe %s: %s %s", name, type(e).__name__, str(e)[:120])
            self.fail(name, "The answer could not be read")
            return False
        with self.lock:
            self.state.setdefault(name, {"tried": self.clock()}).update(at=self.clock(), bad=0, error=None, busy=False)
        return True

    def _read(self, name, body):
        text = body.decode("utf-8", "replace") if name != "gdelt" else ""
        now = self.clock()
        if name in ("hormuz", "bab"):
            rows = read_tracking(text)
        elif name == "hormuznow":
            rows = read_hormuznow(text)
        elif name == "vessels":
            self.extra = {str(v["mmsi"]): v for v in json.loads(text) if ais_kind(v.get("shipType"))}
            return
        elif name == "baltic":
            rows = []
            for f in json.loads(text)["features"]:
                v, p = self.extra.get(str(f["mmsi"])), f["properties"]
                if v:
                    (b, a), h = f["geometry"]["coordinates"][:2], num(p.get("heading"))
                    if spot_ok(a, b):
                        rows.append(ship(f["mmsi"], a, b, iso_s(p["timestampExternal"]), ais_kind(v["shipType"]), name=v.get("name"), sog=num(p.get("sog")), to=v.get("destination"),
                                         draft=(num(v.get("draught")) or 0) / 10 or None, hdg=h if h is not None and h < 360 else num(p.get("cog")), src="Fintraffic / digitraffic.fi"))
            if not self.extra:
                raise ValueError("ship types are not here yet")
        elif name in gf.READ or name.split(":")[0] in gf.READ:
            rows = gf.READ[name if name in gf.READ else name.split(":")[0]](text, now)
            if name == "infra":
                if self.db:
                    self.db.set_meta("globe:infra", text)
                rows = json.loads(text)
        elif name.startswith(("ow:", "owm:")):
            rows = read_openwaters(text)
        elif name.startswith("rss:"):
            rows = read_rss(text, name[4:], now)
            old = {r["url"]: r for r in self.data.get(name, []) if now - r["t"] < DAY}
            old.update({r["url"]: r for r in rows})
            rows = list(old.values())
        else:
            rows = {"planes": read_planes, "quakes": read_quakes, "straits": read_straits}.get(name, read_price)(text)
        with self.lock:
            self.data[name] = rows
            if name.startswith(SHIPS):
                self._trail(rows)
            if name == "planes":
                for p in rows:
                    tr = self.flown.setdefault(p["id"], [])
                    if not tr or p["t"] - tr[-1][0] >= 90:
                        tr.append((p["t"], p["lat"], p["lon"]))
                self.flown = {k: [x for x in v if now - x[0] < 7200] for k, v in self.flown.items() if now - v[-1][0] < 1800}

    def add_events(self, rows, stamp) -> None:
        with self.lock:
            now = self.clock()
            self.data["gdelt"] = [r for r in self.data.get("gdelt", []) if now - r["t"] < DAY and r["url"] not in {x["url"] for x in rows}] + rows
            self.gdelt_done = (self.gdelt_done + [stamp])[-40:]
            self.state.setdefault("gdelt", {"tried": now}).update(at=now, bad=0, error=None, busy=False)

    # ---- where each ship has been: only positions that were received ----
    def _past(self, i, rows) -> None:
        pts = sorted((iso_s(r["timestamp"]), round(float(r["latitude"]), 4), round(float(r["longitude"]), 4)) for r in rows if spot_ok(num(r.get("latitude")), num(r.get("longitude"))))
        with self.lock:
            have = self.trails.pop(i, [])
            now = self.clock()
            for t, a, b in pts + [p for p in have if not pts or p[0] > pts[-1][0]]:
                if now - t < DAY:
                    self._trail([{"id": i, "t": t, "lat": a, "lon": b}])

    def _trail(self, rows) -> None:
        now = self.clock()
        for s in rows:
            tr = self.trails.setdefault(s["id"], [])
            if tr and s["t"] <= tr[-1][0]:
                continue
            p = (s["t"], s["lat"], s["lon"])
            if tr:
                h = (p[0] - tr[-1][0]) / 3600
                if far(tr[-1][1], tr[-1][2], p[1], p[2]) > 1 + 45 * h:          # faster than any ship: a jammed or false position, so the line starts again
                    tr.clear()
                elif len(tr) > 1 and p[0] - tr[-2][0] < 600:                     # a point every ten minutes, the newest always kept
                    tr.pop()
            tr.append(p)
        if now - self.cleaned > 900:
            self.cleaned = now
            self.trails = {k: v for k, v in ((k, [p for p in v if now - p[0] < DAY]) for k, v in self.trails.items()) if v}

    def save(self) -> None:
        if self.db:
            with self.lock:
                now = self.clock()
                t = json.dumps({k: v for k, v in self.trails.items() if now - v[-1][0] < DAY and len(v) > 1}, separators=(",", ":"))
            self.db.set_meta("globe:trails", t)

    # ---- the page ----
    def ships(self) -> list:
        """One row per ship. Two feeds can hear the same ship: the newest report wins, and details only the other one knows (cargo, size) are kept."""
        now, out = self.clock(), {}
        live = bool(self.data.get("hormuznow")) and now - (self.state["hormuznow"]["at"] or 0) < 1200
        for f, rows in self.data.items():
            if not f.startswith(SHIPS):
                continue
            for s in rows:
                if now - s["t"] > 7200 or s["t"] > now + 600 or (live and f == "hormuz" and s["id"][0] == "x"):
                    continue
                o = out.get(s["id"])
                if o:
                    new, old = (s, o) if s["t"] >= o["t"] else (o, s)
                    s = {**old, **new, "kind": next((x["kind"] for x in (new, old) if x.get("type")), new["kind"])}
                out[s["id"]] = s
        return list(out.values())

    def _zones(self, news) -> list:
        key = (len(news), news[0]["url"] if news else "")
        if self.zoned[0] != key:
            self.zoned = key, gf.zones(news)
        return self.zoned[1]

    def page(self, pick=None, had: float = 0) -> dict:
        """had: when the page last got the trails; they are big, so they are only sent every two minutes."""
        with self.lock:
            self.pick = pick or self.pick
            self.asked = now = self.clock()
            ships = self.ships()
            news, seen = [], set()
            for r in sorted((r for k, v in self.data.items() if k.startswith(("rss:", "gdelt")) for r in v), key=lambda r: -r["t"]):
                key = re.sub(r"\W+", "", r["title"].lower())[:50]
                if key not in seen and now - r["t"] < DAY:
                    seen.add(key)
                    news.append(r)
            more = now - (had or 0) > 120
            tr, fl = {}, {}
            if more:
                for x in ships:
                    t = [p for p in self.trails.get(x["id"], []) if now - p[0] < DAY]
                    if len(t) > 1:
                        tr[x["id"]] = [[p[0], p[1], p[2]] for p in t]
                fl = {k: [[p[0], p[1], p[2]] for p in v] for k, v in self.flown.items() if len(v) > 1}
            for n in news:
                n.setdefault("tags", gf.tags(n["title"]))
            events = [e for k, v in self.data.items() if k.split(":")[0] in gf.EVENTS for e in v]
            groups = []
            for label, pre in GROUPS.items():
                st = [(k, v) for k, v in self.state.items() if k.startswith(pre)]
                ok = [v["at"] for k, v in st if v.get("at") and k != "vessels"]
                bad = [k for k, v in st if v.get("error")]
                groups.append({"name": label, "at": int(max(ok)) if ok else None, "waiting": not ok and not bad and bool(st), "failed": len(bad), "of": len(st), "error": next((v["error"] for _, v in st if v.get("error")), None) if not ok else None})
            first = min((v[0][0] for v in tr.values()), default=None)
            return {"now": int(now), "ships": ships, **({"trails": tr, "flown": fl, "since": first} if more else {}), "events": gf.merge(events), "zones": self._zones(news), "infra_at": self.state.get("infra", {}).get("at"), "planes": self.data.get("planes", []) if now - (self.state.get("planes", {}).get("at") or 0) < 900 else [],
                    "news": news[:400], "quakes": self.data.get("quakes", []), "straits": self.data.get("straits", []),
                    "prices": [{"name": n, **self.data["prices:" + k]} for k, n in PRICES.items() if "prices:" + k in self.data], "sources": [g for g in groups if g["of"]],
                    "credits": ["hormuz.now", "hormuz.data-tracking.net (CC BY 4.0)", "Open Waters AIS", "Fintraffic / digitraffic.fi (CC BY 4.0)", "adsb.lol (ODbL)", "adsb.fi", "GDELT", "IMF PortWatch", "USGS", *gf.CREDITS, "GeoNames (CC BY 4.0)", "Natural Earth"]}


class GlobeFeed:
    """The computer app's downloads: a small pool of threads, so one slow site never holds up the others."""
    label = "Globe"

    def __init__(self, db, client: httpx.Client | None = None, clock=time.time):
        self.globe = Globe(clock, db=db)
        self.client = client or httpx.Client(timeout=40.0, follow_redirects=True, headers=UA)
        self._stop, self._wake, self._thread, self._saved = threading.Event(), threading.Event(), None, clock()

    def page(self, pick=None, had: float = 0) -> dict:
        first = not self.globe.open()
        out = self.globe.page(pick, had)
        if first:
            self._wake.set()
        return out

    def _get(self, url) -> bytes:
        r = self.client.get(url)
        r.raise_for_status()
        return r.content

    def fetch(self, name, url) -> None:
        try:
            body = self._get(url)
            if name == "gdelt":
                return self._gdelt(body.decode())
        except httpx.HTTPStatusError as e:
            return self.globe.fail(name, f"The site answered with error {e.response.status_code}")
        except httpx.HTTPError as e:
            return self.globe.fail(name, "The site did not answer in time" if isinstance(e, httpx.TimeoutException) else "The site could not be reached")
        except Exception:
            log.exception("globe %s", name)
            return self.globe.fail(name, "The answer could not be read")
        self.globe.give(name, body)

    def _gdelt(self, text) -> None:
        """The newest 15 minutes, and on the first look the three before them."""
        urls = [ln.split()[-1] for ln in text.splitlines() if ln.strip()]
        ev, kg = (next(u for u in urls if u.endswith(e)) for e in (".export.CSV.zip", ".gkg.csv.zip"))
        stamp = re.search(r"(\d{14})", ev)[1]
        t0 = datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).timestamp()
        for n in range(1 if self.globe.gdelt_done else 4):
            s = datetime.fromtimestamp(t0 - 900 * n, timezone.utc).strftime("%Y%m%d%H%M%S")
            if s in self.globe.gdelt_done:
                continue
            try:
                self.globe.add_events(read_gdelt(self._get(ev.replace(stamp, s)), self._get(kg.replace(stamp, s))), s)
            except (httpx.HTTPError, zipfile.BadZipFile):
                if n == 0:
                    raise
        with self.globe.lock:
            self.globe.state["gdelt"].update(at=self.globe.clock(), bad=0, error=None, busy=False)

    def _loop(self):
        with ThreadPoolExecutor(6, "globe") as pool:
            while not self._stop.is_set():
                try:
                    for name, url, _ in self.globe.due():
                        pool.submit(self.fetch, name, url)
                    if self.globe.clock() - self._saved > 1800:
                        self._saved = self.globe.clock()
                        self.globe.save()
                except Exception:
                    log.exception("globe loop")
                self._wake.wait(3 if self.globe.open() else 30)
                self._wake.clear()

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="globe", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._wake.set()
        try:
            self.globe.save()
        except Exception:
            log.exception("globe save")


def register(app):
    @app.get("/api/globe")
    def globe_page(pick: str | None = None, had: float = 0):
        g = getattr(app.state, "globe", None)
        return {"available": True, **g.page(pick, had)} if g else {"available": False, "reason": "The globe's feeds are not running."}

    @app.get("/api/globe/infra")
    def globe_infra():
        """Pipelines, LNG terminals, nuclear plants and ports: made by GitHub from Global Energy Monitor and IMF PortWatch (phone/globe_job.py)."""
        g = getattr(app.state, "globe", None)
        return (getattr(g, "globe", g).data.get("infra") if g else None) or {}
