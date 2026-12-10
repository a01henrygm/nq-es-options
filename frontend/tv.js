"use strict";
// TradingView tab and level-change alerts.
// Paste-in indicators: Q DATA GEX (gamma levels), Q DATA Levels (everything else) and Q DATA All Tabs (both in one, rebuilt in 1.25.0). Add each script to TradingView once;
// when levels change, Q DATA alerts (banner here, plus a desktop notification and sound from the desktop app), then copy and paste.
// Per-kind show / color choices are saved in this browser (localStorage "nqes.tv2") and travel with the copied levels.
const TV2 = (() => { try { return Object.assign({ kinds: {}, copied: {} }, JSON.parse(localStorage.getItem("nqes.tv2") || "{}")); } catch (e) { return { kinds: {}, copied: {} }; } })();
const TVW = { last: 0, desktop: null, started: false };
function tv2Save() { try { localStorage.setItem("nqes.tv2", JSON.stringify(TV2)); } catch (e) { /* private window */ } }
const TVNAME = { gex: "Q DATA GEX", lv: "Q DATA Levels" }, TVBTN = { gex: "Copy GEX levels", lv: "Copy Levels" };
async function tvFetch(path, params, body) {
  const qs = new URLSearchParams(Object.entries(Object.assign({}, params, S.src ? { source: S.src } : {})).filter(([, v]) => v != null && v !== "")).toString();
  const r = await fetch("/api" + path + "?" + qs, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => null);
  if (!r.ok) { const d = j && j.detail; throw { status: r.status, msg: (d && d.reason) || (typeof d === "string" ? d : "Request failed") }; }
  return j;
}
const tvLevels = ind => tvFetch("/tv/levels", { underlying: S.u, ind }, { prefs: { kinds: TV2.kinds } });

// ---- 1.33.0: GEX and Key levels for the index AND its ETF (NDX + QQQ, or SPX + SPY) from this one tab, no symbol switching ----
const TVPAIRS = [["_NDX", "QQQ"], ["_SPX", "SPY"]];
function tvPair() {
  const have = new Set([...(($("u") || {}).options || [])].map(o => o.value));
  const pr = TVPAIRS.find(p => p.includes(S.u)) || TVPAIRS[0];
  return pr.filter(x => have.has(x) || x === S.u);
}
const tvNice = u => String(u || "").replace(/^_/, "");
async function tvQuickCopy(u, kind, btn) {
  const old = btn.textContent; btn.disabled = true; btn.textContent = "Copying...";
  try {
    let r;
    if (kind === "gex") r = await tvFetch("/tv/levels", { underlying: u, ind: "gex" }, { prefs: { kinds: TV2.kinds } });
    else r = await tvFetch("/tv/keylevels/levels", Object.assign({ underlying: u, convention: "standard", method: "auto", top: S.lvtop, by_expiry: S.lvexp, mid: S.lvmid, moves: S.lvmov,
      categories: [...S.cats].join(",") }, selParams()), { prefs: { kinds: TV2.kinds } });
    try { await copyText(r.text); } catch (e) { showText(`${tvNice(u)} ${kind === "gex" ? "GEX" : "Key levels"}`, r.text); }
    TV2.copied[u + ":" + (kind === "gex" ? "gex" : "kl")] = Date.now(); tv2Save();
    btn.textContent = `Copied ${r.levels} ${tvNice(u)} levels`;
    const h = document.getElementById("tvq_" + u.replace(/\W/g, "") + "_" + kind);
    if (h) h.textContent = `${r.mapped ? "NQ/ES points (estimated)" : tvNice(u) + " units: save a basis on Key levels"}, data ${new Date(r.data_as_of).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false })} ET`;
  } catch (e) { btn.textContent = old; alert(`Could not copy ${tvNice(u)} ${kind === "gex" ? "GEX" : "Key levels"}: ` + (e.msg || e.message)); }
  setTimeout(() => { btn.disabled = false; btn.textContent = old; }, 5000);
}
function tvQuickPanel() {
  const pr = tvPair();
  const at = (u, k) => { const c = TV2.copied[u + ":" + k]; return c ? new Date(c).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false }) : "not yet"; };
  const col = u => `<div class="tvqcol"><h3 style="margin:0 0 6px">${esc(tvNice(u))}</h3>
      <div class="actions"><button class="go" data-q="${esc(u)}" data-k="gex">Copy ${esc(tvNice(u))} GEX</button><button data-q="${esc(u)}" data-k="kl">Copy ${esc(tvNice(u))} Key levels</button></div>
      <p class="hint" style="margin:4px 0 0">You copied GEX ${at(u, "gex")}, Key levels ${at(u, "kl")}. <span id="tvq_${u.replace(/\W/g, "")}_gex"></span> <span id="tvq_${u.replace(/\W/g, "")}_kl"></span></p></div>`;
  return `<div class="panel tvcard"><h2>${pr.map(tvNice).join(" + ")}: GEX and Key levels</h2>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px">${pr.map(col).join("")}</div>
      <p class="hint">Both symbols from here, no switching. On TradingView add Q DATA GEX and Q DATA Key Levels twice (one copy for ${esc(tvNice(pr[0]))}, one for ${esc(tvNice(pr[1] || ""))}) and paste each into its own copy. ${esc(tvNice(pr[1] || ""))} levels are converted to futures points and tagged "${esc(tvNice(pr[1] || ""))}" on their labels so you can tell them apart.</p></div>`;
}
// ---- 1.34.0: one combined indicator per ticker (Q DATA NDX, Q DATA QQQ, Q DATA SPX): GEX + Key levels + All Tabs in one paste-in ----
const TVCOMBO = [["NDX", "_NDX"], ["QQQ", "QQQ"], ["SPX", "_SPX"]];
function comboList() {
  const have = new Set([...(($("u") || {}).options || [])].map(o => o.value));
  return TVCOMBO.filter(([, u]) => have.has(u) || u === S.u);
}
async function comboCopy(t, btn) {
  const old = btn.textContent; btn.disabled = true; btn.textContent = "Copying...";
  try {
    const r = await tvFetch("/tv/combo/levels", Object.assign({ ticker: t, convention: "standard", method: "auto", top: S.lvtop, by_expiry: S.lvexp, mid: S.lvmid, moves: S.lvmov,
      categories: [...(S.cats || [])].join(",") }, typeof selParams === "function" ? selParams() : {}), { prefs: { kinds: TV2.kinds } });
    try { await copyText(r.text); } catch (e) { showText(`Levels for Q DATA ${t}`, r.text); }
    TV2.copied["combo:" + t] = Date.now(); tv2Save();
    btn.textContent = `Copied ${r.levels} ${t} levels`;
    const h = document.getElementById("tvc_" + t);
    if (h) h.textContent = `${r.mapped ? (t === "SPX" ? "ES" : "NQ") + " points (estimated)" : t + " units: save a basis on Key levels"}, data ${new Date(r.data_as_of).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false })} ET${r.cut ? `, ${r.cut} far levels left out to fit` : ""}.`;
  } catch (e) { btn.textContent = old; alert(`Could not copy the ${t} levels: ` + (e.msg || e.message)); }
  setTimeout(() => { btn.disabled = false; btn.textContent = old; }, 5000);
}
async function comboScript(t, btn, dl) {
  try {
    const r = await tvFetch("/tv/combo/script", { ticker: t });
    if (dl) { download(r.filename, r.code); btn.textContent = "Downloaded"; return; }
    try { await copyText(r.code); btn.textContent = "Copied the indicator"; } catch (e) { showText(r.title, r.code); }
  } catch (e) { alert(`Could not get Q DATA ${t}: ` + (e.msg || e.message)); }
}
// 1.38.0: Q DATA Day Map - every GEX strike, the key levels of the day and the straddle; reads the combined copy
async function dayMapScript(btn, dl) {
  try {
    const r = await tvFetch("/tv/daymap/script", {});
    if (dl) { download(r.filename, r.code); btn.textContent = "Downloaded"; return; }
    try { await copyText(r.code); btn.textContent = "Copied the indicator"; } catch (e) { showText(r.title, r.code); }
  } catch (e) { alert("Could not get Q DATA Day Map: " + (e.msg || e.message)); }
}
function tvComboPanel() {
  const list = comboList();
  if (!list.length) return "";
  const at = t => { const c = TV2.copied["combo:" + t]; return c ? new Date(c).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false }) : "not yet"; };
  const col = ([t]) => `<div class="tvqcol"><h3 style="margin:0 0 6px">Q DATA ${t}</h3>
      <div class="actions"><button class="go" data-cc="${t}">Copy ${t} combined</button></div>
      <p class="hint" style="margin:4px 0 0">You copied: ${at(t)}. <span id="tvc_${t}"></span></p>
      <details class="adv"><summary>Once: add Q DATA ${t} to TradingView</summary><div class="body"><div class="actions"><button data-cs="${t}">Copy the indicator</button><button data-csdl="${t}">Download .pine</button></div></div></details></div>`;
  return `<div class="panel tvcard"><h2>Combined: one indicator per ticker</h2>
      <p class="dim" style="margin:0 0 6px">Each one holds that ticker's GEX levels, Key levels and every All Tabs section in one paste-in, named for the ticker. GEX levels are zones everywhere; every other level (expected move, OI, HOD / LOD...) is a zone only when it is decently close to price, and a small tight zone when it is very close. Each indicator only accepts its own ticker's levels.</p>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px">${list.map(col).join("")}</div>
      <p class="hint">Add each indicator once, then paste its own copy into its first setting. QQQ levels are converted to NQ points and SPX to ES points, like the others.</p>
      <div style="margin-top:10px;padding-top:10px;border-top:1px solid var(--line, #e2e8f0)"><h3 style="margin:0 0 4px">Q DATA Day Map</h3>
      <p class="dim" style="margin:0 0 6px">The clean one: every GEX strike as bars, only the key levels of the day (flips, walls, HOD / LOD, projected HOD / LOD, stacks, your levels) and the straddle drawn as a band, with how much of it today's move has used. It takes the same copy as above (Copy NDX combined, or QQQ / SPX), so one copy feeds both.</p>
      <details class="adv"><summary>Once: add Q DATA Day Map to TradingView</summary><div class="body"><div class="actions"><button data-dm="1">Copy the indicator</button><button data-dmdl="1">Download .pine</button></div></div></details></div></div>`;
}
// ---- 1.43.0: Q DATA Pro - one clean indicator, a paste box per symbol, each box only draws on its own chart ----
const PROCHART = { NDX: "NQ / MNQ", QQQ: "NQ / MNQ (converted)", SPX: "ES / MES" };
async function proCopy(t, btn) {
  const old = btn.textContent; btn.disabled = true; btn.textContent = "Copying...";
  try {
    const r = await tvFetch("/tv/pro/levels", { ticker: t }, {});
    try { await copyText(r.text); } catch (e) { showText(`Q DATA Pro: ${t} levels`, r.text); }
    TV2.copied["pro:" + t] = Date.now(); tv2Save();
    btn.textContent = `Copied ${r.levels} ${t} levels`;
    const h = document.getElementById("tvp_" + t);
    if (h) h.innerHTML = `Draws on <b>${esc(r.roots)}</b> only. Data ${new Date(r.data_as_of).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false })} ET.<br>`
      + Object.entries(r.counts || {}).map(([k, n]) => `<span class="pchip">${esc((r.layers || {})[k] || k)} <b>${n}</b></span>`).join(" ");
  } catch (e) { btn.textContent = old; alert(`Could not copy the ${t} levels: ` + (e.msg || e.message)); }
  setTimeout(() => { btn.disabled = false; btn.textContent = old; }, 5000);
}
async function proScript(btn, dl) {
  try {
    const r = await tvFetch("/tv/pro/script", {});
    if (dl) { download(r.filename, r.code); btn.textContent = "Downloaded"; return; }
    try { await copyText(r.code); btn.textContent = "Copied the indicator"; } catch (e) { showText(r.title, r.code); }
  } catch (e) { alert("Could not get Q DATA Pro: " + (e.msg || e.message)); }
}
function tvProPanel() {
  const list = comboList();
  if (!list.length) return "";
  const at = t => { const c = TV2.copied["pro:" + t]; return c ? new Date(c).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false }) : "not yet"; };
  const box = { NDX: 1, QQQ: 2, SPX: 3 };
  const col = ([t]) => `<div class="tvqcol procol"><div class="prohead"><span class="fk">BOX ${box[t] || 4}</span><b>${t}</b><span class="dim">${esc(PROCHART[t] || "")}</span></div>
      <div class="actions"><button class="go" data-pc="${t}">Copy ${t}</button></div>
      <p class="hint" style="margin:4px 0 0">Last copy: ${at(t)}. <span id="tvp_${t}"></span></p></div>`;
  return `<div class="panel tvcard pro"><h2>Q DATA Pro <span class="newtag">NEW</span></h2>
      <p class="dim" style="margin:0 0 8px">One clean indicator with a paste box per symbol. A box only draws on its own chart (NDX and QQQ on NQ, SPX on ES), so you can paste all three and nothing shows up on the wrong chart.
      Layers: gamma flip, expected move 1 / 2 / 3 SD (no straddle), call and put wall zones, 0DTE call and put walls, GEX zones, the biggest GEX strikes (only those get a zone and label),
      charm, vanna, activity stacks of 5+, stack zones, the heaviest volume strikes, the 8 newest volume strikes, projected HOD / LOD and quant targets (playbook targets and Monte Carlo HOD / LOD), plus the live high and low of day from the chart. Each one has its own switch.
      Zones that overlap (NDX and QQQ together) are merged into one zone with one label. <b>1.44.0: re-add the indicator once</b> (Copy the indicator below), then paste fresh copies.</p>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">${list.map(col).join("")}</div>
      <details class="adv"><summary>Once: add Q DATA Pro to TradingView</summary><div class="body"><div class="actions"><button data-ps="1">Copy the indicator</button><button data-psdl="1">Download .pine</button></div>
        <p class="hint">Pine Editor &gt; new script &gt; select all &gt; paste &gt; Save &gt; Add to chart. Then paste each copy into its box (Box 1 NDX, Box 2 QQQ, Box 3 SPX). Add the same indicator on your ES chart too: it shows only the SPX box there.</p></div></details></div>`;
}
// GEX levels of an earlier day, for backtesting on TradingView (1.29.0)
async function tvCopyDay(day, btn) {
  if (!day) return;
  try {
    const r = await tvFetch("/tv/levels", { underlying: S.u, ind: "gex", day }, { prefs: { kinds: TV2.kinds } });
    try { await copyText(r.text); btn.textContent = `Copied ${day} (${r.levels + r.history} levels)`; }
    catch (e) { showText(`GEX levels for ${day}`, r.text); }
    const h = document.getElementById("tvdayhint");
    if (h) h.textContent = `${day}: ${r.exact ? "exactly what Q DATA showed that day" : "an older day, so no zones or HOLD / BREAK reads were saved"}. Prices: ${r.prices}.`;
  } catch (e) { alert(`Could not build the GEX levels for ${day}: ` + (e.msg || e.message)); }
}
async function tvCopy(ind, btn) {
  try {
    const r = await tvLevels(ind);
    try { await copyText(r.text); if (btn) btn.textContent = `Copied ${r.levels} levels`; }
    catch (e) { showText(`Levels for ${TVNAME[ind]}`, r.text); }
    TV2.copied[S.u + ":" + ind] = Date.now(); tv2Save();
    return r;
  } catch (e) { alert(`Could not build the ${TVNAME[ind]} levels: ` + (e.msg || e.message)); }
}
async function tvScriptCopy(ind, btn, dl) {
  try {
    const r = await tvFetch("/tv/script", { ind });
    if (dl) { download(r.filename, r.code); btn.textContent = "Downloaded"; return; }
    try { await copyText(r.code); btn.textContent = "Copied the indicator"; } catch (e) { showText(r.title, r.code); }
  } catch (e) { alert("Could not get the indicator: " + (e.msg || e.message)); }
}

// ---- Q DATA All Tabs (classic): every tab's levels in one paste-in indicator ----
async function allCopy(btn) {
  try {
    const r = await tvFetch("/tv/alltabs/levels", { underlying: S.u }, { prefs: { kinds: TV2.kinds } });
    try { await copyText(r.text); if (btn) btn.textContent = `Copied ${r.levels} levels`; }
    catch (e) { showText("Levels for Q DATA All Tabs", r.text); }
    TV2.copied[S.u + ":all"] = Date.now(); tv2Save();
  } catch (e) { alert("Could not build the All Tabs levels: " + (e.msg || e.message)); }
}
async function allScript(btn, dl) {
  try {
    const r = await tvFetch("/tv/alltabs/script", {});
    if (dl) { download(r.filename, r.code); btn.textContent = "Downloaded"; return; }
    try { await copyText(r.code); btn.textContent = "Copied the indicator"; } catch (e) { showText(r.title, r.code); }
  } catch (e) { alert("Could not get the indicator: " + (e.msg || e.message)); }
}

// ---- alerts: a banner on every page, with its own sound per kind of change ----
function tvSound(tier) {
  try {
    const c = new (window.AudioContext || window.webkitAudioContext)();
    const notes = tier === 2 ? [[660, 0], [990, 0.16], [1320, 0.32]] : tier === 1 ? [[880, 0], [880, 0.2]] : [[520, 0]];
    notes.forEach(([f, at]) => { const o = c.createOscillator(), g = c.createGain(); o.type = tier === 2 ? "triangle" : "sine"; o.frequency.value = f; o.connect(g); g.connect(c.destination);
      g.gain.setValueAtTime(0.0001, c.currentTime + at); g.gain.exponentialRampToValueAtTime(0.18, c.currentTime + at + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + at + 0.22);
      o.start(c.currentTime + at); o.stop(c.currentTime + at + 0.25); });
  } catch (e) { /* no audio */ }
}
function tvBanner(evs) {
  const gex = evs.filter(e => e.ind === "gex"), other = evs.filter(e => e.ind !== "gex");
  const tm = e => { try { return new Date(e.data_ts).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false }); } catch (x) { return ""; } };
  const list = evs.slice(0, 6).map(e => `<li><b class="${e.ind === "gex" ? "tvgex" : ""}">${e.ind === "gex" ? "GEX" : "Levels"}</b> ${esc(e.text)} <span class="dim">${tm(e)} ET data</span></li>`).join("");
  const d = document.createElement("div"); d.className = "toastmsg tvalert";
  d.innerHTML = `<button data-x>Close</button><b>${gex.length ? "GEX levels changed" : "Levels changed"} (${evs.length}) ${esc(String(evs[0].underlying || "").replace(/^_/, ""))}</b><ul style="margin:4px 0;padding-left:1.1em">${list}</ul>${evs.length > 6 ? `<span class="dim">+${evs.length - 6} more in the Level log</span><br>` : ""}
    <span class="actions">${gex.length ? `<button class="go" data-c="gex">Copy GEX levels</button>` : ""}${other.length ? `<button class="${gex.length ? "" : "go"}" data-c="lv">Copy Levels</button>` : ""}</span>
    <span class="hint">Then in TradingView: indicator settings &gt; Levels &gt; select all &gt; paste &gt; OK.</span>`;
  d.querySelector("[data-x]").onclick = () => d.remove();
  d.querySelectorAll("[data-c]").forEach(b => b.onclick = () => tvCopy(b.dataset.c, b));
  $("toast").appendChild(d); setTimeout(() => d.remove(), 15 * 60000);
}
async function tvWatchTick() {
  if (!S.u) return;
  if (TVW.desktop === null) { try { TVW.desktop = (await fetch("/api/desktop/info")).ok; } catch (e) { TVW.desktop = false; } }
  try {
    const j = await tvFetch("/tv/events", { since: TVW.last });
    if (TVW.last > 0 && j.events.length) {
      const evs = j.events.filter(e => e.underlying === S.u || !S.u);
      const a = TVW.alerts || {};
      const want = evs.filter(e => a.which === "gex" ? e.tier === 2 : a.which === "important" ? e.tier >= 1 : true);
      if (want.length && a.on !== false) {
        tvBanner(want);
        if (!TVW.desktop && a.sound !== false) tvSound(Math.max(...want.map(e => e.tier)));        // the desktop app plays its own sounds
      }
      if (S.tab === "tv" && !userBusy()) render();
    }
    TVW.last = Math.max(TVW.last, j.last);
  } catch (e) { /* the next tick tries again */ }
}
async function tvWatch() {
  if (TVW.started) return; TVW.started = true;
  try { TVW.alerts = await tvFetch("/tv/alerts", {}); } catch (e) { TVW.alerts = {}; }
  const wait = () => S.u ? tvWatchTick() : setTimeout(wait, 1000);
  wait(); setInterval(tvWatchTick, 20000);
}
setTimeout(tvWatch, 1500);

// ---- the TradingView tab ----
R.tv = async function () {
  if (!S.u) { $("view").innerHTML = note("Pick a symbol first."); return; }
  const [g, l, log, al, dd] = await Promise.all([tvLevels("gex"), tvLevels("lv"), tvFetch("/tv/log", { underlying: S.u }), tvFetch("/tv/alerts", {}), tvFetch("/tv/days", { underlying: S.u, ind: "gex" }).catch(() => ({ days: [] }))]);
  TVW.alerts = al;
  const lastChange = ind => log.events.find(e => e.ind === ind && e.action !== "session");
  const stale = ind => { const c = TV2.copied[S.u + ":" + ind], e = lastChange(ind); return c && e && new Date(e.ts).getTime() > c; };
  const copiedAt = ind => { const c = TV2.copied[S.u + ":" + ind]; return c ? new Date(c).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false }) : "not yet"; };
  const card = (ind, r) => `<div class="panel tvcard"><h2>${TVNAME[ind]}</h2>
      <p class="dim" style="margin:0 0 6px">${ind === "gex" ? "Gamma flips, call / put walls, 0DTE walls, the biggest GEX strikes and GEX zones." : "Open interest, volume, expected move, charm / vanna, dealer delta, new positions, HOD / LOD, stack zones, Game plan setups, VIX day and Quant targets. Heatmap included, off until you switch it on in the indicator."}</p>
      <div class="actions"><button class="go big" data-copy="${ind}">${TVBTN[ind]}</button>${stale(ind) ? `<span class="badge stale">changed since your last copy</span>` : ""}</div>
      <p class="hint">${fmt(r.levels)} levels now${r.history ? `, ${fmt(r.history)} earlier positions (faded on the chart)` : ""}. Data as of ${esc(new Date(r.data_as_of).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false }))} ET (about 15 min delayed). You copied: ${copiedAt(ind)}.${r.mapped ? "" : " No futures price or basis saved, so prices are index units (Key levels tab > Convert)."}${r.cut ? ` ${r.cut} far-away levels left out to fit.` : ""}${r.catching_up ? ` <b>Still replaying today's stored data so every level gets its real start time: wait a minute or two, then copy.</b>` : ""}</p>
      ${ind === "gex" ? `<div class="tvback"><h3 style="margin:10px 0 4px">Backtest: an earlier day's GEX</h3>
        ${dd.days.length ? `<div class="actions"><select id="tvday">${dd.days.map(x => `<option value="${esc(x.day)}">${esc(x.weekday)} ${esc(x.day)} (${fmt(x.levels)}${x.exact ? "" : ", older"})</option>`).join("")}</select>
          <button id="tvdaycopy">Copy GEX levels for this day</button></div>
        <p class="hint" id="tvdayhint">Paste into the same Q DATA GEX indicator. The levels start when they appeared that day and stop at that day's 5 pm ET close, with zones and reads worked out from that day's price. Scroll back to the day, or use TradingView's Bar Replay from that morning. Copy today's again when you're done.</p>`
        : `<p class="hint">No earlier days stored yet. Q DATA saves each day's levels while it runs.</p>`}</div>` : ""}
      <details class="adv"><summary>Once: add ${TVNAME[ind]} to TradingView</summary><div class="body"><div class="actions"><button data-scr="${ind}">Copy the indicator</button><button data-scrdl="${ind}">Download .pine</button></div>
        <p class="hint">Pine Editor &gt; new script &gt; select all &gt; paste &gt; Save &gt; Add to chart. Only again if a Q DATA update says this indicator changed.</p></div></details></div>`;
  const allCard = `<div class="panel tvcard"><h2>Q DATA All Tabs</h2>
      <p class="dim" style="margin:0 0 6px">Everything in one indicator: every GEX section (flips, walls, GEX strikes, GEX zones) and every Levels section (OI, volume, expected move, charm / vanna, dealer delta, new positions, HOD / LOD, stack zones, Game plan, VIX day, Quant targets, heatmap off by default). Each section has its own switch in the indicator's "What to show" settings. Rebuilt in 1.25.0 on the same script as the two above.</p>
      <div class="actions"><button class="go big" data-allcopy>Copy All Tabs levels</button>${stale("gex") || stale("lv") ? `<span class="badge stale">levels changed</span>` : ""}</div>
      <p class="hint">You copied: ${copiedAt("all")}. Use it instead of the two above, or alongside them.</p>
      <details class="adv"><summary>Once: add Q DATA All Tabs to TradingView</summary><div class="body"><div class="actions"><button data-allscr>Copy the indicator</button><button data-allscrdl>Download .pine</button></div>
        <p class="hint">Pine Editor &gt; new script &gt; select all &gt; paste &gt; Save &gt; Add to chart. Then its settings &gt; Levels &gt; paste &gt; OK. If you added the old All Tabs before 1.25.0, remove it and add this one: the old script is gone.</p></div></details></div>`;
  const tm = t => t || "";
  const rows = log.events.slice(0, 120).map(e => `<tr><td class="num">${esc(tm(e.time_et))}</td><td><span class="badge ${e.ind === "gex" ? "tvgexb" : ""}">${e.ind === "gex" ? "GEX" : "Levels"}</span></td><td>${esc(e.text)}</td></tr>`).join("");
  const kinds = [...g.kinds, ...(g.hidden_kinds || [])].map(k => ({ ...k, ind: "GEX" })).concat([...l.kinds, ...(l.hidden_kinds || [])].map(k => ({ ...k, ind: "Levels" })));
  $("view").innerHTML = `<div class="panel pagehead"><h2>TradingView</h2>
      <p style="max-width:90ch">Paste-in indicators: Q DATA GEX and Q DATA Levels, or both in one with Q DATA All Tabs. Add each once, then paste new levels when Q DATA tells you they changed. Each level starts on the candle of the <b>options data time</b> it first appeared; when a level moves, the old spot stays faded with a step to the new price. Levels near price are see-through zones, farther ones thin lines, and every label says what price should do there. Colors are made for a white chart.</p></div>
    ${tvProPanel()}
    ${tvComboPanel()}
    ${tvQuickPanel()}
    <div class="tvgrid">${card("gex", g)}${card("lv", l)}${allCard}</div>
    <div class="panel"><h2>Alerts when levels change</h2>
      <div class="row"><label><span><input type="checkbox" id="tval_on" ${al.on ? "checked" : ""}> Alerts on</span></label>
        <label><span><input type="checkbox" id="tval_snd" ${al.sound ? "checked" : ""}> Sound</span></label>
        <label><span><input type="checkbox" id="tval_pop" ${al.notify ? "checked" : ""}> Desktop notification</span></label>
        <label>Alert on<select id="tval_which"><option value="all">Any level change</option><option value="important">GEX and important levels</option><option value="gex">GEX only</option></select></label></div>
      <p class="hint">One alert per data update, saying what changed (for example "Call wall moved 21,400 -> 21,450"). Three sounds: GEX, other important levels (high / low of day, stack zones, top setups), everything else.
        <button data-test="2">Hear GEX sound</button> <button data-test="1">Important</button> <button data-test="0">Other</button></p></div>
    <div class="panel"><h2>Level log, ${esc(log.day)}</h2><p class="hint" style="margin:0 0 6px">${esc(log.note)}</p>
      <div class="scroll tall"><table><tr><th>Data time (ET)</th><th></th><th>What changed</th></tr>${rows || `<tr><td colspan="3" class="dim">No changes yet today.</td></tr>`}</table></div></div>
    <div class="panel"><details class="adv"><summary>Kinds of level: show or hide, colors</summary><div class="body">
      <p class="hint">Applies to what you copy next. Sections (Walls, Open interest, Heatmap...) can also be switched in each indicator's "What to show" settings.</p>
      <div class="scroll"><table><tr><th>Show</th><th>Color</th><th>Kind</th><th>Indicator</th></tr>
      ${kinds.map(k => `<tr><td><input type="checkbox" data-kon="${esc(k.name)}" ${(TV2.kinds[k.name] || {}).on === false ? "" : "checked"}></td><td><input type="color" data-kcol="${esc(k.name)}" value="${esc((TV2.kinds[k.name] || {}).color || k.color)}"></td><td><b style="color:${esc((TV2.kinds[k.name] || {}).color || k.color)}">${esc(k.name)}</b>${k.key ? ' <span class="dim">(key)</span>' : ""}</td><td class="dim">${k.ind}</td></tr>`).join("")}</table></div>
      <div class="actions"><button id="tvkdef">Back to Q DATA's colors</button></div></div></details></div>`;
  const v = $("view");
  v.querySelectorAll("[data-copy]").forEach(b => b.onclick = async () => { await tvCopy(b.dataset.copy, b); });
  v.querySelectorAll("[data-q]").forEach(b => b.onclick = () => tvQuickCopy(b.dataset.q, b.dataset.k, b));
  v.querySelectorAll("[data-cc]").forEach(b => b.onclick = () => comboCopy(b.dataset.cc, b));
  v.querySelectorAll("[data-pc]").forEach(b => b.onclick = () => proCopy(b.dataset.pc, b));
  v.querySelectorAll("[data-ps]").forEach(b => b.onclick = () => proScript(b, false));
  v.querySelectorAll("[data-psdl]").forEach(b => b.onclick = () => proScript(b, true));
  v.querySelectorAll("[data-cs]").forEach(b => b.onclick = () => comboScript(b.dataset.cs, b, false));
  v.querySelectorAll("[data-csdl]").forEach(b => b.onclick = () => comboScript(b.dataset.csdl, b, true));
  v.querySelectorAll("[data-dm]").forEach(b => b.onclick = () => dayMapScript(b, false));
  v.querySelectorAll("[data-dmdl]").forEach(b => b.onclick = () => dayMapScript(b, true));
  const dc = $("tvdaycopy"); if (dc) dc.onclick = () => tvCopyDay($("tvday").value, dc);
  const ds = $("tvday"); if (ds) ds.onchange = () => { dc.textContent = "Copy GEX levels for this day"; };
  v.querySelector("[data-allcopy]").onclick = e => allCopy(e.target);
  v.querySelector("[data-allscr]").onclick = e => allScript(e.target, false);
  v.querySelector("[data-allscrdl]").onclick = e => allScript(e.target, true);
  v.querySelectorAll("[data-scr]").forEach(b => b.onclick = () => tvScriptCopy(b.dataset.scr, b, false));
  v.querySelectorAll("[data-scrdl]").forEach(b => b.onclick = () => tvScriptCopy(b.dataset.scrdl, b, true));
  $("tval_which").value = al.which;
  const saveAl = async () => { S.touch = Date.now(); TVW.alerts = await tvFetch("/tv/alerts", {}, { on: $("tval_on").checked, sound: $("tval_snd").checked, notify: $("tval_pop").checked, which: $("tval_which").value }); };
  ["tval_on", "tval_snd", "tval_pop", "tval_which"].forEach(id => $(id).onchange = saveAl);
  v.querySelectorAll("[data-test]").forEach(b => b.onclick = async () => { const t = +b.dataset.test; const r = await tvFetch("/tv/alerts/test", { tier: t }, {}); if (!r.desktop) tvSound(t); });
  v.querySelectorAll("[data-kon]").forEach(el => el.onchange = () => { S.touch = Date.now(); TV2.kinds[el.dataset.kon] = Object.assign(TV2.kinds[el.dataset.kon] || {}, { on: el.checked }); tv2Save(); });
  v.querySelectorAll("[data-kcol]").forEach(el => el.onchange = () => { S.touch = Date.now(); TV2.kinds[el.dataset.kcol] = Object.assign(TV2.kinds[el.dataset.kcol] || {}, { color: el.value }); tv2Save(); render(); });
  $("tvkdef").onclick = () => { if (!confirm("Put every kind back to Q DATA's show and color?")) return; TV2.kinds = {}; tv2Save(); render(); };
};
