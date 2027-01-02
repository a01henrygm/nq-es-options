"use strict";
const $ = id => document.getElementById(id);
const big = n => n == null || isNaN(n) ? "-" : (Math.abs(n) >= 1e12 ? (n / 1e12).toFixed(2) + " trillion" : Math.abs(n) >= 1e9 ? (n / 1e9).toFixed(2) + " billion" : Math.abs(n) >= 1e6 ? (n / 1e6).toFixed(1) + " million" : fmt(n));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmt = (n, d = 0) => n == null || isNaN(n) ? "-" : Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const hm12 = s => { const [h, m] = s.slice(11, 16).split(":"); return `${h % 12 || 12}:${m} ${h < 12 ? "AM" : "PM"}`; };      // "2026-12-23 13:00:00" to "1:00 PM"
const et = iso => iso ? new Date(iso).toLocaleString("en-US", { timeZone: "America/New_York", hour12: true, month: "short", day: "numeric", hour: "numeric", minute: "2-digit", second: "2-digit" }) + " ET" : "none supplied";
// 1.47.0: a date and time in place of a status word. Only data that is too old for the situation is called old.
const stamp = t => t ? new Date(t).toLocaleString("en-US", { timeZone: "America/New_York", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) + " ET" : "";
const stTxt = (st, t) => (st === "stale" ? "Old: " : "") + (stamp(t) || "No time given");
const TABS = [["home", "Home"], ["gameplan", "Game plan"], ["levels", "Key levels"], ["bias", "Bias and plan"], ["session", "Session"], ["regime", "Regime"], ["globe", "Globe"], ["vix", "Volatility (VIX)"], ["earnings", "Earnings"], ["levelmap", "Level map"], ["drift", "Level drift"], ["playbook", "Playbook"], ["stackmap", "Stack map"], ["chartread", "Chart read"], ["hodlod", "HOD / LOD"], ["models", "Models"], ["quant", "Quant lab"], ["overview", "All symbols"], ["sheet", "Pre-market sheet"], ["day", "Day sheet"], ["report", "Daily report"],
  ["chain", "Options chain"], ["gex", "GEX by strike"], ["zerodte", "0DTE GEX"], ["flip", "Gamma flip"], ["flows", "Charm and vanna"], ["oi", "Open interest"], ["volume", "Volume"], ["heatmap", "Activity heatmap"], ["imap", "Interval map"], ["preopen", "Overnight changes"],
  ["iv", "IV by strike"], ["surface", "Vol surface"], ["move", "Expected move"], ["delta", "Delta exposure"], ["journal", "Journal"], ["scorecard", "Scorecard"], ["react", "Level reactions"], ["flow", "Unusual volume"],
  ["events", "Events"], ["history", "History"], ["replay", "Replay"], ["tv", "TradingView"], ["stratqs", "Strat QS"], ["status", "Data status"], ["phone", "Phone access"]];
const TABICON = { globe: "news", vix: "implied_volatility", earnings: "calendar", replay: "live_charts", home: "home", gameplan: "insights", levels: "key_levels", bias: "insights", session: "live_charts", regime: "market_data", levelmap: "live_charts", drift: "live_charts", playbook: "live_charts", stackmap: "tools", chartread: "search", hodlod: "volume", models: "volatility_smile", quant: "delta", overview: "watchlist", sheet: "reports", day: "insights", report: "reports", chain: "search", gex: "options_analytics",
  zerodte: "gamma", flip: "logout", flows: "options_flow", oi: "open_interest", volume: "volume", heatmap: "tools", imap: "live_charts", preopen: "news", iv: "implied_volatility", surface: "data_feeds", move: "market_data",
  delta: "delta", journal: "account", scorecard: "reports", react: "alerts", flow: "options_flow", events: "calendar", history: "news", status: "settings", phone: "help", tv: "key_levels", stratqs: "insights" };
const RB = [[128, 0, 255], [47, 139, 245], [27, 224, 214], [127, 233, 122], [255, 211, 77], [255, 122, 46], [255, 0, 0]];
const RCS = RB.map((c, i) => [i / 6, `rgb(${c})`]);
function rgbAt(t) { t = Math.max(0, Math.min(1, t)) * 6; const i = Math.min(5, Math.floor(t)), u = t - i; return "rgb(" + RB[i].map((v, j) => Math.round(v + (RB[i + 1][j] - v) * u)).join(",") + ")"; }
// The vol surface without holes or steps, for drawing only (levels never use it). Each expiry is smoothed over nearby strikes, a price and date with no quote
// is blended from the quoted ones around it (every empty cell settles at the average of its neighbours), then the sheet is redrawn on an even grid.
function smoothSurface(ks, ts, Z, nx = 90, ny = 56) {
  const nr = ts.length, k0 = ks[0], dk = (ks[ks.length - 1] - k0) / (nx - 1), x = Array.from({ length: nx }, (_, i) => k0 + i * dk);
  const g = [], fix = [];
  Z.forEach(row => {
    const pts = ks.map((k, i) => [k, row[i]]).filter(p => p[1] != null), a = pts[0][0], b = pts[pts.length - 1][0], h = Math.max(dk * 1.1, (b - a) / 45);
    fix.push(x.map(k => k >= a - dk / 2 && k <= b + dk / 2));
    g.push(x.map((k, i) => {
      if (!fix[fix.length - 1][i]) return null;
      let s0 = 0, s1 = 0, s2 = 0, t0 = 0, t1 = 0;                                   // a local straight line, so the ends are not flattened
      pts.forEach(([q, v]) => { const d = q - k, w = Math.exp(-d * d / (2 * h * h)); s0 += w; s1 += w * d; s2 += w * d * d; t0 += w * v; t1 += w * d * v; });
      const den = s0 * s2 - s1 * s1, v = den > 1e-9 * s0 * s0 * h * h ? (s2 * t0 - s1 * t1) / den : t0 / s0;
      return Math.max(Math.min(...pts.map(p => p[1])), Math.min(Math.max(...pts.map(p => p[1])), v));
    }));
  });
  const T = (ts[nr - 1] - ts[0]) || 1;
  g.forEach((row, r) => { row.forEach((v, i) => { if (v == null) { let n = 1; while (row[i - n] == null && row[i + n] == null) n++; row[i] = row[i - n] ?? row[i + n]; } }); });      // a start: the nearest quote
  const wx = 1 / (1 / nx) ** 2, up = ts.map((t, r) => r ? 1 / (((t - ts[r - 1]) / T) || .001) : 0);
  for (let n = 0, most = 1; n < 1500 && most > .004; n++) {
    most = 0;
    for (let r = 0; r < nr; r++) { const span = (((ts[Math.min(nr - 1, r + 1)] - ts[Math.max(0, r - 1)]) / T) / 2) || .001, a = up[r] / span, b = r < nr - 1 ? up[r + 1] / span : 0;
      for (let i = 0; i < nx; i++) { if (fix[r][i]) continue;
        const l = i ? wx : 0, q = i < nx - 1 ? wx : 0, v = ((l ? g[r][i - 1] * l : 0) + (q ? g[r][i + 1] * q : 0) + (a ? g[r - 1][i] * a : 0) + (b ? g[r + 1][i] * b : 0)) / (l + q + a + b), d = 1.6 * (v - g[r][i]);
        g[r][i] += d; most = Math.max(most, Math.abs(d)); } }
  }
  const y = Array.from({ length: ny }, (_, i) => ts[0] + T * i / (ny - 1)), kern = [.06, .24, .4, .24, .06];
  const blur = (a, on) => a.map((row, r) => row.map((_, i) => { let v = 0; kern.forEach((w, n) => { const o = n - 2; v += w * (on ? a[r][Math.max(0, Math.min(nx - 1, i + o))] : a[Math.max(0, Math.min(a.length - 1, r + o))][i]); }); return v; }));
  let e = y.map(t => { let r = 0; while (r < nr - 2 && ts[r + 1] < t) r++; const f = (t - ts[r]) / ((ts[r + 1] - ts[r]) || 1); return x.map((_, i) => g[r][i] + (g[r + 1][i] - g[r][i]) * f); });
  const real = y.map(t => { let r = 0; while (r < nr - 2 && ts[r + 1] < t) r++; return x.map((_, i) => fix[r][i] && fix[r + 1][i]); });
  e = blur(blur(blur(blur(e, 1), 0), 1), 0);
  return { x, y, z: e, real, rows: blur(g, 1), rowReal: fix };
}
const pickIdx = (n, m) => n <= m ? [...Array(n).keys()] : [...new Set([...Array(m).keys()].map(i => Math.round(i * (n - 1) / (m - 1))))];
const cleanNote = c => `Cleaning: ${esc(c.method)} Used ${fmt(c.stats.used)} contracts; dropped ${fmt(c.stats.zero_bid)} with zero bid, ${fmt(c.stats.wide_spread)} with wide spreads, ${fmt(c.stats.no_iv)} without IV, ${fmt(c.stats.bad_iv)} with out-of-range IV, ${fmt(c.stats.itm_skipped)} in-the-money.`;
const S = { u: null, tab: "home", busy: false, hmf: "volume", hms: "total", hmw: "0.04", hma: "all", hmx: "8", ivx: "strike", ivotm: true, ivsm: true, svx: "strike", svview: "both", svside: "both", svexp: "", svotm: true, cats: new Set(["gex0_call_wall", "gex0_put_wall", "gex0_flip", "gamma_flip", "gex_concentration", "open_interest", "volume", "expected_move", "custom", "oi_by_expiry", "volume_by_expiry", "oi_mid", "volume_mid", "gex_call_zone", "gex_put_zone", "gex_pos_zone", "gex_neg_zone", "oi_call_zone", "oi_put_zone", "volume_call_zone", "volume_put_zone", "expected_move_ext", "charm_sell_zone", "charm_buy_zone", "vanna_pos_zone", "vanna_neg_zone", "dex_pos_zone", "dex_neg_zone", "new_call_zone", "new_put_zone", "iv_vega_wall", "iv_spike", "iv_skew_flip"]), lvtop: 2, lvexp: 3, lvmid: 2, lvmov: 3, lvkey: 10, lvnear: 0, lvq: "", lvqc: { gex: 8, oi: 2, vol: 1, move: 2, charm: 2, vanna: 2, dex: 1, new: 2, iv: 4 }, qstop: null, qmodel: "auto", lmcall: "ALL", lmnear: true, smk: 3, smt: 0.05, hday: "", hmet: "total_net_gex", zoom: 1, det: {}, touch: 0 };
const UIKEYS = ["tab", "u", "drFam", "drS", "drR", "drP", "drZ", "drM", "drTf", "imM", "imS", "imI", "imL", "imN", "imStyle", "imTags", "hmf", "hms", "hmw", "hma", "hmx", "ivx", "ivotm", "ivsm", "svx", "svview", "svside", "svotm", "lvtop", "lvexp", "lvmid", "lvmov", "lvkey", "lvnear", "lvq", "lvqc", "qstop", "qmodel", "gbOff", "gbLay", "gbRg", "gbHr", "gbCat", "gbView", "gbPan", "gbGrp", "lmcall", "lmnear", "pbsel", "pbtf", "pblv", "pbtheme", "smk", "smt", "hmet", "zoom"];
function loadUI() {
  try {
    const j = JSON.parse(localStorage.getItem("nqes.ui") || "{}");
    const qc0 = S.lvqc;
    UIKEYS.forEach(k => { if (j[k] !== undefined) S[k] = j[k]; });
    S.lvqc = { ...qc0, ...S.lvqc };                       // counts saved before a family existed start at its default
    if (Array.isArray(j.cats)) S.cats = new Set([...j.cats, ...[...S.cats].filter(c => !(j.known || []).includes(c))]);
    S.det = j.det || {}; S.savedConv = j.conv; S.savedMethod = j.method;
  } catch (e) { /* settings just start fresh */ }
  const q = new URLSearchParams(location.search);          // a window opened with + Window starts on the page it was opened from
  if (q.get("tab")) S.tab = q.get("tab");
  if (q.get("u")) S.u = q.get("u");
  applyZoom();
}
const EXTRA_WINDOW = new URLSearchParams(location.search).has("w");
async function newWindow() {
  try {
    const r = await fetch("/api/desktop/new-window", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ tab: S.tab, u: S.u }) });
    if (r.ok) return;
  } catch (e) { /* not the desktop app */ }
  window.open(`/?w=1&tab=${encodeURIComponent(S.tab)}&u=${encodeURIComponent(S.u || "")}`, "_blank");       // in a browser: a new tab or window
}
// 1.33.0: tell the desktop app which page this window shows, so it reopens there (and reopens extra windows) after a restart
let DESKWIN = null;
async function reportWindow() {
  if (DESKWIN === false) return;
  try {
    const r = await fetch("/api/desktop/window-state", { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ w: new URLSearchParams(location.search).get("w") || "main", tab: S.tab, u: S.u || "" }) });
    DESKWIN = r.ok;
  } catch (e) { DESKWIN = false; }
}
function saveUI() {
  try {
    const o = {}; UIKEYS.forEach(k => o[k] = S[k]);
    if (EXTRA_WINDOW) {                                    // extra windows keep their own page and symbol; the main window's stay as they were
      const old = JSON.parse(localStorage.getItem("nqes.ui") || "{}");
      o.tab = old.tab ?? o.tab; o.u = old.u ?? o.u;
    }
    o.cats = [...S.cats]; o.known = [...ALLCATS]; o.det = S.det; o.conv = $("conv").value; o.method = $("method").value;
    localStorage.setItem("nqes.ui", JSON.stringify(o));
  } catch (e) { /* private mode or storage full: nothing to save */ }
}
const QPRESET = { gex: { gex: 8, oi: 2, vol: 1, move: 2, charm: 2, vanna: 2, dex: 1, new: 2, iv: 4 }, bal: { gex: 3, oi: 3, vol: 2, move: 2, charm: 2, vanna: 2, dex: 1, new: 2, iv: 4 },
  tv: { gex: 16, oi: 8, vol: 6, move: 8, charm: 6, vanna: 6, dex: 4, new: 6, iv: 6 } };
const QNAMES = [["gex", "GEX"], ["oi", "Open interest"], ["vol", "Volume"], ["move", "Expected move"], ["charm", "Charm"], ["vanna", "Vanna"], ["dex", "Dealer delta"], ["new", "New positions"], ["iv", "IV walls"]];
const quotaFor = () => { const q = S.lvq === "custom" ? S.lvqc : QPRESET[S.lvq]; return q ? QNAMES.map(([k]) => `${k}:${q[k] || 0}`).join(",") : undefined; };
const selParams = () => (S.lvq ? { quota: quotaFor() } : { key: S.lvkey, near: S.lvnear, iv: S.cats.has("iv_vega_wall") ? 6 : 0 });
function applyZoom() { document.documentElement.style.setProperty("--z", S.zoom); }
const userBusy = () => Date.now() - S.touch < 30000;
function persistDetails() {
  $("view").querySelectorAll("details[data-k]").forEach(d => { const k = d.dataset.k; if (k in S.det) d.open = S.det[k]; d.ontoggle = () => { S.det[k] = d.open; saveUI(); }; });
}
const CATCOL = { gex0_call_wall: "#00e5ff", gex0_put_wall: "#ff1f7a", gex0_flip: "#ffdd00", gamma_flip: "#ffc400", gex_concentration: "#1e7bff", open_interest: "#ff6a00", volume: "#00d65c", expected_move: "#4da6ff", expected_move_ext: "#7a5cff", custom: "#ffffff", oi_by_expiry: "#ff6a00", volume_by_expiry: "#00d65c", oi_mid: "#ff6a00", volume_mid: "#00d65c",
  gex_call_zone: "#00d65c", gex_put_zone: "#ff3b30", gex_pos_zone: "#1e7bff", gex_neg_zone: "#a64dff", oi_call_zone: "#ff9500", oi_put_zone: "#ff4500", volume_call_zone: "#00e0c6", volume_put_zone: "#ff4fa3",
  charm_sell_zone: "#ff5a36", charm_buy_zone: "#00c9a7", vanna_pos_zone: "#c34dff", vanna_neg_zone: "#ffb300", dex_pos_zone: "#29d3ff", dex_neg_zone: "#ff0a78", new_call_zone: "#9dff4d", new_put_zone: "#ff4d4d", iv_vega_wall: "#a3e635", iv_spike: "#f472b6", iv_skew_flip: "#fde68a" };
const FAMILIES = [["flip", "Gamma flip", ["gamma_flip"], "#ffc400"], ["gex", "GEX zones", ["gex_call_zone", "gex_put_zone", "gex_pos_zone", "gex_neg_zone", "gex_concentration", "gex0_call_wall", "gex0_put_wall", "gex0_flip"], "#1e7bff"],
  ["oi", "Open interest", ["open_interest", "oi_call_zone", "oi_put_zone", "oi_by_expiry", "oi_mid"], "#ff9f43"], ["vol", "Volume", ["volume", "volume_call_zone", "volume_put_zone", "volume_by_expiry", "volume_mid"], "#2ec4b6"],
  ["move", "Expected moves", ["expected_move", "expected_move_ext"], "#7db7ff"], ["charm", "Charm (est.)", ["charm_sell_zone", "charm_buy_zone"], "#e76f51"],
  ["vanna", "Vanna (est.)", ["vanna_pos_zone", "vanna_neg_zone"], "#c77dff"], ["dex", "Dealer delta (est.)", ["dex_pos_zone", "dex_neg_zone"], "#4cc9f0"],
  ["new", "New positions", ["new_call_zone", "new_put_zone"], "#b5e48c"], ["iv", "IV walls", ["iv_vega_wall", "iv_spike", "iv_skew_flip"], "#a3e635"], ["mine", "My levels", ["custom"], "#ffffff"]];
const ALLCATS = new Set(FAMILIES.flatMap(f => f[2]));
const GROUPS = [["Desk", ["home", "gameplan", "levels", "bias", "playbook", "overview", "sheet", "day", "report"]], ["Maps", ["globe", "levelmap", "drift", "stackmap", "chartread", "hodlod", "models", "quant", "session", "regime"]],
  ["Options", ["chain", "gex", "zerodte", "flip", "flows", "delta", "oi", "volume", "heatmap", "imap", "preopen"]], ["Volatility", ["vix", "iv", "surface", "move", "earnings"]],
  ["Review", ["journal", "scorecard", "react", "flow", "events", "history", "replay"]], ["System", ["tv", "stratqs", "status", "phone"]]];
const HELP = {
  globe: ["The world on a 3D globe: news, tankers and cargo ships, military aircraft, energy and trade infrastructure, military, markets, natural events and the strategic straits, each on its own layer.", "Drag to turn; tap the globe once, then scroll or pinch to zoom (a tap beside it gives scrolling back to the page). State borders, state names and cities appear as you go closer. Tap anything for its details, its source and its time. The row of views sets a whole picture with one tap. FULL SCREEN fills the whole screen, with the views and layers still in reach; EXIT or Esc leaves it. LAYERS opens the full list; the colored dot says what kind of knowledge a layer is: green is live, yellow is real but hours to weeks old, red is what a news story or an agency reports, purple is worked out here from other rows, blue is a fixed place from public records. The region and time menus filter the globe and the event feed together; In view keeps only events on the visible part. Markers that would overlap become one with a number; tap it for the list, or zoom in. Ships and planes show the last reported positions with their trail; a ship under way has a moving wake, but real ships barely move on a map in a minute. REPLAY 24H runs the last day in 40 seconds from positions that were received. Nothing is simulated: a ship that stops reporting for two hours is taken off. Ships with their signal off, most warships, and areas with no free receivers are not shown, so an empty sea does not mean no ships. Conflict zones are counted from headlines: five or more different conflict stories within about 180 miles in 24 hours. Missile, border, exercise and airspace marks are news stories sorted by their words, so some will be misfiled. Airspace limits cover only the US, because no free source covers the world. A hollow ring means a story only names a country or a sea. Freight routes are the shortest sea path, not a real ship's track. The strait table counts ships heard within about 75 miles right now; a dash means no free receiver hears that place."],
  drift: ["Every kind of level as its own zone that flows through the day, with real NQ candles on the same clock, so you see levels climb, fall, bunch up, and price close in on them.", "Tap a name to switch that kind on or off. Price can be NQ candles (1 to 30 minutes) or a plain line; candles come from Yahoo about ten minutes late. GEX, DEX, charm, vanna, volume and open interest zones follow the weighted center of their strikes, so they can sit between strikes; hover the middle of a zone for its biggest strike. A single price, like a wall or a flip, is a thin zone around it. Levels can also be boxes: a box stays put until the level has shifted for 10 minutes, then a new one starts with an arrow and the points moved. The background shows the market type from NQ's candles, 8:00 to 4:00 PM ET: blue quiet, purple trending, red expanding. It learns from earlier days, needs two 5-minute candles to change, and never recolors the past. On 765 past sessions, candles were about 1.35 times their usual size in the half hour after red; purple did not say which way price went next. Charm buy / sell is the side dealers are modeled to trade into the close. Play runs the day from the start. The table lists each line's move and whether price is getting closer to it."],
  models: ["Statistical models on about three years of sessions: a volatility map, a 0-100 volatility index, the market's hidden regime, how far the day usually runs, whether yesterday's high and low hold or break, and how fast price snaps back to VWAP.", "Everything except the snap-back is worked out before the open and does not move during the day. Scores next to the models come from days they had not seen. They describe what usually happens, not what will."],
  imap: ["A time x strike map of one exposure through the day: GEX, dealer delta (DEX), charm, vanna, volume or open interest. Each column is one interval, each row a strike in futures points, brighter = bigger. Price runs through it as NQ candles (a line where there are none), with the gamma flip and walls.", "Switch the measure with the buttons, pick any stored day, all expiries or 0DTE only, and the interval (every snapshot up to 30 minutes). Tap the chart to zoom. Delta exposure, charm, vanna, volume and open interest are saved over time from 1.30.0 on; GEX works for every stored day."],
  stratqs: ["Everything for the Q DATA Gamma Strategy, a TradingView strategy that trades only from Q DATA's levels: the current gamma regime and the levels it will use, one copy button for each of its two paste boxes, past days for backtesting, the strategy script and the setup steps.", "The regime decides the playbook: above the gamma flip it fades levels, below it it trades breaks. It also fades the projected HOD / LOD, trades stack zones by their HOLD / BREAK read and plays the afternoon pin toward the biggest 0DTE strike. After pasting new levels, re-create the TradingView alert."],
  tv: ["The two TradingView indicators: Q DATA GEX (gamma levels) and Q DATA Levels (everything else). Add each to TradingView once; when levels change Q DATA alerts you, then copy and paste the new levels.", "Each level starts on your chart at the options data time it first appeared, and moves show as faded steps. Zones only near price, and every label says what price should do there. The Level log lists every change with its time."],
  vix: ["The volatility backdrop for NQ and ES from Cboe's VIX family: VIX1D (today), VIX9D, VIX, VIX3M, VIX6M, VXN (the Nasdaq-100's own VIX) and VVIX (how wild VIX itself is). The regime label comes from the shape of the curve: upward-sloping is calm, inverted is stress.", "Typical NQ day is one standard deviation of a day's move priced by VXN (adjusted by today's VIX1D/VIX), in NQ points once a basis is saved: about two days in three stay inside it. Percentiles compare today with the last year. Volatility rising is shown red because fear is rising."],
  earnings: ["When the biggest Nasdaq-100 companies report, how far their options say the stock will move, and what that one stock moves NQ by itself (index weight x implied move x NQ).", "The implied move is the at-the-money straddle of the first expiry after the report. Weights apply the Nasdaq-100 capping rule to market caps and are approximate; type your own and press Save. Nights with several reports are added together. Sympathy moves in related stocks are not counted, so the real move is often bigger."],
  replay: ["Replay any stored session snapshot by snapshot: watch the GEX profile, the call and put walls and the gamma flip move while price travels through them.", "Press Play or drag the slider; arrow keys step one snapshot and the space bar plays and pauses. The table lists every wall move, flip crossing and wall touch; click one to jump there. Built only from what the app stored while it ran, about every 2 minutes."],
  home: ["Today at a glance: the lean and why, the regime, and where price sits against the levels that matter.", "The ladder shows the key levels above and below price at their real distances, in futures points once a basis is saved. Open Bias and plan for the full reasoning, Key levels for the complete list."],
  session: ["How the session is unfolding: dealer gamma by strike through the day, price inside its expected-move cone, whether dealers are long or short gamma at the current price, and the call vs put volume race.", "Charts fill in as the app collects data during the day (a point about every 2 minutes). Use the Day box to look back at earlier sessions. The GEX map shows NET gamma per strike: blue is positive (dealers dampen moves there), purple is negative (they add to moves)."],
  zerodte: ["Gamma from today's expiry only (0DTE). Same-day options carry the most gamma per contract, so they drive most of the intraday dealer hedging and pinning.", "Bars are 0DTE GEX by strike near price. The 0DTE call wall, put wall and flip are also level types on the Levels tab and in the TradingView paste text. After the close, the next expiry takes over and the page says so."],
  preopen: ["What changed overnight and how fragile the market is before the bell: the gamma curve, the overnight change in GEX and open interest by strike, and implied volatility and skew across days.", "The gamma curve is total dealer gamma if price moved to each level: where it crosses zero is the flip, and the steeper it falls below, the faster moves can get there. Overnight change needs stored data from two sessions."],
  journal: ["Your trade journal. Log a trade and the app records which level, regime and bias you traded into, so you can see where your best trades come from.", "Enter prices in the units you trade (NQ or ES points); with a saved basis the app matches them to the mapped levels. Stats group your results by the nearest level type, the regime and whether you traded with or against the bias."],
  scorecard: ["Which levels actually work, and whether the regime call matched the day: how often each level type held after a touch and how far price went, and each day's regime next to its real range.", "Built from the app's own level reaction log and stored prices, so it gets more reliable with weeks of data. Small samples are marked. Descriptive, not proof of an edge."],
  phone: ["Open the dashboard on your phone. On the same Wi-Fi it works right away; from anywhere it uses Tailscale, a free private network app, so nothing is exposed to the internet.", "Turning it on asks for a password, lets other devices on your network reach this computer, and restarts the app. Windows or macOS may ask once to allow Q DATA through the firewall or to accept incoming connections: allow it."],
  levels: ["The short list of price levels and zones that matter most right now, built from option positioning. A zone is a band of neighbouring strikes, not a single price.", "Each row is one level or zone, highest price first. Score is how important it ranks (size x type x closeness to price). Use Show to switch between the most important, the closest to price, or everything. Copy the paste text into the TradingView indicator to draw them. These are estimates from the data time shown, not signals."],
  bias: ["A scorecard of what option positioning leans toward today: bullish, bearish or mixed, and how much to trust that reading.", "Each row is one clue with its own lean; the verdict is their total. It describes positioning, not a forecast. Event days and stale data lower the trust."],
  regime: ["Is today likely to be a pinned, mean-reverting day or one that can trend and expand? A scorecard that combines the gamma flip, volatility level and shape, skew, how much price has already moved, and scheduled events.", "Each row is one measure with its own lean (calm, neutral or unstable); the label is just their total, with the rule shown below. A tendency of how option hedging behaves, not a forecast of direction. The thresholds are my own and not backtested, and the volatility comparison gets better after about 10 sessions of stored history."],
  playbook: ["A chart like TradingView with the biggest levels as zones, and three plans for how to react to them: Bullish, Bearish and Choppy. The banner says which plan fits today and why.", "Each plan lists its levels with what to do there (must hold, work through, target, fade the edge), what makes it play out and what proves it wrong. Projected candles on the chart act each plan out; pick a plan or All three with the buttons. The pick scores the gamma regime, the 0DTE flip, the move from the open and dealer delta drift. Scenarios, not forecasts."],
  levelmap: ["Every key level from highest to lowest, with what price should do when it gets there: HOLD (respect it and reject), CHOP (stall and swing around it) or BREAK (go through it and run to the next level), plus the chance price gets there today.", "Each row reads like a plan: what to expect at the level, where the fade or the break should go next, and why. The call comes from the 0DTE gamma regime and the dealer gamma at that level. Chance = how often price reaches that far before the close, from the remaining expected move. Use the buttons to show only one kind of call. Track record = how often that level type held in this app's own touch log. Scenarios, not forecasts."],
  gameplan: ["Everything working as one team: every tool votes on each possible trade and the best two or three setups come out as cards, each with an entry, stop and target in NQ, the odds, and a grade (A, B, C) from how many of the team agree. When they disagree it says no trade, and why.", "Coach = gamma regime, Scout = how stacked the area is, Reach = chance price gets there, Timekeeper = is the high or low already in, Referee = mean-reversion test, Odds maker = Monte Carlo from the entry, 2nd opinion = NQ against ES, Clock = charm into the close, Film room = how that level type has held before. A tick is a vote for, a cross against, a dash means no opinion. Every top card is logged and graded against what price did next in the track record, so after a few weeks you can see whether A cards really beat C cards. My own rules, not backtested."],
  stackmap: ["Only the areas where many DIFFERENT kinds of levels pile up: GEX, walls, the gamma flip, open interest, volume, expected moves, charm, vanna, dealer delta, new positions, the HOD/LOD ladder and projections, yesterday's high, low and close, today's open, high and low, activity hot spots and your own levels. Plus whether the high or low of the day is likely already in.", "Each band on the chart is one stacked area; the number in brackets is how many different kinds agree there. A kind counts once however many of its strikes sit there, so a stack really means different reasons lining up. Each area gets the same HOLD / CHOP / BREAK call as the Level map. Use the boxes to ask for more kinds or a tighter distance. Not backtested."],
  chartread: ["Drop a screenshot of your TradingView chart and get it back marked up: every Q DATA level tagged RESPECT, CHOP or DISRESPECT, what the candles on your chart have already done at each one, and projected candles after your last candle acting the calls out.", "Claude reads the picture (the price scale, your last candle, what price did at each level) through your own Anthropic API key, a few cents per read. Q DATA makes the calls from today's options data, the same way as the Level map tab. Keep the price scale visible. A screenshot is one moment: send a new one when price moves or the regime flips. Scenarios, not forecasts."],
  hodlod: ["The projected high and low of the day: a ladder of levels from the 9:30 open at steps of the day's expected move, with the chance each one gets touched, plus the 0DTE walls and the gamma regime.", "Chance at the open is fixed for the session; chance now re-runs it from the current price with the time left. A level the day already traded through shows HIT. The ladder uses the expected move priced near the open, so it does not move during the day. Copy HOD/LOD indicator puts the same ladder, live chances, regime playbook, mean-reversion test, Monte Carlo and ES/NQ split on your TradingView chart (re-copy each session)."],
  quant: ["Four tools in one place: how far to aim by gamma regime, whether price is really pulling back to its average, how often a target is hit before the stop and the close, and whether NQ is running ahead of or behind ES.", "Short gamma (dealers add to moves) favors one trade with a far target; long gamma (dealers absorb moves) favors 1 to 3 R fades of failed auctions at the range edges. The mean-reversion test only counts a pull when its t statistic is below -2.9. The Monte Carlo simulates the rest of the session from the market's own expected move; type your stop in futures points. The NQ/ES split needs both NDX and SPX tracked. None of it is backtested."],
  overview: ["The daily bias for every symbol you track, side by side, plus whether related symbols agree.", "Green leans bullish, red bearish, grey mixed. NDX and QQQ (or SPX and SPY) move together, so agreement is a consistency check, not extra proof."],
  sheet: ["A one-page summary of today's bias, events and levels to read before the open.", "Use the Print button to save it as a PDF."],
  day: ["Your one page before the open, in pictures: bull or bear, the price that changes it, how high and low the day can go (80% to 100%), the best setup in points, the market regime, how the big QQQ companies are doing, and the levels to watch when New York opens. All prices are NQ.", "The plan locks the first time you open it with fresh data after 8:35 AM and stays the same all day. The side is four votes and is scored every day against what NQ really did. 100% is the furthest any past day went, not a promise. The setup is the best card from the Game plan."],
  report: ["Every report in the app as one PDF file: the plan, all the levels, how dealers are positioned, open interest and volume, volatility, the odds, the companies and calendar, and how it has done. Each part says what it means.", "Tap Download report. On the iPhone choose Save to Files, or send it to someone. On the computer it goes to your Downloads folder. The file is a snapshot, so tap Update now close to 9:30 first. Anything that had no data is listed on the last page."],
  chain: ["The raw option chain: every contract with its price, implied volatility, volume and open interest.", "Use the filters to narrow it down. A zero open interest is real, not missing."],
  gex: ["Estimated gamma exposure by strike: how much hedging the option positions could force in each direction.", "Bars up are positive GEX (dealer hedging tends to calm price under the standard sign scenario); bars down are negative (it can speed moves). It is modeled from open interest, and the Dealer sign scenario box at the top changes it."],
  flip: ["The estimated price where modeled dealer gamma changes sign.", "Above it moves tend to be calmer; below it they can be bigger (under the standard sign scenario). Treat it as a zone, not a line: the scenarios table shows how much it shifts with the assumptions."],
  oi: ["Open interest: contracts still open from before today, by strike. It updates once a day.", "Tall bars are strikes with a lot of positions, which can act as magnets or barriers. The change view shows where positions were added or removed since the last session."],
  volume: ["Contracts traded today by strike, with unusually busy strikes flagged.", "A flagged strike is trading far more than the rest of today's chain. Volume does not say who bought or sold."],
  heatmap: ["Where the activity is: a strike by expiry heatmap of every measure at once (new positions, volume, open interest and the modeled dealer flows blended into one heat), or any single measure, with the prices where it is concentrated.", "All measures (combined) is the default: each measure is scaled to its own busiest cells and blended, so a cell glows hottest where several kinds of activity agree. The Levels column marks every measure's hot spots (diamonds, bigger is stronger) and activity centers (dashes) in that measure's color, the stacked bars show what each strike's heat is made of, and the table under the chart lists every level. Click a measure in the legend to hide it or double-click to show only it. Each row is a strike and each column an expiry; brighter or deeper color means more. The bars on the right add up each strike across expiries. Hot spots are bands of neighbouring strikes with the most activity, listed with their futures price once a basis is saved. The activity center is the price that splits the activity in half. The yellow dotted line is the current price. Copy heatmap indicator puts all of it on your TradingView chart: every measure and side, the strike heat bands, hot spots and activity centers, switchable in the indicator settings (uses your strikes and expirations choices; re-copy each session)."],
  flows: ["Charm and vanna: how dealer hedging may shift as time passes and as implied volatility moves, plus how much delta dealers hold at each strike. All modeled estimates.", "Charm: as the day goes on, option deltas drift, and dealers hedge that drift. The drift-to-close figure is how much they would need to buy or sell by 16:00 ET if price and IV stayed put; it is biggest on 0DTE afternoons. Vanna: when IV falls, dealer deltas change too, so a vol crush can force buying or selling. The sign of each depends on the dealer-positioning assumption in Settings."],
  iv: ["Implied volatility across strikes (the smile or skew) and across expiries (term structure).", "A higher left side means puts are priced richer than calls. The other chart shows whether near expiries cost more or less volatility than far ones."],
  surface: ["Confluence today at the top: the stacked areas that the vol surface agrees with. Then the put side against the call side: which has more vol, where and by how much. Below it, the whole volatility picture: strike, expiry and implied volatility. The 3D view and the heatmap show the same data, and Both shows them together.", "Side shows only the puts below price or only the calls above it. The white line on the 3D view is the price. Drag to rotate the 3D view, scroll to zoom, and use the buttons above each chart to zoom, reset or fill the screen. Your view and settings are remembered."],
  move: ["How far option prices say the market may travel by each expiry, up and down.", "The table lists the straddle, 1 sigma and 2 sigma moves and the price levels they imply; the cone shows how the range widens with time. 1 sigma is about a 68% range if the usual bell-curve assumption held. Real markets move beyond it more often."],
  delta: ["How directional the option positions are, by strike and at different prices.", "Delta exposure is how much of the option positions behaves like holding the underlying. It is modeled and depends on the sign scenario."],
  react: ["A log of what price did when it touched earlier levels.", "It only starts to mean something after weeks of data. Held means price was still on the side it approached from."],
  flow: ["Trade-by-trade options flow is not available in this version.", "Nothing is drawn here because the app has no trade feed."],
  events: ["Scheduled releases and expirations that can move price more than options imply.", "You maintain this list. The starter entries came from published calendars; check them against the official sites."],
  history: ["Look back at any stored day: how big the day was against what options expected, whether the morning's regime call was right, what price did each time it reached a level (held or broke), and how the main numbers moved.", "Pick a day at the top. Section 3 is the useful one for trading: every level the app saved that morning, the time price got there, and whether it held 30 minutes later. Over many days this shows which levels you can lean on. Everything comes from what the app stored while it was running, so days it was off are thin."],
  status: ["Is the data flowing? Each data source, its timing and any errors.", "If another tab says there is no data, start here."]
};
function addHelp() {
  const first = $("view").querySelector(".panel"), h = HELP[S.tab];
  if (!first || !h || first.querySelector(".lede")) return;
  const p = document.createElement("p"); p.className = "lede"; p.textContent = h[0];
  const d = document.createElement("details"); d.className = "help"; d.dataset.k = "help-" + S.tab;
  d.innerHTML = `<summary>How to read this</summary><p>${esc(h[1])}</p>`;
  const h2 = first.querySelector("h2"); if (!h2) return;
  h2.insertAdjacentElement("afterend", p); (first.querySelector(".metabar") || p).insertAdjacentElement("afterend", d);
}
const LAY = (t, o = {}) => Object.assign({ title: { text: t, x: 0, xanchor: "left", font: { size: 12, color: "#FFA028", family: "IBM Plex Mono, Consolas, monospace" } }, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "#050505",
  font: { color: "#B8B8B8", family: "IBM Plex Mono, Consolas, monospace", size: 11 }, hoverlabel: { bgcolor: "#0A0A0A", bordercolor: "#FFA028", font: { color: "#F2F2F2", family: "IBM Plex Mono, Consolas, monospace" } },
  colorway: ["#FFA028", "#4DA3FF", "#00D26A", "#FF4D4D", "#C77DFF", "#F2F2F2", "#00E5FF", "#FFD84D"],
  margin: { l: 60, r: 20, t: 40, b: 80 }, xaxis: { gridcolor: "#1A1A1A", zerolinecolor: "#3A3A3A", linecolor: "#2A2A2A", tickfont: { color: "#9A9A9A" } },
  yaxis: { gridcolor: "#1A1A1A", zerolinecolor: "#3A3A3A", linecolor: "#2A2A2A", tickfont: { color: "#9A9A9A" } }, legend: { orientation: "h", y: -0.22, x: 0, font: { color: "#C8C8C8" } } }, o);
const PCFG = { displayModeBar: "hover", displaylogo: false, scrollZoom: true, responsive: true, doubleClick: "reset+autosize", modeBarButtonsToRemove: ["zoom2d", "select2d", "lasso2d", "toggleSpikelines"] };
const ZOOM = {};                                        // zoom and rotation you set on each chart, kept across the automatic refreshes
const DEFAULT_EYE = { x: 1.55, y: -1.75, z: 0.85 };

async function api(path, params) {
  const q = new URLSearchParams(Object.entries(Object.assign({}, params, S.src ? { source: S.src } : {})).filter(([, v]) => v != null && v !== "")).toString();
  const r = await fetch("/api" + path + (q ? "?" + q : ""));
  const j = await r.json().catch(() => null);
  if (!r.ok) { const d = j && j.detail; throw { status: r.status, msg: (d && d.reason) || (typeof d === "string" ? d : "Request failed"), last: d && d.last_error }; }
  return j;
}
const exps = () => [...$("exp").selectedOptions].map(o => o.value).filter(Boolean).join(",") || "all";
const base = () => ({ underlying: S.u, expiration: exps(), convention: $("conv").value });

function metaBar(m) {
  if (!m) return "";
  return `<div class="metabar"><span class="badge ${esc(m.data_status)}">${esc(stTxt(m.data_status, m.source_timestamp))}</span><span>${esc(m.provider)}</span>
  <details><summary>Details</summary><div class="full"><span>Symbol ${esc(m.underlying)}</span><span>Source time: ${et(m.source_timestamp)}</span><span>Retrieved: ${et(m.retrieved_at)}</span><span>Calculated: ${esc(m.calculated_at_et)}</span>
  <span>${esc(m.served_from)}</span><span>${esc(m.freshness.note)}</span>${m.spot_note ? `<span>Price note: ${esc(m.spot_note)}</span>` : ""}</div></details></div>`;
}
const panel = (title, m, body) => `<div class="panel"><h2>${esc(String(title).replace(/(^|[^A-Za-z0-9])_([A-Z]{2,})/g, "$1$2"))}</h2>${metaBar(m)}${body}</div>`;
const note = (t, bad) => `<div class="msg ${bad ? "bad" : ""}">${esc(t)}</div>`;
function showError(e) {
  $("view").innerHTML = `<div class="panel"><h2>No data to show</h2>${note(e.msg || "The backend is not reachable. Is start.bat still running?", true)}
  ${e.last ? `<p class="dim">Last provider error: ${esc(e.last.kind)}: ${esc(e.last.message)}</p>` : ""}
  <p class="dim">Nothing is drawn when there is no real data. Open the Status tab for details.</p></div>`;
}
const TOUCH = !!(window.matchMedia && matchMedia("(pointer: coarse)").matches);      // on a phone a finger must still be able to scroll past a big chart
function plot(div, traces, layout, opts) {
  const el = $(div);
  if (!window.Plotly) { el.textContent = "Chart library did not load (needs internet access for the chart script)."; return; }
  const key = S.tab + ":" + S.u + ":" + div, z = ZOOM[key], L = Object.assign({}, layout);
  el._origLayout = layout; el._zkey = key; el._gate = !!(opts && opts.gate) && TOUCH;
  const locked = el._gate && !el._live;
  L.dragmode = locked ? false : L.scene ? L.dragmode : "pan";                 // 1.54.0: dragging moves the chart; there is no zoom box
  if (z) {
    if (z.x) L.xaxis = Object.assign({}, L.xaxis, { range: z.x, autorange: false });
    if (z.y) L.yaxis = Object.assign({}, L.yaxis, { range: z.y, autorange: false });
    if (z.cam) L.scene = Object.assign({}, L.scene, { camera: z.cam });
  }
  if (traces.some(t => t.x && typeof t.x[0] === "string" && /^\d{4}-\d\d-\d\d \d\d:/.test(t.x[0])))         // clock times as 1:00 PM
    L.xaxis = Object.assign({ hoverformat: "%b %-d, %-I:%M %p", tickformatstops: [{ dtickrange: [null, 86400000 - 1], value: "%-I:%M %p" }, { dtickrange: [86400000, null], value: "%b %-d" }] }, L.xaxis);
  wrapChart(el);
  Plotly.react(el, traces, L, locked ? Object.assign({}, PCFG, { scrollZoom: false }) : PCFG).then(() => {
    if (!el._hooked) { el._hooked = true; hookChart(el); }
    const h = el.parentNode.querySelector(".zh");
    el.parentNode.classList.toggle("live", el._gate && !!el._live);
    if (h) h.textContent = locked ? "Tap the chart to move or zoom it. Hover still shows the values." : el._gate ? "Chart unlocked: pinch or scroll to zoom, drag to move. Tap outside the chart to lock it again."
      : el._fullLayout && el._fullLayout.scene ? "Drag to rotate. Scroll to zoom." : "Scroll to zoom. Drag to move. Double-click to reset.";
  });
  if (el._gate && !el._gateHooked) {
    el._gateHooked = true;
    el.addEventListener("click", () => { if (!el._live) { el._live = true; plot(div, el.data, el._origLayout, { gate: true }); } });
  }
}
document.addEventListener("click", e => {                 // tapping anywhere outside an unlocked chart locks it again
  document.querySelectorAll(".chartwrap.live").forEach(w => {
    const c = w.querySelector(".js-plotly-plot");
    if (c && c._live && !w.contains(e.target)) { c._live = false; plot(c.id, c.data, c._origLayout, { gate: true }); }
  });
}, true);
function wrapChart(el) {
  if (el.parentNode.classList.contains("chartwrap")) return;
  const w = document.createElement("div"); w.className = "chartwrap";
  el.parentNode.insertBefore(w, el);
  const bar = document.createElement("div"); bar.className = "zbar";
  bar.innerHTML = '<span class="zh"></span><button data-z="in" title="Zoom in">Zoom +</button><button data-z="out" title="Zoom out">Zoom -</button><button data-z="reset" title="Back to the full view">Reset</button><button data-z="full" title="Fill the screen (Esc to close)">Full screen</button>';
  w.appendChild(bar); w.appendChild(el);
  bar.onclick = e => {
    const a = e.target.dataset.z; if (!a) return; S.touch = Date.now();
    if (a === "in") zoomBy(el, 0.7); else if (a === "out") zoomBy(el, 1.4); else if (a === "reset") resetZoom(el); else toggleFull(w, el);
  };
}
function hookChart(el) {
  el.on("plotly_relayout", ev => {
    const z = ZOOM[el._zkey] || (ZOOM[el._zkey] = {});
    for (const [k, v] of Object.entries(ev)) {
      if (k === "xaxis.autorange") { if (v) delete z.x; } else if (k === "yaxis.autorange") { if (v) delete z.y; }
      else if (k === "xaxis.range[0]") (z.x = z.x || [])[0] = v; else if (k === "xaxis.range[1]") (z.x = z.x || [])[1] = v;
      else if (k === "yaxis.range[0]") (z.y = z.y || [])[0] = v; else if (k === "yaxis.range[1]") (z.y = z.y || [])[1] = v;
      else if (k === "xaxis.range") z.x = v; else if (k === "yaxis.range") z.y = v;
      else if (k === "scene.camera") z.cam = v; else if (k === "scene.camera.eye") z.cam = Object.assign({}, z.cam, { eye: v });
    }
    S.touch = Date.now();
  });
}
function zoomBy(el, f) {
  const fl = el._fullLayout; if (!fl) return;
  if (fl.scene) { const eye = (fl.scene.camera && fl.scene.camera.eye) || DEFAULT_EYE; Plotly.relayout(el, { "scene.camera.eye": { x: eye.x * f, y: eye.y * f, z: eye.z * f } }); return; }
  const u = {};
  for (const k of ["xaxis", "yaxis"]) { const ax = fl[k]; if (!ax || !ax.range) continue; const a = ax.r2l(ax.range[0]), b = ax.r2l(ax.range[1]), c = (a + b) / 2, h = (b - a) / 2 * f; u[k + ".range"] = [ax.l2r(c - h), ax.l2r(c + h)]; }
  if (Object.keys(u).length) Plotly.relayout(el, u);
}
function resetZoom(el) {
  delete ZOOM[el._zkey];
  if (el.data && el._origLayout) Plotly.react(el, el.data, el._origLayout, PCFG);
}
function toggleFull(w, el) {
  w.classList.toggle("full"); document.body.classList.toggle("nofs", !!document.querySelector(".chartwrap.full"));
  setTimeout(() => { if (window.Plotly) Plotly.Plots.resize(el); }, 60);
}
document.addEventListener("keydown", e => { if (e.key === "Escape") { const w = document.querySelector(".chartwrap.full"); if (w) toggleFull(w, w.querySelector(".chart") || w.lastChild); } });
const BUSY_SEL = ".chartwrap, textarea, input:not([type=checkbox]):not([type=radio])";
document.addEventListener("pointerdown", e => { if (e.target.closest && e.target.closest(BUSY_SEL) && $("view").contains(e.target)) S.touch = Date.now(); });
document.addEventListener("keydown", e => { if (e.target.closest && e.target.closest("textarea, input:not([type=checkbox]):not([type=radio])") && $("view").contains(e.target)) S.touch = Date.now(); });
document.addEventListener("wheel", e => { if (e.target.closest && e.target.closest(".chartwrap")) S.touch = Date.now(); }, { passive: true });

const R = {
  async levels() { await R.levelsTable(); await priceChart(); },
  async levelsTable() {
    const [lv, mk] = await Promise.all([api("/analytics/levels", { underlying: S.u, convention: $("conv").value, method: $("method").value, top: S.lvtop, expiration: exps(), by_expiry: S.lvexp, mid: S.lvmid, moves: S.lvmov, ...selParams() }), api("/markets")]);
    S.lv = lv; const m = lv.meta, root = lv.mapping.futures_root, fut = mk.markets[S.u] || {};
    const keyMode = lv.selection.mode !== "all", shown = keyMode ? lv.zones : lv.levels.filter(l => S.cats.has(l.category));
    const dot = c => `<span class="dot" style="background:${CATCOL[c] || "#999"}"></span>`;
    const why = l => {
      if (keyMode) { const it = l.inputs.members.map(m => `${esc(m.label)} ${fmt(m.value, 0)}`), rest = it.slice(3);
        return `<span class="dim">${it.slice(0, 3).join("; ")}</span>${rest.length ? ` <details class="more"><summary>+${rest.length} more</summary><span class="dim">${rest.join("; ")}</span></details>` : ""}`; }
      const first = String(l.method).split(". ")[0];
      return `<span class="dim">${esc(first)}</span>${first.length < String(l.method).length - 1 ? ` <details class="more"><summary>details</summary><span class="dim">${esc(l.method)}</span></details>` : ""}`;
    };
    const rows = shown.slice().sort((a, b) => b.value - a.value).map(l => {
      const mp = l.mapped, pct = Math.round((l.importance || 0) * 100);
      return `<tr><td>${dot(l.category)}${esc(l.label)}${l.category === "custom" && !keyMode ? ` <button data-del="${l.custom_id}" title="Remove this level">x</button>` : ""}</td>
      <td class="num">${l.low != null ? `${fmt(l.low, 0)} to ${fmt(l.high, 0)}<br><span class="dim">strongest ${fmt(l.value, 0)}</span>` : fmt(l.value, 2)}</td>
      <td class="num">${mp && mp.mapped != null ? `<b>${l.low != null && l.mapped_low != null ? fmt(l.mapped_low, 0) + " to " + fmt(l.mapped_high, 0) : fmt(mp.mapped, 1)}</b>${mp.status && mp.status !== "ok" ? ` <span class="badge ${esc(mp.status)}">${esc(mp.status)}</span>` : ""}` : "-"}</td>
      <td><span class="score"><i style="width:${pct * 0.5}px"></i><b>${pct}</b></span></td>
      <td>${why(l)}</td><td class="dim">${l.first_seen ? etStamp(l.first_seen).slice(11) : "-"}</td><td class="rel-${l.reliability}">${l.reliability}</td></tr>`;
    }).join("");
    const map = lv.mapping, d = map.diagnostics || {}, warns = [...new Set(lv.levels.flatMap(l => (l.mapped && l.mapped.warnings) || []))];
    const sel = (id, opts) => `<select id="${id}">${opts.map(([v, n]) => `<option value="${v}">${n}</option>`).join("")}</select>`;
    const cnt = [["0", "Off"], ["1", "Nearest expiry"], ["2", "Next 2 expiries"], ["3", "Next 3 expiries"], ["5", "Next 5 expiries"]];
    $("view").innerHTML = panel(`Key levels for ${S.u}${root ? " mapped to " + root : ""}`, m, `
      <div class="toolbar"><label>Show<select id="lvkey"><option value="all">All levels</option><optgroup label="Most important"><option value="k6">Key levels: top 6</option><option value="k8">Key levels: top 8</option><option value="k10">Key levels: top 10</option><option value="k12">Key levels: top 12</option><option value="k15">Key levels: top 15</option></optgroup><optgroup label="Set count per type"><option value="qgex">GEX-heavy (GEX 8, OI 2, volume 1, move 2, charm 2, vanna 2, dealer delta 1, new 2)</option><option value="qbal">Balanced (GEX 3, OI 3, volume 2, move 2, charm 2, vanna 2, dealer delta 1, new 2)</option><option value="qtv">Send extra, trim in TradingView (GEX 16, OI 8, volume 6, move 8, charm 6, vanna 6, dealer delta 4, new 6)</option><option value="qcustom">Custom counts...</option></optgroup><optgroup label="Closest to price"><option value="n8">Nearest 8</option><option value="n14">Nearest 14</option><option value="n20">Nearest 20</option><option value="n30">Nearest 30</option></optgroup></select></label>
        <div class="chips" title="Switch whole families of levels on or off">${FAMILIES.map(([k, n, cs, col]) => `<label class="chip" style="--c:${col}"><input type="checkbox" data-fam="${k}" ${cs.every(c => S.cats.has(c)) ? "checked" : ""}><span>${n}</span></label>`).join("")}</div></div>
      ${S.lvq === "custom" ? `<div class="row quota" title="How many zones of each kind to show. The gamma flip and your own levels are always shown on top.">${QNAMES.map(([k, n]) => `<label>${n}<input type="number" min="0" max="20" step="1" data-q="${k}" value="${S.lvqc[k] || 0}" style="width:4.5em"></label>`).join("")}<span class="hint">Gamma flip and your own levels are always shown.</span></div>` : ""}
      <p class="status"><b>${keyMode ? `Showing ${lv.zones.length} of ${lv.selection.available} zones (${lv.selection.mode === "nearest" ? "the closest to price" : lv.selection.mode === "custom" ? "per-type counts: " + QNAMES.map(([k, n]) => `${n} ${lv.selection.used[k]}/${lv.selection.quota[k]}`).join(", ") : "the most important"}).` : `Showing all ${lv.levels.length} levels.`}</b>
        ${exps() === "all" ? "Using every expiration in the data." : "Using only the expirations chosen in the Expiration box."} A zone is a band of neighbouring strikes.</p>
      <details class="adv" data-k="lv-more"><summary>More settings: how many levels of each kind</summary><div class="body"><div class="row">
        <label>Strikes kept per type${sel("lvtop", [[2, "2"], [3, "3"], [5, "5"], [10, "10"]])}<span class="hint">How many zones of each kind to build.</span></label>
        <label>Mid-size zones${sel("lvmid", [["0", "Off"], ["1", "1 per type"], ["2", "2 per type"], ["3", "3 per type"]])}<span class="hint">Extra, smaller zones for variety.</span></label>
        <label>Expected-move zones${sel("lvmov", cnt)}<span class="hint">Up and down, for each expiry.</span></label>
        <label>Open interest and volume by expiry${sel("lvexp", cnt)}<span class="hint">One set of zones per expiry.</span></label></div></div></details>
      <details class="adv" data-k="lv-mine"><summary>Add your own level</summary><div class="body"><div class="row"><label>Price<input id="cu_price" size="10" placeholder="e.g. 30205"></label><label>Name<input id="cu_label" size="18" placeholder="e.g. Quant GEX 205"></label>
        <label>Price is in<select id="cu_units"><option value="underlying">${esc(S.u)} units</option>${root ? `<option value="futures">${esc(root)} points (needs a saved basis)</option>` : ""}</select></label>
        <button class="go" id="cu_add">Add level</button></div><span class="hint">Levels you type are kept and shown in the table, the chart and the indicator text.</span></div></details>
      ${root ? `<details class="adv" data-k="lv-nq" ${map.available ? "" : "open"}><summary>Convert to ${root} ${map.available ? "(done)" : "(set this once to see " + root + " numbers)"}</summary><div class="body">
        <div class="row"><label>${root} minus ${esc(S.u)} (basis)<input id="fb" size="10" placeholder="e.g. 260"></label><button class="go" id="fbsave">Save basis</button>
          <span class="dim">${map.typed_basis ? `Saved basis: <b>${fmt(map.typed_basis.value, 2)}</b> (${fmt(map.typed_basis.age_minutes, 0)} min ago).` : `Easiest way: on TradingView read ${root} and ${esc(S.u)} at the same moment and type ${root} minus ${esc(S.u)} here once.`}</span></div>
        <div class="row"><label>${root} contract<input id="fc" value="${esc((map.roll && map.roll.contract) || "")}" size="8"></label><label>${root} price<input id="fp" size="10" placeholder="e.g. 21500.25"></label>
          <label>Price as of (ET, optional)<input id="fa" size="10" placeholder="HH:MM"></label><button id="fsave">Save ${root} price</button>
          <span class="dim">${esc(S.u)} reference: ${fmt(m.spot, 2)} at ${et(m.spot_timestamp)}. Enter the ${root} price from that same moment.</span></div></div></details>` : ""}
      <div class="panel klcard"><h2>Q DATA Key Levels indicator</h2>
        <p class="dim" style="margin:0 0 8px">Copies exactly what this tab is showing (${keyMode ? `${shown.length} key zones` : `${shown.length} levels`}) for the Key Levels indicator on TradingView. Built like Q DATA GEX: GEX levels are zones, each level starts when it first appeared, HOLD / CHOP / BREAK reads on every label, and an on/off switch per section.</p>
        <div class="actions"><button class="go big" id="klcopy">Copy Key levels</button><span class="dim" id="klmsg"></span></div>
        <p class="hint" style="margin:6px 0 0">Every time: click Copy Key levels, then in TradingView open the indicator's settings &gt; Levels &gt; select all &gt; paste &gt; OK.</p>
        <details class="adv" data-k="kl-once"><summary>Once: add Q DATA Key Levels to TradingView</summary><div class="body">
          <p class="dim">TradingView &gt; Pine Editor &gt; Open &gt; New indicator &gt; select everything &gt; paste the script &gt; Save &gt; Add to chart. Make sure <code>//@version=6</code> ends up as the very top line. You only do this once; after that you only paste levels.</p>
          <div class="actions"><button class="go" id="klscript">Copy the indicator script</button><button id="kldl">Download .pine</button></div></div></details></div>
      <div class="actions"><button data-gotv>TradingView indicators</button>${root ? `<button id="fcopy">Copy ${root} levels as text</button>` : ""}</div>
      ${root && map.roll && map.roll.note ? note(map.roll.note, map.roll.status === "expired") : ""}${root && warns.length ? note("Mapping warnings: " + warns.join(" ")) : ""}
      ${root && !map.available ? note(map.note || "No futures price entered yet, so levels are shown in " + S.u + " units only.") : ""}
      <div class="scroll tall"><table><tr><th>Level</th><th>${esc(S.u.replace(/^_/, ""))}</th><th>${root || "Futures"} estimate</th><th>Score</th><th>${keyMode ? "What lines up here" : "Where it comes from"}</th><th>Since (ET)</th><th>Trust</th></tr>${rows || "<tr><td colspan=7>No levels available</td></tr>"}</table></div>
      <p class="hint">${esc(lv.note)} Trust rule: ${esc(lv.meta.reliability_rule)}</p>
      ${d.available ? `<p class="hint">Mapping check on ${d.n} stored pairs: ratio error ${fmt(d.ratio.mae, 2)}, basis error ${fmt(d.basis.mae, 2)} (mean absolute, futures points). Best so far: ${d.best}.</p>` : `<p class="hint">Mapping accuracy: ${esc(d.note || "not measured yet")}</p>`}
`);
    $("lvtop").value = String(S.lvtop); $("lvtop").onchange = () => { S.lvtop = +$("lvtop").value; render(); };
    $("lvkey").value = S.lvq ? "q" + S.lvq : S.lvnear ? "n" + S.lvnear : S.lvkey ? "k" + S.lvkey : "all";
    $("lvkey").onchange = () => { const v = $("lvkey").value; S.lvq = v[0] === "q" ? v.slice(1) : ""; S.lvkey = v[0] === "k" ? +v.slice(1) : 0; S.lvnear = v[0] === "n" ? +v.slice(1) : 0; render(); };
    document.querySelectorAll("[data-q]").forEach(i => i.onchange = () => { S.lvqc = { ...S.lvqc, [i.dataset.q]: Math.max(0, Math.min(20, Math.round(+i.value || 0))) }; render(); });
    $("lvmov").value = String(S.lvmov); $("lvmov").onchange = () => { S.lvmov = +$("lvmov").value; render(); };
    $("lvmid").value = String(S.lvmid); $("lvmid").onchange = () => { S.lvmid = +$("lvmid").value; render(); };
    $("lvexp").value = String(S.lvexp); $("lvexp").onchange = () => { S.lvexp = +$("lvexp").value; render(); };
    $("cu_add").onclick = async () => {
      try { const r = await fetch("/api/custom-levels" + (S.src ? "?source=" + S.src : ""), { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ underlying: S.u, label: $("cu_label").value || "Custom level", value: parseFloat($("cu_price").value), units: $("cu_units").value }) });
        if (!r.ok) { const j = await r.json(); throw new Error(typeof j.detail === "string" ? j.detail : "Could not save"); } S.cats.add("custom"); render(); }
      catch (e) { alert("Could not add: " + e.message); }
    };
    document.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => { await fetch(`/api/custom-levels/${b.dataset.del}?underlying=${encodeURIComponent(S.u)}${S.src ? "&source=" + S.src : ""}`, { method: "DELETE" }); render(); });
    document.querySelectorAll("[data-fam]").forEach(c => c.onchange = () => { const f = FAMILIES.find(x => x[0] === c.dataset.fam); f[2].forEach(k => c.checked ? S.cats.add(k) : S.cats.delete(k)); render(); });
    const bs = $("fbsave");
    if (bs) bs.onclick = async () => {
      try { const r = await fetch("/api/basis", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ root, basis: parseFloat($("fb").value) }) });
        if (!r.ok) throw new Error((await r.json()).detail); $("method").value = "typed_basis"; render(); } catch (e) { alert("Could not save: " + e.message); }
    };
    const cp = $("fcopy");
    if (cp) cp.onclick = async () => {
      const lines = lv.levels.filter(l => S.cats.has(l.category) && l.mapped && l.mapped.mapped != null).sort((a, b) => b.mapped.mapped - a.mapped.mapped)
        .map(l => `${l.label}: ${fmt(l.mapped.mapped, 2)}`);
      if (!lines.length) return alert("No " + root + " levels yet. Save a basis or a " + root + " price first.");
      const txt = `${root} levels (estimates, ${S.u} ${et(m.source_timestamp)})\n` + lines.join("\n");
      try { await copyText(txt); cp.textContent = "Copied"; } catch (e) { prompt("Copy this text:", txt); }
    };
    document.querySelectorAll("[data-gotv]").forEach(b => b.onclick = () => goTab("tv"));
    // Copy Key levels (1.28.0): the levels this tab shows, as paste-in text for the Q DATA Key Levels indicator
    $("klcopy").onclick = async () => {
      const b = $("klcopy"); b.disabled = true; b.textContent = "Copying...";
      try {
        const q = new URLSearchParams(Object.entries({ underlying: S.u, convention: $("conv").value, method: $("method").value, top: S.lvtop, by_expiry: S.lvexp, mid: S.lvmid,
          moves: S.lvmov, ...selParams(), expiration: exps(), ...(keyMode ? {} : { categories: [...S.cats].join(",") }), ...(S.src ? { source: S.src } : {}) })
          .filter(([, v]) => v !== undefined && v !== null && v !== ""));
        const r = await fetch("/api/tv/keylevels/levels?" + q, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
        if (!r.ok) throw new Error((await r.json()).detail || "Could not build the levels");
        const j = await r.json();
        try { await copyText(j.text); } catch (e) { showText("Copy these levels", j.text); }
        b.textContent = `Copied ${j.levels} levels`; $("klmsg").textContent = `${j.showing}, prices in ${j.mapped ? "estimated futures points" : esc(S.u)}, data ${new Date(j.data_as_of).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit", hour12: true })} ET${j.cut ? `, ${j.cut} far levels left out to fit TradingView's limit` : ""}. Now paste into the indicator's Levels setting.`;
        setTimeout(() => { if ($("klcopy")) { $("klcopy").textContent = "Copy Key levels"; $("klcopy").disabled = false; } }, 6000);
      } catch (e) { b.disabled = false; b.textContent = "Copy Key levels"; alert("Could not copy: " + e.message); }
    };
    const klScript = async () => (await api("/tv/keylevels/script", {}));
    $("klscript").onclick = async () => { const j = await klScript(); try { await copyText(j.code); $("klscript").textContent = "Script copied"; } catch (e) { showText(j.title, j.code); } };
    $("kldl").onclick = async () => { const j = await klScript(); download(j.filename, j.code); };
    const sv = $("fsave");
    if (sv) sv.onclick = async () => {
      const t = $("fa").value.trim(); let as_of = null;
      if (t) { const [h, mi] = t.split(":").map(Number); const n = new Date(new Date().toLocaleString("en-US", { timeZone: "America/New_York" })); n.setHours(h, mi, 0, 0);
        const off = new Date() - new Date(new Date().toLocaleString("en-US", { timeZone: "America/New_York" })); as_of = new Date(n.getTime() + off).toISOString(); }
      try { await fetch("/api/futures-price", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ root, price: parseFloat(String($("fp").value).replace(/[,\s$]/g, "")), contract: $("fc").value, as_of }) }).then(async r => { if (!r.ok) throw new Error((await r.json()).detail); }); render(); }
      catch (e) { alert("Could not save: " + e.message); }
    };
  },
  async chain() {
    const p = base(); const right = $("cr") ? $("cr").value : "all";
    const j = await api("/options/chain", { underlying: p.underlying, expiration: p.expiration, right, strike_min: $("ck1") ? $("ck1").value : "", strike_max: $("ck2") ? $("ck2").value : "", limit: 500 });
    const rows = j.contracts.map(c => `<tr><td>${c.expiry}</td><td class="num">${fmt(c.strike, 2)}</td><td>${c.right}</td><td class="num">${fmt(c.bid, 2)}</td><td class="num">${fmt(c.ask, 2)}</td><td class="num">${fmt(c.last, 2)}</td>
      <td class="num">${fmt(c.volume)}</td><td class="num">${fmt(c.oi)}</td><td class="num">${c.iv == null ? "-" : fmt(c.iv * (c.iv > 3 ? 1 : 100), 1) + "%"}</td>
      <td class="num">${fmt(c.delta, 3)}</td><td class="num">${fmt(c.gamma, 5)}</td><td class="num">${fmt(c.theta, 3)}</td><td class="num">${fmt(c.vega, 3)}</td><td class="dim">${esc(c.ticker)}</td></tr>`).join("");
    $("view").innerHTML = panel("Options chain", j.meta, `<div class="row"><label>Type<select id="cr"><option value="all">Calls and puts</option><option value="C">Calls</option><option value="P">Puts</option></select></label>
      <label>Strike from<input id="ck1" size="8"></label><label>to<input id="ck2" size="8"></label><button id="capply">Apply</button><span class="dim">${fmt(j.total_matching)} contracts match, showing up to 500. "-" means the provider supplied no value.</span></div>
      <div class="scroll"><table><tr><th>Expiry</th><th>Strike</th><th>C/P</th><th>Bid</th><th>Ask</th><th>Last</th><th>Volume</th><th>Open int.</th><th>IV</th><th>Delta</th><th>Gamma</th><th>Theta</th><th>Vega</th><th>Contract</th></tr>${rows}</table></div>`);
    $("cr").value = right; $("capply").onclick = render;
  },
  async gex() {
    const j = await api("/analytics/gex", base()), d = j.data, m = j.meta, K = d.strikes.map(s => s.strike);
    $("view").innerHTML = panel(`Modeled gamma exposure, ${S.u}`, m, `<div id="c1" class="chart"></div>
      ${note("Modeled, not observed. Open interest does not show who owns each contract, so the sign comes from the scenario selected above (" + d.convention + ").")}
      <p class="dim">Formula: ${esc(d.formula)}. Units: ${esc(d.units)}. Contracts used: ${d.contracts_used.provider} with provider gamma, ${d.contracts_used.model} with modeled gamma; excluded: ${d.contracts_excluded.no_open_interest} without open interest, ${d.contracts_excluded.no_gamma_or_iv} without gamma or IV. Total net: ${big(d.total_net_gex)}. Click a bar for its contracts.</p><div id="inspect"></div>`);
    plot("c1", [{ type: "bar", x: K, y: d.strikes.map(s => s.call_gex), name: "Calls", marker: { color: "#2f8bf5" } }, { type: "bar", x: K, y: d.strikes.map(s => s.put_gex), name: "Puts", marker: { color: "#ff7a2e" } },
      { type: "scatter", mode: "lines", x: K, y: d.strikes.map(s => s.net_gex), name: "Net", line: { color: "#fff", width: 2 } }],
      LAY("GEX by strike ($ delta per 1% move)", { barmode: "relative", shapes: [{ type: "line", xref: "x", yref: "paper", x0: m.spot, x1: m.spot, y0: 0, y1: 1, line: { color: "#fff", dash: "dot" } }], xaxis: { title: "Strike (" + S.u + " price units)", gridcolor: "#1E2840" } }));
    $("c1").on && $("c1").on("plotly_click", ev => { const s = d.strikes.find(x => x.strike === ev.points[0].x); if (!s) return;
      $("inspect").innerHTML = `<h3>Strike ${fmt(s.strike, 2)}</h3><table><tr><th>Contract</th><th>Expiry</th><th>Open int.</th><th>Gamma</th><th>Source</th><th>Exposure</th></tr>${s.contributions.map(c => `<tr><td>${esc(c.ticker)}</td><td>${c.expiry}</td><td class="num">${fmt(c.oi)}</td><td class="num">${fmt(c.gamma, 5)}</td><td>${c.gamma_source}</td><td class="num">${fmt(c.exposure)}</td></tr>`).join("")}</table>`; });
  },
  async flip() { await R.flipMain(); await scenariosPanel(); },
  async flipMain() {
    const j = await api("/analytics/gamma-flip", base()), d = j.data;
    $("view").innerHTML = panel("Estimated gamma flip", j.meta, `${d.found ? `<div class="grid"><div class="card">Estimated flip<b>${fmt(d.flip, 2)}</b></div><div class="card">Reliability<b>${esc(d.reliability)}</b></div>
      <div class="card">Modeled exposure just below / above<b>${big(d.exposure_below)} / ${big(d.exposure_above)}</b></div><div class="card">Contracts used<b>${d.contracts_used}</b></div></div>` : note("No valid crossing was found, so no flip level is shown.", true)}
      ${note(d.note)}<div id="c1" class="chart"></div><p class="dim">Method: ${esc(d.method)}. The result depends on the sign scenario and on the quality of IV and open interest.</p>`);
    if (d.grid.length) plot("c1", [{ type: "scatter", mode: "lines", x: d.grid.map(g => g.price), y: d.grid.map(g => g.total_gex), line: { color: "#2f8bf5", width: 2.5 }, name: "Total modeled GEX" }],
      LAY("Total modeled GEX at hypothetical prices", { shapes: [{ type: "line", xref: "x", yref: "paper", x0: j.meta.spot, x1: j.meta.spot, y0: 0, y1: 1, line: { color: "#fff", dash: "dot" } }, { type: "line", xref: "paper", yref: "y", x0: 0, x1: 1, y0: 0, y1: 0, line: { color: "#e5534b" } }].concat(d.found ? [{ type: "line", xref: "x", yref: "paper", x0: d.flip, x1: d.flip, y0: 0, y1: 1, line: { color: "#e6b422", dash: "dash" } }] : []) }));
  },
  async oi() {
    await bars("/analytics/oi", "Open interest by strike", "Open interest", d => note("Open interest is the end-of-previous-trading-day figure and does not change during the session. Each stored snapshot keeps its own copy, so changes between sessions can be compared below."));
    const h = await api("/history/oi-change", { underlying: S.u }), box = document.createElement("div");
    box.className = "panel";
    box.innerHTML = h.available ? `<h2>Open interest change between sessions</h2><div id="c2" class="chart"></div><p class="dim">Latest stored snapshot (${et(h.to)}) compared with an earlier session (${et(h.from)}). Only contracts present in both are compared. Positive means more open contracts.</p>`
      : `<h2>Open interest history</h2>${note(h.reason)}`;
    $("view").appendChild(box);
    if (h.available) plot("c2", [{ type: "bar", x: h.change_by_strike.map(r => r.strike), y: h.change_by_strike.map(r => r.call), name: "Calls", marker: { color: "#3fb96a" } }, { type: "bar", x: h.change_by_strike.map(r => r.strike), y: h.change_by_strike.map(r => r.put), name: "Puts", marker: { color: "#e5534b" } }],
      LAY("Change in open interest by strike", { barmode: "group", yaxis: { title: "Contracts", gridcolor: "#1E2840" } }));
  },
  async volume() {
    let flagged = [];
    await bars("/analytics/volume", "Options volume by strike", "Contracts traded", (d, j) => { const u = j.unusual_volume; flagged = u.flagged || [];
      return note("Session volume does not say who bought or sold.") + (u.available ? `<h3>Unusual volume (same-chain comparison)</h3>${flagged.length ? `<table><tr><th>Strike</th><th>Total volume</th><th>Times the median strike</th><th>Robust z</th></tr>${flagged.map(f => `<tr><td>${fmt(f.strike, 2)}</td><td class="num">${fmt(f.volume)}</td><td class="num">${fmt(f.times_median, 1)}x</td><td class="num">${fmt(f.robust_z, 1)}</td></tr>`).join("")}</table>` : "<p class='dim'>No strike stands out from the rest of today's chain.</p>"}<p class="dim">${esc(u.method)}</p>` : note(u.note)); });
    if (flagged.length && window.Plotly && $("c1")) Plotly.addTraces("c1", [{ type: "scatter", mode: "markers", x: flagged.map(f => f.strike), y: flagged.map(f => f.volume), name: "Unusual", marker: { symbol: "diamond", size: 11, color: "#ffd34d", line: { color: "#000", width: 1 } }, hovertemplate: "Unusual: %{x}<br>total volume %{y}<extra></extra>" }]);
  },
  async heatmap() {
    const want = { underlying: S.u, measure: S.hma, side: S.hms, window: S.hmw, expiries: S.hmx, convention: $("conv").value, method: $("method").value };
    const j = await api("/analytics/activity", want);
    const M = [["all", "All measures (combined)"], ["oi_change", "New positions (open interest change since the last session)"], ["volume", "Volume today"], ["oi", "Open interest"], ["gex", "Modeled GEX"], ["charm", "Modeled charm (est.)"], ["vanna", "Modeled vanna (est.)"], ["dex", "Modeled dealer delta (est.)"]];
    const modeled = ["gex", "charm", "vanna", "dex"].includes(S.hma);
    const ctl = `<div class="toolbar">
      <label>Show<select id="hmm">${M.map(([v, n]) => `<option value="${v}">${n}</option>`).join("")}</select></label>
      <label>Side<select id="hms"><option value="total">Calls + puts</option><option value="call">Calls only</option><option value="put">Puts only</option>${modeled ? "" : '<option value="net">Calls minus puts</option>'}</select></label>
      <label>Strikes within<select id="hmw"><option value="0.015">1.5% of price</option><option value="0.02">2% of price</option><option value="0.04">4% of price</option><option value="0.08">8% of price</option><option value="0">All strikes</option></select></label>
      <label>Expirations<select id="hmx"><option value="2">Next 2</option><option value="4">Next 4</option><option value="8">Next 8</option><option value="15">Next 15</option><option value="30">Up to 30</option></select></label>
      <span class="dim">On your chart: Q DATA Levels indicator, Heatmap switch in its settings.</span></div>`;
    const wire = () => { $("hmm").value = S.hma; $("hms").value = modeled && S.hms === "net" ? "total" : S.hms; $("hmw").value = S.hmw; $("hmx").value = S.hmx;
      ["hmm", "hms", "hmw", "hmx"].forEach(id => $(id).onchange = () => { S.hma = $("hmm").value; S.hms = $("hms").value; S.hmw = $("hmw").value; S.hmx = $("hmx").value; render(); });
 };
    if (!j.available) { $("view").innerHTML = panel(`Activity heatmap, ${S.u}`, j.meta, ctl + note(j.reason)); wire(); return; }
    const d = j.data, m = j.meta, root = j.futures_root, all = d.measure === "all", fut = v => v == null ? "" : `<i class="fut">${esc(root)} ${fmt(v, 0)}</i>`;
    const px = v => fmt(v, v % 1 ? 2 : 0);
    const unitTxt = all ? (v => fmt(v, 0)) : d.modeled ? big : (v => fmt(v));
    const green = d.measure === "oi_change" || (d.side === "net" && !d.modeled);
    // one heat ramp for the whole page: night blue -> violet -> magenta -> coral -> amber -> pale gold
    const HEAT = [[0, "#0c1226"], [0.06, "#141d45"], [0.18, "#2a2f86"], [0.34, "#5a2ca6"], [0.5, "#a3319a"], [0.66, "#e2506a"], [0.8, "#ff8a4c"], [0.92, "#ffc65a"], [1, "#fff4b8"]];
    const POS = green ? [[0, "#0c1226"], [0.35, "#11553a"], [0.75, "#2fcf7c"], [1, "#9dffc6"]] : [[0, "#0c1226"], [0.35, "#134a7a"], [0.75, "#3fb6f0"], [1, "#a6ecff"]];
    const NEG = green ? [[0, "#0c1226"], [0.35, "#6a1a2c"], [0.75, "#ff4d61"], [1, "#ffa3ad"]] : [[0, "#0c1226"], [0.35, "#5c1a60"], [0.75, "#f2459a"], [1, "#ffa6d2"]];
    const signedScale = [...NEG.slice().reverse().map(([t, c]) => [(1 - t) * 0.5, c]), ...POS.slice(1).map(([t, c]) => [0.5 + t * 0.5, c])];
    const ramp = (scale, t) => { t = Math.max(0, Math.min(1, t)); for (let i = 1; i < scale.length; i++) if (t <= scale[i][0]) { const [a, ca] = scale[i - 1], [b, cb] = scale[i], f = (t - a) / (b - a || 1), h = s => [1, 3, 5].map(k => parseInt(s.slice(k, k + 2), 16)), A = h(ca), B = h(cb); return `rgb(${A.map((x, k) => Math.round(x + (B[k] - x) * f)).join(",")})`; } return scale[scale.length - 1][1]; };
    const meanCol = h => all ? "#ffc65a" : ({ call: "#3fb96a", put: "#e5534b", positive: green ? "#3fb96a" : "#4cc9f0", negative: green ? "#e5534b" : "#f72585" }[h.side]);
    const hot = d.hot_spots.map((h, i) => `<tr><td><span class="rk${i ? "" : " top"}">${i + 1}</span></td><td class="num"><b>${px(h.price)}</b><br><span class="dim">${px(h.low)} to ${px(h.high)}</span></td>
      <td class="num">${h.futures != null ? `<b>${fmt(h.futures, 0)}</b><br><span class="dim">${fmt(h.futures_low, 0)} to ${fmt(h.futures_high, 0)}</span>` : "-"}</td>
      <td>${all ? `<span class="heatchip" style="background:${ramp(HEAT, h.heat / 100)}">${h.heat}</span>` : `<span class="dot" style="background:${meanCol(h)}"></span>`}${esc(h.meaning)}</td>
      <td><span class="share"><i style="width:${Math.round(h.share * 100)}%;background:${all ? "linear-gradient(90deg,#a3319a,#ffc65a)" : meanCol(h)}"></i></span> ${fmt(h.share * 100, 0)}%</td>
      <td class="num">${h.distance_pct >= 0 ? "+" : ""}${fmt(h.distance_pct, 2)}%</td><td>${h.top_expiry ? esc(h.top_expiry.slice(5)) : "-"}</td></tr>`).join("");
    const lv = all ? d.levels : [];
    const lvRows = lv.map(L => `<tr${Math.abs(L.distance_pct) < 0.35 ? ' class="nearpx"' : ""}><td><span class="mchip" style="--c:${L.color}">${esc(L.name)}</span></td>
      <td>${L.kind === "center" ? "Activity center" : "Hot spot #" + L.rank}</td>
      <td class="num"><b>${px(L.price)}</b>${L.kind === "hot" && L.low !== L.high ? `<br><span class="dim">${px(L.low)} to ${px(L.high)}</span>` : ""}</td>
      <td class="num">${L.futures != null ? `<b>${fmt(L.futures, 0)}</b>` : "-"}</td><td>${esc(L.meaning)}${L.modeled ? ' <span class="dim">(est.)</span>' : ""}</td>
      <td class="num">${L.distance_pct >= 0 ? "+" : ""}${fmt(L.distance_pct, 2)}%</td></tr>`).join("");
    const above = d.share_above, below = d.share_below, h0 = d.hot_spots[0];
    const legend = all ? `<div class="mlegend">${d.measures.map(k => `<span class="mchip" style="--c:${d.colors[k]}">${esc(d.names[k])}</span>`).join("")}${(d.missing || []).includes("oi_change") ? '<span class="dim">New positions fill in from the next session (needs yesterday\'s open interest).</span>' : ""}</div>` : "";
    const tiles = `<div class="hm-tiles">
      <div class="card hm-big"><span>Activity center</span><b>${d.center != null ? px(d.center) : "-"}</b>${fut(d.center_futures)}<em>Half the ${all ? "combined heat" : "activity"} in view sits above this price, half below.</em></div>
      <div class="card hm-hot"><span>Biggest hot spot</span><b>${h0 ? px(h0.price) : "-"}</b>${h0 ? fut(h0.futures) : ""}<em>${h0 ? esc(h0.meaning) + ", " + fmt(h0.share * 100, 0) + "% of the total" : "none"}</em></div>
      <div class="card"><span>Price now</span><b>${px(m.spot)}</b>${fut(d.spot_futures)}<em>${above != null ? `${fmt(above * 100, 0)}% of activity above, ${fmt(below * 100, 0)}% below` : ""}</em></div>
      ${above != null ? `<div class="card"><span>Above vs below price</span><div class="tilt"><i style="width:${Math.round(above * 100)}%"></i></div><em>${above > 0.6 ? "Weighted above price" : below > 0.6 ? "Weighted below price" : "Spread on both sides"}</em></div>` : ""}</div>`;
    $("view").innerHTML = panel(`${esc(d.title)}, ${S.u}`, m, ctl + `<div class="readout">${esc(d.summary)}</div>` + tiles + legend +
      (d.strikes.length ? `<div class="hm-frame"><div id="c1" class="chart" style="height:${Math.min(1300, Math.max(560, d.strikes.length * 17 + 150))}px"></div></div>` : note("Nothing in this window. Widen the strikes or add expirations.", true)) +
      `<h3>Hot spots: where the ${all ? "combined heat" : "activity"} is concentrated</h3>
      <div class="scroll"><table class="hot"><tr><th></th><th>${esc(S.u.replace(/^_/, ""))} price (band)</th><th>${root || "Futures"} price</th><th>${all ? "Heat and what makes it" : "What it is"}</th><th>Share</th><th>From price</th><th>Main expiry</th></tr>${hot || "<tr><td colspan=7>None</td></tr>"}</table></div>
      ${all ? `<h3>Every level from every measure</h3><p class="hint">Each measure's top hot spots and its activity center, highest price first. Rows within 0.35% of price are highlighted.</p>
      <div class="scroll"><table class="hot lvall"><tr><th>Measure</th><th>Level</th><th>${esc(S.u.replace(/^_/, ""))} price</th><th>${root || "Futures"} price</th><th>What it is</th><th>From price</th></tr>${lvRows || "<tr><td colspan=6>None</td></tr>"}</table></div>` : ""}
      ${!j.mapped && root ? note(`Save a basis on the Key levels tab to see ${root} prices here. ${j.mapping_note || ""}`) : ""}
      ${d.modeled || all ? note(all ? "GEX, charm, vanna and dealer delta are modeled estimates from the positioning assumption in Settings, not observed positions." : "Modeled estimate. The dealer side comes from the positioning assumption in Settings, not from observed positions.") : ""}
      <p class="hint">${(d.measure === "oi_change" || all) && j.oi_from ? `Open interest change compared with the open interest stored ${esc(et(j.oi_from))}. ` : ""}Units: ${esc(d.units)}. ${esc(d.hot_rule)} ${!all && d.color_max && d.color_max < d.max ? `Colors stop getting stronger at ${unitTxt(d.color_max)} so smaller cells stay visible.` : ""} Hover a cell for its exact value.</p>`);
    wire();
    if (!d.strikes.length) return;
    const ys = d.strikes.map(k => px(k)), xs = d.expiries.map((e, i) => `${e.slice(5)} · ${fmt(d.dte[i], d.dte[i] < 1 ? 1 : 0)}d`);
    let near = 0; d.strikes.forEach((k, i) => { if (Math.abs(k - m.spot) < Math.abs(d.strikes[near] - m.spot)) near = i; });
    const sg = v => v == null ? null : Math.sign(v) * Math.sqrt(Math.abs(v)), cm = d.color_max || d.max || 1;
    const cs = d.signed ? signedScale : HEAT;
    const fr = all ? [0, 10, 25, 50, 75, 100].map(v => v / 100) : d.signed ? [-1, -.4, -.1, 0, .1, .4, 1] : [0, .05, .2, .45, 1], tv = fr.map(f => f * cm);
    const hov = all ? "heat %{customdata:.0f}" : d.modeled ? "%{customdata:,.3s}" : "%{customdata:,.0f}";
    const GX = all ? [0, 0.69] : [0, 0.79], LX = [0.705, 0.795], BX = [0.81, 1];
    const hotIdx = d.hot_spots.map(h => d.strikes.indexOf(h.price));
    const bandOf = (h, i) => [Math.min(...h.members.map(k => d.strikes.indexOf(k)).filter(x => x >= 0), hotIdx[i]) - 0.5, Math.max(...h.members.map(k => d.strikes.indexOf(k)), hotIdx[i]) + 0.5];
    const shapes = d.hot_spots.flatMap((h, i) => { const [y0, y1] = bandOf(h, i), a = i ? 0.55 : 1; return [
        { type: "rect", xref: "paper", yref: "y", x0: GX[0], x1: GX[1], y0, y1, line: { width: 0 }, fillcolor: `rgba(255,214,120,${i ? 0.035 : 0.06})`, layer: "above" },
        { type: "line", xref: "paper", yref: "y", x0: GX[0], x1: GX[0], y0, y1, line: { color: `rgba(255,198,90,${a})`, width: i ? 3 : 5 } },
        { type: "line", xref: "paper", yref: "y", x0: GX[0], x1: GX[1], y0: hotIdx[i], y1: hotIdx[i], line: { color: `rgba(255,244,184,${i ? 0.25 : 0.45})`, width: 1, dash: "dot" }, layer: "above" }]; })
      .concat([{ type: "line", xref: "paper", yref: "y", x0: 0, x1: 1, y0: near, y1: near, line: { color: "rgba(255,211,77,.18)", width: 7 }, layer: "above" },
        { type: "line", xref: "paper", yref: "y", x0: 0, x1: 1, y0: near, y1: near, line: { color: "#ffd34d", width: 1.5 }, layer: "above" }]);
    if (d.center != null) { const ci = d.strikes.indexOf(d.center); if (ci >= 0) shapes.push({ type: "line", xref: "paper", yref: "y", x0: GX[0], x1: GX[1], y0: ci, y1: ci, line: { color: "rgba(231,236,245,.55)", width: 1, dash: "dash" }, layer: "above" }); }
    const ann = d.hot_spots.map((h, i) => ({ xref: "paper", yref: "y", x: GX[1] - 0.006, y: hotIdx[i], xanchor: "right", showarrow: false, bgcolor: i ? "rgba(12,18,38,.78)" : "rgba(255,198,90,.95)", bordercolor: i ? "rgba(255,198,90,.6)" : "#fff4b8", borderwidth: 1, borderpad: 4,
      text: `<b>${i + 1}</b>  ${px(h.price)}${h.futures != null ? `  ·  ${root} ${fmt(h.futures, 0)}` : ""}${all ? `  ·  heat ${h.heat}` : ""}`, font: { size: 11, color: i ? "#fff4b8" : "#1a1206" } }))
      .concat([{ xref: "paper", yref: "y", x: 0.004, y: near, xanchor: "left", yanchor: "bottom", yshift: 3, showarrow: false, text: `<b>price ${px(m.spot)}</b>${d.spot_futures != null ? `  ${root} ${fmt(d.spot_futures, 0)}` : ""}`, font: { size: 11, color: "#ffd34d" }, bgcolor: "rgba(12,18,38,.8)", borderpad: 3 }]);
    if (d.center != null && d.strikes.indexOf(d.center) >= 0) ann.push({ xref: "paper", yref: "y", x: GX[0] + (GX[1] - GX[0]) * 0.3, y: d.strikes.indexOf(d.center), xanchor: "left", yanchor: "middle", showarrow: false, text: `center ${px(d.center)}`, font: { size: 10, color: "#E7ECF5" }, bgcolor: "rgba(12,18,38,.7)", borderpad: 2 });
    const traces = [{ type: "heatmap", x: xs, y: ys, z: d.z.map(r => r.map(all ? (v => v == null ? null : Math.pow(v, 0.8)) : sg)), customdata: d.z, colorscale: cs, zmid: d.signed ? 0 : undefined, zmin: all ? 0 : d.signed ? -sg(cm) : 0, zmax: all ? Math.pow(100, 0.8) : sg(cm), xgap: 3, ygap: 2, hoverongaps: false,
      hovertemplate: `<b>Strike %{y}</b><br>Expiry %{x}<br>${hov} ${all ? "" : esc(d.units)}<extra></extra>`, xaxis: "x", yaxis: "y",
      colorbar: { orientation: "h", thickness: 8, outlinewidth: 0, x: GX[0], xanchor: "left", y: -0.075, yanchor: "top", len: GX[1] - GX[0], title: { text: d.units, side: "top", font: { size: 11 } }, tickmode: "array", tickvals: all ? fr.map(f => Math.pow(f * 100, 0.8)) : tv.map(sg), ticktext: all ? fr.map(f => fmt(f * 100, 0)) : tv.map(v => d.modeled ? big(v) : fmt(v)) } }];
    if (all) {
      d.measures.forEach(k => traces.push({ type: "bar", orientation: "h", name: d.names[k], legendgroup: k, x: d.parts[k], y: ys, xaxis: "x2", yaxis: "y", marker: { color: d.colors[k], line: { width: 0 } }, opacity: 0.92,
        hovertemplate: `<b>Strike %{y}</b><br>${esc(d.names[k])}: %{x:.1f} of the heat<extra></extra>` }));
      const col = Object.fromEntries(d.measures.map((k, i) => [k, i]));
      ["hot", "center"].forEach(kind => d.measures.forEach(k => { const L = lv.filter(l => l.measure === k && l.kind === kind && d.strikes.indexOf(l.price) >= 0); if (!L.length) return;
        traces.push({ type: "scatter", mode: "markers", legendgroup: k, showlegend: false, name: d.names[k], xaxis: "x3", yaxis: "y", x: L.map(() => col[k]), y: L.map(l => px(l.price)),
          marker: kind === "hot" ? { symbol: "diamond", size: L.map(l => l.rank === 1 ? 13 : l.rank === 2 ? 10 : 8), color: d.colors[k], line: { color: "#0c1226", width: 1.5 } } : { symbol: "line-ew-open", size: 14, color: d.colors[k], line: { color: d.colors[k], width: 3 } },
          customdata: L.map(l => [l.kind === "center" ? "activity center" : "hot spot #" + l.rank, l.meaning, l.futures != null ? `${root} ${fmt(l.futures, 0)}` : ""]),
          hovertemplate: `<b>${esc(d.names[k])} %{customdata[0]}</b><br>Strike %{y}  %{customdata[2]}<br>%{customdata[1]}<extra></extra>` }); }));
    } else {
      const prof = d.profile, vmx = Math.max(...prof.map(Math.abs), 1e-9);
      const pcol = prof.map(v => d.signed ? ramp(v >= 0 ? POS : NEG, 0.35 + 0.65 * Math.sqrt(Math.abs(v) / vmx)) : ramp(HEAT, 0.25 + 0.75 * Math.sqrt(Math.abs(v) / vmx)));
      traces.push({ type: "bar", orientation: "h", x: prof, y: ys, xaxis: "x2", yaxis: "y", marker: { color: pcol, line: { width: 0 } }, hovertemplate: `<b>Strike %{y}</b><br>all expiries: ${d.modeled ? "%{x:,.3s}" : "%{x:,.0f}"}<extra></extra>` });
    }
    const lay = LAY("", { margin: { l: 70, r: 14, t: all ? 34 : 16, b: 120 }, showlegend: all, barmode: "stack", bargap: 0.18, plot_bgcolor: "#0c1226",
      legend: { orientation: "h", x: 0, xanchor: "left", y: 1.0, yanchor: "bottom", font: { size: 10 }, bgcolor: "rgba(0,0,0,0)", itemclick: "toggle", itemdoubleclick: "toggleothers" },
      xaxis: { domain: GX, gridcolor: "rgba(0,0,0,0)", tickangle: -30, side: "bottom", tickfont: { size: 11 } },
      xaxis2: { domain: BX, gridcolor: "#1E2840", zerolinecolor: "#5D6884", title: { text: all ? "What the heat is made of" : "All expiries", font: { size: 11 } }, showticklabels: false },
      yaxis: { type: "category", categoryorder: "array", categoryarray: ys, autorange: "reversed", gridcolor: "rgba(0,0,0,0)", title: "Strike", dtick: Math.max(1, Math.round(ys.length / 32)), tickfont: { size: 11 } },
      shapes, annotations: ann });
    if (all) lay.xaxis3 = { domain: LX, range: [-0.7, d.measures.length - 0.3], showgrid: true, gridcolor: "rgba(255,255,255,.035)", dtick: 1, zeroline: false, showticklabels: false, fixedrange: true, title: { text: "Levels", font: { size: 11 } } };
    plot("c1", traces, lay);
  },
  async flows() {
    const j = await api("/analytics/greeks", base()), d = j.data, m = j.meta, F = j.futures || {}, nqOn = !!F.available, root = F.root || "NQ";
    const K = d.strikes.map(s => nqOn ? s.nq : s.strike), ix = uName(S.u), px = nqOn ? F.spot : m.spot;
    const t = d.totals, dr = d.drift_to_close;
    const sideTxt = { charm: { positive: "dealers sell as time passes", negative: "dealers buy as time passes" }, vanna: { positive: "dealers buy if IV falls", negative: "dealers sell if IV falls" }, dex: { positive: "dealers long delta", negative: "dealers short delta" } };
    const zrows = ["charm", "vanna", "dex"].flatMap(k => j.zones[k].map(z => ({ k, ...z }))).sort((a, b) => b.center - a.center).map(z =>
      `<tr><td><span class="dot" style="background:${{ charm: { positive: "#e76f51", negative: "#2a9d8f" }, vanna: { positive: "#c77dff", negative: "#ffb703" }, dex: { positive: "#4cc9f0", negative: "#f72585" } }[z.k][z.side]}"></span>${{ charm: "Charm", vanna: "Vanna", dex: "Dealer delta" }[z.k]}</td>
      <td class="num">${z.nq_center != null ? `<b>${fmt(z.nq_center, 2)}</b><br><span class="dim">${fmt(z.nq_low, 2)} to ${fmt(z.nq_high, 2)}</span>` : "-"}</td>
      <td class="num">${fmt(z.center, 0)}<br><span class="dim">${fmt(z.low, 0)} to ${fmt(z.high, 0)}</span></td><td>${esc(sideTxt[z.k][z.side])}</td><td class="num">${big(z.magnitude)}</td></tr>`).join("");
    const vSent = t.vanna === 0 ? "" : `If IV falls 1 point, dealers would need to ${t.vanna > 0 ? "BUY" : "SELL"} about $${big(Math.abs(t.vanna))} of ${esc(S.u.replace(/^_/, ""))} to stay hedged (the reverse if IV rises).`;
    $("view").innerHTML = panel(`Charm and vanna, ${S.u}`, m, `<div class="grid">
      <div class="card ${dr > 0 ? "bear" : dr < 0 ? "bull" : ""}">Charm drift to the close<b>${dr === 0 ? "none" : (dr > 0 ? "Sell " : "Buy ") + "$" + big(Math.abs(dr))}</b><span class="dim">${fmt(d.hours_to_close, 1)} hours left</span></div>
      <div class="card">Charm per day (all strikes)<b>${t.charm > 0 ? "Sell " : "Buy "}$${big(Math.abs(t.charm))}</b><span class="dim">if price and IV held for a day</span></div>
      <div class="card ${t.vanna > 0 ? "bull" : "bear"}">Vanna (per 1 IV point)<b>$${big(t.vanna)}</b><span class="dim">${t.vanna > 0 ? "IV down = dealer buying" : "IV down = dealer selling"}</span></div>
      <div class="card">Dealer delta now<b>$${big(t.dex)}</b><span class="dim">${t.dex > 0 ? "dealers net long" : "dealers net short"}</span></div></div>
      <div class="readout">${esc(d.drift_note)} ${vSent}</div>
      <div id="c1" class="chart"></div><div id="c2" class="chart"></div><div id="c3" class="chart"></div>
      ${nqOn ? `<p class="hint">Prices are shown as ${esc(root)} (${esc(F.method)}). Hover any bar for its ${esc(root)} price, the ${esc(ix)} strike and the size.${F.note ? " " + esc(F.note) : ""}</p>` : note(F.note || `Save a ${root} price or basis on the Key levels tab to see ${root} prices.`)}
      <h3>Zones</h3><div class="scroll"><table><tr><th>Kind</th><th>${esc(root)} price (band)</th><th>${esc(ix)} strike (band)</th><th>What it means</th><th>Size</th></tr>${zrows || "<tr><td colspan=5>None</td></tr>"}</table></div>
      ${note(j.note)}<p class="hint">${esc(d.rules.charm)}</p><p class="hint">${esc(d.rules.vanna)}</p><p class="hint">${esc(d.rules.dex)} Contracts used: ${fmt(d.contracts_used)}. These zones are also level types on Key levels and in the TradingView paste text, each with its own settings group.</p>`);
    const spotLine = [{ type: "line", xref: "x", yref: "paper", x0: px, x1: px, y0: 0, y1: 1, line: { color: "#ffd34d", dash: "dot" } }];
    const cd = d.strikes.map(s => [s.strike, s.nq]);
    const hov = nqOn ? `<b>${root} %{customdata[1]:,.2f}</b><br>${ix} strike %{customdata[0]:,.0f}<br>%{y:,.3s}<extra></extra>` : `${ix} strike %{x:,.0f}<br>%{y:,.3s}<extra></extra>`;
    const bars = (div, key, title, pos, neg) => plot(div, [{ type: "bar", x: K, y: d.strikes.map(s => s[key]), customdata: cd, marker: { color: d.strikes.map(s => s[key] >= 0 ? pos : neg) }, hovertemplate: hov }],
      LAY(title, { shapes: spotLine, showlegend: false, hovermode: "closest", annotations: [{ x: px, y: 1, yref: "paper", text: `${nqOn ? root : ix} ${fmt(px, 2)}`, showarrow: false, yanchor: "bottom", font: { color: "#ffd34d", size: 11 } }],
        xaxis: { title: nqOn ? `${root} price` : `${ix} strike`, gridcolor: "#1E2840", tickformat: ",.0f" }, yaxis: { gridcolor: "#1E2840", title: "$ delta" } }), { gate: true });
    bars("c1", "charm", "Charm by strike ($ delta per day; up = dealers sell as time passes)", "#e76f51", "#2a9d8f");
    bars("c2", "vanna", "Vanna by strike ($ delta per 1 IV point; up = dealers buy if IV falls)", "#c77dff", "#ffb703");
    bars("c3", "dex", "Dealer delta by strike ($ of underlying)", "#4cc9f0", "#f72585");
  },
  async iv() {
    const j = await api("/analytics/iv", { underlying: S.u, expiration: exps(), otm_only: S.ivotm, smooth: S.ivsm }), m = j.meta, pc = j.percentile, sp = m.spot;
    $("view").innerHTML = panel(`IV by strike, ${S.u}`, m, `<div class="row">
      <label>X axis<select id="ivx"><option value="strike">Strike</option><option value="moneyness">Moneyness (strike / spot)</option></select></label>
      <label><span><input type="checkbox" id="ivotm" ${S.ivotm ? "checked" : ""}> Out-of-the-money options only</span></label>
      <label><span><input type="checkbox" id="ivsm" ${S.ivsm ? "checked" : ""}> Remove isolated spikes</span></label>
      <span class="dim">Pick expirations in the box at the top, or leave it on All to see the first four.</span></div>
      ${j.smiles.length ? `<div id="c1" class="chart" style="height:440px"></div><div id="c2" class="chart"></div>` : note("Not enough clean quotes to draw a smile. Try unticking the filters, or wait for the market to open.", true)}
      <p class="dim">${cleanNote(j.cleaning)}</p>
      <p class="dim">Percentile: ${pc.available ? fmt(pc.value * 100, 0) + "th percentile of " + pc.observations + " stored observations" : esc(pc.note) + ` (have ${pc.observations} observations over ${pc.days} days)`}. Historical volatility: ${esc(j.historical_volatility.reason)}</p>`);
    $("ivx").value = S.ivx;
    $("ivx").onchange = () => { S.ivx = $("ivx").value; render(); }; $("ivotm").onchange = () => { S.ivotm = $("ivotm").checked; render(); }; $("ivsm").onchange = () => { S.ivsm = $("ivsm").checked; render(); };
    if (!j.smiles.length) return;
    const X = p => S.ivx === "strike" ? p.strike : p.moneyness, n = j.smiles.length;
    const traces = j.smiles.map((r, i) => ({ type: "scatter", mode: "lines+markers", x: r.points.map(X), y: r.points.map(p => p.iv * 100), name: `${r.expiry} (${fmt(r.dte, 1)}d)`,
      line: { color: rgbAt(n > 1 ? i / (n - 1) : 0), width: 2.5 }, marker: { size: 4 }, hovertemplate: `${r.expiry}<br>%{x}<br>IV %{y:.2f}%<extra></extra>` }));
    plot("c1", traces, LAY("Cleaned IV smile, one line per expiry", { hovermode: "closest", xaxis: { title: S.ivx === "strike" ? "Strike" : "Strike / spot", gridcolor: "#1E2840", tickformat: S.ivx === "strike" ? ",d" : ".3f" }, yaxis: { title: "IV %", gridcolor: "#1E2840", ticksuffix: "%" },
      shapes: [{ type: "line", xref: "x", yref: "paper", x0: S.ivx === "strike" ? sp : 1, x1: S.ivx === "strike" ? sp : 1, y0: 0, y1: 1, line: { color: "#fff", dash: "dot", width: 1.5 } }] }));
    plot("c2", [{ type: "scatter", mode: "lines+markers+text", x: j.term_structure.map(t => t.dte), y: j.term_structure.map(t => t.iv * 100), text: j.term_structure.map(t => (t.iv * 100).toFixed(1) + "%"), textposition: "top center",
      fill: "tozeroy", fillcolor: "rgba(27,224,214,.10)", line: { color: "#1be0d6", width: 3 }, marker: { size: 9 }, hovertemplate: "%{x:.1f} days<br>IV %{y:.2f}%<extra></extra>" }],
      LAY("ATM IV by days to expiry", { xaxis: { title: "Days to expiry", gridcolor: "#1E2840", range: j.term_structure.length ? [Math.min(...j.term_structure.map(t => t.dte)) - 1.5, Math.max(...j.term_structure.map(t => t.dte)) + 1.5] : undefined }, yaxis: { title: "IV %", gridcolor: "#1E2840", ticksuffix: "%" }, showlegend: false }));
  },
  async surface() {
    const j = await api("/analytics/surface", { underlying: S.u, otm_only: S.svotm, smooth: true, min_points: 6 }), m = j.meta, d = j.data;
    const ctl = `<div class="row"><label>View<select id="svview"><option value="3d">3D surface</option><option value="heat">Heatmap</option><option value="both">Both</option></select></label>
      <label>Side<select id="svside"><option value="both">Puts and calls</option><option value="put">Put side (below price)</option><option value="call">Call side (above price)</option></select></label>
      <label>X axis<select id="svx"><option value="strike">Strike</option><option value="moneyness">Moneyness (strike / spot)</option></select></label>
      <label><span><input type="checkbox" id="svotm" ${S.svotm ? "checked" : ""}> Out-of-the-money options only</span></label></div>`;
    if (!d.available) { $("view").innerHTML = panel(`Volatility surface, ${S.u}`, m, ctl + note(d.note + " Increase MAX_DTE or STRIKE_WINDOW in .env, or wait until the market is open and quotes fill in.", true) + `<p class="dim">${cleanNote(j.cleaning)}</p>`); }
    else {
      const wantHeat = S.svview !== "3d", want3d = S.svview !== "heat";
      $("view").innerHTML = volSides(j) + panel(`Volatility surface, ${S.u}`, m, ctl + (want3d ? `<div id="c1" class="chart svol" style="height:560px"></div>` : "") + (wantHeat ? `<div id="c2" class="chart svol" style="height:520px"></div>` : "") +
        `<p class="dim"><b>${d.expiries.length} expirations, ${fmt(d.strikes.length, 0)} strikes</b>, ${fmt(d.strikes[0], 0)} to ${fmt(d.strikes[d.strikes.length - 1], 0)}, out to ${fmt(d.dte[d.dte.length - 1], 0)} days. Smoothed, with empty areas filled in from the quotes around them. Tap a point to see if it was quoted or filled in. Your levels do not use the filled parts. Colors run from low IV (purple) to high IV (red). The walls show the IV term structure at five strikes (left) and the skew at five expiries (back). ${cleanNote(j.cleaning)}</p>`);
      volSidesPlot(j);
      const sp = m.spot, RT = d.dte.map(Math.sqrt), sm = smoothSurface(d.strikes, RT, d.z), all = sm.z.flat(), one = S.svside !== "both";
      if (one) {                                                                     // one side only: cut at the price, colors stay those of the whole surface
        const keep = sm.x.map((k, i) => i).filter(i => S.svside === "put" ? sm.x[i] <= sp : sm.x[i] >= sp), cut = a => a.map(q => keep.map(i => q[i]));
        if (keep.length > 1) { sm.x = keep.map(i => sm.x[i]); ["z", "real", "rows", "rowReal"].forEach(k => { sm[k] = cut(sm[k]); }); }
      }
      const X = S.svx === "strike" ? sm.x : sm.x.map(k => k / sp), Y = sm.y, Z = sm.z, pxX = S.svx === "strike" ? sp : 1, lo = Math.min(...all), hi = Math.max(...all), nz = v => (v - lo) / ((hi - lo) || 1);
      const narrow = innerWidth < 700, tag = q => q ? "" : "<br>Filled in, no quote here", srt = all.slice().sort((a, b) => a - b), top = srt[Math.floor(srt.length * 0.98)];      // days on a square-root scale: near expiries keep their room
      const nzc = v => Math.min(1, (v - lo) / ((top - lo) || 1)), days = [1, 7, 30, 90, 180, 365].filter(x => x <= d.dte[d.dte.length - 1] * 1.05);
      if (want3d) {
        const tr = [{ type: "surface", x: X, y: Y, z: Z, customdata: Y.map(t => X.map(() => t * t)), text: sm.real.map(q => q.map(tag)), colorscale: RCS, cmin: lo, cmax: top, lighting: { ambient: .82, diffuse: .45, specular: .06, roughness: .9 }, hovertemplate: "X %{x}<br>%{customdata:.1f} days<br>IV %{z:.2f}%%{text}<extra></extra>", showscale: !narrow, colorbar: { thickness: 14, len: .7, title: { text: "IV %" } } }];
        pickIdx(X.length, 5).forEach(ki => { const y = [], z = []; Y.forEach((t, di) => { y.push(t); z.push(Z[di][ki]); });
          if (z.length > 1) tr.push({ type: "scatter3d", mode: "lines", x: y.map(() => X[0]), y, z, line: { width: 4, color: rgbAt(nzc(z.reduce((a, b) => a + b, 0) / z.length)) }, hoverinfo: "skip", showlegend: false }); });
        pickIdx(Y.length, 5).forEach(di => { const x = [], z = []; X.forEach((k, ki) => { x.push(k); z.push(Z[di][ki]); });
          if (z.length > 1) tr.push({ type: "scatter3d", mode: "lines", x, y: x.map(() => Y[Y.length - 1]), z, line: { width: 4, color: rgbAt(nzc(z.reduce((a, b) => a + b, 0) / z.length)) }, hoverinfo: "skip", showlegend: false }); });
        if (!one && X[0] < pxX && X[X.length - 1] > pxX) {                             // the price as a white line over the surface, and the name of each side
          const at = X.findIndex(x => x >= pxX), lift = (hi - lo) * .02, mid = i => Math.round(i), n = Y.length - 1;
          tr.push({ type: "scatter3d", mode: "lines", x: Y.map(() => pxX), y: Y, z: Y.map((_, i) => Z[i][at] + lift), line: { width: 7, color: "#fff" }, hoverinfo: "skip", showlegend: false });
          const pi = mid(at * .35), ci = mid(at + (X.length - 1 - at) * .6);
          tr.push({ type: "scatter3d", mode: "text", x: [X[pi], pxX, X[ci]], y: [Y[0], Y[0], Y[0]], z: [Z[0][pi] + lift * 9, Z[0][at] + lift * 9, Z[0][ci] + lift * 9], text: ["PUT SIDE", "PRICE", "CALL SIDE"],
            textfont: { size: narrow ? 11 : 15, color: [SIDEC.put, "#fff", SIDEC.call] }, hoverinfo: "skip", showlegend: false });
        }
        const ax = (t, o = {}) => ({ title: { text: t, font: { color: "#ddd", size: narrow ? 10 : 12 } }, tickfont: { size: narrow ? 9 : 11 }, color: "#ddd", gridcolor: "#3a3a3a", backgroundcolor: "#000", showbackground: true, ...o });
        plot("c1", tr, { paper_bgcolor: "#000", font: { color: "#ddd" }, margin: { l: 0, r: 0, t: 0, b: 0 }, scene: { xaxis: ax(S.svx === "strike" ? "Strike" : "Strike / spot"), yaxis: ax("Days", { tickvals: days.map(Math.sqrt), ticktext: days.map(String) }), zaxis: ax("IV %", { nticks: 5 }),
          aspectmode: "manual", aspectratio: narrow ? { x: 1.5, y: 1.5, z: .85 } : { x: 1.7, y: 1.5, z: .8 }, camera: { eye: narrow ? { x: 1.95, y: -2.3, z: 1.35 } : { x: 1.75, y: -2.05, z: 1.05 }, center: { x: 0, y: 0, z: -.12 } } } });
      }
      if (wantHeat) plot("c2", [{ type: "heatmap", x: X, y: d.expiries.map((e, i) => `${narrow ? e.slice(5) : e} (${fmt(d.dte[i], d.dte[i] < 10 ? 1 : 0)}d)`), z: sm.rows, text: sm.rowReal.map(q => q.map(tag)), colorscale: RCS, zmin: lo, zmax: top, zsmooth: "best", hovertemplate: "Strike/ratio %{x}<br>%{y}<br>IV %{z:.2f}%%{text}<extra></extra>", showscale: !narrow, colorbar: { thickness: 14, title: { text: "IV %" } } }],
        LAY("IV heatmap (rows are expirations)", { shapes: [{ type: "line", xref: "x", yref: "paper", x0: S.svx === "strike" ? sp : 1, x1: S.svx === "strike" ? sp : 1, y0: 0, y1: 1, line: { color: "#fff", dash: "dot", width: 1.2 } }],
          annotations: [["put", "PUT SIDE", "right", -10], ["call", "CALL SIDE", "left", 10]].filter(q => S.svside === "both" || S.svside === q[0]).map(q => ({ x: pxX, y: 1, yref: "paper", yanchor: "bottom", xanchor: q[2], xshift: q[3], text: `<b>${q[1]}</b>`, showarrow: false, font: { size: 12, color: SIDEC[q[0]] } })), xaxis: { title: S.svx === "strike" ? "Strike" : "Strike / spot", gridcolor: "#1E2840", tickformat: S.svx === "strike" ? ",d" : ".2f" }, yaxis: { type: "category", autorange: "reversed", gridcolor: "#1E2840", tickfont: { size: narrow ? 9 : 11 } }, margin: { l: narrow ? 84 : 150, r: narrow ? 8 : 20, t: 44, b: 48 } }));
    }
    $("svview").value = S.svview; $("svx").value = S.svx; $("svside").value = S.svside;
    $("svside").onchange = () => { S.svside = $("svside").value; render(); };
    if ($("svexp")) $("svexp").onchange = () => { S.svexp = $("svexp").value; volSidesPlot(j); };
    try { const vc = await api("/analytics/vol-confluence", { underlying: S.u, convention: $("conv").value }); if (S.tab === "surface") $("view").insertAdjacentHTML("afterbegin", volConfluence(vc)); } catch (e) { /* the surface itself still shows */ }
    $("svview").onchange = () => { S.svview = $("svview").value; render(); }; $("svx").onchange = () => { S.svx = $("svx").value; render(); }; $("svotm").onchange = () => { S.svotm = $("svotm").checked; render(); };
  },
  async move() { await R.moveOne(); await movesTop(); },
  async moveOne() {
    const j = await api("/analytics/expected-move", { underlying: S.u, expiration: exps() === "all" ? "" : exps().split(",")[0] }), d = j.data, a = j.actual;
    const actual = a.available ? `<h3>Actual move versus expected</h3><div class="grid">
      <div class="card">Move since ${et(a.reference_time)}<b>${fmt(a.move_points, 2)} pts</b>${fmt(a.move_pct * 100, 2)}% from ${fmt(a.reference_price, 2)} (${a.observations} observations)</div>
      <div class="card">Expected move<b>${fmt(a.expected_move, 2)}</b>from the options</div>
      <div class="card">Used so far<b>${a.fraction_of_expected == null ? "-" : fmt(a.fraction_of_expected * 100, 0) + "%"}</b>of the expected move</div>
      ${a.futures ? `<div class="card">${esc(a.futures.root)} (typed-in prices)<b>${fmt(a.futures.move_points, 1)} pts</b>${fmt(a.futures.first, 2)} to ${fmt(a.futures.last, 2)}</div>` : ""}</div>
      <div style="background:#0b0d10;border:1px solid var(--line);border-radius:6px;height:12px;margin:10px 0"><div style="width:${Math.min(100, (a.fraction_of_expected || 0) * 100)}%;height:100%;background:var(--acc);border-radius:6px"></div></div>${note(a.note)}`
      : `<h3>Actual move versus expected</h3>${note(a.note)}`;
    $("view").innerHTML = panel(`Expected move, ${S.u}`, j.meta, !d.available ? note(d.note, true) : `<div class="grid">
      <div class="card">Reference price<b>${fmt(d.reference_price, 2)}</b></div><div class="card">Expiry<b>${d.expiry}</b>${fmt(d.horizon_days, 2)} days</div>
      ${d.straddle ? `<div class="card">ATM straddle (strike ${fmt(d.straddle.strike, 2)})<b>+/- ${fmt(d.straddle.price, 2)}</b>${fmt(d.straddle.lower, 2)} to ${fmt(d.straddle.upper, 2)}</div>` : ""}
      ${d.iv_1sd ? `<div class="card">One std. dev. from ATM IV ${fmt(d.iv_1sd.atm_iv * 100, 1)}%<b>+/- ${fmt(d.iv_1sd.move, 2)}</b>${fmt(d.iv_1sd.lower, 2)} to ${fmt(d.iv_1sd.upper, 2)}</div>` : ""}</div>
      ${j.garch ? `<h3>GARCH levels for today (fixed)</h3><div class="scroll"><table><tr><th>Level</th><th>${esc(S.u.replace(/^_/, ""))}</th>${j.garch.root ? `<th>${esc(j.garch.root)}</th>` : ""}</tr>${j.garch.levels.map(x => `<tr><td><b>${x.k > 0 ? "+" : "-"}${Math.abs(x.k)} SD</b></td><td class="num">${fmt(x.price, 2)}</td>${j.garch.root ? `<td class="num"><b>${fmt(x.futures, 2)}</b></td>` : ""}</tr>`).join("")}</table></div><p class="hint">${esc(j.garch.note)}</p>` : ""}
      ${note(d.note + " " + j.note)}<p class="dim">Straddle = call mid + put mid at the strike nearest spot. One std. dev. = spot x ATM IV x sqrt(time to expiry). Values are in ${esc(S.u)} units.</p>${actual}`);
  },
  async delta() {
    const j = await api("/analytics/delta-exposure", base()), d = j.data, pr = d.profile;
    $("view").innerHTML = panel(`Modeled delta exposure, ${S.u}`, j.meta, `<div id="c1" class="chart"></div>${note(d.note)}
      <p class="dim">Formula: ${esc(d.formula)}. Units: ${esc(d.units)}. Total: ${big(d.total)}. Contracts: ${d.contracts_used.provider} provider delta, ${d.contracts_used.model} modeled.</p>
      ${pr.available ? `<div id="c2" class="chart"></div><p class="dim">Profile: ${esc(pr.method)}. ${pr.contracts_used} contracts. Same sign scenario as above (${esc(pr.convention)}).</p>` : note(pr.note)}`);
    plot("c1", [{ type: "bar", x: d.strikes.map(s => s.strike), y: d.strikes.map(s => s.delta_exposure), marker: { color: d.strikes.map(s => s.delta_exposure >= 0 ? "#2f8bf5" : "#ff7a2e") } }],
      LAY("Delta exposure by strike", { shapes: [{ type: "line", xref: "x", yref: "paper", x0: j.meta.spot, x1: j.meta.spot, y0: 0, y1: 1, line: { color: "#fff", dash: "dot" } }] }));
    if (pr.available) plot("c2", [{ type: "scatter", mode: "lines", x: pr.grid.map(g => g.price), y: pr.grid.map(g => g.total_delta), line: { color: "#2f8bf5", width: 2.5 }, name: "Total modeled delta" }],
      LAY("Total modeled delta if price were here", { shapes: [{ type: "line", xref: "x", yref: "paper", x0: j.meta.spot, x1: j.meta.spot, y0: 0, y1: 1, line: { color: "#fff", dash: "dot" } }], xaxis: { title: "Hypothetical price", gridcolor: "#1E2840" } }));
  },
  async bias() {
    const j = await api("/analytics/bias", { underlying: S.u, convention: $("conv").value }), d = j.data, m = j.meta, L = d.levels, em = L.expected_move;
    const col = d.verdict.startsWith("Leans bull") ? "#3fb96a" : d.verdict.startsWith("Leans bear") ? "#e5534b" : "#8a8f98", cf = d.confidence;
    const rows = d.signals.map(x => `<tr><td>${esc(x.name)}</td><td>${esc(x.reading)}</td><td style="color:${x.scored ? leanCol(x.lean) : "#8a8f98"};font-weight:600">${x.scored ? leanTxt(x.lean) : "Info only"}</td><td class="dim">${esc(x.why)}</td></tr>`).join("");
    $("view").innerHTML = panel(`Daily bias, ${S.u}`, m, `
      <div class="msg" style="border-color:${col};background:#0f1318"><b style="font-size:22px;color:${col}">${esc(d.verdict)}</b>
        <span class="dim"> score ${d.score > 0 ? "+" : ""}${d.score} from ${d.scored_signals} scored signals. Confidence in the read: <b>${esc(cf.label)}</b> (${cf.points} of ${cf.of}${cf.reasons.length ? "; " + esc(cf.reasons.join(", ")) : ""}).</span>
        <br>${esc(d.day_type.label)}. <span class="dim">${esc(d.day_type.why)}</span></div>
      <div class="grid"><div class="card">Price<b>${fmt(L.spot, 2)}</b></div><div class="card">Gamma flip<b>${L.flip == null ? "none" : fmt(L.flip, 2)}</b></div>
        <div class="card">Call wall<b>${L.call_wall == null ? "none" : fmt(L.call_wall, 2)}</b>by ${esc(L.walls_basis)}</div><div class="card">Put wall<b>${L.put_wall == null ? "none" : fmt(L.put_wall, 2)}</b>by ${esc(L.walls_basis)}</div>
        <div class="card">Expected move range<b>${em ? fmt(em.low, 0) + " to " + fmt(em.high, 0) : "n/a"}</b>${em ? esc(em.method) : ""}</div></div>
      <h3>Signals</h3><div class="scroll"><table><tr><th>Signal</th><th>Reading</th><th>Lean</th><th>How to read it</th></tr>${rows}</table></div>
      <h3>What would change the view</h3><ul>${d.what_would_change.map(x => `<li>${esc(x)}</li>`).join("") || "<li class='dim'>Not enough levels yet.</li>"}</ul>
      <h3>Read this with care</h3><ul class="dim">${d.cautions.map(x => `<li>${esc(x)}</li>`).join("")}</ul>`);
  },
  async regime() {
    const j = await api("/analytics/regime", { underlying: S.u, convention: $("conv").value }), d = j.data, m = j.meta, c = regCol(d.label), off = j.futures_offset, root = j.futures_root;
    const lean = x => !x.available ? ["Not available", "#8a8f98"] : !x.scored ? ["Info", "#8a8f98"] : x.lean >= 2 ? ["Calm", "#3fb96a"] : x.lean === 1 ? ["Leans calm", "#3fb96a"] : x.lean === 0 ? ["Neutral", "#8a8f98"] : x.lean === -1 ? ["Leans unstable", "#e5534b"] : ["Unstable", "#e5534b"];
    const rows = d.dimensions.map(x => { const [t, k] = lean(x); return `<tr><td><b>${esc(x.name)}</b></td><td>${esc(x.reading)}</td><td style="color:${k};font-weight:600;white-space:nowrap">${t}</td><td class="dim">${esc(x.why)}</td></tr>`; }).join("");
    const g = d.gamma;
    $("view").innerHTML = panel(`Market regime, ${S.u}`, m, `
      <div class="msg" style="border-color:${c};background:#0f1318"><b style="font-size:1.7em;color:${c}">${esc(d.label)}</b>
        <span class="dim"> confidence ${esc(d.confidence)}; score ${d.total > 0 ? "+" : ""}${d.total} from ${d.dimensions_available} measures</span><p style="margin:6px 0 0">${esc(d.meaning)}</p></div>
      ${d.event_today_high ? note("A high-importance event is scheduled today. It can break any regime.") : ""}
      ${g ? `<div class="grid"><div class="card">Gamma flip<b>${fmt(g.flip, 0)}</b>${off != null ? `${esc(root)} about ${fmt(g.flip + off, 0)}` : ""}</div>
        <div class="card">Price vs flip<b>${g.distance_points > 0 ? "+" : ""}${fmt(g.distance_points, 0)} pts</b>${fmt(g.distance_pct, 2)}%${g.in_expected_moves != null ? `, ${fmt(g.in_expected_moves, 1)} expected moves` : ""}</div>
        <div class="card">3-week IV<b>${d.iv.mid != null ? fmt(d.iv.mid * 100, 1) + "%" : "-"}</b>nearest expiry past today: ${d.iv.front != null ? fmt(d.iv.front * 100, 1) + "%" : "-"}</div></div>` : ""}
      <h3>The measures</h3><div class="scroll"><table><tr><th>Measure</th><th>Reading</th><th>Lean</th><th>Why it counts</th></tr>${rows}</table></div>
      <h3>Where price sits</h3>${d.notes.map(n => `<p>${esc(n)}</p>`).join("")}
      <h3>What would change it</h3><ul>${d.what_would_change.map(n => `<li>${esc(n)}</li>`).join("")}</ul>
      <details class="adv" data-k="rg-rule"><summary>How the label is decided</summary><div class="body"><pre style="white-space:pre-wrap;font:inherit" class="dim">${esc(d.rule)}</pre></div></details>
      <p class="hint">${esc(d.caution)} History stored: ${d.history_sessions.iv_mid} sessions of 3-week volatility, ${d.history_sessions.skew_25d} of skew.</p>`);
  },
  async overview() {
    const j = await api("/analytics/bias-overview", { convention: $("conv").value });
    const colOf = l => l === 1 ? "#3fb96a" : l === -1 ? "#e5534b" : "#8a8f98";
    const rng = (z, off) => z ? `${fmt(z.low, 0)} to ${fmt(z.high, 0)}${off != null ? ` <span class="dim">(${fmt(z.low + off, 0)} to ${fmt(z.high + off, 0)})</span>` : ""}` : '<span class="dim">none found</span>';
    const cards = j.rows.map(r => {
      const head = `<b style="font-size:17px">${esc(r.underlying)}${r.futures_root ? ` <span class="dim" style="font-weight:400">tracks ${esc(r.futures_root)}</span>` : ""}</b>`;
      if (!r.available) return `<div class="card">${head}<span class="dim">${esc(r.reason || "No data yet.")}</span></div>`;
      const off = r.futures_offset, c = colOf(r.lean), em = r.expected_move, z = r.zones;
      return `<div class="card" style="border-left:4px solid ${c}">${head}
        <span style="color:${c};font-size:18px;font-weight:700">${esc(r.verdict)}</span> <span class="dim">score ${r.score > 0 ? "+" : ""}${r.score}, confidence ${esc(r.confidence)}</span>
        <div style="margin:8px 0;line-height:1.7">
          <span class="dim">Regime</span> <b style="display:inline;font-size:14px;color:${regCol(r.regime.label)}">${esc(r.regime.label)}</b> <span class="dim">(${esc(r.regime.confidence)} confidence)</span><br>
          Price <b style="display:inline;font-size:14px">${fmt(r.spot, 2)}</b>${off != null ? ` <span class="dim">(${esc(r.futures_root)} about ${fmt(r.spot + off, 1)})</span>` : ""}<br>
          ${esc(r.day_type)}${r.flip != null ? ` <span class="dim">(gamma flip ${fmt(r.flip, 0)}, price ${r.above_flip ? "above" : "below"})</span>` : ""}<br>
          <span style="color:#3fb96a">Call wall zone</span> ${rng(z.call, off)}<br><span style="color:#e5534b">Put wall zone</span> ${rng(z.put, off)}<br>
          <span style="color:#2f8bf5">Positive GEX zone</span> ${rng(z.positive, off)}<br><span style="color:#a371f7">Negative GEX zone</span> ${rng(z.negative, off)}<br>
          <span style="color:#ff9f43">Call OI zone</span> ${rng(z.oi_call, off)}<br><span style="color:#d9480f">Put OI zone</span> ${rng(z.oi_put, off)}<br>
          <span style="color:#2ec4b6">Call volume zone</span> ${rng(z.volume_call, off)}<br><span style="color:#f06292">Put volume zone</span> ${rng(z.volume_put, off)}<br>
          ${em ? `Expected move ${fmt(em.low, 0)} to ${fmt(em.high, 0)}<br>` : ""}
          <span class="badge ${esc(r.data_status)}">${esc(stTxt(r.data_status, r.source_timestamp))}</span></div>
        <button data-open="${esc(r.underlying)}">Open full daily bias</button></div>`;
    }).join("");
    $("view").innerHTML = `<div class="panel"><h2>Market overview: daily bias for every symbol</h2>
      <div class="msg"><b>${esc(j.summary)}</b>${j.cross ? " " + esc(j.cross) : ""}</div>
      ${j.groups.length ? `<ul>${j.groups.map(g => `<li style="color:${g.state === "disagree" ? "#e6b422" : "inherit"}">${esc(g.text)}</li>`).join("")}</ul>` : ""}
      <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(300px,1fr))">${cards}</div>
      ${note(j.note)}<p class="dim">Numbers in brackets are ${"futures"} estimates from the basis you saved on the Levels tab (index symbols only). The market overview follows the Dealer sign scenario box at the top.</p></div>`;
    document.querySelectorAll("[data-open]").forEach(b => b.onclick = async () => {
      S.u = b.dataset.open; $("u").value = S.u; await loadExps(); S.tab = "bias";
      $("tabs").querySelectorAll("[data-t]").forEach(x => x.classList.toggle("on", x.dataset.t === "bias")); render();
    });
  },
  async sheet() {
    // locked like the Day sheet: the first complete one between 8:35 and 9:30 AM stays until the close
    const clock = etx(new Date()), hm = clock.slice(11, 16), lockKey = [clock.slice(0, 10), S.src, S.u, $("conv").value, $("method").value, S.lvtop, S.lvexp, S.lvmid, S.lvmov, JSON.stringify(selParams())].join("|");
    let kept = null; try { kept = JSON.parse(localStorage.getItem("nqes.presheet") || "null"); } catch (e) { /* storage is off */ }
    if (kept && kept.key === lockKey && hm < "16:00") { $("view").innerHTML = kept.html; $("prn").onclick = () => window.print(); return; }
    const [lv, b, vol] = await Promise.all([api("/analytics/levels", { underlying: S.u, convention: $("conv").value, method: $("method").value, top: S.lvtop, by_expiry: S.lvexp, mid: S.lvmid, moves: S.lvmov, ...selParams() }),
      api("/analytics/bias", { underlying: S.u, convention: $("conv").value }), api("/analytics/volume", { underlying: S.u })]);
    const rgj = await api("/analytics/regime", { underlying: S.u, convention: $("conv").value }).catch(() => null);
    const evs = (await api("/events", { days: 3 })).events, m = lv.meta, d = b.data, root = lv.mapping.futures_root, mapped = (lv.selection.mode !== "all" ? lv.zones : lv.levels).some(x => x.mapped && x.mapped.mapped != null);
    const col = d.verdict.startsWith("Leans bull") ? "#3fb96a" : d.verdict.startsWith("Leans bear") ? "#e5534b" : "#8a8f98";
    const rows = (lv.selection.mode !== "all" ? lv.zones : lv.levels).slice().sort((a, c) => c.value - a.value).map(x => {
      const nq = x.mapped && x.mapped.mapped != null ? x.mapped.mapped : null, dist = x.value - m.spot;
      return `<tr><td>${esc(x.label)}</td><td class="num">${fmt(x.value, 2)}</td><td class="num">${nq == null ? "-" : `<b>${fmt(nq, 1)}</b>`}</td><td class="num" style="color:${dist > 0 ? "#3fb96a" : "#e5534b"}">${dist > 0 ? "+" : ""}${fmt(dist, 1)}</td><td>${x.zone ? "zone of " + x.inputs.members.length : esc(x.category.replace(/_/g, " "))}</td><td class="rel-${x.reliability}">${x.reliability}</td></tr>`;
    }).join("");
    const unusual = (vol.unusual_volume && vol.unusual_volume.flagged) || [];
    $("view").innerHTML = `<div class="panel sheet"><div class="noprint" style="float:right"><button class="go" id="prn">Print / save as PDF</button></div>
      <h1>Pre-market sheet: ${esc(S.u)}${root ? " to " + esc(root) : ""}</h1>
      <div class="metabar"><span>Source: <b>${esc(m.provider)}</b></span><span>Data time: <span class="badge ${esc(m.data_status)}">${esc(stTxt(m.data_status, m.source_timestamp))}</span></span><span>Printed ${new Date().toLocaleString("en-US", { timeZone: "America/New_York" })} ET</span></div>
      <div class="msg" style="border-color:${col}"><span class="big" style="color:${col}">${esc(d.verdict)}</span> (confidence ${esc(d.confidence.label)}). ${esc(d.day_type.label)}. <span class="dim">${esc(d.day_type.why)}</span></div>
      ${rgj ? `<p><b>Regime:</b> <b style="color:${regCol(rgj.data.label)}">${esc(rgj.data.label)}</b> (confidence ${esc(rgj.data.confidence)}). <span class="dim">${esc(rgj.data.meaning)}</span></p>` : ""}
      <p><b>Scheduled events (next 3 days):</b> ${evs.length ? evs.map(e => `${e.days_away === 0 ? "today" : e.days_away === 1 ? "tomorrow" : "in " + e.days_away + " days"}${e.time ? " " + e.time + " ET" : ""} ${esc(e.name)} (${esc(e.importance)})`).join("; ") : "none listed"}</p>
      <h3>Levels, highest first (${mapped ? esc(root) + " estimates" : esc(S.u) + " units; type a basis on the Levels tab for " + esc(root || "futures")})</h3>
      <table><tr><th>Level</th><th>${esc(S.u)}</th><th>${esc(root || "Futures")} estimate</th><th>vs price (${fmt(m.spot, 2)})</th><th>Type</th><th>Reliability</th></tr>${rows || "<tr><td colspan=6>No levels</td></tr>"}</table>
      ${d.levels.expected_move ? `<p><b>Expected move:</b> ${fmt(d.levels.expected_move.low, 0)} to ${fmt(d.levels.expected_move.high, 0)} (${esc(S.u)} units, ${esc(d.levels.expected_move.method)}). It is a statistical estimate, not a limit.</p>` : ""}
      <p><b>Unusual volume strikes:</b> ${unusual.length ? unusual.slice(0, 6).map(f => fmt(f.strike, 0) + " (" + fmt(f.volume) + ")").join(", ") : "none flagged"}</p>
      <h3>Signals</h3><table><tr><th>Signal</th><th>Reading</th><th>Lean</th></tr>${d.signals.map(x => `<tr><td>${esc(x.name)}</td><td>${esc(x.reading)}</td><td style="color:${x.scored ? leanCol(x.lean) : "#8a8f98"}">${x.scored ? leanTxt(x.lean) : "Info"}</td></tr>`).join("")}</table>
      <h3>If price...</h3><ul>${d.what_would_change.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
      <p class="dim">${esc(d.cautions.join(" "))} ${esc(lv.note)}</p></div>`;
    if (hm >= "08:35" && hm < "09:30" && mapped && rgj && m.retrieved_at && etx(m.retrieved_at) >= clock.slice(0, 10) + " 08:30") {
      $("view").querySelector(".metabar").insertAdjacentHTML("beforeend", `<span><b>Locked ${stamp(new Date())}</b></span>`);
      try { localStorage.setItem("nqes.presheet", JSON.stringify({ key: lockKey, html: $("view").innerHTML })); } catch (e) { /* storage is off or full: it stays live */ }
    }
    $("prn").onclick = () => window.print();
  },
  async react() {
    const j = await api("/analytics/reactions", { underlying: S.u }), pc = v => v == null ? "-" : fmt(v * 100, 0) + "%";
    const recent = j.sessions.flatMap(s => s.touches.map(t => Object.assign({ date: s.date }, t))).sort((a, c) => (c.time || "").localeCompare(a.time || "")).slice(0, 30);
    $("view").innerHTML = `<div class="panel"><h2>Level reactions, ${esc(S.u)}</h2>
      ${j.total_touches ? "" : note("No level touches recorded yet. The app keeps the first set of levels each session and compares them with the prices it observes, so this fills in over days of running.")}
      <h3>Stacked levels (${j.total_events || 0} touch events, each counted once)</h3>
      <table><tr><th>Kinds stacked at the price</th><th>Events</th><th>Held after 15 min</th><th>Held after 30 min</th><th>Pinned (15 / 30)</th></tr>
      ${(j.stacks || []).map(r => `<tr><td>${esc(r.stack)}</td><td class="num">${r.events}</td><td class="num">${pc(r.held_pct_15)} of ${r.measured_15}</td><td class="num">${pc(r.held_pct_30)} of ${r.measured_30}</td><td class="num">${r.pinned_15} / ${r.pinned_30}</td></tr>`).join("")}</table>
      <h3>Summary by level type (${j.sessions.length} session${j.sessions.length === 1 ? "" : "s"} stored, ${j.total_touches} touches)</h3>
      <table><tr><th>Level type</th><th>Touches</th><th>Held after 15 min</th><th>Held after 30 min</th><th>Pinned (15 / 30)</th><th>Enough data?</th></tr>
      ${j.summary.map(r => `<tr><td>${esc(r.category.replace(/_/g, " "))}</td><td class="num">${r.touches}</td><td class="num">${pc(r.held_pct_15)} of ${r.measured_15}</td><td class="num">${pc(r.held_pct_30)} of ${r.measured_30}</td><td class="num">${r.pinned_15 ?? 0} / ${r.pinned_30 ?? 0}</td><td>${r.enough_data ? "10+ touches" : '<span class="dim">too few to conclude</span>'}</td></tr>`).join("") || "<tr><td colspan=6 class='dim'>Nothing yet</td></tr>"}</table>
      <h3>Recent touches</h3><div class="scroll"><table><tr><th>Date</th><th>Time (ET)</th><th>Level</th><th>Price</th><th>Approach</th><th>After 15 min</th><th>After 30 min</th></tr>
      ${recent.map(t => `<tr><td>${t.date}</td><td>${et(t.time).replace(/^[A-Za-z]+ \d+, /, "")}</td><td>${esc(t.label)}</td><td class="num">${fmt(t.level, 2)}</td><td>${t.approach}</td>
        <td>${t.outcome_15 || (t.held_15 == null ? "-" : t.held_15 ? "held" : "broke")} <span class="dim">${t.move_15 == null ? "" : (t.move_15 > 0 ? "+" : "") + fmt(t.move_15, 1)}</span></td><td>${t.outcome_30 || (t.held_30 == null ? "-" : t.held_30 ? "held" : "broke")} <span class="dim">${t.move_30 == null ? "" : (t.move_30 > 0 ? "+" : "") + fmt(t.move_30, 1)}</span></td></tr>`).join("") || "<tr><td colspan=7 class='dim'>None</td></tr>"}</table></div>
      <p class="dim">${esc(j.method)} Tolerance: ${j.tolerance_pct}% of the level.</p>${note(j.note)}</div>`;
  },
  async events() {
    const j = await api("/events", { days: 400 }), today = etStamp(new Date().toISOString()).slice(0, 10);
    $("view").innerHTML = `<div class="panel"><h2>Scheduled events</h2>${note("Big releases and expirations can move price far more than the options implied. You maintain this list. The starter entries came from published Fed and BLS calendars and expiration rules; check them against the official sites before relying on them.")}
      <div class="row"><label>Date<input id="ev_d" type="date" value="${today}"></label><label>Time (ET, optional)<input id="ev_t" size="6" placeholder="08:30"></label>
        <label>Name<input id="ev_n" size="26" placeholder="e.g. FOMC rate decision"></label><label>Importance<select id="ev_i"><option>high</option><option>medium</option><option>low</option></select></label>
        <button class="go" id="ev_add">Add event</button></div>
      <table><tr><th>Date</th><th>Time (ET)</th><th>Event</th><th>Importance</th><th>When</th><th></th></tr>
      ${j.events.map(e => `<tr><td>${e.date}</td><td>${esc(e.time || "all day")}</td><td>${esc(e.name)}${e.note ? ` <span class="dim">${esc(e.note)}</span>` : ""}</td><td><span class="badge ${e.importance === "high" ? "stale" : e.importance === "medium" ? "premarket" : ""}">${e.importance}</span></td>
        <td>${e.days_away === 0 ? "<b>today</b>" : e.days_away === 1 ? "tomorrow" : "in " + e.days_away + " days"}</td><td><button data-evdel="${e.id}">Remove</button></td></tr>`).join("") || "<tr><td colspan=6 class='dim'>No upcoming events. Add some above.</td></tr>"}</table></div>`;
    $("ev_add").onclick = async () => {
      const r = await fetch("/api/events", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ date: $("ev_d").value, time: $("ev_t").value.trim(), name: $("ev_n").value, importance: $("ev_i").value }) });
      if (!r.ok) { const d = (await r.json()).detail; return alert("Could not add: " + (typeof d === "string" ? d : "check the fields")); } render();
    };
    document.querySelectorAll("[data-evdel]").forEach(b => b.onclick = async () => { await fetch("/api/events/" + b.dataset.evdel, { method: "DELETE" }); render(); });
  },
  async flow() { const j = await api("/options/flow"); $("view").innerHTML = `<div class="panel"><h2>Options flow</h2>${note(j.reason, true)}</div>`; },
  async history() {
    const j = await api("/history/day", { underlying: S.u, date: S.hday || "", metric: S.hmet || "total_net_gex" });
    if (!j.available) { $("view").innerHTML = `<div class="panel"><h2>History, ${esc(S.u)}</h2>${note(j.reason)}</div>`; return; }
    const sm = j.summary, root = j.futures_root || "futures", k = j.futures_ratio, nq = v => v == null || !k ? null : v * k, ix = S.u.replace(/^_/, "");
    const P = v => v == null ? "-" : (k ? fmt(v * k, 2) : fmt(v, 2)), unit = k ? root : ix;
    const tme = iso => new Date(iso).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit", hour12: true });
    const mo = j.metric.options.find(o => o.name === j.metric.name) || j.metric.options[0];
    const res = r => r === "held" ? '<span style="background:#0f6e56;color:#9FE1CB;padding:2px 8px;border-radius:4px;font-weight:700">HELD</span>'
      : r === "broke" ? '<span style="background:#a32d2d;color:#F7C1C1;padding:2px 8px;border-radius:4px;font-weight:700">BROKE</span>' : '<span class="dim">not measured</span>';
    const tc = j.touch_counts;
    const touchRows = j.touches.map(t => `<tr><td>${tme(t.time)}</td><td class="num"><b>${P(t.level)}</b>${k ? `<br><span class="dim">${esc(ix)} ${fmt(t.level, 0)}</span>` : ""}</td><td>${esc(t.label)}</td>
      <td>Price ${esc(t.approach)}</td><td>${res(t.result)}</td><td class="num">${t.bounce != null ? fmt(t.bounce * (k || 1), 0) + " pts" : "-"}</td><td class="num">${t.through != null ? fmt(t.through * (k || 1), 0) + " pts" : "-"}</td></tr>`).join("");
    const regTxt = sm.regime_label ? `${esc(sm.regime_label)}${sm.regime_matched === true ? ' <span class="badge ok">matched the day</span>' : sm.regime_matched === false ? ' <span class="badge stale">missed</span>' : ' <span class="dim">(no size call to grade)</span>'}` : "not stored that morning";
    $("view").innerHTML = `<div class="panel"><h2>History, ${esc(ix)}: ${esc(j.day)}</h2>
      <p class="lede">Look back at one day: how it went against what options expected, what price did at each level, and how the main numbers moved.</p>
      <div class="toolbar"><label>Day<select id="hday">${j.days.map(d => `<option value="${d}" ${d === j.day ? "selected" : ""}>${d}</option>`).join("")}</select></label>
        <span class="dim">Prices in ${esc(unit)}${k ? ` (converted with today's ${esc(root)} conversion, so older days are approximate)` : ""}.</span></div>
      <h3>1. How the day went</h3>
      ${sm.open == null ? note("No regular-session prices were stored that day.") : `
      <div class="grid">${["open", "high", "low", "close"].map(x => `<div class="card">${x[0].toUpperCase() + x.slice(1)}<b>${P(sm[x])}</b>${k ? `${esc(ix)} ${fmt(sm[x], 2)}` : ""}</div>`).join("")}
        <div class="card">Range<b>${fmt(sm.range * (k || 1), 0)} pts</b>${sm.change >= 0 ? "closed up " : "closed down "}${fmt(Math.abs(sm.change) * (k || 1), 0)} pts from the open</div>
        <div class="card">Expected move at the open<b>${sm.expected_move ? fmt(sm.expected_move * (k || 1), 0) + " pts" : "-"}</b>what options priced for the day</div></div>
      <div class="msg"><b>${esc(sm.verdict)}</b><p style="margin:6px 0 0">Regime call that morning: ${regTxt}.</p>${sm.open_late_minutes ? `<p class="dim" style="margin:4px 0 0">The app started ${fmt(sm.open_late_minutes, 0)} minutes after 9:30 that day, so the open shown is the first price it saw.</p>` : ""}</div>`}
      <h3>2. Price and the key levels through the day</h3>
      <div id="hc1" class="chart" style="height:440px"></div>
      <p class="hint">White = price. Gold = gamma flip (above it calmer, below it rougher). Green = call wall (often a ceiling). Red = put wall (often a floor). Blue dotted = the expected-move edges. Each line moves when the options data changed during the day.</p>
      <h3>3. What price did at each level</h3>
      <p>${tc.levels ? `Price reached <b>${tc.touched_levels}</b> of the <b>${tc.levels}</b> levels saved that morning. Of the ${j.touches.length} times it got to one, the level <b style="color:#3fb96a">held ${tc.held} times</b> and <b style="color:#e5534b">broke ${tc.broke} times</b>.` : "No levels were saved that morning (the app saves the first set of each session)."}</p>
      ${j.touches.length ? `<div class="scroll"><table><tr><th>Time (ET)</th><th>Level price</th><th>Level</th><th>How price got there</th><th>30 min later</th><th>Best bounce</th><th>Pushed through by</th></tr>${touchRows}</table></div>
        <p class="hint">HELD = 30 minutes after the touch price was still on the side it came from. Best bounce = how far price moved away from the level on that side. Pushed through by = how far it went past the level.</p>` : ""}
      ${j.untouched.length ? `<details class="adv" data-k="hist-untouched"><summary>${j.untouched.length} levels price never reached that day</summary><div class="body">${j.untouched.map(u => `${P(u.level)} ${esc(u.label)}`).join("<br>")}</div></details>` : ""}
      <h3>4. How the numbers changed</h3>
      <div class="toolbar"><label>Show<select id="hmet">${j.metric.options.map(o => `<option value="${o.name}" ${o.name === j.metric.name ? "selected" : ""}>${esc(o.label)}</option>`).join("")}</select></label></div>
      <p><b>${esc(mo.label)}:</b> ${esc(mo.meaning)}</p>
      <div class="grid wide"><div id="hc2" class="chart"></div><div id="hc3" class="chart"></div></div>
      <p class="hint">${esc(j.note)}</p></div>`;
    $("hday").onchange = () => { S.hday = $("hday").value; saveUI(); render(); };
    $("hmet").onchange = () => { S.hmet = $("hmet").value; saveUI(); render(); };
    const tl = j.price.map(p => etx(p.t)), conv = v => k ? v * k : v;
    const L = [["gamma_flip", "Gamma flip", "#e6b422", "solid"], ["call_wall", "Call wall", "#3fb96a", "solid"], ["put_wall", "Put wall", "#e5534b", "solid"], ["em_high", "Expected move high", "#7db7ff", "dot"], ["em_low", "Expected move low", "#7db7ff", "dot"]];
    plot("hc1", [{ type: "scatter", mode: "lines", x: tl, y: j.price.map(p => conv(p.price)), name: "Price", line: { color: "#fff", width: 2 }, hovertemplate: `Price %{y:,.2f}<extra></extra>` }]
      .concat(L.filter(([n]) => j.lines[n].length).map(([n, label, c, d]) => ({ type: "scatter", mode: "lines", x: j.lines[n].map(p => etx(p.t)), y: j.lines[n].map(p => conv(p.value)), name: label, line: { color: c, width: 1.6, dash: d, shape: "hv" }, hovertemplate: `${label} %{y:,.2f}<extra></extra>` }))),
      LAY(`${j.day} in ${unit}`, { legend: { orientation: "h", y: -0.18 }, hovermode: "x unified", xaxis: { gridcolor: "#1E2840", tickformat: "%-I:%M %p" }, yaxis: { gridcolor: "#1E2840", tickformat: ",.0f" } }));
    const isPrice = ["gamma_flip", "expected_move_straddle"].includes(j.metric.name), mv = v => isPrice && j.metric.name === "gamma_flip" ? conv(v) : v;
    const fmtY = j.metric.name === "total_net_gex" ? ".3s" : j.metric.name === "atm_iv_front" ? ".1%" : ",.2f";
    plot("hc2", [{ type: "bar", x: j.metric.daily.map(d => d.day), y: j.metric.daily.map(d => mv(d.value)), marker: { color: j.metric.daily.map(d => d.day === j.day ? "#e6b422" : "#2f8bf5") }, hovertemplate: `%{x}<br>%{y:${fmtY}}<extra></extra>` }],
      LAY("End of each day", { showlegend: false, xaxis: { type: "category", gridcolor: "#1E2840" }, yaxis: { gridcolor: "#1E2840", tickformat: fmtY } }));
    plot("hc3", [{ type: "scatter", mode: "lines", x: j.metric.intraday.map(p => etx(p.t)), y: j.metric.intraday.map(p => mv(p.value)), line: { color: "#2f8bf5", width: 2 }, hovertemplate: `%{x|%-I:%M %p}<br>%{y:${fmtY}}<extra></extra>` }],
      LAY(`Through ${j.day}`, { showlegend: false, xaxis: { gridcolor: "#1E2840", tickformat: "%-I:%M %p" }, yaxis: { gridcolor: "#1E2840", tickformat: fmtY } }));
  },
  async status() {
    const s = await api("/status");
    const alp = s.available_sources.find(n => n.name === "alpaca"), ak = S.ak = S.ak || { key: "", secret: "", msg: "" };
    const alpaca = !alp || !s.can_connect_alpaca ? "" : `<div class="panel" id="alpaca"><h2>Alpaca ${alp.enabled ? '<span class="badge ok">on</span>' : '<span class="badge unavailable">not set up</span>'}</h2>
      <p>${alp.enabled ? "Pick it under Settings, Data source. Cboe keeps running beside it." : "A second free data source. Make a free account at <b>app.alpaca.markets</b>, open <b>Paper trading</b>, create <b>API keys</b> and paste both here. The same keys as on your iPhone work."}</p>
      <p class="dim">QQQ and SPX options, close to the real quotes but not exact. No NDX. NQ is the traded price from Yahoo, about 10 minutes late.</p>
      <div class="row"><input id="ak_key" placeholder="Key" autocomplete="off" spellcheck="false" value="${esc(ak.key)}"><input id="ak_secret" type="password" placeholder="Secret" autocomplete="off" value="${esc(ak.secret)}"><button class="go" id="ak_go">${alp.enabled ? "Change keys" : "Connect Alpaca"}</button></div>
      <p class="hint" id="ak_msg">${esc(ak.msg || "The keys stay on this computer and go only to Alpaca.")}</p></div>`;
    const rows = Object.entries(s.underlyings).map(([u, v]) => `<tr><td>${esc(u)}</td><td><span class="badge ${esc(v.data_status)}">${esc(stTxt(v.data_status, v.snapshot_source_timestamp))}</span></td><td>${et(v.snapshot_source_timestamp)}</td><td>${et(v.last_attempt)}</td><td>${et(v.last_success)}</td><td>${et(v.last_new_data)}</td><td>${v.consecutive_failures}</td><td>${v.last_error ? esc(v.last_error.kind + ": " + v.last_error.message) : ""}</td></tr>`).join("");
    $("view").innerHTML = `<div class="panel"><h2>System status</h2><p>Data sources: ${s.available_sources.map(n => `<b>${esc(n.label)}</b> ${n.enabled ? '<span class="badge ok">on</span>' : `<span class="badge unavailable">off</span> <span class="dim">${esc(n.reason)}</span>`}`).join(" &nbsp; ")}. Showing: <b>${esc(s.source)}</b>.</p><p>Provider: <b>${esc(s.provider)}</b>. ${s.requires_key ? `API key configured: <b>${s.api_key_configured ? "yes" : "NO"}</b>. ` : "No API key needed for this provider. "}Data timing: <b>${esc(s.options_plan)}</b>. Market: <span class="badge ${esc(s.market_state)}">${esc(s.market_state)}</span> (${esc(s.now_et)}). Next open: ${et(s.next_open_et)}. Polling every ${s.poll_seconds}s (slower when closed).</p>
      <table><tr><th>Underlying</th><th>Data</th><th>Source time</th><th>Last attempt</th><th>Last success</th><th>Last new data</th><th>Failures</th><th>Last error</th></tr>${rows}</table>
      <h3>Recent provider errors</h3><table><tr><th>Time</th><th>Underlying</th><th>Kind</th><th>Message</th></tr>${s.recent_errors.map(e => `<tr><td>${et(e.at)}</td><td>${esc(e.underlying)}</td><td>${esc(e.kind)}</td><td>${esc(e.message)}</td></tr>`).join("") || "<tr><td colspan=4>None</td></tr>"}</table></div>${alpaca}`;
    if (!$("ak_go")) return;
    $("ak_key").oninput = e => { ak.key = e.target.value; }; $("ak_secret").oninput = e => { ak.secret = e.target.value; };
    $("ak_go").onclick = async () => {
      const b = $("ak_go"); b.disabled = true; $("ak_msg").textContent = "Checking with Alpaca...";
      try {
        const r = await fetch("/api/alpaca/keys", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: ak.key, secret: ak.secret }) });
        const j = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "Alpaca could not be connected.");
        S.ak = { key: "", secret: "", msg: "Connected. The first download takes about a minute." };
        srcMenu((await api("/status")).available_sources); render();
      } catch (e) { ak.msg = e.message; $("ak_msg").textContent = e.message; b.disabled = false; }
    };
  },
};
const srcMenu = list => { $("src").innerHTML = list.map(n => `<option value="${n.name}" ${n.enabled ? "" : "disabled"}>${esc(n.label)}${n.enabled ? "" : " (not set up)"}</option>`).join(""); $("src").value = S.src; };

async function bars(path, title, ytitle, extra) {
  const j = await api(path, base()), d = j.data, K = d.strikes.map(s => s.strike);
  $("view").innerHTML = panel(`${title}, ${S.u}`, j.meta, `<div id="c1" class="chart"></div>${extra(d, j)}
    <div class="grid"><div class="card">Calls<b>${fmt(d.total_calls)}</b></div><div class="card">Puts<b>${fmt(d.total_puts)}</b></div><div class="card">Put/call ratio<b>${d.put_call_ratio == null ? "-" : fmt(d.put_call_ratio, 2)}</b></div></div>
    <h3>Largest concentrations</h3><table><tr><th>Strike</th><th>Calls</th><th>Puts</th><th>Share of total</th></tr>${d.top.map(t => `<tr><td>${fmt(t.strike, 2)}</td><td class="num">${fmt(t.call)}</td><td class="num">${fmt(t.put)}</td><td class="num">${fmt(t.share_of_total * 100, 1)}%</td></tr>`).join("")}</table><p class="dim">${esc(d.note)}</p>`);
  plot("c1", [{ type: "bar", x: K, y: d.strikes.map(s => s.call), name: "Calls", marker: { color: "#3fb96a" } }, { type: "bar", x: K, y: d.strikes.map(s => s.put), name: "Puts", marker: { color: "#e5534b" } }],
    LAY(title, { barmode: "group", yaxis: { title: ytitle, gridcolor: "#1E2840" }, shapes: [{ type: "line", xref: "x", yref: "paper", x0: j.meta.spot, x1: j.meta.spot, y0: 0, y1: 1, line: { color: "#fff", dash: "dot" } }] }));
}

// 1.57.0: the put below price beside the call the same distance above it: which side has more vol, where and by how much
const SIDEC = { put: "#ff5c5c", call: "#2fd27a" };
function volSides(j) {
  const a = j.sides || [], fut = j.spot_futures != null, unit = fut ? j.futures_root : S.u.replace(/^_/, ""), P = (f, v) => fmt(fut ? f : v, fut ? 0 : 2), iv = v => fmt(v * 100, 1) + "%";
  if (!a.length) return "";
  const side = x => x.lead === "puts" ? `<b style="color:${SIDEC.put}">PUTS</b>` : x.lead === "calls" ? `<b style="color:${SIDEC.call}">CALLS</b>` : "<b>Even</b>", f = x => x.ref;
  const q = a[0], n = k => a.filter(x => x.lead === k).length, how = q.full_sd ? "1 SD" : `${fmt(f(q).dist * 100, 1)}%`;
  const rows = a.map(x => `<tr><td>${esc(x.expiry)}<br><span class="dim">${fmt(x.dte, x.dte < 10 ? 1 : 0)} days</span></td><td class="num"><b style="color:${SIDEC.put}">${iv(f(x).put)}</b><br><span class="dim">at ${P(f(x).put_futures, f(x).put_strike)}</span></td>
    <td class="num"><b style="color:${SIDEC.call}">${iv(f(x).call)}</b><br><span class="dim">at ${P(f(x).call_futures, f(x).call_strike)}</span></td><td>${side(x)}</td><td class="num">${fmt(Math.abs(x.gap) * 100, 1)} pts</td><td class="num">${fmt(f(x).dist * 100, 1)}%${x.full_sd ? "" : " *"}</td></tr>`).join("");
  return `<div class="panel" id="volsides"><h2>Put side and call side: where the vol is (${esc(unit)})</h2>
    <div class="grid"><div class="card">More vol, ${esc(q.expiry.slice(5))}${side(q).replace("<b", '<b id="vs_lead"')}${q.lead === "even" ? "less than 1 IV point apart" : `by ${fmt(Math.abs(q.gap) * 100, 1)} IV points`}</div>
      <div class="card">Put side, ${how} below<b style="color:${SIDEC.put}">${iv(f(q).put)}</b>at ${P(f(q).put_futures, f(q).put_strike)}</div><div class="card">Call side, ${how} above<b style="color:${SIDEC.call}">${iv(f(q).call)}</b>at ${P(f(q).call_futures, f(q).call_strike)}</div>
      <div class="card">All ${a.length} expiries<b>${n("puts")} puts, ${n("calls")} calls</b>${n("even")} even</div></div>
    <div class="row"><label>Expiry on the chart<select id="svexp">${a.map(x => `<option value="${esc(x.expiry)}" ${x.expiry === S.svexp ? "selected" : ""}>${esc(x.expiry)} (${fmt(x.dte, x.dte < 10 ? 1 : 0)}d)</option>`).join("")}</select></label></div>
    <div id="c3" class="chart" style="height:340px"></div>
    <details class="more"><summary>Every expiry</summary><div class="scroll"><table><tr><th>Expiry</th><th>Put side IV</th><th>Call side IV</th><th>More vol</th><th>Gap</th><th>Distance</th></tr>${rows}</table></div>${a.every(x => x.full_sd) ? "" : '<p class="dim">* Both sides were not quoted as far as 1 SD, so the farthest distance they share is used.</p>'}</details>
    <p class="dim">The same distance below and above price, out-of-the-money options only. Index puts usually cost more than calls, so a put lead by itself is not a call for lower prices.</p></div>`;
}
function volSidesPlot(j) {
  const a = j.sides || [];
  if (!a.length || !$("c3")) return;
  const x = a.find(q => q.expiry === S.svexp) || a[0], fut = j.spot_futures != null, sp = j.meta.spot, k = fut ? j.spot_futures / sp : 1, unit = fut ? j.futures_root : S.u.replace(/^_/, "");
  const line = (key, sign, name) => ({ type: "scatter", mode: "lines", name, x: x.points.map(p => p.dist * 100), y: x.points.map(p => p[key] == null ? null : p[key] * 100), customdata: x.points.map(p => sp * (1 + sign * p.dist) * k),
    line: { color: SIDEC[key], width: 3 }, hovertemplate: `${name}: %{y:.1f}% at ${esc(unit)} %{customdata:,.0f}<extra></extra>` });
  const both = x.points.filter(p => p.put != null && p.call != null), d = both.map(p => p.dist * 100);
  const gap = { type: "scatter", mode: "lines", x: [...d, ...d.slice().reverse()], y: [...both.map(p => p.put * 100), ...both.map(p => p.call * 100).reverse()], fill: "toself", line: { width: 0 }, fillcolor: x.gap >= 0 ? "rgba(255,92,92,.14)" : "rgba(47,210,122,.14)", hoverinfo: "skip", showlegend: false };
  plot("c3", [gap, line("put", -1, "Put side (below price)"), line("call", 1, "Call side (above price)")], LAY(`IV by distance from price, ${x.expiry}`, { hovermode: "x unified", xaxis: { title: "Distance from price", gridcolor: "#1E2840", ticksuffix: "%", hoverformat: ".2f" }, yaxis: { title: "IV %", gridcolor: "#1E2840", ticksuffix: "%" },
    shapes: [{ type: "line", xref: "x", yref: "paper", x0: x.ref.dist * 100, x1: x.ref.dist * 100, y0: 0, y1: 1, line: { color: "#8a8f98", dash: "dot", width: 1 } }], annotations: [{ x: x.ref.dist * 100, y: 1, yref: "paper", yanchor: "bottom", text: x.full_sd ? "1 SD" : "compared here", showarrow: false, font: { size: 11, color: "#B8B8B8" } }] }));
}

// 1.52.0: today's stacked areas that the vol surface agrees with
function volConfluence(j) {
  const fut = j.spot_futures != null, unit = fut ? j.futures_root : S.u.replace(/^_/, ""), P = (f, v) => fmt(fut ? f : v, fut ? 0 : 2);
  if (!j.available) return `<div class="panel" id="volconf"><h2>Confluence today</h2>${note(j.reason)}</div>`;
  const d = j.day, hit = j.areas.filter(a => a.kinds.length), k = d.edges, kf = d.edges_futures, edge = n => k[n] == null ? "-" : P(kf[n], k[n]);
  const rows = hit.map(a => `<tr><td class="num"><b>${P(a.futures, a.center)}</b><br><span class="dim">${P(a.futures_low, a.low)} to ${P(a.futures_high, a.high)}</span></td><td><span class="badge ${a.grade === "Strong" ? "ok" : "premarket"}">${a.grade}</span></td>
      <td>${a.side === "above" ? "Above" : "Below"}${a.chance == null ? "" : `<br><span class="dim">${fmt(a.chance * 100, 0)}% to touch</span>`}</td><td>${a.surface.map(x => `<b>${esc(x.label)}</b> <span class="dim">${esc(x.detail)}</span>`).join("<br>")}</td><td>${a.family_names.map(esc).join(", ")}</td><td><b>${esc({ RESPECT: "HOLD", CHOP: "CHOP", DISRESPECT: "BREAK" }[a.call] || a.call)}</b></td></tr>`).join("");
  return `<div class="panel" id="volconf"><h2>Confluence today: levels the vol surface agrees with (${esc(unit)})</h2>
    <div class="grid"><div class="card">Price<b>${P(j.spot_futures, j.spot)}</b></div><div class="card">1 SD by the surface<b>${edge("-1")} to ${edge("1")}</b>to ${esc(d.expiry.slice(5))}</div><div class="card">2 SD by the surface<b>${edge("-2")} to ${edge("2")}</b>to ${esc(d.expiry.slice(5))}</div><div class="card">IV at price<b>${fmt(d.atm * 100, 1)}%</b>${d.term ? `later ${fmt(d.term.later * 100, 1)}%` : ""}</div></div>
    <ul>${d.term ? `<li>${esc(d.term.text)}</li>` : ""}${d.skew ? `<li>${esc(d.skew.text)}</li>` : ""}</ul>
    ${rows ? `<div class="scroll"><table><tr><th>Area</th><th>Grade</th><th>Side</th><th>From the vol surface</th><th>Levels there</th><th>Read</th></tr>${rows}</table></div>` : note("The surface does not agree with any stacked area right now.")}
    ${j.surface_only.length ? `<p class="dim">Other surface prices, not counted as confluence: ${j.surface_only.map(x => `${esc(x.label)} ${P(x.futures, x.price)}`).join(", ")}.</p>` : ""}
    <details class="more"><summary>How this is worked out</summary><p class="dim" style="white-space:pre-line">${esc(j.rule)}</p></details></div>`;
}

async function movesTop() {
  const mv = await api("/analytics/moves", { underlying: S.u, n: 6 }), m = mv.meta, sp = m.spot, root = mv.futures_root, fx = mv.basis != null;
  const lv = x => x == null ? "-" : fmt(x, 0);
  const ev = r => r.events.length ? r.events.map(e => `<span class="badge ${e.importance === "high" ? "stale" : "premarket"}">${esc(e.name)} ${e.date.slice(5)}</span>`).join(" ") : '<span class="dim">none listed</span>';
  const cell = (r, k, dir, col) => { const l = r[k + "_levels"]; return `<td class="num" style="color:${col}">${l ? lv(l[dir]) : "-"}${fx && l ? ` <span class="dim">(${lv(l[dir + "_futures"])})</span>` : ""}</td>`; };
  const rows = mv.rows.map(r => `<tr><td>${r.expiry.slice(5)}</td><td class="num">${fmt(r.days, 1)}</td><td class="num">${r.atm_iv == null ? "-" : fmt(r.atm_iv * 100, 1) + "%"}</td>
    <td class="num">${r.straddle == null ? "-" : "&plusmn; " + fmt(r.straddle, 0)}</td><td class="num">${r.sd1 == null ? "-" : "&plusmn; " + fmt(r.sd1, 0)}</td><td class="num">${r.sd2 == null ? "-" : "&plusmn; " + fmt(r.sd2, 0)}</td>
    ${cell(r, "sd1", "up", "#3fb96a")}${cell(r, "sd1", "down", "#e5534b")}${cell(r, "sd2", "up", "#3fb96a")}${cell(r, "sd2", "down", "#e5534b")}<td>${ev(r)}</td></tr>`).join("");
  const box = document.createElement("div"); box.className = "panel";
  box.innerHTML = `<h2>Expected moves up and down, ${esc(S.u)}</h2>${metaBar(m)}
    <details open><summary><b>How these are worked out (plain English)</b></summary>${(mv.explain || []).map(t => `<p>${esc(t)}</p>`).join("")}</details>
    <div id="cone" class="chart" style="height:420px"></div>
    <div class="scroll"><table><tr><th>Expiry</th><th>Days left</th><th>ATM IV</th><th>Straddle move</th><th>1 sigma move</th><th>2 sigma move</th><th>1 sigma UP</th><th>1 sigma DOWN</th><th>2 sigma UP</th><th>2 sigma DOWN</th><th>Events before expiry</th></tr>${rows}</table></div>
    <p class="dim">Levels are ${esc(S.u)} units${fx ? `; the numbers in brackets are ${esc(root)} estimates using your saved basis` : `. Save a basis on the Levels tab to also see ${esc(root || "futures")} numbers`}. 1 sigma means price finishes inside the range about 68% of the time and 2 sigma about 95%, if the usual bell-curve assumption held. ${esc(mv.note)}</p>`;
  $("view").prepend(box);
  if (!mv.rows.length) return;
  const x = mv.rows.map(r => r.days), st = r => r.straddle || 0;
  plot("cone", [
    { type: "scatter", mode: "lines", x, y: mv.rows.map(r => sp - r.sd2), name: "2 sigma down", line: { color: "#e5534b", width: 1, dash: "dot" } },
    { type: "scatter", mode: "lines", x, y: mv.rows.map(r => sp + r.sd2), name: "2 sigma up", line: { color: "#3fb96a", width: 1, dash: "dot" }, fill: "tonexty", fillcolor: "rgba(125,183,255,.08)" },
    { type: "scatter", mode: "lines", x, y: mv.rows.map(r => sp - r.sd1), name: "1 sigma down", line: { color: "#e5534b", width: 2 } },
    { type: "scatter", mode: "lines", x, y: mv.rows.map(r => sp + r.sd1), name: "1 sigma up", line: { color: "#3fb96a", width: 2 }, fill: "tonexty", fillcolor: "rgba(125,183,255,.18)" },
    { type: "scatter", mode: "lines+markers", x, y: mv.rows.map(r => sp + st(r)), name: "straddle up", line: { color: "#7db7ff", width: 1.5, dash: "dash" }, marker: { size: 5 } },
    { type: "scatter", mode: "lines+markers", x, y: mv.rows.map(r => sp - st(r)), name: "straddle down", line: { color: "#7db7ff", width: 1.5, dash: "dash" }, marker: { size: 5 } },
    { type: "scatter", mode: "lines", x: [Math.min(...x), Math.max(...x)], y: [sp, sp], name: "price now", line: { color: "#fff", width: 1.5 } }],
    LAY("Expected-move cone: how far the options say price can travel by each expiry", { xaxis: { title: "Days until expiry", gridcolor: "#1E2840" }, yaxis: { gridcolor: "#1E2840", tickformat: ",.0f" }, legend: { orientation: "h", y: -0.25 } }));
}

async function eventsBanner() {
  try {
    const j = await api("/events", { days: 3 });
    $("evbanner").innerHTML = j.events.filter(e => e.days_away <= 1 || e.importance === "high").slice(0, 4).map(e => {
      const when = e.days_away === 0 ? "TODAY" : e.days_away === 1 ? "Tomorrow" : "In " + e.days_away + " days";
      return `<div class="msg ${e.importance === "high" ? "bad" : ""}" style="margin:0 0 8px"><b>${when}${e.time ? " " + e.time + " ET" : ""}: ${esc(e.name)}</b> <span class="dim">(${esc(e.importance)} importance). ${e.importance === "high" && e.days_away === 0 ? "Expect larger, jumpier moves than the options implied; levels can break more easily." : ""}</span></div>`;
    }).join("");
  } catch (e) { $("evbanner").innerHTML = ""; }
}

async function priceChart() {
  const lv = S.lv; if (!lv) return;
  const h = await api("/history/prices", { underlying: S.u }), sp = lv.meta.spot, root = lv.mapping.futures_root, box = document.createElement("div");
  const COL = CATCOL;
  const ticked = lv.selection.mode !== "all" ? lv.zones : lv.levels.filter(l => S.cats.has(l.category));
  const lvls = ticked;
  const H = Math.max(500, Math.min(950, 300 + lvls.length * 24));
  box.className = "panel";
  box.innerHTML = `<h2>Price this session vs key levels (${esc(S.u)} units${root ? "; the label also shows the " + esc(root) + " estimate when one is available" : ""})</h2>
    <p class="dim">The chart draws the same ${lvls.length} ${lv.selection.mode !== "all" ? "zones" : "levels"} as the table and the paste text. Change them with the <b>Show</b> menu and the level-type boxes at the top of this tab.</p>
    <div id="cpx" class="chart" style="height:${H}px"></div>
    <p class="dim">${h.points.length} price observation${h.points.length === 1 ? "" : "s"} this session. ${esc(h.note)}</p>`;
  $("view").appendChild(box);
  const t = h.points.map(p => p.t); let x0 = t.length ? new Date(t[0]) : new Date(), x1 = t.length ? new Date(t[t.length - 1]) : new Date();
  if (x1 - x0 < 3600e3) { x0 = new Date(x0 - 1800e3); x1 = new Date(+x1 + 1800e3); }
  const vals = lvls.flatMap(l => l.low != null ? [l.low, l.high] : [l.value]).concat(h.points.map(p => p.price), [sp]), lo = Math.min(...vals), hi = Math.max(...vals), pad = (hi - lo) * 0.04 || sp * 0.005;
  const top = hi + pad, bot = lo - pad, plotH = H - 70, ppu = plotH / (top - bot);
  // spread the labels out so none sit on top of another; a short leader line connects each label to its level
  const arr = lvls.slice().sort((a, b) => b.value - a.value).map(l => ({ l, pos: (top - l.value) * ppu }));
  let prev = -1e9; arr.forEach(o => { o.lab = Math.max(o.pos, prev + 14); prev = o.lab; });
  let nxt = plotH + 14; for (let i = arr.length - 1; i >= 0; i--) { arr[i].lab = Math.min(arr[i].lab, nxt - 14); nxt = arr[i].lab; }
  const short = l => l.label.replace(/High |Large |modeled |Estimated /gi, "") + " " + fmt(l.value, 0) + (l.mapped && l.mapped.mapped != null && l.mapped.status !== "invalid" ? " | " + (root || "") + " " + fmt(l.mapped.mapped, 0) : "");
  plot("cpx", [{ type: "scatter", mode: "lines+markers", x: t, y: h.points.map(p => p.price), line: { color: "#fff", width: 2 }, marker: { size: 4 }, name: S.u }],
    LAY("", { showlegend: false, margin: { l: 70, r: 360, t: 20, b: 50 }, xaxis: { type: "date", range: [x0.toISOString(), x1.toISOString()], gridcolor: "#1E2840" }, yaxis: { range: [bot, top], gridcolor: "#1E2840", tickformat: ",.0f" },
      shapes: lvls.filter(l => l.low != null).map(l => ({ type: "rect", xref: "x", yref: "y", x0: (l.first_seen && new Date(l.first_seen) > x0 ? new Date(l.first_seen) : x0).toISOString(), x1: x1.toISOString(), y0: l.low, y1: l.high, fillcolor: (COL[l.category] || "#999") + "4d", line: { color: COL[l.category] || "#999", width: 1 }, layer: "below" }))
        .concat(lvls.map(l => ({ type: "line", xref: "x", yref: "y", x0: (l.first_seen && new Date(l.first_seen) > x0 ? new Date(l.first_seen) : x0).toISOString(), x1: x1.toISOString(), y0: l.value, y1: l.value, line: { color: COL[l.category] || "#999", width: 1.4, dash: l.category === "expected_move" ? "dot" : "solid" } }))),
      annotations: arr.map(o => ({ xref: "paper", yref: "y", x: 1, y: o.l.value, xanchor: "left", axref: "pixel", ayref: "pixel", ax: 16, ay: Math.round(o.lab - o.pos), showarrow: true, arrowhead: 0, arrowwidth: 0.8,
        arrowcolor: COL[o.l.category] || "#999", text: short(o.l), font: { size: 10, color: COL[o.l.category] || "#999" } })) }));
}
function etStamp(iso) {
  if (!iso) return null;
  const f = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date(iso)).map(p => [p.type, p.value]));
  return `${f.year}-${f.month}-${f.day} ${f.hour}:${f.minute}`;
}
// which TradingView settings group a row belongs to (gex, oi, vol, move, flip, mine). A zone that holds the flip or your own level stays in that group.
const FAMOF = { gamma_flip: "flip", custom: "mine", expected_move: "move", expected_move_ext: "move" };
function famOf(l) {
  const cats = [l.category, ...((l.inputs && l.inputs.members) || []).map(m => m.category)];
  if (cats.includes("custom")) return "mine";
  if (cats.includes("gamma_flip")) return "flip";
  if (l.slot) return l.slot;
  const c = l.category;
  return FAMOF[c] || (c.startsWith("gex") ? "gex" : c.startsWith("oi") || c === "open_interest" ? "oi" : c.startsWith("volume") ? "vol" : c.startsWith("charm") ? "charm" : c.startsWith("vanna") ? "vanna" : c.startsWith("dex") ? "dex" : c.startsWith("new_") ? "new" : "other");
}
function indicatorText(lv, m, root) {
  const src = lv.selection.mode !== "all" ? lv.zones : lv.levels.filter(l => S.cats.has(l.category));
  const rows = src.slice().sort((a, b) => b.value - a.value).map(l => {
    const mp = l.mapped && l.mapped.mapped != null && l.mapped.status !== "invalid" ? l.mapped.mapped : l.value;
    const st = etStamp(l.first_seen), ok = l.mapped && l.mapped.mapped != null && l.mapped.status !== "invalid";
    const base = `${mp.toFixed(2)}, ${l.label.replace(/[,"]/g, "")}, ${l.category}`, tail = `${Math.round((l.importance || 0) * 100)}, ${famOf(l)}`;
    if (l.low != null) return `${base}, ${st || ""}, ${(ok && l.mapped_low != null ? l.mapped_low : l.low).toFixed(2)}, ${(ok && l.mapped_high != null ? l.mapped_high : l.high).toFixed(2)}, ${tail}`;
    return `${base}, ${st || ""}, , , ${tail}`;
  });
  const mapped = src.some(l => l.mapped && l.mapped.mapped != null && l.mapped.status !== "invalid");
  const st = etStamp(m.source_timestamp);
  return { count: rows.length, mapped, text: `// ${S.u} levels, ${et(m.source_timestamp)}. ${mapped ? "Estimated " + root + " points" : S.u + " units (no " + root + " basis typed in yet)"}\n` + (st ? `// @start ${st}\n` : "") + rows.join("\n") };
}
const IS_MAC = /Mac/i.test(navigator.platform || navigator.userAgent || "");
const KEY = IS_MAC ? "Cmd" : "Ctrl";
function showText(title, text) {
  const box = document.createElement("div"); box.className = "panel";
  box.innerHTML = `<h2>${esc(title)}</h2><p class="dim"><button class="btn" data-st="copy">Copy</button> or click in the box, select all (${KEY}+A) and copy (${KEY}+C).</p><textarea style="width:100%;height:240px;background:#0b0d10;color:#e8eaed;border:1px solid #262c34;border-radius:6px;font:12px monospace" readonly></textarea>`;
  const ta = box.querySelector("textarea"); ta.value = text; $("view").prepend(box);
  box.querySelector('[data-st="copy"]').onclick = async ev => {
    const b = ev.currentTarget;
    try { await copyText(text); b.textContent = "Copied"; }
    catch (e) { ta.focus(); ta.select(); b.textContent = `Selected: press ${KEY}+C`; }
  };
}
function goTab(tab) { S.tab = tab; $("tabs").querySelectorAll("[data-t]").forEach(x => x.classList.toggle("on", x.dataset.t === S.tab)); render(); }
// Copy text to the clipboard. The desktop app's window does not reliably allow the browser clipboard, so the app sets it itself;
// in a browser it uses the clipboard API, then the older copy command. Throws if nothing worked (callers then show the text to copy by hand).
const IS_TOUCH = !!(window.matchMedia && matchMedia("(pointer:coarse)").matches);
async function copyText(text) {
  try {
    if (IS_TOUCH && navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }   // iPhone: copy inside the tap, nothing before it
  } catch (e) { /* not allowed: try the other ways */ }
  try {
    const r = await fetch("/api/desktop/copy", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ name: "", text }) });
    if (r.ok && (await r.json()).ok) return true;
  } catch (e) { /* not the desktop app */ }
  try {
    await Promise.race([navigator.clipboard.writeText(text), new Promise((_, no) => setTimeout(() => no(new Error("timeout")), 1500))]);
    return true;
  } catch (e) { /* try the older way */ }
  const ta = document.createElement("textarea"); ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta); ta.select();
  let ok = false; try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
  ta.remove();
  if (!ok) throw new Error("clipboard blocked");
  return true;
}
// In the desktop app the window cannot do browser downloads, so the file is handed to the app, which saves it in Downloads and
// shows it in Explorer / Finder. In a browser (no /api/desktop routes) it is a normal download.
async function download(name, text) {
  try {
    const r = await fetch("/api/desktop/save-file", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ name, text }) });
    if (r.ok) {
      const j = await r.json();
      if (j.ok) { toast(`Saved ${j.name} in ${j.folder}`); return; }
      alert("Could not save the file: " + (j.reason || "unknown error")); return;
    }
  } catch (e) { /* not the desktop app: fall through to a browser download */ }
  browserDownload(name, text);
}
function toast(msg) {
  const t = document.createElement("div"); t.className = "toast"; t.textContent = msg;
  document.body.appendChild(t); setTimeout(() => t.remove(), 6000);
}
function browserDownload(name, text) { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/plain" })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }
const regCol = l => /^(Pinned|Calm)/.test(l) ? "#3fb96a" : /^(Trending|Leaning unstable)/.test(l) ? "#e5534b" : /^Transition/.test(l) ? "#e6b422" : "#8a8f98";
const leanTxt = l => l > 0 ? "Bullish" : l < 0 ? "Bearish" : "Neutral", leanCol = l => l > 0 ? "#3fb96a" : l < 0 ? "#e5534b" : "#8a8f98";

async function scenariosPanel() {
  const j = await api("/analytics/scenarios", { underlying: S.u }), d = j.data, box = document.createElement("div");
  box.className = "panel";
  box.innerHTML = `<h2>Scenarios side by side</h2><div class="scroll"><table><tr><th>Weighting</th><th>Gamma flip</th><th>Total modeled GEX</th><th>Biggest positive GEX strikes</th><th>Biggest negative GEX strikes</th><th>Notes</th></tr>
    ${d.rows.map(r => `<tr><td>${esc(r.label)}</td><td class="num">${r.flip == null ? "none found" : fmt(r.flip, 2)}</td><td class="num">${big(r.total_gex)}</td><td>${r.top_positive_strikes.map(k => fmt(k, 0)).join(", ") || "-"}</td><td>${r.top_negative_strikes.map(k => fmt(k, 0)).join(", ") || "-"}</td><td class="dim">${esc(r.found ? "" : r.note)}</td></tr>`).join("")}</table></div>
    ${d.flip_spread != null ? note(`The two weightings put the flip ${fmt(d.flip_spread, 1)} points (${fmt(d.flip_spread_pct * 100, 2)}%) apart. ${d.flip_spread_pct > 0.005 ? "That is a big gap, so treat the flip as a zone, not a line." : "They agree closely."}`) : ""}
    <p class="dim">${esc(d.sign_note)}</p>`;
  $("view").appendChild(box);
}

// ---- 1.43.0: terminal navigation - six function groups (Alt+1..6), a strip of functions with their codes, a command line (/ or Ctrl+K),
// a monitor of every symbol, a status line with the New York clock and a wire of the open symbol's level changes ----
const CODES = { home: "HOME", gameplan: "PLAN", levels: "KEY", bias: "BIAS", playbook: "PLAY", overview: "ALL", sheet: "PRE", day: "DAY", report: "RPT",
  globe: "GLOB", levelmap: "LMAP", drift: "DRFT", stackmap: "STK", chartread: "READ", hodlod: "HL", models: "MDL", quant: "QNT", session: "SESS", regime: "REG",
  chain: "CHN", gex: "GEX", zerodte: "0DTE", flip: "FLIP", flows: "CV", delta: "DEX", oi: "OI", volume: "VOL", heatmap: "HEAT", imap: "IMAP", preopen: "OVN",
  vix: "VIX", iv: "IV", surface: "SURF", move: "EM", earnings: "ERN",
  journal: "JRNL", scorecard: "SCOR", react: "REAC", flow: "UVOL", events: "EVT", history: "HIST", replay: "RPLY",
  tv: "TV", stratqs: "STRAT", status: "STAT", phone: "PHN" };
const groupOf = t => GROUPS.find(([, ks]) => ks.includes(t)) || GROUPS[0];
const NAV = { g: null, last: {}, sel: 0, items: [], mon: {} };
function buildNav() {
  const nameOf = Object.fromEntries(TABS);
  if (!NAV.g) NAV.g = groupOf(S.tab)[0];
  $("fkeys").innerHTML = GROUPS.map(([gn, ks], i) => `<button data-g="${esc(gn)}" class="${gn === NAV.g ? "on" : ""}${ks.includes(S.tab) ? " here" : ""}" title="${esc(gn)} (Alt+${i + 1})"><span class="fk">${i + 1}</span>${esc(gn.toUpperCase())}</button>`).join("");
  const ks = (GROUPS.find(([gn]) => gn === NAV.g) || GROUPS[0])[1];
  $("tabs").innerHTML = ks.map(k => `<button data-t="${k}" class="${k === S.tab ? "on" : ""}" title="${esc(nameOf[k])} (type ${CODES[k] || ""})"><span class="code">${CODES[k] || ""}</span><span class="tn">${esc(nameOf[k])}</span></button>`).join("");
}
function syncNav() { NAV.g = groupOf(S.tab)[0]; NAV.last[NAV.g] = S.tab; buildNav(); }
function openGroup(gn) {
  const g = GROUPS.find(([n]) => n === gn); if (!g) return;
  NAV.g = gn; goTab(NAV.last[gn] && g[1].includes(NAV.last[gn]) ? NAV.last[gn] : g[1][0]);
}
function cmdMatches(q) {
  q = q.trim().toUpperCase(); if (!q) return [];
  const syms = [...$("u").options].map(o => ({ kind: "sym", u: o.value, code: o.textContent.toUpperCase(), name: "Switch symbol to " + o.textContent }));
  const fns = TABS.map(([k, n]) => ({ kind: "tab", k, code: CODES[k] || k.toUpperCase(), name: n, grp: groupOf(k)[0] }));
  const score = x => x.code === q ? 0 : x.code.startsWith(q) ? 1 : x.name.toUpperCase().startsWith(q) ? 2 : x.name.toUpperCase().includes(q) ? 3 : 9;
  return [...syms, ...fns].map(x => [score(x), x]).filter(([s]) => s < 9).sort((a, b) => a[0] - b[0]).map(([, x]) => x).slice(0, 9);
}
function cmdShow() {
  const v = $("cmd").value, parts = v.trim().toUpperCase().split(/\s+/);
  const symFirst = parts.length > 1 && [...$("u").options].some(o => o.textContent.toUpperCase() === parts[0]);
  NAV.items = cmdMatches(symFirst ? parts.slice(1).join(" ") : v);
  NAV.sym = symFirst ? [...$("u").options].find(o => o.textContent.toUpperCase() === parts[0]).value : null;
  NAV.sel = Math.min(NAV.sel, Math.max(0, NAV.items.length - 1));
  const L = $("cmdlist");
  L.hidden = !NAV.items.length;
  L.innerHTML = NAV.items.map((x, i) => `<div class="ci${i === NAV.sel ? " on" : ""}" data-ci="${i}"><span class="code">${esc(x.code)}</span><span>${esc(x.name)}</span><span class="dim">${x.kind === "sym" ? "SECURITY" : esc((x.grp || "").toUpperCase())}${NAV.sym && x.kind === "tab" ? " - " + esc(NAV.sym.replace(/^_/, "")) : ""}</span></div>`).join("");
}
async function cmdRun(x) {
  if (!x) return;
  $("cmd").value = ""; $("cmdlist").hidden = true; $("cmd").blur(); NAV.sel = 0;
  if (NAV.sym && NAV.sym !== S.u) { S.u = NAV.sym; $("u").value = S.u; await loadExps(); }
  NAV.sym = null;
  if (x.kind === "sym") { S.u = x.u; $("u").value = S.u; await loadExps(); render(); return; }
  goTab(x.k);
}
function navWire() {
  $("fkeys").onclick = e => { const b = e.target.closest && e.target.closest("[data-g]"); if (b) openGroup(b.dataset.g); };
  const c = $("cmd");
  c.oninput = () => { NAV.sel = 0; cmdShow(); };
  c.onfocus = () => { if (c.value) cmdShow(); };
  c.onblur = () => setTimeout(() => { $("cmdlist").hidden = true; }, 150);
  c.onkeydown = e => {
    if (e.key === "ArrowDown") { NAV.sel = Math.min(NAV.items.length - 1, NAV.sel + 1); cmdShow(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { NAV.sel = Math.max(0, NAV.sel - 1); cmdShow(); e.preventDefault(); }
    else if (e.key === "Enter") { cmdShow(); cmdRun(NAV.items[NAV.sel]); e.preventDefault(); }
    else if (e.key === "Escape") { c.value = ""; $("cmdlist").hidden = true; c.blur(); }
  };
  $("cmdlist").onmousedown = e => { const d = e.target.closest("[data-ci]"); if (d) { e.preventDefault(); cmdRun(NAV.items[+d.dataset.ci]); } };
  document.addEventListener("keydown", e => {
    const t = e.target, typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
    if ((e.key === "/" && !typing) || (e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); c.focus(); c.select(); return; }
    if (e.altKey && !e.ctrlKey && /^[1-6]$/.test(e.key)) { e.preventDefault(); openGroup(GROUPS[+e.key - 1][0]); }
  });
  const tickClock = () => { $("sbclock").textContent = "NY " + new Date().toLocaleTimeString("en-US", { timeZone: "America/New_York", hour12: true }); };
  tickClock(); setInterval(tickClock, 1000);
  wireTick(); setInterval(wireTick, 90000);
}
function monitorDraw(st) {
  const us = st.underlyings || {};
  $("monitor").innerHTML = Object.entries(us).map(([u, x]) => {
    const prev = NAV.mon[u], dir = prev != null && x.spot != null ? Math.sign(x.spot - prev) : 0;
    if (x.spot != null) NAV.mon[u] = x.spot;
    const ds = x.data_status ? stTxt(x.data_status, x.snapshot_source_timestamp) : "";
    return `<button class="mon${u === S.u ? " on" : ""}${dir > 0 ? " up" : dir < 0 ? " dn" : ""}" data-mu="${esc(u)}" title="Switch to ${esc(u.replace(/^_/, ""))}">
      <span class="ms">${esc(u.replace(/^_/, ""))}</span><b>${x.spot != null ? fmt(x.spot, 2) : "-"}</b><span class="md ${esc(x.data_status || "")}">${esc(ds.toUpperCase())}</span></button>`;
  }).join("") + `<span class="monnote">${esc(String(st.market_state || "").replace(/_/g, " ").toUpperCase())}</span>`;
  $("monitor").querySelectorAll("[data-mu]").forEach(b => b.onclick = async () => { S.u = b.dataset.mu; $("u").value = S.u; await loadExps(); render(); });
  const x = us[S.u];
  $("sbsym").innerHTML = x ? `<b>${esc(S.u.replace(/^_/, ""))}</b> ${x.spot != null ? fmt(x.spot, 2) : "-"} <span class="dim">${esc(x.data_status ? stTxt(x.data_status, x.snapshot_source_timestamp) : "")}</span>` : "";
}
async function wireTick() {
  if (!S.u) return;
  try {
    const r = await fetch(`/api/tv/log?underlying=${encodeURIComponent(S.u)}`); if (!r.ok) return;
    const j = await r.json(), ev = (j.events || []).filter(e => e.action !== "session").slice(0, 14);
    $("wire").innerHTML = ev.length ? ev.map(e => `<span class="wi"><b>${esc(e.time_et || "")}</b> ${esc(S.u.replace(/^_/, ""))} ${esc(e.text)}</span>`).join("")
      : `<span class="dim">No level changes yet today for ${esc(S.u.replace(/^_/, ""))}.</span>`;
    $("wire").classList.toggle("run", ev.length > 2);
  } catch (e) { /* the wire just stays as it was */ }
}
async function render() {
  if (S.busy) { S.again = true; return; }                  // something changed while a refresh was running: run again right after it
  S.busy = true; $("clock").textContent = "Updating...";
  syncNav();
  saveUI(); reportWindow();
  try { await R[S.tab](); } catch (e) { showError(e); } finally { S.busy = false; }
  if (S.again) { S.again = false; return render(); }
  addHelp(); persistDetails(); eventsBanner();
  $("clock").textContent = "Updated " + new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit", second: "2-digit" });
}
const AL = Object.assign({ on: false, pct: 0.1, sound: true, notify: false, cats: ["gamma_flip", "gex_concentration", "open_interest", "volume", "expected_move"] }, JSON.parse(localStorage.getItem("alerts") || "{}"));
const alerted = {};
function saveAlerts() { localStorage.setItem("alerts", JSON.stringify(AL)); $("alertbtn").textContent = "Alerts: " + (AL.on ? "on" : "off"); }
function beep() { try { const c = new (window.AudioContext || window.webkitAudioContext)(), o = c.createOscillator(), g = c.createGain(); o.connect(g); g.connect(c.destination); o.frequency.value = 880; g.gain.value = 0.15; o.start(); o.stop(c.currentTime + 0.35); } catch (e) { } }
function toast(html) {
  const d = document.createElement("div"); d.className = "toastmsg"; d.innerHTML = `<button>Close</button>${html}`; d.querySelector("button").onclick = () => d.remove(); $("toast").appendChild(d); setTimeout(() => d.remove(), 120000);
}
function drawAlertPanel() {
  const cats = [["gamma_flip", "Gamma flip"], ["gex_concentration", "GEX"], ["open_interest", "Open interest"], ["volume", "Volume"], ["expected_move", "Expected move"]];
  $("alerts").innerHTML = `<h2>Level alerts</h2><div class="row"><label><span><input type="checkbox" id="al_on" ${AL.on ? "checked" : ""}> Alerts on</span></label>
    <label>Alert when price is within (% of price)<input id="al_pct" size="6" value="${AL.pct}"></label>
    <label><span><input type="checkbox" id="al_sound" ${AL.sound ? "checked" : ""}> Sound</span></label><label><span><input type="checkbox" id="al_notify" ${AL.notify ? "checked" : ""}> Desktop notification</span></label></div>
    <div class="row">${cats.map(([k, n]) => `<label><span><input type="checkbox" data-ac="${k}" ${AL.cats.includes(k) ? "checked" : ""}> ${n}</span></label>`).join("")}</div>
    <p class="dim">Alerts only work while this page is open in a browser tab. They use the app's data at the time shown at the top, and they pause when the market is closed or data is stale. Each level alerts at most once per 30 minutes.</p><div id="al_status" class="dim"></div>`;
  $("al_on").onchange = async () => { AL.on = $("al_on").checked; if (AL.on && AL.notify && "Notification" in window) await Notification.requestPermission(); saveAlerts(); alertTick(); };
  $("al_pct").onchange = () => { AL.pct = Math.max(0.01, parseFloat($("al_pct").value) || 0.1); saveAlerts(); };
  $("al_sound").onchange = () => { AL.sound = $("al_sound").checked; saveAlerts(); if (AL.sound) beep(); };
  $("al_notify").onchange = async () => { AL.notify = $("al_notify").checked; if (AL.notify && "Notification" in window) await Notification.requestPermission(); saveAlerts(); };
  document.querySelectorAll("[data-ac]").forEach(c => c.onchange = () => { AL.cats = [...document.querySelectorAll("[data-ac]")].filter(x => x.checked).map(x => x.dataset.ac); saveAlerts(); });
}
async function alertTick() {
  const stEl = $("al_status"), say = t => { if (stEl) stEl.textContent = t; };
  if (!AL.on || !S.u) return say(AL.on ? "" : "Alerts are off.");
  try {
    const j = await api("/analytics/levels", { underlying: S.u, ...selParams() }), spot = j.meta.spot, ds = j.meta.data_status;
    if (j.selection.mode !== "all") j.levels = j.zones;
    if (!["live", "delayed"].includes(ds)) return say(`Paused: the newest data is from ${stamp(j.meta.source_timestamp) || "an unknown time"}.`);
    const near = j.levels.filter(l => AL.cats.includes(l.category) && Math.abs(l.value - spot) / spot * 100 <= AL.pct);
    say(`Watching ${j.levels.filter(l => AL.cats.includes(l.category)).length} levels. Price ${fmt(spot, 2)}. ${near.length} within ${AL.pct}%.`);
    for (const l of near) {
      const key = S.src + S.u + l.category + Math.round(l.value);
      if (alerted[key] && Date.now() - alerted[key] < 30 * 60e3) continue;
      alerted[key] = Date.now();
      const mp = l.mapped && l.mapped.mapped != null ? ` (about ${fmt(l.mapped.mapped, 1)} in ${j.mapping.futures_root})` : "", dist = l.value - spot;
      const msg = `${l.label} ${fmt(l.value, 2)}${mp} is ${fmt(Math.abs(dist), 1)} points ${dist > 0 ? "above" : "below"} price ${fmt(spot, 2)}.`;
      toast(`<b>Level alert</b><br>${esc(msg)}<br><span class="dim">Check the live chart.</span>`);
      if (AL.sound) beep();
      if (AL.notify && "Notification" in window && Notification.permission === "granted") new Notification("Level alert", { body: msg });
    }
  } catch (e) { say("Could not check levels right now."); }
}

async function boot() {
  const nameOf = Object.fromEntries(TABS);
  if (!nameOf[S.tab]) S.tab = "levels";
  buildNav(); navWire();
  $("conv").value = S.savedConv || "standard"; if (S.savedMethod) $("method").value = S.savedMethod;
  $("zm").onclick = () => { S.zoom = Math.max(0.8, +(S.zoom - 0.1).toFixed(2)); applyZoom(); saveUI(); };
  $("zp").onclick = () => { S.zoom = Math.min(1.7, +(S.zoom + 0.1).toFixed(2)); applyZoom(); saveUI(); };
  $("tabs").onclick = e => { const bt = e.target.closest && e.target.closest("[data-t]"), t = bt && bt.dataset.t; if (!t) return; document.body.classList.remove("navopen"); S.tab = t; $("tabs").querySelectorAll("[data-t]").forEach(b => b.classList.toggle("on", b.dataset.t === t)); render(); };
  ["conv", "method", "exp"].forEach(id => $(id).onchange = render);
  $("reload").onclick = render;
  $("newwin").onclick = newWindow;
  $("setbtn").onclick = () => { $("controls").hidden = !$("controls").hidden; };
  $("setclose").onclick = () => { $("controls").hidden = true; };
  $("navbtn").onclick = () => document.body.classList.toggle("navopen");
  saveAlerts(); drawAlertPanel();
  $("alertbtn").onclick = () => { const a = $("alerts"); a.style.display = a.style.display === "none" ? "block" : "none"; };
  setInterval(alertTick, 30000);
  try {
    const st0 = await api("/status"), saved = localStorage.getItem("src");
    S.src = saved && st0.available_sources.some(n => n.name === saved && n.enabled) ? saved : st0.default_source;
    srcMenu(st0.available_sources);
    $("src").onchange = async () => { S.src = $("src").value; localStorage.setItem("src", S.src); await useSource(); render(); };
    $("u").onchange = async () => { S.u = $("u").value; await loadExps(); render(); };
    await useSource();
  } catch (e) { return showError(e); }
  render();
  setInterval(async () => { try { setState(await api("/status")); } catch (e) { $("mstate").textContent = "backend unreachable"; $("mstate").className = "badge stale"; } if (!userBusy()) render(); }, 20000);
}
async function useSource() {
  const st = await api("/status"), us = Object.keys(st.underlyings);
  S.u = us.includes(S.u) ? S.u : us[0]; $("u").innerHTML = us.map(u => `<option value="${u}">${u.replace(/^_/, "")}</option>`).join(""); $("u").value = S.u;
  await loadExps(); setState(st);
}
async function loadExps() {
  try { const e = await api("/options/expirations", { underlying: S.u }); $("exp").innerHTML = e.expirations.map(x => `<option value="${x}">${x}</option>`).join(""); } catch (e) { $("exp").innerHTML = ""; }
}
// Desktop app only: a small bar when a new version is ready. In the browser version /api/desktop/info does not exist and nothing shows.
async function desktopTick() {
  let j; try { const r = await fetch("/api/desktop/info"); if (!r.ok) return; j = await r.json(); } catch (e) { return; }
  let bar = $("updbar");
  if (!bar) { bar = document.createElement("div"); bar.id = "updbar"; $("evbanner").before(bar); }
  const u = j.update, v = u.latest;
  const msg = u.state === "ready" ? `Version ${esc(v)} is downloaded (you have ${esc(u.current)}). It installs by itself after the market closes, or now:`
    : u.state === "available" ? `Version ${esc(v)} is available (you have ${esc(u.current)}).`
    : u.state === "downloading" ? `Downloading version ${esc(v)}... ${Math.round(u.progress * 100)}%` : "";
  bar.innerHTML = msg ? `<div class="msg" style="margin:0 0 8px;display:flex;gap:10px;align-items:center;flex-wrap:wrap"><b>${msg}</b>${["ready", "available"].includes(u.state) ? '<button class="go" id="updgo">Restart and update</button>' : ""}${u.notes ? `<details class="more"><summary>What changed</summary><span class="dim" style="white-space:pre-wrap">${esc(u.notes)}</span></details>` : ""}</div>` : "";
  const b = $("updgo");
  if (b) b.onclick = async () => { b.disabled = true; b.textContent = "Updating, the app will reopen..."; await fetch("/api/desktop/update/install", { method: "POST" }).catch(() => null); };
}
function setState(st) {
  $("mstate").textContent = "Market " + st.market_state.replace(/_/g, " "); $("mstate").className = "badge " + st.market_state;
  const x = (st.underlyings || {})[S.u];
  monitorDraw(st);
  $("tick").innerHTML = x && x.spot != null ? `<b>${fmt(x.spot, 2)}</b><span class="sub">${esc(S.u.replace(/^_/, ""))}${x.data_status ? ", " + esc(stTxt(x.data_status, x.snapshot_source_timestamp)) : ""}</span>` : "";
}
loadUI();
boot();
desktopTick(); setInterval(desktopTick, 60000);
