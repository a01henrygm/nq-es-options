"""The Globe tab's feeds. Every row here is TEST DATA ONLY, in the shape each site answers with."""
import io
import json
import time
import zipfile

import httpx
import pytest

from backend import globe as gl
from backend.services.places import find

NOW = 1798866000                                          # 2027-01-02 05:00 UTC
ISO = lambda back=0: time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(NOW - back))


def track(i="630001209", lat=26.3, lon=56.4, back=60, **x):
    return {"ais_mmsi": i, "mmsi": "214", "name": "TEST ONE", "latitude": lat, "longitude": lon, "timestamp": ISO(back), "ship_category": "Crude Oil Tanker", "speed": 11.0, "hdg": 511, "course": 130.0, "dwt": 300000.0, **x}


def ow(i=1, lat=1.2, lon=103.7, type=81, back=30):
    return {"type": "FeatureCollection", "features": [{"id": i, "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": {"mmsi": i, "name": "T", "type": type, "sog": 9.5, "cog": 90, "heading": 91, "position_at": ISO(back)}}]}


@pytest.fixture
def g():
    t = [float(NOW)]
    x = gl.Globe(lambda: t[0]); x.t = t; x.page()
    return x


B = lambda j: (j if isinstance(j, str) else json.dumps(j)).encode()


def test_headlines_are_pinned_where_they_say():
    at = lambda s, d="": (find(s, d) or [None])[0]
    assert at("Iran seizes tanker in Strait of Hormuz") == "Strait of Hormuz" and find("Explosion in Houston")[3] is False
    assert at("Israeli strikes hit southern Lebanon") == "Lebanon" and at("US seizes tanker off Venezuela") == "Venezuela"       # where it happened, not who did it
    assert at("North Korea fires missile") == "North Korea" and find("France votes")[3] is True                                     # a country is an area, never an exact spot
    assert at("Apple shares slip") is None and at("Talks resume", "Officials met in Vienna") == "Vienna"


def test_only_reported_positions_and_the_newest_wins(g):
    assert g.give("hormuz", B([track(), track("2", ship_category="Tug"), track(None, mmsi="77", lat=0, lon=0), track("3", back=9000)]))
    s = g.page()["ships"]
    assert [x["id"] for x in s] == ["630001209"] and s[0]["kind"] == "oil" and s[0]["hdg"] == 130.0                               # tugs, 0/0 and old reports are left out
    assert g.give("ow:suez", B(ow(630001209, 26.5, 56.5, 80, back=5)))
    s = g.page()["ships"]
    assert len(s) == 1 and s[0]["lat"] == 26.5 and s[0]["dwt"] == 300000.0 and s[0]["type"] == "Crude Oil Tanker"               # newest position, other feed's details kept


def test_gas_and_cargo_are_told_apart():
    assert [gl.name_kind(x) for x in ("LNG Tanker", "LPG Carrier", "Crude Oil Tanker", "Asphalt/Bitumen Tanker", "Bulk Carrier", "Accommodation Ship")] == ["gas", "gas", "oil", "oil", "bulk", None]
    assert gl.name_kind("Container Ship") == "box" and gl.name_kind("Vehicle Carrier") == "cargo" and gl.ais_kind(35) == "navy"
    assert gl.ais_kind(84) == "oil" and gl.ais_kind(70) == "cargo" and gl.ais_kind(36) is None


def test_trail_keeps_reports_and_drops_false_jumps(g):
    for i in range(5):
        g.t[0] = NOW + i * 1800
        g.give("ow:malacca", B({"features": [{"id": 9, "geometry": {"coordinates": [103.0 + i * .08, 1.2]}, "properties": {"mmsi": 9, "type": 80, "sog": 10, "position_at": g.t[0]}}]}))
    d = g.page()
    assert len(d["trails"]["9"]) == 5 and d["since"] == NOW
    g.give("ow:malacca", B({"features": [{"id": 9, "geometry": {"coordinates": [110.0, 5.0]}, "properties": {"mmsi": 9, "type": 80, "position_at": g.t[0] + 60}}]}))
    assert "9" not in g.page()["trails"]                                                                                          # 450 miles in a minute: a false position, no line is drawn


def test_past_day_of_moving_tankers_is_asked_for_once(g):
    [g.due() for _ in range(1)]
    g.give("hormuz", B([track(), track("5", ship_category="Bulk Carrier"), track("6", speed=0.0)]))
    first = [x for x in g.due() if x[0].startswith("track:")]
    assert [x[0] for x in first] == ["track:630001209"] and "mmsi=630001209&hours=24" in first[0][1]
    assert g.give(first[0][0], B([{"latitude": 26.0 + i * .1, "longitude": 56.4, "timestamp": ISO(7200 - i * 1800), "course": 1, "speed": 9, "zone": "x"} for i in range(4)]))
    assert len(g.page()["trails"]["630001209"]) >= 4 and not [x for x in g.due() if x[0].startswith("track:")]


def test_hormuznow_is_used_only_when_its_layout_is_understood(g):
    row = {"mmsi": 11, "name": "A", "lat": 26.4, "lon": 56.5, "sog": 12, "cog": 120, "shipType": 82, "lastSeen": ISO(20)}
    assert g.give("hormuznow", B({"generatedAt": ISO(), "vessels": [row]}))
    assert g.give("hormuznow", B({"updatedAt": ISO(), "fields": ["mmsi", "lat", "lon", "type"], "vessels": [[11, 26.4, 56.5, 82]]}))
    assert not g.give("hormuznow", B({"v": [[11, 26.4, 56.5, 82]]})) and g.state["hormuznow"]["error"]                           # no names: never guessed
    assert not g.give("hormuznow", B({"generatedAt": ISO(), "vessels": [{**row, "lat": 56.4, "lon": 26.5}]}))                   # outside its own area: misread
    assert len(g.page()["ships"]) == 1                                                                                            # the last good answer stays


def test_a_failed_feed_says_so_waits_longer_and_planes_change_site(g):
    assert {k for k, *_ in g.due()} >= {"hormuz", "planes", "gdelt", "rss:BBC"} and not g.due()
    g.fail("planes", "The site answered with error 451")
    g.t[0] += 16
    assert "planes" not in {k for k, *_ in g.due()}
    g.t[0] += 60; g.page()
    assert "adsb.fi" in next(u for k, u, _ in g.due() if k == "planes")
    src = {s["name"]: s for s in g.page()["sources"]}
    assert src["Military aircraft"]["at"] is None and "451" in src["Military aircraft"]["error"]


def test_closed_tab_only_listens_to_ships(g):
    g.due(); g.t[0] += 3700
    assert all(k.startswith(gl.SHIPS) for k, *_ in g.due())


def test_rss_quakes_planes_prices_and_straits(g):
    rss = f"""<rss><channel><item><title><![CDATA[Drone attack hits refinery in Novorossiysk &amp; port]]></title><link>https://x.test/a</link><pubDate>{time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime(NOW - 300))}</pubDate></item>
      <item><title>Nothing named here</title><link>https://x.test/b</link><pubDate>{time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime(NOW))}</pubDate></item></channel></rss>"""
    assert g.give("rss:BBC", B(rss)) and not g.give("rss:NYT", b"<html>blocked</html>")
    assert g.give("quakes", B({"features": [{"id": "q", "geometry": {"coordinates": [139.0, 35.0, 10]}, "properties": {"mag": 5.1, "place": "T", "time": NOW * 1000, "url": "https://x.test"}}]}))
    assert g.give("planes", B({"now": NOW * 1000, "ac": [{"hex": "ae1", "flight": "RCH1 ", "t": "C17", "lat": 50, "lon": 8, "track": 90, "alt_baro": 31000, "gs": 440, "seen_pos": 1}, {"hex": "ae2"}, {"hex": "ae3", "lat": 1, "lon": 1, "alt_baro": "ground"}]}))
    assert g.give("prices:CL=F", B({"chart": {"result": [{"meta": {"regularMarketPrice": 70.0, "chartPreviousClose": 69.0, "regularMarketTime": NOW}}]}}))
    rows = [{"attributes": {"date": f"{y}-12-{d:02d}", "portname": "Strait of Hormuz", "n_tanker": n, "n_total": 2 * n, "n_container": 1, "n_dry_bulk": 2}} for y, n in ((2026, 5), (2025, 20)) for d in range(15, 25)]
    assert g.give("straits", B({"features": rows}))
    d = g.page()
    assert [(n["place"], n["kind"], n["area"]) for n in d["news"]] == [("Novorossiysk", "energy", False)] and d["news"][0]["title"].endswith("& port")
    assert len(d["planes"]) == 1 and d["quakes"][0]["mag"] == 5.1 and d["prices"][0] == {"name": "WTI", "price": 70.0, "change": 1.45, "t": NOW}
    assert d["straits"] == [{"name": "Hormuz", "lat": 26.57, "lon": 56.25, "tankers": 5.0, "ships": 10.0, "container": 1.0, "bulk": 2.0, "day": "2026-12-24", "year": -75}]


def zipped(text):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.CSV", text)
    return b.getvalue()


def test_gdelt_end_to_end_through_the_computer_feed():
    def ev(url, kind="4", n="9"):
        c = [""] * 61
        c[31], c[51], c[52], c[56], c[57], c[59], c[60] = n, kind, "Kharkiv, Kharkivska Oblast, Ukraine", "49.98", "36.25", "20270102044500", url
        return "\t".join(c)

    def art(url, title):
        c = [""] * 27
        c[4], c[26] = url, f"<PAGE_TITLE>{title}</PAGE_TITLE>"
        return "\t".join(c)
    seen = []

    def answer(r):
        seen.append(str(r.url))
        if r.url.path.endswith("lastupdate.txt"):
            return httpx.Response(200, text="1 a http://data.gdeltproject.org/gdeltv2/20270102044500.export.CSV.zip\n1 a http://data.gdeltproject.org/gdeltv2/20270102044500.mentions.CSV.zip\n1 a http://data.gdeltproject.org/gdeltv2/20270102044500.gkg.csv.zip")
        if "20270102044500.export" in str(r.url):
            return httpx.Response(200, content=zipped("\n".join([ev("https://a.test/1"), ev("https://a.test/2", "1"), ev("https://a.test/3")])))
        if "20270102044500.gkg" in str(r.url):
            return httpx.Response(200, content=zipped("\n".join([art("https://a.test/1", "Missile strike on Kharkiv &#x2013; officials"), art("https://a.test/2", "War in Ukraine"), art("https://a.test/3", "Local bakery wins prize")])))
        return httpx.Response(404)
    f = gl.GlobeFeed(None, httpx.Client(transport=httpx.MockTransport(answer)), clock=lambda: float(NOW))
    f.fetch("gdelt", "http://data.gdeltproject.org/gdeltv2/lastupdate.txt")
    n = f.page()["news"]
    assert [(x["title"], x["place"], x["kind"]) for x in n] == [("Missile strike on Kharkiv \u2013 officials", "Kharkiv, Ukraine", "conflict")]
    f.fetch("hormuz", "https://hormuz.data-tracking.net/api/ships")
    assert "404" in f.globe.state["hormuz"]["error"]


def test_trails_survive_a_restart(tmp_path):
    from backend.database import Database
    db, t = Database(tmp_path / "g.db"), [float(NOW)]
    a = gl.Globe(lambda: t[0], db=db)
    for i in range(3):
        t[0] = NOW + i * 1800
        a.give("bab", B([{**track(lat=14 + i * .1, lon=42.5), "timestamp": t[0]}]))
    a.save()
    assert len(gl.Globe(lambda: t[0], db=db).trails["630001209"]) == 3


def test_page_and_phone(tmp_path, monkeypatch):
    import asyncio
    from datetime import datetime, timezone
    from backend.phone_engine import PhoneEngine
    monkeypatch.setenv("NQES_DATA_DIR", str(tmp_path)); monkeypatch.setenv("NQES_STANDALONE", "1")
    e = PhoneEngine(str(tmp_path), clock=lambda: datetime.fromtimestamp(NOW, timezone.utc))
    assert json.loads(e.globe_due()) == []                                                                                        # nothing is downloaded until the tab is opened
    s, _, t = asyncio.run(e.request("GET", "/api/globe?source=alpaca"))
    assert s == 200 and json.loads(t)["available"]
    names = [x[0] for x in json.loads(e.globe_due())]
    assert "hormuz" in names and "gdelt" not in names
    assert e.globe_give("hormuz", B([track()])) and len(json.loads(asyncio.run(e.request("GET", "/api/globe"))[2])["ships"]) == 1


# ---- 1.59.0: the second set of feeds ----
from backend import globe_feeds as gf


def test_natural_events_and_which_agency_wins(g):
    assert g.give("eonet", B({"events": [{"id": "E1", "title": "Tropical Storm Test", "link": "https://x.test", "categories": [{"id": "severeStorms"}], "sources": [{"id": "JTWC", "url": "https://x.test/j"}], "geometry": [{"date": ISO(90000), "type": "Point", "coordinates": [130.0, 15.0], "magnitudeValue": 45, "magnitudeUnit": "kts"}, {"date": ISO(3600), "type": "Point", "coordinates": [129.0, 16.0], "magnitudeValue": 60, "magnitudeUnit": "kts"}]},
        {"id": "E2", "title": "Test Prescribed Fire", "categories": [{"id": "wildfires"}], "geometry": [{"date": ISO(), "type": "Point", "coordinates": [1, 2]}]}]}))
    gd = lambda kind, i, name: f"<item><title>{name}</title><link>https://g.test</link><pubDate>Sat, 02 Jan 2027 03:00:00 GMT</pubDate><geo:Point><geo:lat>16.1</geo:lat><geo:long>129.2</geo:long></geo:Point><gdacs:eventtype>{kind}</gdacs:eventtype><gdacs:alertlevel>Orange</gdacs:alertlevel><gdacs:eventid>{i}</gdacs:eventid></item>"
    assert g.give("gdacs", B("<rss>" + gd("TC", 9, "Tropical Cyclone TEST") + gd("EQ", 8, "Quake") + "</rss>"))
    e = g.page()["events"]
    assert [(x["layer"], x["source"], x["alert"]) for x in e] == [("storms", "GDACS", "Orange")]                       # one storm, two agencies: the one with a level; no prescribed burns, quakes come from USGS
    assert g.give("nhc", B({"activeStorms": []})) and not g.give("nhc", b"<html>")


def test_warnings_airspace_and_volcanoes_are_read():
    poly = {"type": "Polygon", "coordinates": [[[-100, 40], [-98, 40], [-98, 42], [-100, 42]]]}
    w = gf.read_nws(json.dumps({"features": [{"properties": {"id": "a", "event": "Tornado Warning", "areaDesc": "Test", "severity": "Extreme", "sent": ISO()}, "geometry": poly}, {"properties": {"id": "b", "event": "X", "severity": "Severe", "sent": ISO()}, "geometry": None}]}), NOW)
    assert len(w) == 1 and w[0]["alert"] == "Red" and (w[0]["lat"], w[0]["lon"]) == (41, -99) and w[0]["status"] == "live"
    f = gf.read_tfr(json.dumps({"features": [{"properties": {"NOTAM_KEY": "1/1", "TITLE": "Test", "LAST_MODIFICATION_DATETIME": "202701020400"}, "geometry": poly}] * 2}), NOW)
    assert len(f) == 1 and f[0]["t"] == NOW - 3600
    t = gf.read_tsunami(f"<feed xmlns:geo='x'><entry><title>10 miles S of Test</title><updated>{ISO(60)}</updated><geo:lat>54</geo:lat><geo:long>-160</geo:long><id>u</id><summary><b>Category:</b> Warning</summary></entry></feed>", NOW)
    assert t[0]["alert"] == "Red" and gf.read_tsunami("<feed></feed>", NOW) == []
    v = gf.read_volcano("<rss xmlns:georss='x'><item><title>Test (Japan)</title><pubDate>Thu, 31 Dec 2026 10:00:00 GMT</pubDate><georss:point>35.1 139.2</georss:point><description>x</description></item></rss>", NOW)
    assert (v[0]["lat"], v[0]["lon"]) == (35.1, 139.2)


def test_ship_attacks_read_the_shared_text_list():
    j = {"t": {"c": ["id", "type", "vessel_type", "place", "lat", "lon", "ts", "fire", "text"], "k": [1, 2, 3, 8], "r": [[7, 0, 1, 2, 26.0, 56.0, NOW - 86400, 1, 3], [8, 0, 1, 2, 0, 0, NOW, 0, 3], [9, 0, 1, 2, 26.0, 56.0, NOW - 200 * 86400, 0, 3]]}, "s": ["Attack", "Tanker", "Off Test", "A long text"]}
    e = gf.read_ukmto(json.dumps(j), NOW)
    assert len(e) == 1 and e[0]["title"] == "Attack: Off Test" and e[0]["info"] == "A long text" and e[0]["size"] == "fire" and e[0]["status"] == "reported"


def test_fleet_report_pins_harbors_and_seas():
    body = "&lt;p class=&quot;wp-caption-text&quot;&gt;USS Gerald R. Ford (CVN-78) in the Red Sea. US Navy photo&lt;/p&gt;".replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"') + "<h2>In Japan</h2><p>USS <em>George Washington</em> (CVN-73) is in port in Yokosuka.</p><h2>In the Arabian Sea</h2><p>The carrier USS <em>Theodore Roosevelt</em> (CVN-71) is operating in the Arabian Sea.</p><p>Carrier Air Wing 11, aboard USS <em>Theodore Roosevelt</em> (CVN-71), homeported at Naval Station Norfolk.</p><p>USS <em>George H.W. Bush</em> (CVN-77) is operating in the Arabian Sea.</p>"
    r = gf.read_usni(f"<rss><item><title>Tracker: Test</title><link>https://u.test</link><pubDate>Mon, 28 Dec 2026 18:00:00 GMT</pubDate><content:encoded><![CDATA[{body}]]></content:encoded></item></rss>".replace("<rss>", "<rss><item><title>Old</title><pubDate>Mon, 07 Dec 2026 18:00:00 GMT</pubDate></item>"), NOW)
    d = {x["id"]: x for x in r}
    assert set(d) == {"fleet:CVN-73", "fleet:CVN-71", "fleet:CVN-77"} and d["fleet:CVN-73"]["lat"] == 35.29 and not d["fleet:CVN-73"]["rough"] and abs(d["fleet:CVN-71"]["lat"] - 16) < 1 and d["fleet:CVN-71"]["rough"] and d["fleet:CVN-71"]["place"] == "Arabian Sea"


def test_gdelt_places_read_like_places():
    assert [gl.gdelt_place(x) for x in ("Mashhad, (IR30), Iran", "Jerusalem, Israel (general), Israel", "Houston, Texas, United States", "Kharkiv, Kharkivska Oblast, Ukraine", "")] == ["Mashhad, Iran", "Jerusalem, Israel", "Houston, Texas", "Kharkiv, Ukraine", ""]


def test_subjects_and_conflict_zones():
    assert gf.tags("Drone attack closes airspace near border clash") == ["missiles", "borders", "airnews"] and gf.tags("Apple posts record profit") == [] and gf.tags("China starts military drills around Taiwan") == ["drills"]
    n = lambda i, lat: {"title": f"Story number {i}", "kind": "conflict", "area": False, "lat": lat, "lon": 36.0, "place": "P", "t": NOW, "tags": []}
    z = gf.zones([n(i, 48 + i * .2) for i in range(6)] + [n(9, 10.0)] + [dict(n(1, 20.0)) for _ in range(9)])              # a story repeated nine times is one story
    assert len(z) == 1 and z[0]["n"] == 6 and 48 < z[0]["lat"] < 49.5


def test_trails_are_sent_only_now_and_then_and_planes_get_one(g):
    for i in range(4):
        g.t[0] += 120
        g.give("planes", B({"now": g.t[0] * 1000, "ac": [{"hex": "ae1", "flight": "T", "lat": 50 + i * .2, "lon": 8, "alt_baro": 31000, "gs": 440, "seen_pos": 1}]}))
    d = g.page()
    assert len(d["flown"]["ae1"]) == 4 and "trails" not in g.page(had=g.t[0] - 10) and "trails" in g.page(had=g.t[0] - 130)


def test_pipeline_file_is_kept_and_made_from_real_shapes(tmp_path, monkeypatch):
    from phone import globe_job as j
    f = [{"properties": {"name": "Test Pipeline", "status-legend": "operating", "areas": "Norway", "owner": "X"}, "geometry": {"type": "LineString", "coordinates": [[5, 60], [6, 61], [7, 62]]}}, {"properties": {"name": "Old", "status-legend": "retired"}, "geometry": {"type": "LineString", "coordinates": [[5, 60], [6, 61]]}},
         {"properties": {"name": "LNG", "tracker-custom": "GGIT-export", "status": "operating", "capacity": "5"}, "geometry": {"type": "Point", "coordinates": [5, 60]}}]
    assert j.pipes(f)[0][0] == "Test Pipeline" and len(j.pipes(f)) == 1 and j.pipes(f)[0][2][:2] == [500, 6000]
    w = {"properties": {"PipelineName": "Work", "Status": "operating", "CountriesOrAreas": "Iraq;Iran", "Owner": "A [60%]; B [40%]"}, "geometry": {"type": "LineString", "coordinates": [[45, 30], [47, 32]]}}
    assert j.pipes([w])[0][:2] == ["Work", "Operating, Iraq, Iran, A; B"]                                                          # their working copy names the fields differently
    monkeypatch.setattr(j.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    monkeypatch.setattr(j, "get", lambda u, tries=3: {"features": []})
    old, out = tmp_path / "old.json", tmp_path / "new.json"
    old.write_text(json.dumps({"oil": [["a", "b", [1, 2, 3, 4]]], "made": {"oil": "GEM"}}))
    monkeypatch.setattr(j.sys, "argv", ["x", str(out), str(old)])
    assert j.main() == 0 and json.loads(out.read_text())["oil"][0][0] == "a"                                                      # an empty answer never replaces good data


def test_reference_files_are_complete():
    from pathlib import Path
    v = Path(__file__).parents[1] / "frontend" / "vendor"
    r, d = json.loads((v / "globe-ref.json").read_text("utf-8")), json.loads((v / "globe-detail.json").read_text("utf-8"))
    for k in ("refinery", "nuclear", "power", "spr", "platform", "lng", "port", "base", "exchange", "cbank", "center", "hub", "vault", "goldres", "mineral"):
        assert r[k] and all(len(x) >= 5 and -90 <= x[1] <= 90 and -180 <= x[2] <= 180 for x in r[k]), k
    assert r["routes"] and r["corridors"] and r["lanes"]["major"] and len(d["states"]) > 5000 and len(d["cities"]) > 7000 and any(x[0] == "Texas" for x in d["stateNames"])
