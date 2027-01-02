"""Builds the Globe tab's reference files from open data.   python globe/build_ref.py DOWNLOADS
DOWNLOADS holds: gppd.csv (WRI Global Power Plant Database v1.3.0, CC BY 4.0), lanes.json (Global Shipping Lanes, P. Benden and CIA, CC BY 4.0),
ne_10m_*.json (Natural Earth, public domain). Needs: pip install searoute. Writes frontend/vendor/globe-ref.json (points, routes) and globe-detail.json (borders, names)."""
import csv
import json
import math
import sys
from pathlib import Path

HERE, D = Path(__file__).resolve().parent, Path(sys.argv[1])
OUT = HERE.parent / "frontend" / "vendor"
load = lambda f: json.loads((D / f).read_text(encoding="utf-8"))


def rings(g):
    return [p[0] for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]


def inside(r, x, y):
    q, j = False, len(r) - 1
    for i in range(len(r)):
        if (r[i][1] > y) != (r[j][1] > y) and x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]:
            q = not q
        j = i
    return q


def near(r, x, y):
    c = math.cos(math.radians(y))
    return min(math.hypot((p[0] - x) * c, p[1] - y) for p in r) * 111


def simplify(l, tol):
    """Douglas-Peucker on longitude and latitude."""
    keep, stack = {0, len(l) - 1}, [(0, len(l) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        (x0, y0), (x1, y1) = l[a][:2], l[b][:2]
        dx, dy = x1 - x0, y1 - y0
        n = dx * dx + dy * dy
        best, at = 0, None
        for i in range(a + 1, b):
            t = max(0, min(1, ((l[i][0] - x0) * dx + (l[i][1] - y0) * dy) / n)) if n else 0
            d = math.hypot(l[i][0] - x0 - t * dx, l[i][1] - y0 - t * dy)
            if d > best:
                best, at = d, i
        if best > tol:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [l[i] for i in sorted(keep)]


def pack(lines, tol, q=1000):
    """Each line as whole numbers: the first point, then steps, in 1/q degree."""
    out = []
    for l in lines:
        s = [(round(x * q), round(y * q)) for x, y, *_ in simplify(l, tol)]
        p = [s[0][0], s[0][1]]
        for a, b in zip(s, s[1:]):
            if a != b:
                p += [b[0] - a[0], b[1] - a[1]]
        if len(p) > 2:
            out.append(p)
    return out


def parts(f):
    g = f["geometry"]
    return [] if not g else [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]


def points():
    land = {}
    for f in load("ne_10m_admin_0_countries.json")["features"]:
        for k in ("ISO_A2", "ISO_A2_EH", "WB_A2"):
            if f["properties"].get(k, "-99") != "-99":
                land.setdefault(f["properties"][k].split("-")[-1], []).extend(rings(f["geometry"]))
                break
    out, bad = {}, []
    for ln in (HERE / "data" / "reference.psv").read_text(encoding="utf-8").splitlines():
        if not ln or ln[0] == "#":
            continue
        k, name, a, b, cc, info = ln.split("|")
        a, b = float(a), float(b)
        if cc == "-":
            hit = next((c for c, rs in land.items() if any(inside(r, b, a) for r in rs)), None)
            if hit and "Reef" not in name and "Das Island" not in name:
                bad.append(f"{name}: says at sea, lies in {hit}")
        elif not any(inside(r, b, a) for r in land.get(cc, [])):
            km = min((near(r, b, a) for r in land.get(cc, [])), default=9e9)
            if km > (30 if k in ("port", "lng", "refinery", "base", "spr") else 12):
                bad.append(f"{name}: {km:.0f} km from {cc}")
        out.setdefault(k, []).append([name, a, b, "" if cc == "-" or name == "Sevastopol" else cc, info])
    return out, bad


def main():
    import searoute
    ref, bad = points()
    for b in bad:
        print("CHECK", b)
    rows = list(csv.DictReader((D / "gppd.csv").open(encoding="utf-8")))
    fuel = lambda r: r["primary_fuel"]
    row = lambda r: [r["name"], round(float(r["latitude"]), 3), round(float(r["longitude"]), 3), r["country_long"], f"{fuel(r)}. {float(r['capacity_mw']):,.0f} MW" + (f", {r['owner']}" if r["owner"] else ""), round(float(r["capacity_mw"]))]
    ref["power"] = sorted((row(r) for r in rows if float(r["capacity_mw"]) >= 1000 and fuel(r) != "Nuclear"), key=lambda r: -r[5])
    ref["nuclear"] = sorted((row(r) for r in rows if fuel(r) == "Nuclear"), key=lambda r: -r[5])
    lanes = {f["properties"]["Type"]: parts(f) for f in load("lanes.json")["features"]}
    ref["lanes"] = {"major": pack(lanes["Major"], .05, 100), "middle": pack(lanes["Middle"], .08, 100)}
    P = {r[0]: (r[2], r[1]) for r in ref["port"]}
    P.update({"Ras Tanura": (50.2, 26.7), "Houston ": (-94.6, 29.2)})
    R = [("Asia to Europe, through Suez", "Shanghai", "Rotterdam", "Containers"), ("Asia to US West Coast", "Shanghai", "Los Angeles", "Containers"), ("Asia to US East Coast, through Panama", "Busan", "Savannah", "Containers"),
         ("North Atlantic", "Rotterdam", "New York and New Jersey", "Containers"), ("Gulf crude to East Asia, through Hormuz and Malacca", "Ras Tanura", "Ningbo-Zhoushan", "Crude oil"), ("Gulf crude to India", "Ras Tanura", "Mundra", "Crude oil"),
         ("US Gulf to Europe", "Houston ", "Rotterdam", "Crude oil and LNG"), ("Australian iron ore to China", "Port Hedland", "Qingdao", "Iron ore"), ("Brazilian iron ore to China", "Ponta da Madeira", "Qingdao", "Iron ore"), ("Brazilian soybeans to China", "Santos", "Shanghai", "Soybeans"),
         ("Black Sea grain", "Odesa", "Port Said East", "Wheat and corn"), ("Australian coal to Japan", "Newcastle", "Tokyo", "Coal")]
    ref["routes"] = []
    for name, a, b, what in R:
        r = searoute.searoute(list(P[a]), list(P[b]), units="naut")
        l, seg = r.geometry.coordinates, [[]]
        for p in l:                                                                                     # cut at the date line
            if seg[-1] and abs(((p[0] + 540) % 360 - 180) - seg[-1][-1][0]) > 180:
                seg.append([])
            seg[-1].append([(p[0] + 540) % 360 - 180, p[1]])
        ref["routes"].append({"name": name, "what": what, "nm": round(r.properties["length"]), "lines": pack([s for s in seg if len(s) > 1], .03, 100)})
    land = [("China-Europe rail (northern corridor)", "Containers", [[108.9, 34.3], [103.8, 36.1], [87.6, 43.8], [80.2, 44.2], [73.1, 49.8], [60.6, 56.8], [49.1, 55.8], [37.6, 55.8], [27.6, 53.9], [23.7, 52.1], [21.0, 52.2], [13.4, 52.5], [6.8, 51.4]]),
            ("Middle Corridor (Trans-Caspian)", "Containers", [[80.2, 44.2], [76.9, 43.2], [65.5, 44.8], [51.2, 43.6], [49.9, 40.4], [44.8, 41.7], [43.1, 40.6], [32.9, 39.9], [29.0, 41.0], [23.3, 42.7], [19.0, 47.5]]),
            ("North-South Corridor (INSTC)", "Mixed freight", [[72.9, 19.0], [66.0, 23.5], [58.5, 25.3], [56.3, 27.2], [51.4, 35.7], [50.0, 37.3], [49.9, 40.4], [48.0, 46.3], [37.6, 55.8]])]
    ref["corridors"] = [{"name": n, "what": w, "lines": pack([p], 0, 100)} for n, w, p in land]
    ref["made"] = {"power": "WRI Global Power Plant Database 1.3.0 (CC BY 4.0), 2021", "lanes": "Global Shipping Lanes, P. Benden and CIA (CC BY 4.0)", "routes": "Shortest sea routes worked out with searoute (Apache 2.0)"}
    (OUT / "globe-ref.json").write_text(json.dumps(ref, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    st = [l for f in load("ne_10m_admin_1_states_provinces_lines.json")["features"] if (f["properties"].get("MIN_ZOOM") or 99) <= 7 for l in parts(f)]
    coast = [l for f in load("ne_10m_coastline.json")["features"] for l in parts(f) if len(l) > 12]
    labels, seen = [], set()
    for f in sorted(load("ne_10m_admin_1_label_points.json")["features"], key=lambda f: f["properties"]["scalerank"]):
        p = f["properties"]
        if p["scalerank"] <= 8 and p["name"] and p["adm1_code"] not in seen:
            seen.add(p["adm1_code"])
            x, y = f["geometry"]["coordinates"][:2]
            labels.append([p["name"], round(y, 2), round(x, 2), p["scalerank"]])
    names = [[p["name"], round(p["latitude"], 3), round(p["longitude"], 3), p["scalerank"], 1 if p["adm0cap"] else 0, max(0, p["pop_max"])] for p in (f["properties"] for f in load("ne_10m_populated_places_simple.json")["features"])]
    ctry = [[p["NAME"], round(p["LABEL_Y"], 2), round(p["LABEL_X"], 2), p["LABELRANK"]] for p in (f["properties"] for f in load("ne_50m_admin_0_countries.json")["features"])]
    det = {"states": pack(st, .01), "coast": pack(coast, .004), "stateNames": labels, "cities": sorted(names, key=lambda c: (c[3], -c[5])), "countries": sorted(ctry, key=lambda c: c[3])}
    (OUT / "globe-detail.json").write_text(json.dumps(det, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for f in ("globe-ref.json", "globe-detail.json"):
        print(f, round((OUT / f).stat().st_size / 1e6, 2), "MB")
    print({k: len(v) for k, v in {**ref, **det}.items()})


main()
