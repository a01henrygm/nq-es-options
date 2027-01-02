// Q DATA on the iPhone: Python (Pyodide) runs the same engine as the computer app, downloads go straight to Alpaca.
import { loadPyodide } from "./py/pyodide.mjs";
let py, eng, keys = null, busy = Promise.resolve(), ready, looping = false, visible = true;
const say = (type, x = {}) => postMessage({ type, ...x });
const lock = f => (busy = busy.then(f, f));                       // one thing at a time in Python

async function start() {
  say("stage", { text: "Starting the engine" });
  py = await loadPyodide({ indexURL: new URL("./py/", import.meta.url).href });
  for (const f of ["wheels.zip", "engine.zip"]) {
    const r = await fetch("./" + f); if (!r.ok) throw new Error("Could not load " + f);
    py.unpackArchive(await r.arrayBuffer(), "zip", { extractDir: "/app" });
  }
  py.FS.mkdirTree("/data"); py.FS.mount(py.FS.filesystems.IDBFS, {}, "/data");
  await new Promise((ok, no) => py.FS.syncfs(true, e => e ? no(e) : ok()));
  say("stage", { text: "Loading your levels" });
  await py.runPythonAsync(`
import sys
sys.path.insert(0, "/app")
from backend.phone_engine import PhoneEngine, run_in_place
run_in_place()
ENG = PhoneEngine("/data")
`);
  eng = py.globals.get("ENG");
  say("ready");
}
const save = () => new Promise(ok => py.FS.syncfs(false, () => ok()));

async function get(url) {
  let r;
  for (let i = 0; ; i++) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), 30000);
    try { r = await fetch(url, { headers: { "APCA-API-KEY-ID": keys.id, "APCA-API-SECRET-KEY": keys.secret }, signal: c.signal }); }
    catch (e) { if (i < 1) continue; throw { status: 0, msg: "Could not reach Alpaca. Check your connection." }; }
    finally { clearTimeout(t); }
    if (r.status === 429 && i < 2) { await new Promise(s => setTimeout(s, 5000 * (i + 1))); continue; }
    break;
  }
  if (r.ok) return r.text();
  throw { status: r.status, msg: [401, 403].includes(r.status) ? "Alpaca did not accept the keys. Check that they are the Paper trading keys." : "Alpaca answered with error " + r.status + "." };
}
async function pages(url, most = 40) {
  const out = []; let tok = null;
  do {
    const t = await get(url + (tok ? "&page_token=" + encodeURIComponent(tok) : ""));
    out.push(t); tok = JSON.parse(t).next_page_token || null;
  } while (tok && out.length < most);
  return out;
}
// NQ futures as traded: Yahoo's chart of NQ=F, about ten minutes late. Yahoo does not answer web apps directly, so a free public relay passes it on.
// It gets no keys. If it does not answer, the last real quote stays, with its time.
let nqAt = 0, nqDays = 0;
const yahoo = async (q) => {
  for (const host of ["query1", "query2"]) try {
    const r = await fetch("https://proxy.cors.dev/https://" + host + ".finance.yahoo.com/v8/finance/chart/NQ%3DF?" + q, { signal: AbortSignal.timeout(15000) });
    if (r.ok) return await r.text();
  } catch (e) { /* the other host */ }
  return null;
};
// QQQ's biggest companies and their last reports: a file GitHub makes from the SEC filings twice every weekday
let coAt = 0;
const reports = async () => {
  if (Date.now() - coAt < 3600000) return; coAt = Date.now();
  try { const r = await fetch("./companies.json"); if (!r.ok) throw 0; const t = await r.text(); if (await lock(() => eng.set_companies(t))) say("data", {}); } catch (e) { coAt = Date.now() - 3300000; }
};
// the nights too, for the Day sheet's overnight levels: every ten minutes, and never in the way of the live quote
const nights = async () => {
  if (Date.now() - nqDays < 600000) return; nqDays = Date.now();
  try { const t = await yahoo("range=5d&interval=5m"); if (!t) { nqDays = Date.now() - 480000; return; } await lock(() => eng.set_nq_days(t)); say("data", {}); } catch (e) { nqDays = Date.now() - 480000; }
};
const nq = async () => {
  if (Date.now() - nqAt < 55000) return; nqAt = Date.now();
  for (const host of ["query1", "query2"]) try {
    const r = await fetch("https://proxy.cors.dev/https://" + host + ".finance.yahoo.com/v8/finance/chart/NQ%3DF?range=1d&interval=1m", { signal: AbortSignal.timeout(15000) });
    if (!r.ok) continue;
    const t = await r.text(); await lock(() => eng.set_nq(t)); return;
  } catch (e) { /* the other host, then the next minute */ }
};
const spot = async () => { const t = await get(eng.spot_url()); await lock(() => eng.set_prices(t)); await nq(); };

// the strip at the top
const live = async () => { if (eng) say("live", { px: JSON.parse(await lock(() => eng.live())) }); };
let ticking = false;
async function tick() {
  if (ticking || !keys || !visible) return; ticking = true;
  try { await nq(); await live(); nights().then(reports); } catch (e) { /* next time */ } finally { ticking = false; }
}
async function refresh(force) {
  if (!keys) return;
  const due = force ? ["QQQ", "_SPX"] : JSON.parse(await lock(() => eng.due()));
  if (!due.length) return;
  let changed = false, err = null;
  try { await spot(); } catch (e) { err = e; }
  const give = async (url, fn) => { const b = await pages(url); await lock(() => { const a = py.toPy(b); try { eng[fn](a); } finally { a.destroy(); } }); changed = true; };
  if (!err) try { const d = await lock(() => eng.daily_url()); if (d) { await give(await lock(() => eng.half_url()), "set_half"); await give(d, "set_daily"); } } catch (e) { /* the options' own expected move is used until it works */ }
  const bars = async () => { if (!err) try { const d = await lock(() => eng.bars_url()); if (d) { await give(d, "set_bars"); say("data", {}); } } catch (e) { /* the chart shows what was stored while open until it works */ } };
  await bars();
  for (const u of due) {
    try {
      if (err) throw err;
      say("stage", { text: "Pulling " + u.replace("_", "") + " options" });
      const snaps = [], oi = [], plan = JSON.parse(await lock(() => eng.plan(u)));
      const res = await Promise.allSettled(plan.map(([, url]) => pages(url)));
      res.forEach((r, i) => { if (r.status === "fulfilled") (plan[i][0] === "oi" ? oi : snaps).push(...r.value); });
      if (!snaps.length) throw res.find(r => r.status === "rejected").reason;
      say("stage", { text: "Working out " + u.replace("_", "") + " levels" });
      changed = (await lock(() => { const a = py.toPy(snaps), b = py.toPy(oi); try { return eng.ingest(u, a, b); } finally { a.destroy(); b.destroy(); } })) || changed;
      say("data", { u });
    } catch (e) {
      if (e.status === undefined) e = { status: 1, msg: "The engine could not read the data: " + String(e.message || e).slice(-200) };
      await lock(() => eng.failed(u, e.status, e.msg)); say("fail", { status: e.status, text: e.msg });
      if ([401, 403].includes(e.status)) break;
    }
  }
  await bars();                                                        // once more on the first load, now that SPX has a price
  say("idle");
  if (changed) await lock(save);
}
async function loop() {
  if (looping) return; looping = true;
  for (;;) { if (visible && keys) { try { await refresh(false); } catch (e) { say("fail", { status: 1, text: String(e.message || e) }); } } await new Promise(s => setTimeout(s, 5000)); }
}
// The volatility surface and IV by strike: answered at once with the usual chain, then the rest of it is downloaded and the page redraws.
let widening = false;
async function widen(u) {
  if (widening || !keys) return; widening = true;
  try {
    const urls = JSON.parse(await lock(() => eng.wide_urls(u)));
    if (!urls.length) return;
    say("stage", { text: "Pulling the rest of the " + u.replace("_", "") + " chain" });
    const res = await Promise.allSettled(urls.map(x => pages(x, 10))), got = res.flatMap(r => r.status === "fulfilled" ? r.value : []);
    if (got.length) { await lock(() => { const a = py.toPy(got); try { eng.set_wide(u, a); } finally { a.destroy(); } }); say("data", {}); }
  } catch (e) { /* the usual chain stays on screen */ } finally { widening = false; say("idle"); }
}
// The Globe tab: news, ships, aircraft and quakes from public sites. Sites that do not answer web apps come through the same relay as Yahoo. No keys are sent.
let globing = false;
async function globe() {
  if (globing) return; globing = true;
  try {
    const todo = JSON.parse(await lock(() => eng.globe_due())), go = async () => {
      for (let j; (j = todo.shift());) {
        const [name, url, direct] = j; let body = null, why = "The site could not be reached";
        for (const u of direct ? [url, "https://proxy.cors.dev/" + url] : ["https://proxy.cors.dev/" + url]) try {
          const r = await fetch(u, { signal: AbortSignal.timeout(25000) }); if (r.ok) { body = new Uint8Array(await r.arrayBuffer()); break; } why = "The site answered with error " + r.status;
        } catch (e) { /* the relay, or the next time */ }
        await lock(() => body ? eng.globe_give(name, body) : eng.globe_fail(name, why));
      }
    };
    await Promise.all([go(), go(), go(), go()]);
  } catch (e) { /* next time */ } finally { globing = false; }
}
async function request({ id, method, url, body }) {
  try {
    await ready;
    if (method === "POST" && url.startsWith("/api/futures-price") && keys) await spot().catch(() => null);   // pair a typed price with QQQ right now
    const [status, type, text] = await lock(async () => { const t = await eng.request(method, url, body || ""); const v = t.toJs(); t.destroy(); return v; });
    say("reply", { id, status, ctype: type, text });
    if (method === "GET" && /^\/api\/analytics\/(surface|iv)\?/.test(url)) widen(new URLSearchParams(url.split("?")[1]).get("underlying"));
    if (url.startsWith("/api/globe")) globe();
    if (method !== "GET") { await live(); await lock(save); }
  } catch (e) { say("reply", { id, status: 500, ctype: "application/json", text: JSON.stringify({ detail: String(e.message || e).slice(-300) }) }); }
}
onmessage = async ({ data: m }) => {
  if (m.type === "keys") { keys = m.keys; await ready; tick(); setInterval(tick, 15000); refresh(true).catch(() => null).then(loop); }
  else if (m.type === "visible") { visible = m.on; if (m.on) tick(); }
  else if (m.type === "request") request(m);
};
ready = start();
ready.catch(e => say("dead", { text: String(e.message || e).slice(-300) }));
