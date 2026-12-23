"use strict";
// The Models tab. Cold to hot reads the same everywhere on this page: blue calm, grey usual, orange to red wild.
const MDCOL = ["#3987e5", "#8b8f98", "#e8622c"];
const MDMAP = [[0, "#1c5cab"], [0.2, "#2a4a78"], [0.4, "#23262c"], [0.6, "#8a4a1c"], [0.8, "#e8622c"], [1, "#ffd0a0"]];

Object.assign(R, {
  async models() {
    const j = await api("/analytics/models", { underlying: S.u }), m = j.meta, fut = j.spot_futures != null;
    if (!j.available) { $("view").innerHTML = panel(`Models, ${uName(S.u)}`, m, note(j.reason)); return; }
    const P = x => x == null ? "-" : fmt(fut ? x.futures : x.price, fut ? 0 : 2), now = fut ? j.spot_futures : j.spot, unit = fut ? j.root : uName(S.u);
    const g = j.regime, top = g.now.indexOf(Math.max(...g.now)), day = d => new Date(d + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
    const heat = j.index < 25 ? ["Quiet", MDCOL[0]] : j.index < 60 ? ["Usual", "#b9bdc6"] : j.index < 85 ? ["Elevated", "#f0a35e"] : ["Stormy", MDCOL[2]];
    const R9 = j.range[2], R5 = j.range[1], R2 = j.range[0], num = x => fut ? x.futures : x.price;
    const ends = [num(R9.low), num(R9.high), now, j.so_far.high && num(j.so_far.high), j.so_far.low && num(j.so_far.low)].filter(x => x != null);
    const a = Math.min(...ends), b = Math.max(...ends), pad = (b - a) * 0.04, at = v => ((v - a + pad) / (b - a + 2 * pad) * 100).toFixed(2) + "%";
    const band = (lo, hi, c) => `<i style="left:${at(lo)};right:calc(100% - ${at(hi)});background:${c}"></i>`;
    const lv = j.levels, s = j.snap;
    $("view").innerHTML = panel(`Models, ${uName(S.u)}`, m, `
      <div class="md-top">
        <div class="md-ix"><span>Volatility index</span><b style="color:${heat[1]}">${j.index}</b><em>${heat[0]}</em>
          <div class="md-bar"><i style="left:${Math.min(98, Math.max(2, j.index))}%"></i></div>
          <p>Today's forecast is higher than ${j.index}% of the last ${fmt(j.n, 0)} sessions. One SD is ${fmt(j.sigma * 100, 2)}%, or ${fmt(j.annual, 0)}% a year.</p></div>
        <div class="md-rg"><span>Market regime</span>${g.names.map((n, i) => `<div class="${i === top ? "on" : ""}"><label>${n}</label><u><i style="width:${Math.round(g.now[i] * 100)}%;background:${MDCOL[i]}"></i></u><b>${Math.round(g.now[i] * 100)}%</b></div>`).join("")}
          <p>A ${g.names[top].toLowerCase()} day usually covers about ${fmt(g.range[top], 1)}% from low to high, and is followed by another one ${Math.round(g.stay[top] * 100)}% of the time.</p></div>
      </div>
      <h3>Volatility map</h3>${j.map ? `<p class="hint">Each square is one half hour. Blue moved less than that half hour usually does, orange and red moved more.</p><div id="md1" class="chart" style="height:470px"></div>` : note("The map fills in on the iPhone app, which loads half-hour prices. This computer does not store them yet.")}
      <h3>How far the day usually runs${fut ? `, in ${esc(unit)}` : ""}</h3>
      <div class="md-day"><div class="md-strip">${band(num(R9.low), num(R9.high), "rgba(57,135,229,.18)")}${band(num(R5.low), num(R5.high), "rgba(57,135,229,.32)")}${band(num(R2.low), num(R2.high), "rgba(57,135,229,.5)")}
        <s style="left:${at(num(j.open))}"></s><q style="left:${at(now)}"></q></div>
        <div class="md-key"><span><i class="o"></i>9:30 open ${P(j.open)}</span><span><i class="n"></i>now ${fmt(now, fut ? 0 : 2)}</span></div></div>
      <div class="scroll"><table><tr><th>Share of days</th><th>High stays under</th><th>Low stays above</th><th>On unseen days</th></tr>
        ${j.range.map(r => `<tr><td><b>${r.q * 100}%</b></td><td class="num" style="color:var(--ok)"><b>${P(r.high)}</b></td><td class="num" style="color:var(--bad)"><b>${P(r.low)}</b></td><td class="num">${Math.round(r.check * 100)}%</td></tr>`).join("")}
        ${j.so_far.high ? `<tr><td class="dim">So far today</td><td class="num">${P(j.so_far.high)}</td><td class="num">${P(j.so_far.low)}</td><td></td></tr>` : ""}</table></div>
      ${lv ? `<h3>Yesterday's high and low: hold or break?</h3><div class="md-lv">${lv.cards.map(c => c.break == null
        ? `<div><span>${esc(c.name)}</span><b>${P(c)}</b><p>Price opened beyond it, so the model does not apply today.</p></div>`
        : `<div><span>${esc(c.name)}</span><b>${P(c)}</b><u><i style="width:${Math.round((1 - c.break) * 100)}%;background:#089981"></i><i style="width:${Math.round(c.break * 100)}%;background:#f23645"></i></u>
           <p><strong>Hold ${Math.round((1 - c.break) * 100)}%</strong><strong>Break ${Math.round(c.break * 100)}%</strong></p><p>${c.touched ? "Reached today." : "Not reached yet: these are the odds if it is."}</p></div>`).join("")}</div>
        <p class="hint">Break means the day closes beyond it. Learned from ${fmt(lv.n, 0)} touches, ${Math.round(lv.base * 100)}% of which broke. ${lv.skill > 0.02 ? `On ${fmt(lv.tested, 0)} touches it had not seen, it beat always saying ${Math.round(lv.base * 100)}% by ${fmt(lv.skill * 100, 0)}%.` : `On ${fmt(lv.tested, 0)} touches it had not seen, it did no better than always saying ${Math.round(lv.base * 100)}%, so lean on it lightly.`}</p>` : ""}
      <h3>Snap-back to VWAP</h3>
      ${!s ? `<p class="dim">Shows once about an hour of today's session is in.</p>` : !s.works ? `<p><b>No reliable pull to VWAP today.</b> Price has not been returning to it more than chance would. VWAP is ${P(s.vwap)}.</p>`
        : `<div class="grid">${card("Halfway back in", fmt(s.half_life, 0) + " min", "how long a gap takes to halve")}${card("Stretch", fmt(s.z, 1) + " SD", `${fmt(s.gap, 1)} ${esc(unit)} pts from VWAP`)}${card("VWAP", P(s.vwap), `at ${hm12("2000-01-01 " + s.at)}`)}</div>`}
      <h3>Volatility forecast, last 250 sessions</h3><div id="md2" class="chart" style="height:260px"></div>
      <p class="hint">Fitted on ${fmt(j.n, 0)} ${esc(j.proxy)} sessions through ${esc(j.last)}. The forecast, regime, ranges and level odds were set before the open and stay put all day. They know past days, not today's news. The hold and break odds for GEX levels need weeks of stored touches first: see Level reactions.</p>`);
    if (j.map) plot("md1", [{ type: "heatmap", x: j.map.slots, y: j.map.days.map(day), z: j.map.z.map(r => r.map(v => v == null ? null : Math.log2(v))), zmin: -1.6, zmax: 1.6, colorscale: MDMAP, xgap: 2, ygap: 2,
        customdata: j.map.z.map((r, i) => r.map((v, k) => [v, j.map.pct[i][k], j.map.usual[k]])), hovertemplate: "%{y}, %{x}<br>Range %{customdata[1]:.2f}%, usually %{customdata[2]:.2f}%<br><b>%{customdata[0]:.1f}x usual</b><extra></extra>",
        colorbar: { tickvals: [-1, 0, 1], ticktext: ["half", "usual", "double"], thickness: 8, len: 0.5, outlinewidth: 0, tickfont: { size: 10 } } }],
      LAY("", { margin: { l: 58, r: 62, t: 34, b: 10 }, plot_bgcolor: "rgba(0,0,0,0)", xaxis: { type: "category", side: "top", showgrid: false, fixedrange: true, tickfont: { size: 10 }, tickangle: 0, tickvals: j.map.slots.filter((_, i) => i % 3 === 0) }, yaxis: { type: "category", autorange: "reversed", showgrid: false, tickfont: { size: 10 } } }), { gate: true });
    const X = j.path.map(p => p[0]), V = j.path.map(p => p[1]);
    plot("md2", [{ type: "scatter", mode: "lines", x: X, y: V, line: { color: "#4a4f59", width: 1.5 }, hoverinfo: "skip" },
      { type: "scatter", mode: "markers", x: X, y: V, marker: { color: j.path.map(p => MDCOL[p[2]]), size: j.path.map((p, i) => i === X.length - 1 ? 10 : 5) }, text: j.path.map(p => g.names[p[2]]), hovertemplate: "%{x|%b %-d, %Y}<br>1 SD %{y:.2f}%<br>%{text}<extra></extra>" }],
      LAY("", { showlegend: false, margin: { l: 44, r: 14, t: 10, b: 34 }, yaxis: { ticksuffix: "%", gridcolor: "#1b1e24", rangemode: "tozero" }, xaxis: { type: "date", gridcolor: "rgba(0,0,0,0)" } }), { gate: true });
  },
});
