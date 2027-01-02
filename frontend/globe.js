"use strict";
// Globe (1.58.0): the data comes from /api/globe (backend/globe.py), the 3D part from vendor/qglobe.js. Nothing shown here is estimated.
const GBL = [["news", "News", "#FF4D4D"], ["oil", "Oil tankers", "#FF8A1F"], ["gas", "LNG / LPG", "#35D6E8"], ["cargo", "Cargo", "#8A96A3"], ["planes", "Military aircraft", "#F4F4F4"], ["quakes", "Earthquakes", "#C77DFF"], ["chokes", "Straits", "#FFA028"], ["terms", "Oil terminals", "#FFC233"]];
const GBC = { conflict: "#FF6B6B", energy: "#FFC233", policy: "#6FB4FF", disaster: "#D19BFF", world: "#C9D1D9" };
const GBP = [["World", 22, 50, 3.8], ["Persian Gulf", 26.3, 54, 1.27], ["Hormuz", 26.3, 56.5, 1.1], ["Red Sea", 20, 39, 1.55], ["Singapore", 2.4, 102.5, 1.25], ["Europe", 54, 8, 1.45], ["US Gulf", 27.5, -91, 1.35], ["US", 38, -97, 2.2]];
const GB = { g: null, d: null, t: null, at: 0, pick: null, busy: false };
const gbT = t => new Date(t * 1000).toLocaleString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit", ...(Date.now() / 1000 - t > 43200 ? { month: "short", day: "numeric" } : {}) });
const gbS = t => new Date(t * 1000).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit", second: "2-digit" });
const gbUrl = u => /^https?:\/\//.test(u || "") ? esc(u) : "";
const gbLib = () => window.QGlobe ? Promise.resolve() : GB.lib = GB.lib || new Promise((ok, no) => { const s = document.createElement("script"); s.src = "vendor/qglobe.js"; s.onload = ok; s.onerror = () => { GB.lib = null; s.remove(); no({ msg: "The 3D globe could not be loaded. Refresh the page." }); }; document.head.appendChild(s); });
const gbOn = k => !(S.gbOff || []).includes(k);

function gbPins(news) {                                      // stories at the same place share one pin: the newest decides its colour, more stories make it bigger
  const by = new Map(); news.forEach(n => { const k = n.place + n.area, e = by.get(k); e ? e.n++ : by.set(k, { ...n, n: 1 }); });
  return [...by.values()].slice(0, 140).map(e => ({ ...e, size: (e.area ? 1.5 : .85) + Math.min(.9, Math.log2(e.n) * .22) }));
}
function gbPick(p, fly) {
  const el = $("gb_pick"); if (!el || !GB.g) return; GB.pick = p;
  if (!p) { GB.g.pick(null); el.innerHTML = `<h3>Selected</h3><p class="dim">Tap a ship, a plane, a story or a quake.</p>`; return; }
  const r = p.row, rows = (a) => `<dl>${a.filter(x => x[1] != null && x[1] !== "").map(([k, v]) => `<div><dt>${k} </dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`, hd = r.hdg == null ? null : Math.round(r.hdg) + "°";
  if (p.what === "ship") {
    const kind = { oil: r.type ? "oil" : "tanker", gas: "gas", cargo: "cargo" }[r.kind];
    el.innerHTML = `<h3>Selected ship</h3><b>${esc(r.name || "Ship " + r.id)}</b>${rows([["Type", r.type || { oil: "Tanker", gas: "Gas tanker", cargo: "Cargo" }[r.kind]], ["Flag", r.flag], ["Speed", r.sog == null ? null : fmt(r.sog, 1) + " kn"], ["Heading", hd], ["Says it is going to", r.to], ["Draft", r.draft ? fmt(r.draft, 1) + " m" : null], ["Size", r.dwt ? fmt(r.dwt) + " dwt" : null], ["Length", r.length ? fmt(r.length) + " m" : null]])}<p class="dim">Position reported ${gbS(r.t)} ET, from ${esc(r.src)}</p>`;
    GB.g.pick({ fleet: p.fleet, id: r.id, top: r.name || "Ship " + r.id, bot: [kind, r.sog == null ? "" : fmt(r.sog, 1) + " kn"].filter(Boolean).join(", ") });
  } else if (p.what === "planes") {
    el.innerHTML = `<h3>Selected aircraft</h3><b>${esc(r.name)}</b>${rows([["Type", r.type], ["Altitude", r.alt == null ? null : fmt(r.alt) + " ft"], ["Speed", r.gs == null ? null : fmt(r.gs) + " kn"], ["Heading", hd]])}<p class="dim">Position reported ${gbS(r.t)} ET</p>`;
    GB.g.pick({ fleet: "planes", id: r.id, top: r.name, bot: r.type });
  } else if (p.what === "quakes") {
    el.innerHTML = `<h3>Earthquake</h3><b>Magnitude ${fmt(r.mag, 1)}</b><p>${esc(r.place)}</p><p class="dim">${gbT(r.t)} ET. ${gbUrl(r.url) ? `<a href="${gbUrl(r.url)}" target="_blank" rel="noopener">USGS page</a>` : ""}</p>`;
    GB.g.pick({ lat: r.lat, lon: r.lon, top: "M " + fmt(r.mag, 1), bot: "" });
  } else {
    const all = GB.d.news.filter(n => n.place === r.place && n.area === r.area).slice(0, 6);
    el.innerHTML = `<h3>${esc(r.place)}</h3>${all.map(n => `<p>${gbUrl(n.url) ? `<a href="${gbUrl(n.url)}" target="_blank" rel="noopener">${esc(n.title)}</a>` : esc(n.title)}<br><span class="dim">${esc(n.source)}, ${gbT(n.t)} ET</span></p>`).join("")}${r.area ? `<p class="dim">The story only names ${esc(r.place)}, so the ring marks the whole area, not an exact spot.</p>` : ""}`;
    GB.g.pick({ lat: r.lat, lon: r.lon, top: r.place, bot: "" });
  }
  if (fly) GB.g.go(r.lat, r.lon, r.area ? 1.9 : 1.25);
}
function gbFill(d) {
  const nw = d.news || [], n = k => d.ships.filter(s => s.kind === k).length, count = { news: nw.length, oil: n("oil"), gas: n("gas"), cargo: n("cargo"), planes: d.planes.length, quakes: d.quakes.length };
  GBL.forEach(([k]) => { const e = $("gb_n_" + k); if (e) e.textContent = count[k] == null ? "" : fmt(count[k]); });
  $("gb_px").innerHTML = d.prices.map(p => `<span>${esc(p.name)} <b>${fmt(p.price, p.name === "NAT GAS" ? 3 : 2)}</b> ${p.change == null ? "" : `<span class="${p.change >= 0 ? "up" : "dn"}">${p.change >= 0 ? "+" : ""}${fmt(p.change, 2)}%</span>`} ${gbT(p.t)}</span>`).join("") || `<span>Oil and gold prices are loading.</span>`;
  $("gb_str").innerHTML = `<tr><th>Strait</th><th>Ships seen now</th><th>Tankers a day</th><th>All ships a day</th><th>Tankers vs a year ago</th><th>Counted through</th></tr>` + (d.straits.map((s, i) => `<tr><td><button data-gbs="${i}">${esc(s.name)}</button></td><td class="num">${fmt(d.ships.filter(x => Math.abs(x.lat - s.lat) < 1.2 && Math.abs(x.lon - s.lon) < 1.4).length)}</td><td class="num">${fmt(s.tankers, 1)}</td><td class="num">${fmt(s.ships, 1)}</td><td class="num">${s.year == null ? "-" : (s.year > 0 ? "+" : "") + s.year + "%"}</td><td class="num">${esc(new Date(s.day + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric" }))}</td></tr>`).join("") || '<tr><td colspan="6" class="dim">The counts are loading.</td></tr>');
  $("gb_str").querySelectorAll("[data-gbs]").forEach(b => b.onclick = () => { const s = d.straits[+b.dataset.gbs]; GB.g.go(s.lat, s.lon, 1.14); });
  const top = $("gb_wire").scrollTop;
  $("gb_wire").innerHTML = nw.slice(0, 120).map((x, i) => `<button class="gbn" data-gbn="${i}" style="--c:${GBC[x.kind]}"><small><b>${esc(x.kind.toUpperCase())}</b><span>${esc(x.place)}</span><i>${gbT(x.t)}</i></small>${esc(x.title)}</button>`).join("") || `<p class="dim">Headlines are loading.</p>`;
  $("gb_wire").scrollTop = top;
  $("gb_wire").querySelectorAll("[data-gbn]").forEach(b => b.onclick = () => { S.touch = Date.now(); gbPick({ what: "news", row: nw[+b.dataset.gbn] }, true); });
  $("gb_src").innerHTML = d.sources.map(s => `<span>${esc(s.name)}</span><b class="${s.at == null && !s.waiting ? "bad" : ""}" title="${esc(s.error || "")}">${s.at ? gbS(s.at) : s.waiting ? "loading" : esc(s.error || "no answer")}</b>`).join("");
  $("gb_cr").textContent = "Data: " + d.credits.join(", ") + ", BBC, Al Jazeera, The Guardian, NYT, CNBC, Yahoo Finance.";
  const rp = $("gb_replay"), past = d.since && d.now - d.since > 900; rp.disabled = !past && !GB.g.replaying;
  if (!GB.g.replaying) $("gb_clock").textContent = `${gbS(d.now)} ET`;
}
async function gbPull() {
  if (GB.busy || !GB.g || !$("gb_gl")) return; GB.busy = true;
  try {
    const p = GB.pick && GB.pick.what === "ship" ? GB.pick.row.id : null, d = await api("/globe", { pick: p });
    if (!$("gb_gl") || !GB.g) return;
    if (!d.available) { $("gb_msg").textContent = d.reason; return; }
    GB.at = Date.now(); d.pins = gbPins(d.news); d.straits.forEach(s => { s.note = `${fmt(s.tankers, s.tankers < 10 && s.tankers % 1 ? 1 : 0)} tankers a day`; s.top = ["Hormuz", "Suez"].includes(s.name); });
    GB.d = d; GB.g.set(d); $("gb_msg").textContent = ""; gbFill(d);
    if (GB.pick && GB.pick.fleet) { const r = (GB.pick.fleet === "planes" ? d.planes : d.ships).find(x => x.id === GB.pick.row.id); if (r) gbPick({ ...GB.pick, fleet: GB.pick.what === "ship" ? r.kind : "planes", row: r }); }
  } catch (e) { if ($("gb_msg") && !GB.d) $("gb_msg").textContent = e.msg || "The globe's data did not load. Trying again."; } finally { GB.busy = false; }
}
Object.assign(R, {
  async globe() {
    if ($("gb_gl") && GB.g) { if (Date.now() - GB.at > 14000) await gbPull(); return; }        // the 20-second refresh never rebuilds the globe
    if (GB.g) { GB.g.stop(); GB.g = null; } GB.d = null; GB.pick = null; clearInterval(GB.t);
    $("view").innerHTML = `<div class="panel"><h2>Globe</h2>
      <div class="gb"><div class="gb-main"><div class="gb-px" id="gb_px"></div>
        <div class="gb-bar">${GBL.map(([k, n, c]) => `<button data-gbl="${k}" aria-pressed="${gbOn(k)}" style="--c:${c}"><i></i>${n} <span class="dim" id="gb_n_${k}"></span></button>`).join("")}</div>
        <div class="gb-stage"><canvas id="gb_gl" role="img" aria-label="3D globe with ships, aircraft and news"></canvas><canvas id="gb_ov" aria-hidden="true"></canvas><p class="gb-hint" id="gb_hint">Tap the globe to zoom</p><p class="gb-msg" id="gb_msg">Loading the globe...</p>
          <div class="gb-mode"><button id="gb_live" aria-pressed="true">LIVE</button><button id="gb_replay" aria-pressed="false" disabled>REPLAY 24H</button><span id="gb_clock"></span></div>
        </div>
        <div class="gb-go" id="gb_go">${GBP.map(([n], i) => `<button data-gbp="${i}">${n}</button>`).join("")}</div>
        <div class="gb-sec"><h3>Oil chokepoints</h3><div class="scroll"><table id="gb_str"></table></div><p class="hint">Ships seen now: within about 75 miles, where free receivers hear them. Tankers and ships a day: IMF PortWatch, average of the last seven days counted.</p></div></div>
        <div class="gb-side"><div class="gb-sec gb-pick" id="gb_pick"></div><div class="gb-sec" style="border:0;padding-bottom:4px"><h3 style="margin:0">News wire</h3></div><div class="gb-wire" id="gb_wire"></div>
          <div class="gb-sec" style="border-top:1px solid var(--line2)"><h3>Last update, ET</h3><div class="gb-src" id="gb_src"></div><p class="hint" id="gb_cr"></p></div></div></div></div>`;
    if (innerWidth > 860) document.querySelector(".gb-stage").appendChild($("gb_go"));
    await gbLib(); if (!$("gb_gl")) return;
    try { GB.g = QGlobe.mount($("gb_gl"), $("gb_ov"), { on: Object.fromEntries(GBL.map(([k]) => [k, gbOn(k)])), onPick: p => { S.touch = Date.now(); gbPick(p); }, onArm: on => { if ($("gb_hint")) $("gb_hint").hidden = on; }, onTime: t => { if ($("gb_clock")) $("gb_clock").textContent = gbT(t) + " ET"; } }); }
    catch (e) { $("gb_msg").textContent = "This device could not start 3D graphics. The news, straits and times still work."; GB.g = new Proxy({}, { get: (_, k) => k === "replaying" ? false : () => null }); }
    const mode = rp => { $("gb_live").setAttribute("aria-pressed", !rp); $("gb_replay").setAttribute("aria-pressed", rp); };
    $("gb_live").onclick = () => { GB.g.live(); mode(false); if (GB.d) $("gb_clock").textContent = `${gbS(GB.d.now)} ET`; };
    $("gb_replay").onclick = () => { if (!GB.d || !GB.d.since) return; GB.g.replay(Math.max(GB.d.since, GB.d.now - 86400), GB.d.now); mode(true); };
    document.querySelectorAll("[data-gbl]").forEach(b => b.onclick = () => { const k = b.dataset.gbl, off = new Set(S.gbOff || []); off.has(k) ? off.delete(k) : off.add(k); S.gbOff = [...off]; saveUI(); b.setAttribute("aria-pressed", gbOn(k)); GB.g.show(k, gbOn(k)); });
    document.querySelectorAll("[data-gbp]").forEach(b => b.onclick = () => { const p = GBP[+b.dataset.gbp]; GB.g.go(p[1], p[2], innerWidth < 600 && p[0] === "World" ? 5.1 : p[3]); });
    gbPick(null); await gbPull();
    let n = 0; GB.t = setInterval(() => { if (!$("gb_gl")) { clearInterval(GB.t); if (GB.g) { GB.g.stop(); GB.g = null; } return; } if (!document.hidden && (++n < 8 || n % 5 === 0)) gbPull(); }, 3000);      // quick while the first answers come in, then every 15 seconds
  },
});
