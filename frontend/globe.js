"use strict";
// Globe (1.60.0): live data comes from /api/globe (backend/globe.py and globe_feeds.py), fixed places from vendor/globe-ref.json, pipelines and ports from /api/globe/infra, the 3D part from vendor/qglobe.js.
// Every layer and every object says what kind of knowledge it is. Nothing shown here is simulated.
const GBX = { live: ["LIVE", "#00D26A", "Measured or issued within the last minutes"], delayed: ["DELAYED", "#FFD84D", "Real, but hours to weeks old"], reported: ["REPORTED", "#FF8A8A", "What a news story or an agency says; not confirmed here"], computed: ["COMPUTED", "#C77DFF", "Worked out here from other rows"], reference: ["REFERENCE", "#8FB4D9", "A fixed place from public records, not a live reading"], historical: ["HISTORY", "#9A9A9A", "Received earlier, played back"] };
const GBG = [["news", "News"], ["energy", "Energy"], ["trade", "Trade and logistics"], ["military", "Military and geopolitical"], ["markets", "Financial and economic"], ["nature", "Environment"], ["chokes", "Strategic chokepoints"]];
const SHIPI = "M2 9h12l-2 4H4zM5 9V5h5v4", LINEI = "M2 12L6 6l4 4 4-7";
const GBI = { ship: SHIPI, line: LINEI, news: "M3 3h10v10H3zM5.5 6h5M5.5 8.5h5M5.5 11h3", quake: "M1.5 8h3l1.5-4 3 9 2-7 1 2h2.5", plane: "M8 2v12M2 9l6-3 6 3M6 14l2-1.5 2 1.5", terms: "M4 3h8v10H4zM4 6.5h8M4 9.5h8", refinery: "M2 13V7l3 2V7l3 2V3h3l1 10zM2 13h12", nuclear: "M8 2.5V6M4 11.5l2.4-2M12 11.5l-2.4-2M8 8m-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0M8 8m-1.5 0a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0",
  power: "M9 2L4 9h4l-1 5 5-7H8z", spr: "M3 5c0-1.6 10-1.6 10 0v6c0 1.6-10 1.6-10 0zM3 5c0 1.6 10 1.6 10 0", platform: "M3 7h10M5 7L4 14M11 7l1 7M4.5 10.5h7M8 7V2l2.5 2", lng: "M2 11a3 3 0 0 1 6 0M8 11a3 3 0 0 1 6 0M2 11h12v2.5H2z", port: "M8 5v9M5 7h6M3 10c0 5 10 5 10 0M8 5a1.5 1.5 0 1 1 .01 0", congest: "M3 13V9M6.3 13V6M9.7 13V8M13 13V3", canal: "M2 5c4-3 8 3 12 0M2 10.5c4-3 8 3 12 0",
  base: "M8 2l1.8 3.9 4.2.5-3.1 2.9.8 4.2L8 11.4 4.3 13.5l.8-4.2L2 6.4l4.2-.5z", fleet: "M1.5 9h13l-2 4h-9zM6 9V5h3v4", drills: "M8 1.5v4M8 10.5v4M1.5 8h4M10.5 8h4M8 8m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0", zones: "M8 2l6 11H2zM8 6v3.5M8 11v.6", borders: "M8 1.5v3M8 6.5v3M8 11.5v3M3 4l2 4-2 4M13 4l-2 4 2 4", missiles: "M13 3c-4 0-7 3-9 7l2 2c4-2 7-5 7-9zM4 10l-2 1 3 3 1-2",
  attacks: "M8 1.5l1.5 4 4-1.5-2 4 3 2-4 .5.5 4L8 11.5 5 14.5l.5-4-4-.5 3-2-2-4 4 1.5z", airspace: "M8 8m-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0M3.8 3.8l8.4 8.4", exchange: "M4 2.5v11M2.8 5h2.4v5H2.8zM8 2v9M6.8 4h2.4v4H6.8zM12 4.500v9M10.8 7h2.400v4h-2.400z", cbank: "M2 6l6-4 6 4zM3.500 6v6M6.500 6v6M9.500 6v6M12.500 6v6M2 13.500h12", center: "M3 14V6h4v8M7 14V2h6v12M9 5h2M9 8h2M9 11h2M2 14h12", hub: "M8 14V7M8 9c-4 0-5-3-5-5 4 0 5 2 5 5M8 8c0-3 1-5 5-5 0 3-1 5-5 5",
  vault: "M5 3h6l1.500 4h-9zM2.500 8.500h4.500l1 4.500H1.500zM9 8.500h4.500l1 4.500H8z", goldres: "M8 8m-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0M10.500 6C9 4 5.500 5 5.500 8s3.500 4 5 2V8H8", mineral: "M4 3h8l2.500 4L8 14 1.500 7zM1.500 7h13M6 7l2 7 2-7", fires: "M8 1.500c1 3 4.500 4.500 4.500 8a4.500 4.500 0 0 1-9 0c0-2 1.500-3 2-4.500C7 6 8 4 8 1.500z", storms: "M8 8m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M10 8c0 4-3 6-7 5.500M6 8c0-4 3-6 7-5.500",
  floods: "M2 6l6-4 6 4M4 6v3M12 6v3M2 11c2-1.500 4 1.500 6 0s4 1.500 6 0M2 14c2-1.500 4 1.500 6 0s4 1.500 6 0", volcano: "M1.500 13.500L6 6h4l4.500 7.500zM8 5V2M5.500 4L4.500 2.500M10.500 4l1-1.500", tsunami: "M1.500 13c6 0 3-9 8.500-9 3 0 4 3 2 4-2-2-5 0-3 5h5.500", weather: "M4 9.500a3 3 0 0 1 .5-6 4 4 0 0 1 7.500 1 2.500 2.500 0 0 1 0 5M9 8l-2 3h2.500l-2 3.500", box: "M2 4h12v9H2zM5 4v9M8 4v9M11 4v9", choke: "M8 2l6 6-6 6-6-6z" };
const HAND = "Q DATA's own list from public records, January 2027. Positions are good to a few miles";
// id, group, name, colour, icon, what kind of knowledge, on at first, where it comes from
const GBL = [
  ["news", "news", "News", "#FF4D4D", "news", "reported", 1, "GDELT every 15 minutes; BBC, Al Jazeera, Guardian, NYT and CNBC every minute. Pinned where the headline says it happened"],
  ["oil", "energy", "Oil tankers", "#FF8A1F", "ship", "live", 1, "AIS signals, where free receivers listen"], ["gas", "energy", "LNG / LPG tankers", "#35D6E8", "ship", "live", 1, "AIS signals. Told apart from oil only where the source knows the ship"],
  ["pipeoil", "energy", "Oil pipelines", "#E0892B", "line", "reference", 0, "Global Energy Monitor"], ["pipegas", "energy", "Gas pipelines", "#3FA7C4", "line", "reference", 0, "Global Energy Monitor"],
  ["refinery", "energy", "Refineries", "#FFB067", "refinery", "reference", 0, HAND], ["terms", "energy", "Oil terminals", "#FFC233", "terms", "reference", 0, HAND], ["lng", "energy", "LNG export and import", "#7BE3EF", "lng", "reference", 0, "Global Energy Monitor; until it is loaded, " + HAND], ["platform", "energy", "Offshore oil and gas", "#F2A65A", "platform", "reference", 0, HAND],
  ["spr", "energy", "Strategic oil reserves", "#FFD98F", "spr", "reference", 0, HAND], ["nuclear", "energy", "Nuclear plants", "#B8F24B", "nuclear", "reference", 0, "Global Energy Monitor; until it is loaded, WRI Global Power Plant Database 2021"], ["power", "energy", "Power plants over 1,000 MW", "#D7DF6B", "power", "reference", 0, "WRI Global Power Plant Database, 2021"],
  ["box", "trade", "Container ships", "#5AA9FF", "ship", "live", 1, "AIS signals. Known only near Hormuz and the Red Sea, where the source names the ship type"], ["bulk", "trade", "Bulk carriers", "#C9AE7C", "ship", "live", 1, "AIS signals. Known only near Hormuz and the Red Sea, where the source names the ship type"], ["cargo", "trade", "Other cargo ships", "#8A96A3", "ship", "live", 1, "AIS signals that only say cargo, so container ships and bulk carriers are among them"],
  ["port", "trade", "Major ports", "#86BDF5", "port", "reference", 0, "IMF PortWatch; until it is loaded, " + HAND], ["lanes", "trade", "Shipping lanes", "#33608F", "line", "reference", 0, "Global Shipping Lanes, P. Benden and CIA"], ["routes", "trade", "Freight routes", "#5FA8E8", "line", "computed", 0, "Shortest sea route between the two ports, not the path of a real ship"], ["corridors", "trade", "Land trade corridors", "#E8C15F", "line", "reference", 0, "Drawn city to city; the line is simplified, not the exact track"], ["portnews", "trade", "Port and freight news", "#9CC8F2", "box", "reported", 0, "News stories that name ports, freight or shipping delays"],
  ["planes", "military", "Military aircraft", "#F4F4F4", "plane", "live", 1, "adsb.lol and adsb.fi. Only aircraft that broadcast"], ["navy", "military", "Warships on AIS", "#7CE07C", "ship", "live", 1, "Ships that announce themselves as military. Most warships do not"], ["base", "military", "Military bases", "#9FB88A", "base", "reference", 0, HAND], ["zones", "military", "Conflict zones", "#FF3B3B", "zones", "computed", 1, "Five or more different conflict stories within about 180 miles in the last 24 hours"], ["missiles", "military", "Missile and drone reports", "#FF7A5C", "missiles", "reported", 1, "News stories that name missiles, drones, rockets or airstrikes"], ["attacks", "military", "Attacks on ships", "#FF5E8A", "attacks", "reported", 1, "UKMTO, last 120 days"],
  ["drills", "military", "Military exercises", "#D6E07C", "drills", "reported", 0, "News stories that name drills, exercises or war games"], ["borders", "military", "Border tensions", "#FFB36B", "borders", "reported", 0, "News stories that name a border clash, closure or incursion"], ["airspace", "military", "US airspace restrictions", "#FFE06B", "airspace", "live", 0, "FAA temporary flight restrictions. No free source covers the rest of the world"], ["airnews", "military", "Airspace and airport news", "#E3D08A", "plane", "reported", 0, "News stories that name closed airspace, airports or flights"],
  ["exchange", "markets", "Stock and futures exchanges", "#4DE08A", "exchange", "reference", 0, HAND], ["cbank", "markets", "Central banks", "#8FD0FF", "cbank", "reference", 0, HAND], ["center", "markets", "Financial centers", "#B7C6FF", "center", "reference", 0, HAND], ["hub", "markets", "Commodity production hubs", "#A7D86B", "hub", "reference", 0, HAND], ["goldres", "markets", "National gold reserves", "#FFD24A", "goldres", "reference", 0, "World Gold Council and IMF figures, 2026"], ["vault", "markets", "Gold vaults", "#F0BE3C", "vault", "reference", 0, HAND], ["mineral", "markets", "Critical mineral mines", "#E39BFF", "mineral", "reference", 0, HAND],
  ["quakes", "nature", "Earthquakes", "#C77DFF", "quake", "live", 1, "USGS, magnitude 4.5 and up"], ["fires", "nature", "Wildfires", "#FF7B2E", "fires", "delayed", 0, "NASA EONET and GDACS"], ["storms", "nature", "Hurricanes and storms", "#6FE3FF", "storms", "delayed", 1, "NOAA National Hurricane Center, NASA EONET, GDACS"], ["floods", "nature", "Floods", "#5C9DFF", "floods", "delayed", 1, "GDACS and NASA EONET"], ["volcano", "nature", "Volcanoes", "#FF6B5E", "volcano", "delayed", 1, "Smithsonian and USGS weekly report, NASA EONET, GDACS"], ["tsunami", "nature", "Tsunami messages", "#49E0C8", "tsunami", "live", 1, "US Tsunami Warning Centers"], ["weather", "nature", "Extreme weather", "#FFD84D", "weather", "live", 0, "US National Weather Service, severe and extreme alerts; drought worldwide from GDACS"],
  ["chokes", "chokes", "Straits and canals", "#FFA028", "choke", "live", 1, "Ships heard there now: AIS signals, where free receivers listen"]];
const GBM = Object.fromEntries(GBL.map(l => [l[0], { id: l[0], group: l[1], name: l[2], color: l[3], icon: l[4], status: l[5], on: !!l[6], from: l[7] }]));
const GBTERMS = [["Ras Tanura", 26.64, 50.16], ["Kharg Island", 29.24, 50.32], ["Fujairah", 25.17, 56.36], ["Basrah Oil Terminal", 29.68, 48.81], ["Mina al Ahmadi", 29.06, 48.17], ["Jask", 25.64, 57.77], ["Yanbu", 24, 38.1], ["Ain Sukhna", 29.6, 32.35], ["Ceyhan", 36.87, 35.9], ["Novorossiysk", 44.7, 37.8], ["Primorsk", 60.34, 28.7], ["Ust-Luga", 59.67, 28.4], ["Rotterdam", 51.95, 4.05], ["Sullom Voe", 60.47, -1.28], ["Mongstad", 60.81, 5.03], ["Sidi Kerir", 31.1, 29.62],
  ["Es Sider", 30.63, 18.35], ["Bonny", 4.42, 7.15], ["Houston", 29.73, -95.1], ["LOOP", 28.88, -90.02], ["Corpus Christi", 27.82, -97.2], ["Valdez", 61.1, -146.35], ["Long Beach", 33.75, -118.22], ["Jose", 10.15, -64.85], ["Singapore", 1.25, 103.7], ["Ningbo", 29.94, 121.95], ["Qingdao", 36, 120.25], ["Chiba", 35.55, 140.05], ["Ulsan", 35.45, 129.38], ["Jamnagar", 22.35, 69.65]];
const GBC = { conflict: "#FF6B6B", energy: "#FFC233", policy: "#6FB4FF", disaster: "#D19BFF", world: "#C9D1D9" }, GBKG = { conflict: "military", energy: "energy", policy: "markets", disaster: "nature", world: "news" };
const GBP = [["World", 22, 50, 3.8], ["Persian Gulf", 26.3, 54, 1.27], ["Hormuz", 26.3, 56.5, 1.1], ["Red Sea", 20, 39, 1.55], ["Singapore", 2.4, 102.5, 1.25], ["Taiwan", 24, 120, 1.35], ["Europe", 50, 10, 1.55], ["US Gulf", 27.5, -91, 1.35], ["US", 38, -97, 2.0]];
// one tap sets a whole picture; the layer list is there for fine tuning
const GBV = [["over", "Overview", null], ["ships", "Ships", ["oil", "gas", "box", "bulk", "cargo", "navy", "attacks", "chokes"]], ["energy", "Energy", ["oil", "gas", "pipeoil", "pipegas", "refinery", "lng", "chokes"]], ["war", "Military", ["planes", "navy", "zones", "missiles", "attacks", "drills", "borders", "airspace", "airnews"]],
  ["money", "Markets", ["news", "exchange", "cbank", "goldres"]], ["nature", "Nature", ["quakes", "fires", "storms", "floods", "volcano", "tsunami", "weather"]]];
const gbWant = v => Object.fromEntries(GBL.map(([k]) => [k, v[2] ? v[2].includes(k) : GBM[k].on]));
const GBR = { all: ["All regions"], me: ["Middle East", 12, 42, 26, 63.5], eu: ["Europe", 35, 72, -25, 41], ru: ["Russia and Central Asia", 36, 82, 38, 180], ap: ["Asia Pacific", -50, 55, 92, 180], sa: ["South Asia", 5, 38, 60, 97], af: ["Africa", -36, 37.5, -19, 52], na: ["North America", 14, 84, -170, -50], la: ["Latin America", -57, 33, -118, -34] };
const GBH = { all: ["Any time", 0], 1: ["Last hour", 1], 6: ["Last 6 hours", 6], 24: ["Last 24 hours", 24], 168: ["Last 7 days", 168] };
const GB = { g: null, d: null, t: null, at: 0, pick: null, busy: false, ref: null, infra: null, infraAt: 0, view: null, got: 0, hist: { trails: {}, flown: {}, since: null }, feed: [] };
const gbT = t => new Date(t * 1000).toLocaleString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit", ...(Date.now() / 1000 - t > 43200 ? { month: "short", day: "numeric" } : {}) });
const gbS = t => new Date(t * 1000).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit", second: "2-digit" });
const gbD = t => new Date(t * 1000).toLocaleDateString("en-US", { timeZone: "America/New_York", month: "short", day: "numeric", year: "numeric" });
const gbAge = t => { const m = Math.max(0, Math.round((GB.d ? GB.d.now : Date.now() / 1000) - t) / 60); return m < 1 ? "under a minute ago" : m < 60 ? `${Math.round(m)} min ago` : m < 2880 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`; };
const gbUrl = u => /^https?:\/\//.test(u || "") ? esc(u) : "";
const gbTag = s => GBX[s] ? `<em class="gbx" style="--c:${GBX[s][1]}" title="${GBX[s][2]}">${GBX[s][0]}</em>` : "";
const gbSvg = (i, c) => `<svg viewBox="0 0 16 16" aria-hidden="true" style="stroke:${c}"><path d="${GBI[i]}"/></svg>`;
const gbLib = () => window.QGlobe ? Promise.resolve() : GB.lib = GB.lib || new Promise((ok, no) => { const s = document.createElement("script"); s.src = "vendor/qglobe.js"; s.onload = ok; s.onerror = () => { GB.lib = null; s.remove(); no({ msg: "The 3D globe could not be loaded. Refresh the page." }); }; document.head.appendChild(s); });
const gbJson = async u => { const r = await fetch(u); if (!r.ok) throw new Error(u); return r.json(); };
const gbOn = k => S.gbLay && k in S.gbLay ? S.gbLay[k] : (S.gbOff || []).includes(k) ? false : GBM[k].on;
const gbIn = (a, b) => { const r = GBR[S.gbRg || "all"]; return !r || r.length < 5 || a >= r[1] && a <= r[2] && b >= r[3] && b <= r[4]; };
const gbNew = t => { const h = (GBH[S.gbHr || "all"] || GBH.all)[1]; return !h || !GB.d || GB.d.now - t <= h * 3600; };
const gbFar = (a, b, c, d) => Math.hypot(a - c, (((b - d) % 360 + 540) % 360 - 180) * Math.cos(a * Math.PI / 180));                // degrees; one is 60 nautical miles
const gbVis = (a, b) => !GB.view || GB.view.deg > 50 || gbFar(a, b, GB.view.lat, GB.view.lon) < GB.view.deg * 1.1;

function gbPins(news) {                                      // stories at the same place share one pin: the newest decides its colour, more stories make it bigger
  const by = new Map(); news.forEach(n => { const k = n.place + n.area, e = by.get(k); e ? e.n++ : by.set(k, { ...n, n: 1 }); });
  return [...by.values()].slice(0, 140).map(e => ({ ...e, size: (e.area ? 1.5 : .85) + Math.min(.9, Math.log2(e.n) * .22) }));
}
// ---- what each layer holds, as one kind of row ----
function gbRow(layer, name, lat, lon, x) { return { layer, name, lat, lon, status: GBM[layer].status, source: GBM[layer].from, ...x }; }
function gbStatic() {                                        // fixed places: rebuilt only when a file arrives
  const r = GB.ref || {}, n = GB.infra || {}, out = {}, made = n.made || {};
  const take = (layer, rows, source) => out[layer] = (rows || []).map(p => gbRow(layer, p[0], p[1], p[2], { country: p[3], info: p[4], big: p[5] || 0, ...(source ? { source } : {}) }));
  for (const k of ["refinery", "platform", "spr", "base", "exchange", "cbank", "center", "hub", "vault", "goldres", "mineral"]) take(k, r[k]);
  take("power", r.power, r.made && r.made.power); n.lng ? take("lng", n.lng, made.lng) : take("lng", r.lng, HAND); n.nuclear ? take("nuclear", n.nuclear, made.nuclear) : take("nuclear", r.nuclear, r.made && r.made.power); n.ports ? take("port", n.ports, made.ports) : take("port", r.port, HAND);
  out.terms = GBTERMS.map(t => gbRow("terms", ...t, { info: "Oil export or import terminal" })); GB.fix = out;
}
function gbRows(layer) {                                     // rows of one layer, before the filters
  const d = GB.d, f = GB.fix || {}; if (!d) return f[layer] || [];
  if (layer === "zones") return d.zones.map(z => gbRow(layer, z.place, z.lat, z.lon, { zone: z, t: z.t }));
  if (["missiles", "drills", "borders", "airnews", "portnews"].includes(layer)) { const by = new Map(); d.news.filter(n => (n.tags || []).includes(layer) && gbNew(n.t)).forEach(n => { const k = n.place, e = by.get(k); e ? e.stories.push(n) : by.set(k, gbRow(layer, n.place, n.lat, n.lon, { t: n.t, area: n.area, stories: [n] })); }); return [...by.values()]; }
  const ev = d.events.filter(e => e.layer === layer); return ev.length || !f[layer] ? ev.map(e => ({ ...e, name: e.title })) : f[layer];
}
const GBLINE = ["pipeoil", "pipegas", "lanes", "routes", "corridors"], GBSHIP = ["oil", "gas", "box", "bulk", "cargo", "navy"], GBTAGS = ["missiles", "drills", "borders", "airnews", "portnews"];
const GBPRI = { attacks: 9, storms: 9, tsunami: 9, zones: 8, missiles: 7, volcano: 6, borders: 6, drills: 6, floods: 5, airnews: 5, fires: 4, weather: 3, airspace: 3, exchange: 3, cbank: 3, goldres: 3 };
function gbLines() {
  const r = GB.ref || {}, n = GB.infra || {}, g = GB.g; if (!g || !g.lines) return; const c = k => GBM[k].color;
  const made = n.made || {}, pipes = (k, list, src) => list && g.lines(k, list.map(p => ({ name: p[0], info: p[1], lines: p.slice(2), source: src })), { color: c(k), opacity: .75 }); pipes("pipeoil", n.oil, made.oil); pipes("pipegas", n.gas, made.gas);
  if (!r.lanes) return; g.lines("lanes", [{ lines: [...r.lanes.major, ...r.lanes.middle] }], { color: c("lanes"), opacity: .65, pick: false });
  g.lines("routes", r.routes.map(x => ({ name: x.name, info: `${x.what}. ${fmt(x.nm)} nautical miles`, lines: x.lines })), { color: c("routes"), opacity: .9, dash: true }); g.lines("corridors", r.corridors.map(x => ({ name: x.name, info: x.what, lines: x.lines })), { color: c("corridors"), opacity: .9, dash: true });
}
function gbDraw() {                                          // puts the filtered rows on the globe and in the list
  const d = GB.d; if (!GB.g) return; const pts = [], count = {}, tagged = new Set(GBTAGS.filter(gbOn));
  for (const l of GBL) { const k = l[0]; if (k === "news" || k === "quakes" || k === "planes" || k === "chokes" || GBSHIP.includes(k) || GBLINE.includes(k)) continue;
    const rows = gbRows(k).filter(r => gbIn(r.lat, r.lon) && (r.t == null || gbNew(r.t))); count[k] = rows.length; if (gbOn(k)) rows.forEach(r => pts.push({ lat: r.lat, lon: r.lon, icon: GBM[k].icon, color: GBM[k].color, round: r.t != null || k === "zones", label: r.name, pri: (GBPRI[k] || 1) + Math.min(.9, (r.big || 0) / 1e5) + (r.alert === "Red" ? 1 : r.alert === "Green" ? -4 : 0), row: r })); }
  GB.g.points(pts);
  if (d) {
    const fl = a => a.filter(x => gbIn(x.lat, x.lon)), ships = fl(d.ships), planes = fl(d.planes), quakes = fl(d.quakes).filter(q => gbNew(q.t)), news = fl(d.news).filter(n => gbNew(n.t)); GB.news = news;
    GBSHIP.forEach(k => count[k] = ships.filter(s => s.kind === k).length); Object.assign(count, { planes: planes.length, quakes: quakes.length, news: news.length, chokes: d.straits.length, pipeoil: GB.infra && GB.infra.oil ? GB.infra.oil.length : null, pipegas: GB.infra && GB.infra.gas ? GB.infra.gas.length : null, routes: GB.ref ? GB.ref.routes.length : null, corridors: GB.ref ? GB.ref.corridors.length : null });
    GB.g.set({ now: d.now, ships: ships.filter(s => gbOn(s.kind)), planes: gbOn("planes") ? planes : [], quakes, pins: gbPins(news.filter(n => !(n.tags || []).some(t => tagged.has(t)))), straits: d.straits, trails: GB.hist.trails, flown: GB.hist.flown });
    const ring = z => { const o = [], a = z.nm / 60; for (let i = 0; i <= 48; i++) { const t = i / 48 * 2 * Math.PI; o.push([z.lon + a * Math.sin(t) / Math.cos(z.lat * Math.PI / 180), z.lat + a * Math.cos(t)]); } return o; }, zs = d.zones.filter(z => gbIn(z.lat, z.lon) && gbNew(z.t));
    GB.g.lines("zones", zs.map(z => ({ lines: [ring(z), ring({ ...z, nm: z.nm * .97 })] })), { color: GBM.zones.color, opacity: .9, pick: false }); GB.g.lines("storms", d.events.filter(e => e.layer === "storms" && e.path && gbIn(e.lat, e.lon)).map(e => ({ lines: [e.path.map(p => [p[2], p[1]]).filter((p, i, a) => !i || Math.abs(p[0] - a[i - 1][0]) < 180)] })), { color: GBM.storms.color, opacity: .7, pick: false });
  }
  GBL.forEach(([k]) => { const e = $("gb_n_" + k); if (e) e.textContent = count[k] == null ? "" : fmt(count[k]); });
  document.querySelectorAll("[data-gbv]").forEach((b, i) => { const w = gbWant(GBV[i]); b.setAttribute("aria-pressed", GBL.every(([k]) => gbOn(k) === w[k])); }); GBG.forEach(([g]) => { const e = $("gb_g_" + g), L = GBL.filter(l => l[1] === g); if (e) e.textContent = `${L.filter(l => gbOn(l[0])).length}/${L.length}`; }); gbFeed();
}
// ---- the event feed: the same events as on the globe, newest first ----
function gbFeed() {
  const d = GB.d, el = $("gb_wire"); if (!d || !el) return; const cat = S.gbCat || "all", F = [];
  if (gbOn("news") || GBTAGS.some(gbOn)) for (const n of GB.news || []) { const t = (n.tags || []).find(k => gbOn(k)); if (!t && !gbOn("news")) continue; F.push({ t: n.t, g: t === "portnews" ? "trade" : t ? "military" : GBKG[n.kind], tag: t ? GBM[t].name : n.kind, color: t ? GBM[t].color : GBC[n.kind], place: n.place, title: n.title, status: "reported", lat: n.lat, lon: n.lon, p: { what: "news", row: n } }); }
  for (const e of d.events) { if (!gbOn(e.layer) || e.alert === "Green" || e.layer === "weather" && e.alert !== "Red" || !gbIn(e.lat, e.lon) || !gbNew(e.t)) continue; const m = GBM[e.layer]; F.push({ t: e.t, g: m.group, tag: m.name, color: m.color, place: e.place || "", title: e.title, status: e.status, lat: e.lat, lon: e.lon, day: e.day, p: { what: "point", row: { layer: e.layer, row: { ...e, name: e.title } } } }); }
  if (gbOn("quakes")) for (const q of d.quakes) if (gbIn(q.lat, q.lon) && gbNew(q.t)) F.push({ t: q.t, g: "nature", tag: "Earthquake", color: GBM.quakes.color, place: "", title: `Magnitude ${fmt(q.mag, 1)}, ${q.place}`, status: "live", lat: q.lat, lon: q.lon, p: { what: "quakes", row: q } });
  GB.feed = F.filter(f => (cat === "all" || f.g === cat) && (!S.gbView || gbVis(f.lat, f.lon))).sort((a, b) => b.t - a.t).slice(0, 150);
  const top = el.scrollTop, sel = GB.pick && GB.pick.row;
  el.innerHTML = GB.feed.map((x, i) => `<button class="gbn" data-gbn="${i}" style="--c:${x.color}"${sel && (sel === x.p.row || sel.url && sel.url === x.p.row.url) ? ' aria-current="true"' : ""}><small><b>${esc(x.tag.toUpperCase())}</b><span>${esc(x.place)}</span><i>${x.day ? gbD(x.t) : gbT(x.t)}</i></small>${esc(x.title)}</button>`).join("") || `<p class="dim">${d.news.length || d.events.length ? "Nothing matches these filters" + (S.gbView ? " in this view" : "") + "." : "Events are loading."}</p>`;
  if (innerWidth <= 860 && !GB.more && GB.feed.length > 8) { [...el.children].slice(8).forEach(b => b.remove()); const m = document.createElement("button"); m.className = "gb-more"; m.textContent = `Show all ${GB.feed.length}`; m.onclick = () => { GB.more = true; gbFeed(); }; el.append(m); }
  el.scrollTop = top; $("gb_fn").textContent = GB.feed.length ? fmt(GB.feed.length) + (GB.feed.length === 150 ? "+" : "") : "";
  el.querySelectorAll("[data-gbn]").forEach(b => b.onclick = () => { S.touch = Date.now(); const f = GB.feed[+b.dataset.gbn]; gbPick(f.p, true); if (innerWidth < 1100) document.querySelector(".gb-stage").scrollIntoView({ block: "start", behavior: "smooth" }); });
}
// ---- details of what was tapped ----
const gbDl = a => `<dl>${a.filter(x => x[1] != null && x[1] !== "").map(([k, v]) => `<div><dt>${k} </dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`;
const gbAt = (a, b) => `${fmt(Math.abs(a), 2)}${a < 0 ? "S" : "N"} ${fmt(Math.abs(b), 2)}${b < 0 ? "W" : "E"}`;
const gbStory = n => `<p>${gbUrl(n.url) ? `<a href="${gbUrl(n.url)}" target="_blank" rel="noopener">${esc(n.title)}</a>` : esc(n.title)}<br><span class="dim">${esc(n.source)}, ${gbT(n.t)} ET</span></p>`;
function gbNear(a, b, skip) {
  const d = GB.d; if (!d) return ""; const s = d.ships.filter(x => gbFar(a, b, x.lat, x.lon) < .84), n = d.news.filter(x => !x.area && x !== skip && gbFar(a, b, x.lat, x.lon) < 2).slice(0, 3);
  return (s.length ? `<p class="dim">${fmt(s.length)} ship${s.length > 1 ? "s" : ""} heard within 50 miles: ${fmt(s.filter(x => x.kind === "oil" || x.kind === "gas").length)} tankers, ${fmt(s.filter(x => (x.sog || 0) < .7).length)} stopped.</p>` : "") + (n.length ? `<h4>News nearby</h4>${n.map(gbStory).join("")}` : "");
}
const gbHere = s => GB.d.ships.filter(x => Math.abs(x.lat - s.lat) < 1.2 && Math.abs(x.lon - s.lon) < 1.4);
function gbStrait(s) { const a = gbHere(s), n = f => fmt(a.filter(f).length), k = (...t) => x => t.includes(x.kind); return a.length ? gbDl([["Ships now", fmt(a.length)], ["Under way", n(x => (x.sog || 0) >= .7)], ["Oil tankers", n(k("oil"))], ["Gas tankers", n(k("gas"))], ["Container, bulk, cargo", n(k("box", "bulk", "cargo"))], ["Newest report", gbAge(Math.max(...a.map(x => x.t)))]]) : `<p>No free receiver hears ships here right now. That does not mean it is empty.</p>`; }
function gbPick(p, fly) {
  const el = $("gb_pick"); if (!el || !GB.g) return; GB.pick = p;
  el.classList.toggle("none", !p); if (!p) { GB.g.pick(null); el.innerHTML = `<h3>Details</h3><p class="dim">Tap anything on the globe, or an event in the list.</p>`; return; }
  const r = p.row, hd = r.hdg == null ? null : Math.round(r.hdg) + "°", head = (t, st) => `<h3>${esc(t)} ${gbTag(st)}</h3>`, when = t => GB.d && GB.d.now - t <= 900 ? "live" : "delayed"; let far = r.area ? 1.9 : 1.25;
  if (p.what === "ship") {
    const m = GBM[r.kind], tr = GB.hist.trails[r.id];
    el.innerHTML = `${head("Ship", when(r.t))}<b>${esc(r.name || "Ship " + r.id)}</b>${gbDl([["Type", r.type || { oil: "Tanker", gas: "Gas tanker", cargo: "Cargo", navy: "Military" }[r.kind] || m.name], ["Flag", r.flag], ["Speed", r.sog == null ? null : fmt(r.sog, 1) + " kn"], ["Heading", hd], ["Says it is going to", r.to], ["Draft", r.draft ? fmt(r.draft, 1) + " m" : null], ["Size", r.dwt ? fmt(r.dwt) + " dwt" : null], ["Length", r.length ? fmt(r.length) + " m" : null], ["Position", gbAt(r.lat, r.lon)], ["Trail", tr ? `since ${gbT(tr[0][0])}` : null]])}<p class="dim">Position reported ${gbS(r.t)} ET (${gbAge(r.t)}), from ${esc(r.src)}</p>`;
    GB.g.pick({ fleet: r.kind, id: r.id, top: r.name || "Ship " + r.id, bot: [r.type ? "" : m.name, r.sog == null ? "" : fmt(r.sog, 1) + " kn"].filter(Boolean).join(", ") });
  } else if (p.what === "planes") {
    el.innerHTML = `${head("Military aircraft", when(r.t))}<b>${esc(r.name)}</b>${gbDl([["Type", r.type], ["Altitude", r.alt == null ? null : fmt(r.alt) + " ft"], ["Speed", r.gs == null ? null : fmt(r.gs) + " kn"], ["Heading", hd], ["Position", gbAt(r.lat, r.lon)], ["Trail", GB.hist.flown[r.id] ? `since ${gbT(GB.hist.flown[r.id][0][0])}` : null]])}<p class="dim">Position reported ${gbS(r.t)} ET (${gbAge(r.t)}), from adsb.lol or adsb.fi</p>`;
    GB.g.pick({ fleet: "planes", id: r.id, top: r.name, bot: r.type });
  } else if (p.what === "quakes") {
    el.innerHTML = `${head("Earthquake", "live")}<b>Magnitude ${fmt(r.mag, 1)}</b><p>${esc(r.place)}</p>${gbDl([["Position", gbAt(r.lat, r.lon)]])}<p class="dim">${gbT(r.t)} ET (${gbAge(r.t)}), from USGS. ${gbUrl(r.url) ? `<a href="${gbUrl(r.url)}" target="_blank" rel="noopener">USGS page</a>` : ""}</p>`;
    GB.g.pick({ lat: r.lat, lon: r.lon, top: "M " + fmt(r.mag, 1), bot: "" });
  } else if (p.what === "strait") {
    el.innerHTML = `${head("Chokepoint", "live")}<b>${esc(r.name)}</b>${gbStrait(r)}<p class="dim">Ships heard within about 75 miles in the last two hours, from AIS signals.</p>${gbNear(r.lat, r.lon).replace(/^<p class="dim">.*?<\/p>/, "")}`; GB.g.pick({ lat: r.lat, lon: r.lon, top: "", bot: "" });
  } else if (p.what === "line") {
    el.innerHTML = `${head(GBM[p.layer].name, GBM[p.layer].status)}<b>${esc(r.name)}</b><p>${esc(r.info)}</p><p class="dim">Source: ${esc(r.source || GBM[p.layer].from)}</p>`; GB.g.pick({ lat: r.lat, lon: r.lon, top: r.name, bot: "" });
  } else if (p.what === "many") {
    const all = p.all.slice(0, 40); el.innerHTML = `<h3>${fmt(p.all.length)} markers here</h3><div class="gb-many">${all.map((m, i) => `<button data-gbm="${i}">${gbSvg(m.icon, m.color)}<span>${esc(m.row.name)}</span></button>`).join("")}</div>${p.all.length > 40 ? `<p class="dim">And ${fmt(p.all.length - 40)} more. Zoom in to separate them.</p>` : ""}`;
    el.querySelectorAll("[data-gbm]").forEach(b => b.onclick = () => { S.touch = Date.now(); gbPick({ what: "point", row: all[+b.dataset.gbm] }, true); }); GB.g.pick({ lat: r.lat, lon: r.lon, top: "", bot: "" });
  } else if (p.what === "point") {
    const x = r.row, m = GBM[x.layer], z = x.zone; far = x.area || x.rough || z ? 1.5 : 1.12;
    const body = x.stories ? x.stories.slice(0, 6).map(gbStory).join("") + (x.area ? `<p class="dim">The story only names ${esc(x.name)}, so the mark is the middle of that area.</p>` : "") : z ? `<p>${fmt(z.n)} conflict stories in 24 hours within ${fmt(z.nm)} nautical miles. Counted from headlines, so it shows where the news is, not a front line.</p>${z.titles.map(t => `<p class="dim">${esc(t)}</p>`).join("")}` : (x.info ? `<p>${esc(x.info)}</p>` : "") + gbDl([["Country", x.country], ["Level", x.alert], ["Size", x.size], ["Ship", x.vessel], ["Area", x.place], ["Moving", x.speed ? `${Math.round(x.heading || 0)}° at ${fmt(x.speed)} mph` : null], ["Ends", x.until ? gbT(x.until) + " ET" : null], ["Position", x.rough ? "Area only" : gbAt(x.lat, x.lon)]]);
    el.innerHTML = `${head(m.name, x.status)}<b>${esc(x.name)}</b>${body}<p class="dim">${x.t ? (x.day ? gbD(x.t) : `${gbT(x.t)} ET (${gbAge(x.t)})`) + ". " : ""}Source: ${esc(x.source)}.${gbUrl(x.url) ? ` <a href="${gbUrl(x.url)}" target="_blank" rel="noopener">Open the source</a>` : ""}</p>${x.stories || z ? "" : gbNear(x.lat, x.lon)}`;
    GB.g.pick({ lat: x.lat, lon: x.lon, top: String(x.name).slice(0, 34), bot: "" });
  } else {
    el.innerHTML = `${head(r.place, "reported")}${GB.d.news.filter(n => n.place === r.place && n.area === r.area).slice(0, 6).map(gbStory).join("")}${r.area ? `<p class="dim">The story only names ${esc(r.place)}, so the ring marks the whole area, not an exact spot.</p>` : ""}`;
    GB.g.pick({ lat: r.lat, lon: r.lon, top: r.place, bot: "" });
  }
  const x = document.createElement("button"); x.className = "gb-x"; x.textContent = "CLOSE"; x.onclick = () => gbPick(null); el.prepend(x); const go = p.what === "point" ? r.row : r; if (fly) GB.g.go(go.lat, go.lon, far); gbMark();
}
function gbMark() { const sel = GB.pick && (GB.pick.what === "point" ? GB.pick.row.row : GB.pick.row); document.querySelectorAll("#gb_wire .gbn").forEach((b, i) => { const f = GB.feed[i]; if (!f) return; const q = f.p.what === "point" ? f.p.row.row : f.p.row, yes = sel && (q === sel || q.id && q.id === sel.id || q.url && q.url === sel.url || sel.stories && sel.stories.includes(q)); yes ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current"); if (yes && !b.matches(":hover")) { const w = $("gb_wire"); if (b.offsetTop < w.scrollTop || b.offsetTop > w.scrollTop + w.clientHeight - 60) w.scrollTop = b.offsetTop - 60; } }); }
function gbFill(d) {
  $("gb_px").innerHTML = d.prices.map(p => `<span>${esc(p.name)} <b>${fmt(p.price, p.name === "NAT GAS" ? 3 : 2)}</b> ${p.change == null ? "" : `<span class="${p.change >= 0 ? "up" : "dn"}">${p.change >= 0 ? "+" : ""}${fmt(p.change, 2)}%</span>`} ${gbT(p.t)}</span>`).join("") || `<span>Oil and gold prices are loading.</span>`;
  $("gb_str").innerHTML = `<tr><th>Strait or canal</th><th>Ships now</th><th>Under way</th><th>Tankers</th></tr>` + d.straits.map((s, i) => { const a = gbHere(s), c = f => a.length ? fmt(a.filter(f).length) : "-"; return `<tr><td><button data-gbs="${i}">${esc(s.name)}</button></td><td class="num">${c(() => true)}</td><td class="num">${c(x => (x.sog || 0) >= .7)}</td><td class="num">${c(x => x.kind === "oil" || x.kind === "gas")}</td></tr>`; }).join("");
  $("gb_str").querySelectorAll("[data-gbs]").forEach(b => b.onclick = () => { const s = d.straits[+b.dataset.gbs]; gbPick({ what: "strait", row: s }); GB.g.go(s.lat, s.lon, 1.14); });
  $("gb_src").innerHTML = d.sources.map(s => `<span>${esc(s.name)}</span><b class="${s.at == null && !s.waiting ? "bad" : ""}" title="${esc(s.error || "")}">${s.at ? gbS(s.at) : s.waiting ? "loading" : esc(s.error || "no answer")}</b>`).join("");
  const bad = d.sources.filter(s => s.at == null && !s.waiting).length, wait = d.sources.filter(s => s.waiting).length; $("gb_fs").textContent = `${d.sources.length - bad - wait} of ${d.sources.length} answering${wait ? `, ${wait} loading` : ""}`;
  $("gb_cr").textContent = "Data: " + d.credits.join(", ") + ", BBC, Al Jazeera, The Guardian, NYT, CNBC, Yahoo Finance, WRI (CC BY 4.0), World Gold Council.";
  const rp = $("gb_replay"), since = GB.hist.since, past = since && d.now - since > 900; rp.disabled = !past && !GB.g.replaying;
  if (!GB.g.replaying) $("gb_clock").textContent = `${gbS(d.now)} ET`;
}
async function gbPull() {
  if (GB.busy || !GB.g || !$("gb_gl")) return; GB.busy = true;
  try {
    const p = GB.pick && GB.pick.what === "ship" ? GB.pick.row.id : null, d = await api("/globe", { pick: p, had: GB.got || null });
    if (!$("gb_gl") || !GB.g) return;
    if (!d.available) { $("gb_msg").textContent = d.reason; return; }
    if (d.trails) { GB.hist = { trails: d.trails, flown: d.flown, since: d.since }; GB.got = Object.keys(d.trails).length ? d.now : 0; }          // the trails are big: they come every two minutes, the positions every time
    GB.at = Date.now(); GB.d = d; d.straits.forEach(s => { const n = gbHere(s).length; s.note = n ? `${fmt(n)} ships now` : ""; s.top = ["Hormuz", "Malacca"].includes(s.name); });
    if (d.infra_at && d.infra_at !== GB.infraAt) { GB.infraAt = d.infra_at; api("/globe/infra").then(x => { if (x.made && GB.g) { GB.infra = x; gbStatic(); gbLines(); gbDraw(); } }).catch(() => { GB.infraAt = 0; }); }
    $("gb_msg").textContent = ""; gbFill(d); gbDraw();
    if (GB.pick && (GB.pick.what === "planes" || GB.pick.what === "ship")) { const r = (GB.pick.what === "planes" ? d.planes : d.ships).find(x => x.id === GB.pick.row.id); if (r) gbPick({ ...GB.pick, row: r }); }
  } catch (e) { if ($("gb_msg") && !GB.d) $("gb_msg").textContent = e.msg || "The globe's data did not load. Trying again."; } finally { GB.busy = false; }
}
function gbPanel() {
  const open = S.gbGrp || (innerWidth > 860 ? ["news", "energy", "military"] : []);
  return `<div class="gb-lh"><b>Layers</b><button id="gb_ld">DONE</button></div>` + GBG.map(([g, n]) => `<details data-gbg="${g}"${open.includes(g) ? " open" : ""}><summary><span>${n}</span><i id="gb_g_${g}"></i></summary><div class="gb-all"><button data-gba="${g}:1">All on</button><button data-gba="${g}:0">All off</button></div>${GBL.filter(l => l[1] === g).map(([k, , nm, c, ic, st, , src]) => `<button class="gbl" data-gbl="${k}" aria-pressed="${gbOn(k)}" title="${esc(src)}">${gbSvg(ic, c)}<span>${nm}</span><i id="gb_n_${k}"></i><em style="background:${GBX[st][1]}" title="${GBX[st][0]}: ${GBX[st][2]}"></em></button>`).join("")}</details>`).join("") + `<div class="gb-key">${Object.values(GBX).map(x => `<span><em style="background:${x[1]}"></em><b>${x[0]}</b> ${x[2]}</span>`).join("")}</div>`;
}
Object.assign(R, {
  async globe() {
    if ($("gb_gl") && GB.g) { if (Date.now() - GB.at > 14000) await gbPull(); return; }        // the 20-second refresh never rebuilds the globe
    if (GB.g) { GB.g.stop(); GB.g = null; } GB.d = null; GB.pick = null; GB.got = 0; GB.view = null; GB.more = false; document.body.classList.remove("gbfull"); clearInterval(GB.t); const wide = innerWidth > 860, sel = (id, o, v) => `<select id="${id}" aria-label="${id === "gb_rg" ? "Region" : "Time"}">${Object.entries(o).map(([k, x]) => [k, x]).sort((a, b) => (b[0] === "all") - (a[0] === "all")).map(([k, x]) => `<option value="${k}"${k === String(v || "all") ? " selected" : ""}>${x[0]}</option>`).join("")}</select>`;
    $("view").innerHTML = `<div class="panel"><h2>Globe</h2>
      <div class="gb${!wide || S.gbPan === false ? " nolay" : ""}" id="gb"><aside class="gb-lay" id="gb_lay" aria-label="Layers">${gbPanel()}</aside><div class="gb-main"><div class="gb-px" id="gb_px"></div>
        <div class="gb-bar" id="gb_bar"><button id="gb_lb" aria-pressed="${wide && S.gbPan !== false}">LAYERS</button>${sel("gb_rg", GBR, S.gbRg)}${sel("gb_hr", GBH, S.gbHr)}<button id="gb_rs">RESET</button></div>
        <div class="gb-vw" id="gb_vw" aria-label="Views">${GBV.map(v => `<button data-gbv="${v[0]}">${v[1]}</button>`).join("")}</div>
        <div class="gb-stage"><canvas id="gb_gl" role="img" aria-label="3D globe with ships, aircraft, news, infrastructure and natural events"></canvas><canvas id="gb_ov" aria-hidden="true"></canvas><p class="gb-hint" id="gb_hint">Tap the globe to zoom</p><p class="gb-msg" id="gb_msg">Loading the globe...</p>
          <div class="gb-mode"><button id="gb_live" aria-pressed="true">LIVE</button><button id="gb_replay" aria-pressed="false" disabled>REPLAY 24H</button><button id="gb_lf">LAYERS</button><button id="gb_full" aria-pressed="false">FULL SCREEN</button><span id="gb_clock"></span></div>
        </div>
        <div class="gb-go" id="gb_go">${GBP.map(([n], i) => `<button data-gbp="${i}">${n}</button>`).join("")}</div>
        <div class="gb-sec"><h3>Strategic chokepoints ${gbTag("live")}</h3><div class="scroll"><table id="gb_str"></table></div><p class="hint">Ships heard within about 75 miles in the last two hours. A dash means no free receiver hears that place, not that it is empty.</p></div></div>
        <div class="gb-side"><div class="gb-sec gb-pick" id="gb_pick"></div><div class="gb-sec gb-fh"><h3>Event feed <i id="gb_fn"></i></h3><div class="gb-cat">${[["all", "All"], ["news", "World"], ["energy", "Energy"], ["trade", "Trade"], ["military", "Military"], ["markets", "Policy"], ["nature", "Nature"]].map(([k, n]) => `<button data-gbc="${k}" aria-pressed="${(S.gbCat || "all") === k}">${n}</button>`).join("")}<button id="gb_iv" aria-pressed="${!!S.gbView}" title="Only what is on the visible part of the globe">In view</button></div></div><div class="gb-wire" id="gb_wire"></div>
          <details class="gb-sec gb-feeds"><summary>Data feeds <i id="gb_fs"></i></summary><div class="gb-src" id="gb_src"></div><p class="hint" id="gb_cr"></p></details></div></div></div>`;
    if (wide) document.querySelector(".gb-stage").appendChild($("gb_go")); else document.querySelector(".gb-stage").appendChild($("gb_pick"));
    await gbLib(); if (!$("gb_gl")) return;
    try { GB.g = QGlobe.mount($("gb_gl"), $("gb_ov"), { icons: GBI, held: () => document.querySelector(".gb-stage.full"), on: Object.fromEntries(GBL.map(([k]) => [k, gbOn(k)])), onPick: p => { S.touch = Date.now(); gbPick(p); }, onArm: on => { if ($("gb_hint")) $("gb_hint").hidden = on; }, onTime: t => { if ($("gb_clock")) $("gb_clock").textContent = gbT(t) + " ET, history"; },
      onView: v => { GB.view = v; if (S.gbView && GB.d) gbFeed(); }, onNeed: () => gbJson("vendor/globe-detail.json").then(x => { if (GB.g) GB.g.detail(x); }).catch(() => null) }); }
    catch (e) { $("gb_msg").textContent = "This device could not start 3D graphics. The news, straits and times still work."; GB.g = new Proxy({}, { get: (_, k) => k === "replaying" ? false : () => null }); }
    const mode = rp => { $("gb_live").setAttribute("aria-pressed", !rp); $("gb_replay").setAttribute("aria-pressed", rp); };
    $("gb_live").onclick = () => { GB.g.live(); mode(false); if (GB.d) $("gb_clock").textContent = `${gbS(GB.d.now)} ET`; };
    $("gb_replay").onclick = () => { if (!GB.d || !GB.hist.since) return; GB.g.replay(Math.max(GB.hist.since, GB.d.now - 86400), GB.d.now); mode(true); };
    const put = (k, yes) => { S.gbLay = { ...(S.gbLay || {}), [k]: yes }; GB.g.show(k, yes); const b = document.querySelector(`[data-gbl="${k}"]`); if (b) b.setAttribute("aria-pressed", yes); }, done = () => { saveUI(); gbDraw(); };
    document.querySelectorAll("[data-gbl]").forEach(b => b.onclick = () => { put(b.dataset.gbl, !gbOn(b.dataset.gbl)); done(); });
    document.querySelectorAll("[data-gba]").forEach(b => b.onclick = () => { const [g, y] = b.dataset.gba.split(":"); GBL.filter(l => l[1] === g).forEach(l => put(l[0], y === "1")); done(); });
    document.querySelectorAll("[data-gbg]").forEach(e => e.ontoggle = () => { S.gbGrp = [...document.querySelectorAll("[data-gbg]")].filter(x => x.open).map(x => x.dataset.gbg); saveUI(); });
    const stage = document.querySelector(".gb-stage"), full = () => stage.classList.contains("full");
    const lay = (on, keep = true) => { $("gb").classList.toggle("nolay", !on); $("gb_lb").setAttribute("aria-pressed", on); if (wide && keep && !full()) { S.gbPan = on; saveUI(); } };
    $("gb_lb").onclick = $("gb_lf").onclick = () => lay($("gb").classList.contains("nolay")); $("gb_ld").onclick = () => lay(false);
    // full screen: the whole monitor where the device allows it (an iPhone does not), otherwise the whole window; Esc or EXIT leaves it
    const big = on => {
      if (on === full()) return; stage.classList.toggle("full", on); document.body.classList.toggle("gbfull", on); $("gb_full").setAttribute("aria-pressed", on); $("gb_full").textContent = on ? "EXIT" : "FULL SCREEN"; GB.g.arm(on);
      on ? stage.append($("gb_vw"), $("gb_pick")) : ($("gb_bar").after($("gb_vw")), wide && document.querySelector(".gb-side").prepend($("gb_pick"))); lay(!on && wide && S.gbPan !== false, false);
      const r = document.documentElement; if (on && r.requestFullscreen) r.requestFullscreen().catch(() => null); else if (!on && document.fullscreenElement) document.exitFullscreen().catch(() => null);
    };
    $("gb_full").onclick = () => big(!full()); GB.big = () => $("gb_gl") && full() && big(false);
    if (!GB.keys) { GB.keys = true; let was = false; document.addEventListener("keydown", e => { if (e.key === "Escape" && GB.big) GB.big(); }); document.addEventListener("fullscreenchange", () => { const now = !!document.fullscreenElement; if (was && !now && GB.big) GB.big(); was = now; }); }
    document.querySelectorAll("[data-gbv]").forEach(b => b.onclick = () => { const w = gbWant(GBV.find(v => v[0] === b.dataset.gbv)); GBL.forEach(([k]) => { if (gbOn(k) !== w[k]) put(k, w[k]); }); gbPick(null); done(); });
    $("gb_rg").onchange = e => { S.gbRg = e.target.value; done(); const r = GBR[S.gbRg]; if (r.length > 1) GB.g.go((r[1] + r[2]) / 2, (r[3] + r[4]) / 2, Math.min(3.4, 1 + Math.max((r[2] - r[1]) / 42, (r[4] - r[3]) / 62))); }; $("gb_hr").onchange = e => { S.gbHr = e.target.value; done(); };
    $("gb_rs").onclick = () => { S.gbLay = {}; S.gbOff = []; S.gbRg = S.gbHr = S.gbCat = "all"; S.gbView = false; GBL.forEach(([k]) => put(k, GBM[k].on)); S.gbLay = {}; $("gb_rg").value = $("gb_hr").value = "all"; $("gb_iv").setAttribute("aria-pressed", false); document.querySelectorAll("[data-gbc]").forEach(b => b.setAttribute("aria-pressed", b.dataset.gbc === "all")); done(); };
    document.querySelectorAll("[data-gbc]").forEach(b => b.onclick = () => { S.gbCat = b.dataset.gbc; document.querySelectorAll("[data-gbc]").forEach(x => x.setAttribute("aria-pressed", x === b)); saveUI(); $("gb_wire").scrollTop = 0; gbFeed(); });
    $("gb_iv").onclick = () => { S.gbView = !S.gbView; $("gb_iv").setAttribute("aria-pressed", S.gbView); saveUI(); gbFeed(); };
    document.querySelectorAll("[data-gbp]").forEach(b => b.onclick = () => { const p = GBP[+b.dataset.gbp]; GB.g.go(p[1], p[2], innerWidth < 600 && p[0] === "World" ? 5.1 : p[3]); });
    gbPick(null); if (GB.ref) { gbStatic(); gbLines(); } else gbJson("vendor/globe-ref.json").then(x => { GB.ref = x; gbStatic(); gbLines(); gbDraw(); }).catch(() => null); await gbPull();
    let n = 0; GB.t = setInterval(() => { if (!$("gb_gl")) { clearInterval(GB.t); if (GB.g) { GB.g.stop(); GB.g = null; } return; } if (!document.hidden && (++n < 8 || n % 5 === 0)) gbPull(); }, 3000);      // quick while the first answers come in, then every 15 seconds
  },
});
