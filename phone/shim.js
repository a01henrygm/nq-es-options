// Loaded before the page's own scripts: sends every /api/ request to the engine on this phone and asks for the Alpaca keys once.
(function () {
  const w = new Worker("./worker.js", { type: "module" }), wait = new Map(), real = window.fetch.bind(window);
  const seen = new Map();
  let n = 0, up = false, got = false;
  const $id = i => document.getElementById(i);
  const load = () => { try { return JSON.parse(localStorage.getItem("qdata.alpaca") || "null"); } catch (e) { return null; } };
  window.fetch = async (input, o = {}) => {
    const url = typeof input === "string" ? input : input.url;
    if (!url.startsWith("/api/")) return real(input, o);
    if (url.startsWith("/api/desktop/")) return new Response("{}", { status: 404 });
    const method = o.method || "GET", fresh = url.startsWith("/api/globe"), hit = method === "GET" && !fresh && seen.get(url);
    if (method !== "GET") seen.clear();
    // the data changes every 2 minutes, so an answer is reused until new data arrives or something is saved (saves battery, tabs open at once)
    const p = hit && Date.now() - hit.at < 110000 ? hit.p : new Promise(ok => { const id = ++n; wait.set(id, ok); w.postMessage({ type: "request", id, method, url, body: typeof o.body === "string" ? o.body : "" }); });
    if (method === "GET" && !fresh && p !== (hit && hit.p)) seen.set(url, { p, at: Date.now() });
    const m = await p;
    if (method !== "GET") seen.clear(); else if (m.status !== 200) seen.delete(url);
    return new Response(m.text, { status: m.status, headers: { "content-type": m.ctype } });
  };
  function bar(text, bad) {
    if (!document.body) return;
    let b = $id("qpbar"); if (!b) { b = document.createElement("div"); b.id = "qpbar"; document.body.appendChild(b); }
    b.className = bad ? "bad" : ""; b.textContent = text || ""; b.hidden = !text;
  }
  function liveBar(p) {
    let b = $id("qplive"); const at = $id("monitor");
    if (!b) { if (!at) return; b = document.createElement("div"); b.id = "qplive"; at.before(b); }
    const at12 = p.t && new Date(p.t * 1000).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" });
    b.innerHTML = p.nq == null ? "<span>NQ futures</span><i>Waiting for a real NQ quote</i>"
      : `<span>NQ futures</span><b>${Number(p.nq).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</b><i class="${p.age > 1800 ? "old" : ""}">traded at ${at12} ET</i>`;
  }
  const page = () => { if (typeof render === "function" && !document.querySelector("#qpsheet")) render(); };
  w.onmessage = ({ data: m }) => {
    if (m.type === "reply") { const f = wait.get(m.id); wait.delete(m.id); if (f) f(m); }
    else if (m.type === "live") liveBar(m.px);
    else if (m.type === "ready") { up = true; bar(""); const k = load(); if (k) w.postMessage({ type: "keys", keys: k }); }
    else if (m.type === "stage") { if (!got || !up) bar(m.text + "..."); }
    else if (m.type === "data") { seen.clear(); if (typeof api === "function") api("/status").then(setState).catch(() => null); page(); if (!got) { got = true; bar(""); } }
    else if (m.type === "idle") { if (!$id("qpbar") || !$id("qpbar").className) bar(""); }
    else if (m.type === "fail") { seen.clear(); bar(m.text, true); setTimeout(() => bar(""), 12000); if ([401, 403].includes(m.status)) keysSheet(m.text); }
    else if (m.type === "dead") bar("Q DATA could not start: " + m.text, true);
  };
  document.addEventListener("visibilitychange", () => w.postMessage({ type: "visible", on: !document.hidden }));
  function sheet(html) {
    const old = $id("qpsheet"); if (old) old.remove();
    const s = document.createElement("div"); s.id = "qpsheet"; s.innerHTML = `<div class="qpin">${html}</div>`; document.body.appendChild(s); return s;
  }
  const close = () => { const s = $id("qpsheet"); if (s) s.remove(); };
  function keysSheet(err) {
    const have = load();
    sheet(`<h2>Connect Alpaca</h2><p>Q DATA uses your free Alpaca account for options data.</p>
      <ol><li>Sign up at <a href="https://app.alpaca.markets/signup" target="_blank" rel="noopener">app.alpaca.markets</a> with your email.</li><li>Open <b>Paper trading</b>, then make <b>API keys</b>.</li><li>Copy both keys here.</li></ol>
      <p class="qperr" id="qp_err">${err ? "Alpaca did not accept those keys. Use the Paper trading keys." : ""}</p>
      <label>API key<input id="qp_id" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false"></label>
      <label>Secret key<input id="qp_sec" type="password" autocomplete="off"></label>
      <button class="go" id="qp_ok">Connect</button>${have ? '<button id="qp_no">Cancel</button>' : ""}
      <p class="hint">The keys are kept on this iPhone and sent only to Alpaca.</p>`);
    $id("qp_ok").onclick = () => {
      const k = { id: $id("qp_id").value.trim(), secret: $id("qp_sec").value.trim() };
      if (!k.id || !k.secret) { $id("qp_err").textContent = "Both keys are needed."; return; }
      if (!/^PK/.test(k.id)) { $id("qp_err").textContent = "That is not a Paper trading key (those start with PK)."; return; }
      localStorage.setItem("qdata.alpaca", JSON.stringify(k)); close(); got = false; bar(up ? "Connecting to Alpaca..." : "Starting the engine...");
      if (up) w.postMessage({ type: "keys", keys: k });
    };
    if (have) $id("qp_no").onclick = close;
  }
  window.QPHONE = { keys: () => keysSheet() };
  addEventListener("DOMContentLoaded", () => { bar("Starting the engine..."); if (!load()) keysSheet(); });
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("./sw.js").catch(() => null);
})();
