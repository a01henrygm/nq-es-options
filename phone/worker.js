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
async function pages(url) {
  const out = []; let tok = null;
  do {
    const t = await get(url + (tok ? "&page_token=" + encodeURIComponent(tok) : ""));
    out.push(t); tok = JSON.parse(t).next_page_token || null;
  } while (tok && out.length < 40);
  return out;
}
// QQQ's price and the Nasdaq-100 at the same moment. The second is public and gets no keys; if it fails the last NQ relationship is kept.
const index = () => fetch("https://api.hyperliquid.xyz/info", { method: "POST", headers: { "Content-Type": "application/json" }, body: '{"type":"metaAndAssetCtxs","dex":"xyz"}', signal: AbortSignal.timeout(10000) })
  .then(r => r.ok ? r.text() : null).catch(() => null);
const spot = async () => {
  const [t, x] = await Promise.all([get(eng.spot_url()), index()]);
  await lock(() => eng.set_prices(t));
  if (x) await lock(() => { try { eng.set_index(x); } catch (e) { /* an unexpected answer never stops the options data */ } });
};

// the strip at the top: both prices every 15 seconds while the app is open
const live = async () => { if (eng) say("live", { px: JSON.parse(await lock(() => eng.live())) }); };
let ticking = false;
async function tick() {
  if (ticking || !keys || !visible) return; ticking = true;
  try { const x = await index(); if (x) await lock(() => { try { eng.set_index(x); } catch (e) { /* next time */ } }); await live(); } catch (e) { /* next time */ } finally { ticking = false; }
}
async function refresh(force) {
  if (!keys) return;
  const due = force ? ["QQQ", "_SPX"] : JSON.parse(await lock(() => eng.due()));
  if (!due.length) return;
  let changed = false, err = null;
  try { await spot(); } catch (e) { err = e; }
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
  say("idle");
  if (changed) await lock(save);
}
async function loop() {
  if (looping) return; looping = true;
  for (;;) { if (visible && keys) { try { await refresh(false); } catch (e) { say("fail", { status: 1, text: String(e.message || e) }); } } await new Promise(s => setTimeout(s, 5000)); }
}
async function request({ id, method, url, body }) {
  try {
    await ready;
    if (method === "POST" && url.startsWith("/api/futures-price") && keys) await get(eng.spot_url()).then(t => lock(() => eng.set_prices(t))).catch(() => null);   // pair a typed price with QQQ right now
    const [status, type, text] = await lock(async () => { const t = await eng.request(method, url, body || ""); const v = t.toJs(); t.destroy(); return v; });
    say("reply", { id, status, ctype: type, text });
    if (method !== "GET") await lock(save);
  } catch (e) { say("reply", { id, status: 500, ctype: "application/json", text: JSON.stringify({ detail: String(e.message || e).slice(-300) }) }); }
}
onmessage = async ({ data: m }) => {
  if (m.type === "keys") { keys = m.keys; await ready; tick(); setInterval(tick, 15000); refresh(true).catch(() => null).then(loop); }
  else if (m.type === "units") { await ready; await lock(() => eng.use_units(m.to)); await lock(save); await live(); say("data", {}); }
  else if (m.type === "visible") { visible = m.on; if (m.on) tick(); }
  else if (m.type === "request") request(m);
};
ready = start();
ready.catch(e => say("dead", { text: String(e.message || e).slice(-300) }));
