"""Makes globe-infra.json for the Globe tab: oil and gas pipelines, LNG terminals and nuclear plants from Global Energy Monitor (CC BY 4.0), ports from IMF PortWatch.
GitHub runs it with every site build (phone.yml); both apps download the small file it makes.   python phone/globe_job.py site/globe-infra.json [the last good file]
A part that fails keeps what the last good file had."""
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

GEM = "https://publicgemdata.nyc3.cdn.digitaloceanspaces.com/"
MAPS = "https://raw.githubusercontent.com/GlobalEnergyMonitor/interim-maps/main/trackers/"            # the config of each public map names its newest data file
WORK = "https://raw.githubusercontent.com/GlobalEnergyMonitor/oil-and-gas-maps/main/trackers/"            # their working copy, used only when the published file is gone
SRC = {"oil": ("goit", GEM + "interim_maps/goit_map_2026-06.1.geojson", [WORK + "goit/goit_map_latest.geojson"]),
       "gas": ("ggit", GEM + "Current_maps/ggit-lng/ggit-lng_map_2026-10-v2.geojson", [WORK + "ggit/ggit_map_latest.geojson", WORK + "ggit-goget-gogpt/lng_map_latest.geojson"]),
       "nuclear": ("gnpt", GEM + "Current_maps/gnpt/gnpt_map_2026-08.geojson", [])}
PW = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
KEEP = {"operating": "Operating", "construction-plus": "Being built", "construction": "Being built"}


def first(p, *names):
    return next((p[n] for n in names if p.get(n) not in (None, "", "--")), "")


def plain(p):
    """The same fields under the same names, whichever of their files this came from."""
    return {"name": text(first(p, "name", "PipelineName")), "status": KEEP.get(str(first(p, "status-legend", "status", "Status")).lower()), "areas": text(str(first(p, "areas", "all-countries", "country-area1", "CountriesOrAreas")).replace(";", ", ").replace(" ,", ",")),
            "owner": text(re.sub(r"\s*\[[^\]]*\]", "", str(first(p, "owner", "Owner")))), "cap": first(p, "capacity-table", "capacity", "Capacity"), "unit": first(p, "units-of-m", "CapacityUnits"), "kind": str(first(p, "tracker-display", "tracker-custom", "FacilityType")).lower(), "fuel": str(first(p, "fuel", "Fuel"))}


def newest(part):
    """The features of a data file: the address in the map's own config first, then the last known address, then the working copy. Returns (features, where from)."""
    folder, known, work = SRC[part]
    urls = [known]
    try:
        with urllib.request.urlopen(MAPS + folder + "/config.js", timeout=60) as r:
            m = re.search(r"""^\s*geojson:\s*['"](https://publicgemdata[^'"]+)""", r.read().decode(), re.M)
        urls = [m[1]] + [u for u in urls if u != m[1]] if m else urls
    except OSError:
        pass
    for u in urls:
        try:
            return get(u, 2)["features"], u
        except (OSError, ValueError) as e:
            print(part, u, type(e).__name__, str(e)[:80])
    if not work:
        raise ValueError("no file")
    return [f for u in work for f in get(u)["features"]], "working copy"


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Q-DATA globe (github.com/a01henrygm/nq-es-options)"}), timeout=240) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def simplify(l, tol):
    keep, stack = {0, len(l) - 1}, [(0, len(l) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        (x0, y0), (x1, y1) = l[a][:2], l[b][:2]
        dx, dy = x1 - x0, y1 - y0
        n, best, at = dx * dx + dy * dy, 0, None
        for i in range(a + 1, b):
            t = max(0, min(1, ((l[i][0] - x0) * dx + (l[i][1] - y0) * dy) / n)) if n else 0
            d = math.hypot(l[i][0] - x0 - t * dx, l[i][1] - y0 - t * dy)
            if d > best:
                best, at = d, i
        if best > tol:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [l[i] for i in sorted(keep)]


def pack(l, tol=.03, q=100):
    s = [(round(p[0] * q), round(p[1] * q)) for p in simplify(l, tol)]
    out = [*s[0]]
    for a, b in zip(s, s[1:]):
        if a != b:
            out += [b[0] - a[0], b[1] - a[1]]
    return out if len(out) > 2 else None


def text(v):
    return re.sub(r"\s+", " ", str(v or "")).strip(" ,;")[:90]


def parts(g):
    """The lines of any geometry, and its points."""
    if not g:
        return [], []
    t, c = g["type"], g.get("coordinates")
    if t == "GeometryCollection":
        a = [parts(x) for x in g["geometries"]]
        return [l for x in a for l in x[0]], [p for x in a for p in x[1]]
    return ([c] if t == "LineString" else c if t == "MultiLineString" else []), ([c] if t == "Point" else c if t == "MultiPoint" else [])


def length(l):
    return sum(math.hypot((b[0] - a[0]) * math.cos(math.radians(a[1])), b[1] - a[1]) * 111 for a, b in zip(l, l[1:]))


def pipes(features, want=lambda p: True, least=60):
    """[[name, info, line, line...]], longest first. Only pipelines that run or are being built, and at least `least` km long."""
    out = {}
    for f in features:
        p = plain(f["properties"])
        st = p["status"]
        ls = [l for l in parts(f["geometry"])[0] if len(l) > 1]
        if not st or not ls or not want(p):
            continue
        k = (p["name"] or "Pipeline", st)
        e = out.setdefault(k, {"km": 0, "info": ", ".join(x for x in (st, p["areas"], p["owner"]) if x), "lines": []})
        e["km"] += sum(map(length, ls))
        e["lines"] += [x for x in map(pack, ls) if x]
    return [[k[0], e["info"], *e["lines"]] for k, e in sorted(out.items(), key=lambda kv: -kv[1]["km"]) if e["km"] >= least and e["lines"]]


def spots(features, info, want=lambda p: True):
    """One row per site: units at the same site are added up."""
    out = {}
    for f in features:
        p, pts = plain(f["properties"]), parts(f["geometry"])[1]
        st = p["status"]
        if not st or not pts or not want(p):
            continue
        k = (p["name"], round(pts[0][1], 1), round(pts[0][0], 1))
        e = out.setdefault(k, {"at": pts[0], "cap": 0.0, "n": 0, "st": st, "p": p})
        e["n"] += 1
        e["st"] = "Operating" if "Operating" in (st, e["st"]) else st
        try:
            e["cap"] += float(str(p["cap"] or 0).replace(",", ""))
        except ValueError:
            pass
    return [[k[0], round(e["at"][1], 3), round(e["at"][0], 3), e["p"]["areas"], info(e)] for k, e in out.items() if k[0]]


def gem(part):
    fs, where = newest(part)
    print(part, "from", where)
    if part == "oil":
        return {"oil": pipes(fs, lambda p: p["fuel"] != "CO2")}
    if part == "nuclear":
        return {"nuclear": spots(fs, lambda e: f"{e['st']}. {e['cap']:,.0f} MW, {e['n']} reactor{'s' * (e['n'] > 1)}")}
    lng = lambda e: f"{'Export' if 'export' in e['p']['kind'] else 'Import'}. {e['st']}" + (f". {e['cap']:,.1f} million tonnes a year" if e["cap"] and e["p"]["unit"] in ("mtpa", "") else "") + (f", {e['p']['owner']}" if e["p"]["owner"] else "")
    out, imp = (spots(fs, lng, lambda p, k=k: k in p["kind"]) for k in ("export", "import"))                     # a site that does both is one marker
    at = {r[0]: r for r in out}
    for r in imp:
        if r[0] in at:
            at[r[0]][4] += ". Also an import terminal"
        else:
            out.append(r)
    return {"gas": pipes(fs, lambda p: "import" not in p["kind"] and "export" not in p["kind"], 120), "lng": out}


def ports():
    q = lambda svc, **k: PW + svc + "/FeatureServer/0/query?" + urllib.parse.urlencode({"f": "json", "outSR": 4326, "returnGeometry": "true", **k})
    rows = get(q("PortWatch_ports_database", where="1=1", outFields="*", orderByFields="vessel_count_total DESC", resultRecordCount=700))["features"]
    out = []
    for f in rows:
        p = {k.lower(): v for k, v in f["attributes"].items()}
        a, b = p.get("lat") or f["geometry"]["y"], p.get("lon") or f["geometry"]["x"]
        n = {k: int(p.get("vessel_count_" + k) or 0) for k in ("total", "container", "dry_bulk", "tanker")}
        out.append([text(p.get("portname")), round(a, 3), round(b, 3), text(p.get("country")), f"{n['total']:,} ship calls a year: {n['container']:,} container, {n['dry_bulk']:,} bulk, {n['tanker']:,} tanker", n["total"], str(p.get("portid"))])
    try:                                                     # how busy each port is now: the last seven days counted against the same dates a year earlier
        last = get(q("Daily_Ports_Data", where="1=1", outFields="date", orderByFields="date DESC", resultRecordCount=1, returnGeometry="false"))["features"][0]["attributes"]["date"]
        end = time.strptime(last[:10], "%Y-%m-%d") if isinstance(last, str) else time.gmtime(last / 1000)
        e = time.mktime(end)
        day = lambda t: time.strftime("%Y-%m-%d", time.localtime(t))
        calls = []
        for back in (0, 364):
            w = f"date > DATE '{day(e - (7 + back) * 86400)}' AND date <= DATE '{day(e - back * 86400)}'"
            r = get(q("Daily_Ports_Data", where=w, returnGeometry="false", groupByFieldsForStatistics="portid", outStatistics=json.dumps([{"statisticType": "sum", "onStatisticField": "portcalls", "outStatisticFieldName": "n"}]), resultRecordCount=2000))["features"]
            calls.append({str(x["attributes"]["portid"]): x["attributes"]["n"] or 0 for x in r})
        for p in out:
            a, b = calls[0].get(p[6]), calls[1].get(p[6])
            p.append([round(a), round(100 * (a / b - 1)), day(e)] if a is not None and b and b >= 7 else None)
    except Exception as x:
        print("port activity:", type(x).__name__, str(x)[:200])
    return {"ports": out}


def main():
    out, old = {}, {}
    if len(sys.argv) > 2:
        try:
            old = json.load(open(sys.argv[2], encoding="utf-8"))
        except (OSError, ValueError):
            pass
    made = dict(old.get("made") or {})
    for name, f, least, credit in (("oil", lambda: gem("oil"), 50, "Global Energy Monitor, Global Oil Infrastructure Tracker, June 2026 (CC BY 4.0)"), ("gas", lambda: gem("gas"), 50, "Global Energy Monitor, Global Gas Infrastructure Tracker, October 2026 (CC BY 4.0)"),
                                   ("nuclear", lambda: gem("nuclear"), 100, "Global Energy Monitor, Global Nuclear Power Tracker, August 2026 (CC BY 4.0)"), ("ports", ports, 300, "IMF PortWatch")):
        if name != "ports" and time.time() - old.get("at_" + name, 0) < 10 * 86400:                # these change a few times a year
            continue
        try:
            got = f()
            if any(len(v) < least for v in got.values()):
                raise ValueError({k: len(v) for k, v in got.items()})
            out.update(got)
            made[name] = credit
            out["at_" + name] = int(time.time())
            if "lng" in got:
                made["lng"] = credit
            print(name, {k: len(v) for k, v in got.items()})
        except Exception as e:
            print(name, "FAILED, the last good data stays:", type(e).__name__, str(e)[:200])
    for k in ("oil", "gas", "lng", "nuclear", "ports"):
        if k not in out and old.get(k):
            out[k] = old[k]
    for k in old:
        if k.startswith("at_"):
            out.setdefault(k, old[k])
    if not any(k in out for k in ("oil", "gas", "nuclear", "ports")):
        return 1
    out.update(made=made, made_at=int(time.time()))
    s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    open(sys.argv[1], "w", encoding="utf-8").write(s)
    print(sys.argv[1], round(len(s) / 1e6, 2), "MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
