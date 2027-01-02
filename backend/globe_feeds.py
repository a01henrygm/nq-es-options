"""The Globe tab's second set of feeds (1.59.0): natural events, airspace, attacks on ships, the US fleet, and news sorted by subject. All free, none needs a key.

Every row says what kind of knowledge it is, and the page shows it:
  live       measured or issued minutes ago (weather service alerts, tsunami messages, US airspace limits)
  delayed    a real observation that is hours to a week old (fires, floods, the weekly fleet and volcano reports)
  reported   what a news story or an agency says happened; not confirmed by Q DATA
  computed   worked out here from other rows (conflict zones), with the rule written down"""
from __future__ import annotations
import html
import json
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import cos, hypot, radians

from .services.places import find

INFRA = "https://a01henrygm.github.io/nq-es-options/globe-infra.json"
CREDITS = ["NASA EONET", "GDACS", "NOAA NHC, NWS and tsunami.gov", "Smithsonian Global Volcanism Program", "FAA", "UKMTO (Open Government Licence)", "USNI News", "Global Energy Monitor (CC BY 4.0)"]
EVENTS = {"eonet", "gdacs", "nhc", "nws", "tsunami", "volcano", "tfr", "ukmto", "usni"}


def feeds(now: float) -> dict:
    return {"eonet": ("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=500", 900, True), "gdacs": ("https://www.gdacs.org/xml/rss.xml", 900, False),
            "nhc": ("https://www.nhc.noaa.gov/CurrentStorms.json", 900, False), "nws": ("https://api.weather.gov/alerts/active?status=actual&severity=Extreme,Severe", 180, True),
            "tsunami:us": ("https://www.tsunami.gov/events/xml/PAAQAtom.xml", 120, False), "tsunami:pacific": ("https://www.tsunami.gov/events/xml/PHEBAtom.xml", 120, False),
            "volcano": ("https://volcano.si.edu/news/WeeklyVolcanoRSS.xml", 21600, False),
            "tfr": ("https://tfr.faa.gov/geoserver/TFR/ows?service=WFS&version=1.1.0&request=GetFeature&typeName=TFR:V_TFR_LOC&maxFeatures=400&outputFormat=application/json&srsname=EPSG:4326", 600, False),
            "ukmto": ("https://hormuz.data-tracking.net/api/incidents", 1800, False), "usni": ("https://news.usni.org/category/fleet-tracker/feed", 21600, False), "infra": (INFRA, 43200, True)}


def _t(v):
    if isinstance(v, (int, float)):
        return int(v / 1000 if v > 1e11 else v)
    try:
        d = datetime.fromisoformat(str(v).strip().replace("Z", "+00:00"))
        return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())
    except ValueError:
        try:
            return int(parsedate_to_datetime(str(v)).timestamp())
        except (TypeError, ValueError, IndexError):
            return None


def _ok(a, b):
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and -90 <= a <= 90 and -180 <= b <= 180 and not (a == 0 and b == 0)


def ev(layer, i, title, a, b, t, source, url, status, **x):
    return {"id": f"{layer}:{i}", "layer": layer, "title": re.sub(r"\s+", " ", str(title)).strip()[:220], "lat": round(a, 3), "lon": round(b, 3), "t": t, "source": source, "url": url if str(url).startswith("http") else "", "status": status,
            **{k: v for k, v in x.items() if v not in (None, "", [])}}


def _middle(g):
    """A point to pin an area on: the average of its outline."""
    if not g:
        return None
    c = g["coordinates"]
    if g["type"] == "Point":
        return c[1], c[0]
    while isinstance(c[0][0], list):
        c = max(c, key=len) if isinstance(c[0][0][0], list) else c[0]
    return sum(p[1] for p in c) / len(c), sum(p[0] for p in c) / len(c)


# ---- natural events ----
NASA = {"wildfires": "fires", "severeStorms": "storms", "volcanoes": "volcano", "floods": "floods", "drought": "weather", "dustHaze": "weather", "landslides": "weather", "snow": "weather", "tempExtremes": "weather"}


def read_eonet(text, now):
    out = []
    for e in json.loads(text)["events"]:
        layer = next((NASA[c["id"]] for c in e["categories"] if c["id"] in NASA), None)
        pts = [g for g in e["geometry"] if g["type"] == "Point" and _t(g["date"])]
        if not layer or not pts or "prescribed" in e["title"].lower():
            continue
        g = max(pts, key=lambda g: _t(g["date"]))
        if _t(g["date"]) < now - 30 * 86400:                     # their list keeps old fires and volcanoes open for months
            continue
        v, u = g.get("magnitudeValue"), g.get("magnitudeUnit")
        out.append(ev(layer, e["id"], e["title"], g["coordinates"][1], g["coordinates"][0], _t(g["date"]), "NASA EONET" + (f", {e['sources'][0]['id']}" if e.get("sources") else ""), (e.get("sources") or [{}])[0].get("url") or e.get("link"), "delayed",
                      size=f"{v:,.0f} {u}" if v else None, path=[[_t(p["date"]), p["coordinates"][1], p["coordinates"][0]] for p in pts][-60:] if layer == "storms" and len(pts) > 1 else None))
    return out


GD = {"TC": "storms", "FL": "floods", "VO": "volcano", "WF": "fires", "DR": "weather", "TS": "tsunami"}


def read_gdacs(text, now):
    if "<rss" not in text:
        raise ValueError("not the alert feed")
    out = []
    for it in re.findall(r"<item[\s>].*?</item>", text, re.S):
        layer, t = GD.get(_xml(it, "eventtype")), _t(_xml(it, "datemodified") or _xml(it, "pubDate"))
        try:
            a, b = (float(_xml(it, "lat")), float(_xml(it, "long"))) if _xml(it, "lat") else map(float, _xml(it, "point").split())
        except ValueError:
            continue
        if layer and t and t > now - 14 * 86400 and _ok(a, b):
            out.append(ev(layer, "g" + _xml(it, "eventid"), _xml(it, "title"), a, b, min(t, int(now)), "GDACS", _xml(it, "link"), "delayed", alert=_xml(it, "alertlevel"), size=_xml(it, "severity")[:80], country=_xml(it, "country"), info=_xml(it, "description")[:300]))
    return out


CLASS = {"HU": "Hurricane", "TS": "Tropical storm", "TD": "Tropical depression", "STS": "Subtropical storm", "STD": "Subtropical depression", "PTC": "Post-tropical cyclone", "TY": "Typhoon"}


def read_nhc(text, now):
    out = []
    for s in json.loads(text)["activeStorms"]:
        a, b = s.get("latitudeNumeric"), s.get("longitudeNumeric")
        if _ok(a, b):
            kn = float(s.get("intensity") or 0)
            out.append(ev("storms", s["id"], f"{CLASS.get(s.get('classification'), 'Storm')} {s['name']}", a, b, _t(s.get("lastUpdate")) or int(now), "NOAA National Hurricane Center", (s.get("publicAdvisory") or {}).get("url") or "https://www.nhc.noaa.gov/", "live",
                          size=f"{kn:,.0f} kn winds" if kn else None, alert="Red" if kn >= 96 else "Orange" if kn >= 64 else None, heading=s.get("movementDir"), speed=s.get("movementSpeed")))
    return out


def read_nws(text, now):
    out = []
    for f in json.loads(text)["features"]:
        p, m = f["properties"], _middle(f.get("geometry"))
        if m:
            out.append(ev("weather", p["id"], f"{p['event']}: {p.get('areaDesc', '')}", *m, _t(p.get("sent")) or int(now), "US National Weather Service", "https://www.weather.gov/", "live", alert="Red" if p.get("severity") == "Extreme" else "Orange", until=_t(p.get("expires") or p.get("ends")), info=p.get("headline")))
    return sorted(out, key=lambda e: (e["alert"] != "Red", -e["t"]))[:250]


_TAG = re.compile(r"<[^>]+>")


def _xml(block, tag):
    m = re.search(rf"<(?:\w+:)?{tag}(?:\s[^>]*)?>(.*?)</(?:\w+:)?{tag}>", block, re.S)
    return html.unescape(_TAG.sub(" ", html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m[1])))).strip() if m else ""


def read_tsunami(text, now):
    if "<feed" not in text:
        raise ValueError("not the alert feed")
    out = []
    for e in re.findall(r"<entry[\s>].*?</entry>", text, re.S):
        try:
            a, b = float(_xml(e, "lat")), float(_xml(e, "long"))
        except ValueError:
            continue
        t, s = _t(_xml(e, "updated")), _xml(e, "summary")
        cat = re.search(r"Category:\s*([A-Za-z]+)", s)
        level = (cat[1] if cat else "Information").title()
        if t and t > now - 3 * 86400 and _ok(a, b):
            out.append(ev("tsunami", _xml(e, "id"), f"Tsunami {level.lower()}: {_xml(e, 'title')}", a, b, t, "US Tsunami Warning Centers", "https://www.tsunami.gov/", "live", alert={"Warning": "Red", "Advisory": "Orange", "Watch": "Orange"}.get(level), info=re.sub(r"\s+", " ", s)[:400]))
    return out


def read_volcano(text, now):
    if "<item" not in text:
        raise ValueError("no reports")
    out = []
    for it in re.findall(r"<item[\s>].*?</item>", text, re.S):
        p, t = _xml(it, "point").split(), _t(_xml(it, "pubDate"))
        if len(p) == 2 and t:
            out.append(ev("volcano", _xml(it, "guid") or _xml(it, "title"), _xml(it, "title"), float(p[0]), float(p[1]), t, "Smithsonian / USGS weekly report", _xml(it, "link"), "delayed", info=re.sub(r"\s+", " ", _xml(it, "description"))[:500]))
    return out


# ---- airspace, ships under attack, the US fleet ----
def read_tfr(text, now):
    out, seen = [], set()
    for f in json.loads(text)["features"]:
        p, m = {k.lower(): v for k, v in f["properties"].items()}, _middle(f.get("geometry"))
        i = str(p.get("notam_key") or p.get("notam_id") or f.get("id"))
        if not m or i in seen or not _ok(*m):
            continue
        seen.add(i)
        t = str(p.get("last_modification_datetime") or "")
        t = _t(f"{t[:4]}-{t[4:6]}-{t[6:8]}T{t[8:10]}:{t[10:12]}:00") if re.fullmatch(r"\d{12,14}", t) else _t(t)
        out.append(ev("airspace", i, p.get("title") or "Temporary flight restriction", *m, t or int(now), "FAA temporary flight restriction", "https://tfr.faa.gov/", "live", info=p.get("legal"), country="United States"))
    return out


def read_ukmto(text, now):
    """Rows of numbers; the columns listed under k are places in the shared list of texts."""
    j = json.loads(text)
    t, words = j["t"], j["s"]
    cols = t["c"]
    keyed = {cols[k] if isinstance(k, int) else k for k in t.get("k", [])}
    out = []
    for r in t["r"]:
        d = {c: words[v] if c in keyed and isinstance(v, int) and 0 <= v < len(words) else v for c, v in zip(cols, r)}
        a, b, at = d.get("lat"), d.get("lon"), _t(d.get("ts") or 0)
        if not _ok(a, b) or not at or at < now - 120 * 86400:
            continue
        hurt = [w for w in ("fire", "sunk", "abandoned", "casualty") if d.get(w)]
        out.append(ev("attacks", d.get("id"), f"{d.get('type')}: {d.get('place')}", a, b, min(at, int(now)), "UKMTO, via hormuz.data-tracking.net", "https://www.ukmto.org/", "reported", info=d.get("text"), vessel=d.get("vessel_type"),
                      alert="Red" if hurt or "attack" in str(d.get("type")).lower() else None, size=", ".join(hurt) or None, day=True))
    return out


SEAS = {"Arabian Sea": (16, 64), "Red Sea": (20, 38.5), "Gulf of Aden": (12.3, 47.5), "Gulf of Oman": (24.8, 58.3), "Persian Gulf": (26.9, 51.5), "Mediterranean Sea": (35, 18), "Eastern Mediterranean": (34, 30), "Mediterranean": (35, 18), "Caribbean Sea": (15, -72), "Caribbean": (15, -72),
        "North Sea": (56.5, 3), "Norwegian Sea": (67, 3), "Baltic Sea": (57.5, 19.5), "Atlantic Ocean": (35, -50), "Atlantic": (35, -50), "Philippine Sea": (19, 131), "South China Sea": (13, 114), "East China Sea": (28, 125), "Sea of Japan": (39.5, 134), "Gulf of Thailand": (9.5, 102),
        "Eastern Pacific": (28, -125), "Western Pacific": (18, 145), "South Pacific": (-20, -160), "Pacific Ocean": (20, -160), "Pacific": (20, -160), "Indian Ocean": (-5, 75), "Coral Sea": (-16, 153), "Virginia Capes": (36.5, -74.5), "Southern California": (32, -119)}
HARBORS = {"Yokosuka": (35.29, 139.67), "Sasebo": (33.16, 129.71), "Norfolk": (36.95, -76.33), "San Diego": (32.69, -117.15), "Bremerton": (47.56, -122.64), "Pearl Harbor": (21.35, -157.95), "Guam": (13.45, 144.66), "Busan": (35.1, 129.04), "Singapore": (1.32, 104.02), "Bahrain": (26.21, 50.61),
           "Newport News": (36.98, -76.44), "Mayport": (30.39, -81.4), "Souda Bay": (35.49, 24.12), "Rota": (36.62, -6.33), "Haifa": (32.82, 35.0), "Okinawa": (26.35, 127.8), "Split": (43.5, 16.44), "Naples": (40.84, 14.27)}
BIG = re.compile(r"USS ([A-Z][\w.'\-\s]+?) \((CVN|LHD|LHA)-(\d+)\)")
AREA = re.compile("|".join(sorted(map(re.escape, SEAS), key=len, reverse=True)))


def read_usni(text, now):
    """The newest weekly report: each US carrier and big-deck amphibious ship, pinned at the harbor its sentence names, else in the middle of the sea its section is about."""
    items = [i for i in re.findall(r"<item[\s>].*?</item>", text, re.S) if _t(_xml(i, "pubDate"))]
    if not items:
        raise ValueError("no report")
    it = max(items, key=lambda i: _t(_xml(i, "pubDate")))
    t, url, title = _t(_xml(it, "pubDate")), _xml(it, "link"), _xml(it, "title")
    m = re.search(r"<content:encoded>(.*?)</content:encoded>", it, re.S)
    body = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m[1] if m else ""))
    body = re.sub(r"<figcaption.*?</figcaption>|<p[^>]*wp-caption-text.*?</p>", " ", body, flags=re.S)
    place, where, found = None, None, {}
    for block in re.split(r"</(?:h\d|p|li|div)>", body):
        txt = re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", block))).strip()
        head = re.match(r"In (?:the |and around )?([A-Z][\w .\-]{2,40})$", txt)
        if head:
            sea = AREA.search(head[1])
            where, place = head[1], SEAS[sea[0]] if sea else (find(head[1]) or [None, None, None])[1:3]
            continue
        if re.search(r"US (?:Navy|Marine Corps|Army) photo", txt):
            continue
        for sent in re.split(r"(?<=[.!?]) (?=[A-Z])", txt.replace("George H.W. Bush", "George H.W.\u00a0Bush")):
            for s in BIG.finditer(sent):
                k = f"{s[2]}-{s[3]}"
                if k in found and found[k][4]:
                    continue
                port = next((p for p in HARBORS if re.search(rf"\b(?:in port|moored|pierside|arrived|returned|pulled)\b.*\b{p}\b", sent)), None)
                sea = AREA.search(sent)
                at = HARBORS[port] if port else SEAS[sea[0]] if sea and "homeport" not in sent else place
                if at and at[0] is not None:
                    found[k] = (s[1].replace("\u00a0", " "), at, port or (sea[0] if sea and "homeport" not in sent else where), s[2], bool(port or sea))
    if not found:
        raise ValueError("no ships in the report")
    return [ev("fleet", k, f"USS {n} ({k})", at[0] + .9 * (i % 3 - 1) * (not in_port), at[1] + 1.1 * (i // 3) * (not in_port), t, "USNI News Fleet Tracker, weekly", url, "delayed", info=f"{'Aircraft carrier' if c == 'CVN' else 'Amphibious assault ship'}, {w}. {title}.",
               vessel="Aircraft carrier" if c == "CVN" else "Amphibious assault ship", place=w, rough=not in_port)
            for i, (k, (n, at, w, c, _)) in enumerate(sorted(found.items())) for in_port in [w in HARBORS]]


READ = {"eonet": read_eonet, "gdacs": read_gdacs, "nhc": read_nhc, "nws": read_nws, "tsunami": read_tsunami, "volcano": read_volcano, "tfr": read_tfr, "ukmto": read_ukmto, "usni": read_usni, "infra": lambda text, now: json.loads(text)["made"]}

# ---- news by subject ----
TAGS = [("missiles", r"missiles?|drones?|rockets?|uavs?|air ?strikes?|shahed|icbm|air defen[cs]es?|intercept(?:s|ed|ion)?"), ("drills", r"military (?:drills?|exercises?|maneuvers)|naval (?:drills?|exercises?)|war games?|joint (?:drills?|exercises?|patrols?)|live[- ]fire|drills"),
        ("borders", r"border (?:clash(?:es)?|tensions?|dispute|closure|crossings?|attack|guards?|troops)|(?:close[sd]?|shuts?|seals?|along|cross) (?:the |its )?border|incursions?|buffer zone|demilitari[sz]ed|ceasefire line|line of control"),
        ("airnews", r"airspace|no-fly|flight ban|airports? (?:closed|shut|suspends?)|flights? (?:suspended|cancel(?:l)?ed|diverted|grounded)|gps jamming"), ("portnews", r"port (?:congestion|strike|closure|backlog)|dockworkers?|longshore\w*|ships? (?:queue|waiting|backlog)|freight rates?|supply chains?|shipping (?:delays?|disruption|routes?|lines?)")]
TAGS = [(k, re.compile(rf"\b(?:{rx})\b", re.I)) for k, rx in TAGS]


def tags(title: str) -> list:
    return [k for k, rx in TAGS if rx.search(title)]


def merge(events: list) -> list:
    """Two agencies often list the same storm, volcano or flood: within 150 miles and 4 days it is one event, and the one with an alert level or the newer one is kept."""
    out = []
    rank = lambda e: (e["status"] != "live", not e.get("alert"), -e["t"])
    for e in sorted(events, key=rank):
        if e["layer"] in ("storms", "volcano", "floods", "tsunami") and any(o["layer"] == e["layer"] and o["source"] != e["source"] and abs(o["t"] - e["t"]) < 4 * 86400 and
                                                                           hypot(o["lat"] - e["lat"], (o["lon"] - e["lon"]) * cos(radians(e["lat"]))) < 2.2 for o in out):
            continue
        out.append(e)
    return out


def zones(news: list) -> list:
    """Conflict zones: at least five different conflict stories of the last 24 hours within about 180 miles of each other. Counted, not judged."""
    pts = [n for n in news if (n["kind"] == "conflict" or "missiles" in (n.get("tags") or [])) and not n.get("area") and not re.match(r"Washington|New York|United Nations", n["place"])]                 # officials speak there; the fighting is elsewhere
    dist = lambda a, b: hypot(a["lat"] - b["lat"], (a["lon"] - b["lon"]) * cos(radians(a["lat"]))) * 60
    key = [re.sub(r"\W+", "", p["title"].lower())[:40] for p in pts]
    near = [[j for j, p in enumerate(pts) if dist(c, p) < 155] for c in pts]
    out, left = [], set(range(len(pts)))
    while left:
        size = {i: len({key[j] for j in near[i] if j in left}) for i in left}
        i = max(size, key=size.get)
        if size[i] < 5:
            break
        use, best = [j for j in near[i] if j in left], []
        left -= set(use)
        for j in use:                                         # the same story printed twice counts once
            if key[j] not in {key[x] for x in best}:
                best.append(j)
        best = [pts[x] for x in best]
        names = {}
        for p in best:
            names[p["place"]] = names.get(p["place"], 0) + 1
        a, b = sum(p["lat"] for p in best) / len(best), sum(p["lon"] for p in best) / len(best)
        mid = {"lat": a, "lon": b}
        out.append({"lat": round(a, 2), "lon": round(b, 2), "n": len(best), "nm": round(max(45, min(155, max(dist(mid, p) for p in best) + 20))), "place": max(names, key=names.get), "t": max(p["t"] for p in best), "titles": [p["title"] for p in sorted(best, key=lambda p: -p["t"])[:6]]})
    return out
