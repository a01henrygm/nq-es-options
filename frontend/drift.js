"use strict";
// Level drift (1.53.0): every level as a line that moves through the day, price as a plain line on the same clock. No candles, no brightness: only movement.
const DRON = ["gex", "walls", "flip", "charm", "vanna", "dex"];                                 // on until you choose otherwise
Object.assign(R, {
  async drift() {
    const j = await api("/charts/drift", { underlying: S.u, day: S.drD || "", scope: S.drS || "all" });
    const on = new Set(S.drFam || DRON), fams = j.families || [];
    const head = `<div class="row"><label>Day${sel("dr_day", (j.days || []).map(d => [d, d]), j.day || (j.days || [])[0])}</label>
      <label>Expiries${sel("dr_scope", [["all", "All expiries"], ["0dte", "0DTE only"]], S.drS || "all")}</label>
      <label>Show${sel("dr_range", [["0.5", "Close to price"], ["1", "Wider"], ["2.5", "Everything"]], S.drR || "1")}</label></div>`;
    const hook = () => {
      if ($("dr_day")) $("dr_day").onchange = () => { S.drD = $("dr_day").value === (j.days || [])[0] ? "" : $("dr_day").value; S.drI = null; stop(); render(); };
      $("dr_scope").onchange = () => { S.drS = $("dr_scope").value; render(); };
      $("dr_range").onchange = () => { S.drR = $("dr_range").value; delete ZOOM[S.tab + ":" + S.u + ":dr1"]; render(); };
    };
    const stop = () => { clearInterval(window.__drT); window.__drT = null; };
    if (!j.available) { stop(); $("view").innerHTML = `<div class="panel"><h2>Level drift, ${esc(uName(S.u))}</h2>${head}${note(j.reason, true)}</div>`; hook(); return; }
    const T = j.times, P = j.price, last = T.length - 1, show = j.lines.filter(l => on.has(l.fam));
    if (S.drI != null && S.drI >= last) S.drI = null;                                              // null = the newest data, and it keeps following
    $("view").innerHTML = `<div class="panel"><h2>Level drift, ${esc(uName(S.u))} ${esc(j.day)}</h2>${head}
      <div class="row drfams">${fams.map(f => `<button data-drf="${f.key}" class="${on.has(f.key) ? "go" : ""}" aria-pressed="${on.has(f.key)}">${esc(f.name)}</button>`).join("")}
        <button data-drf="*all">All</button><button data-drf="*none">None</button></div>
      <div class="row rpbar"><button class="go" id="dr_play">Play</button><input id="dr_slider" type="range" min="0" max="${last}" value="${S.drI ?? last}" aria-label="Time" style="flex:1;min-width:160px"><b id="dr_time"></b><button id="dr_now">Latest</button></div>
      <div id="dr1" class="chart" style="height:680px"></div>
      <h3>Closest to price</h3><div class="scroll"><table id="dr_tbl"></table></div>
      <p class="dim">Levels and price both stop at ${esc(stamp(j.as_of))}, the time of the options data. ${P.traded ? "Price is NQ as traded." : j.mapped ? `Prices are ${esc(j.units)} (${esc(j.method)}).` : `Prices are ${esc(j.units)}: no futures price or basis is saved.`}
        ${j.missing.length ? `Nothing stored this day for: ${esc(j.missing.join(", "))}.` : ""}</p></div>`;
    hook();
    const half = +(S.drR || 1) / 100, pv = P.v.length ? P.v : show.flatMap(l => l.v), lo = Math.min(...pv) * (1 - half), hi = Math.max(...pv) * (1 + half);
    const tx = T.map(etx), LT = show.map(l => l.t.map(etx)), PT = P.t.map(etx);
    const upto = (arr, t) => { let a = 0, b = arr.length; while (a < b) { const m = (a + b) >> 1; arr[m] <= t ? a = m + 1 : b = m; } return a; };
    const draw = () => {
      const i = S.drI ?? last, now = tx[i], live = i === last, tr = [], tags = [], small = $("dr1").clientWidth < 600, cut = small ? 10 : 18;
      show.forEach((l, n) => {
        const c = live ? l.t.length : upto(LT[n], now); if (!c) return;
        const x = LT[n].slice(0, c), y = l.v.slice(0, c), here = live ? l.active : upto(LT[n], tx[Math.max(0, i - 3)]) < LT[n].length;
        tr.push({ type: "scatter", mode: c === 1 ? "markers" : "lines", x, y, name: l.name, line: { color: l.color, width: 2, dash: l.dash }, marker: { color: l.color, size: 5 }, showlegend: false,
          customdata: l.k ? l.k.slice(0, c) : undefined, hovertemplate: `<b>${esc(l.name)}</b> %{y:,.0f}${l.k ? "<br>Biggest strike %{customdata:,.0f}" : ""}<br>%{x}<extra></extra>` });
        const v = y[c - 1];
        if (here && v >= lo && v <= hi) tags.push({ v, c: l.color, t: `${esc(l.name.length > cut ? l.name.slice(0, cut - 1).trim() + "…" : l.name)} ${fmt(v, 0)}` });
      });
      const n = live ? P.t.length : upto(PT, now), p = n ? P.v[n - 1] : null;
      if (n) tr.push({ type: "scatter", mode: "lines", x: PT.slice(0, n), y: P.v.slice(0, n), name: "Price", line: { color: "#ffffff", width: 3 }, showlegend: false, hovertemplate: `<b>${esc(j.units)}</b> %{y:,.2f}<br>%{x}<extra></extra>` });
      if (p != null) tags.push({ v: p, c: "#ffffff", t: `<b>${esc(j.units)} ${fmt(p, 2)}</b>`, price: true });
      // names at the right end, pushed apart so none cover each other
      const H = ($("dr1").clientHeight || 680) - 90, px = v => (v - lo) / (hi - lo) * H, gap = 15;
      tags.sort((a, b) => a.v - b.v);
      const pi = tags.findIndex(t => t.price), pos = tags.map(t => px(t.v));
      if (pi >= 0) { for (let k = pi + 1; k < pos.length; k++) pos[k] = Math.max(pos[k], pos[k - 1] + gap); for (let k = pi - 1; k >= 0; k--) pos[k] = Math.min(pos[k], pos[k + 1] - gap); }
      else for (let k = 1; k < pos.length; k++) pos[k] = Math.max(pos[k], pos[k - 1] + gap);
      const ann = tags.map((t, k) => ({ xref: "paper", x: 1, xanchor: "left", xshift: 6, y: t.v, yanchor: "middle", yshift: pos[k] - px(t.v), text: t.t, showarrow: false, font: { color: t.price ? "#000000" : t.c, size: small ? 10 : 11 }, bgcolor: t.price ? "#ffffff" : "rgba(0,0,0,0.75)", borderpad: 1 }))
        .filter((a, k) => pos[k] > -10 && pos[k] < H + 10);
      const L = LAY(`${uName(S.u)} levels and price in ${j.units} points (ET)`, { showlegend: false, hovermode: "closest", annotations: ann, margin: { l: small ? 46 : 64, r: small ? 118 : 172, t: 40, b: 50 } });
      L.yaxis = Object.assign({}, L.yaxis, { range: [lo, hi], tickformat: ",d" });
      L.xaxis = Object.assign({}, L.xaxis, { range: [[tx[0], PT[0]].filter(Boolean).sort()[0], tx[last]] });
      plot("dr1", tr, L, { gate: true });
      $("dr_slider").value = i; $("dr_time").textContent = hm12(now) + " ET";
    };
    const step = on2 => { S.touch = Date.now(); S.drI = on2 >= last ? null : on2; draw(); };
    const label = () => { if ($("dr_play")) $("dr_play").textContent = window.__drT ? "Pause" : "Play"; };
    const play = () => { stop(); window.__drT = setInterval(() => { if (S.tab !== "drift" || !$("dr_slider")) return stop(); if (S.drI == null) { stop(); return label(); } step(S.drI + Math.max(1, Math.round(T.length / 150))); if (S.drI == null) { stop(); label(); } }, 130); label(); };
    const was = !!window.__drT; stop();
    $("dr_play").onclick = () => { if (window.__drT) { stop(); return label(); } if (S.drI == null) S.drI = 0; play(); };
    $("dr_slider").oninput = e => { stop(); label(); step(+e.target.value); };
    $("dr_now").onclick = () => { stop(); label(); step(last); };
    document.querySelectorAll("[data-drf]").forEach(b => b.onclick = () => {
      const k = b.dataset.drf;
      if (k === "*all") S.drFam = fams.map(f => f.key); else if (k === "*none") S.drFam = []; else { on.has(k) ? on.delete(k) : on.add(k); S.drFam = [...on]; }
      render();
    });
    const sg = v => v == null ? "-" : Math.abs(v) < 0.5 ? "0" : signed(v, 0);
    const near = show.filter(l => l.active && l.gap != null).sort((a, b) => Math.abs(a.gap) - Math.abs(b.gap)).slice(0, 14);
    $("dr_tbl").innerHTML = `<tr><th>Level</th><th>Now</th><th>From price</th><th>Moved today</th><th>Moved, last hour</th><th>Price vs level, last hour</th></tr>` + (near.map(l => `<tr><td><span class="mchip" style="--c:${l.color}">${esc(l.name)}</span></td><td class="num">${fmt(l.now, 0)}</td><td class="num">${sg(l.gap)}</td><td class="num">${sg(l.moved)}</td><td class="num">${sg(l.moved_1h)}</td>
      <td>${l.gap_change == null ? "-" : Math.abs(l.gap_change) < 3 ? "Same distance" : l.gap_change < 0 ? `${fmt(-l.gap_change, 0)} points closer` : `${fmt(l.gap_change, 0)} points farther`}</td></tr>`).join("") || '<tr><td colspan="6" class="dim">Switch a kind of level on above.</td></tr>');
    draw();
    if (was && S.drI != null) play(); else label();
  },
});
