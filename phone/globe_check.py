"""Asks every live feed of the Globe tab once and prints what came back. Never fails a build.   python phone/globe_check.py"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.globe import GlobeFeed                                            # noqa: E402

f = GlobeFeed(None)
f.globe.page()
for _ in range(2):                                                             # the second round has the feeds that wait for another one
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda j: f.fetch(j[0], j[1]), f.globe.due()))
for k, s in sorted(f.globe.state.items()):
    d = f.globe.data.get(k)
    print("FEED", k, "ok" if s.get("at") else "FAILED", len(d) if hasattr(d, "__len__") else "", s.get("error") or "")
p = f.globe.page()
print("PAGE", {k: len(v) for k, v in p.items() if hasattr(v, "__len__")})
print("STRAITS", [(x["name"], x["ships"], x["day"]) for x in p["straits"]])
by = {}
for e in p["events"]:
    by.setdefault(e["layer"], []).append((e["title"][:60], e["lat"], e["lon"]))
for k, v in by.items():
    print("EVENTS", k, len(v), v[:3])
print("FLEET", [(e["title"], e.get("place")) for e in p["events"] if e["layer"] == "fleet"])
print("FLEET REPORT", {e.get("info", "")[-70:] for e in p["events"] if e["layer"] == "fleet"})
print("ZONES", [(z["place"], z["n"]) for z in p["zones"]])
