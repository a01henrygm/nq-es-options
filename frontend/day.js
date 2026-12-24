"use strict";
// Day sheet: the plan before the open, drawn. Every section is one picture and at most a line or two of words.
// Black and white only: bull is solid white, bear is striped or hollow.
const DYG = "#fff", DYR = "#fff", DYN = "#8c8c8c", DYA = "#fff", DYS = "url(#dyh)";
const DYDEF = '<defs><pattern id="dyh" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#000"/><rect width="2.6" height="7" fill="#fff"/></pattern></defs>';
const dySvg = (w, h, body, label) => `<svg class="dy-svg" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}">${DYDEF}${body}</svg>`;
const dyT = (x, y, s, o = {}) => `<text x="${x}" y="${y}" fill="${o.c || "#E6E6E6"}" font-size="${o.s || 13}" font-weight="${o.b ? 700 : 400}" text-anchor="${o.a || "start"}">${esc(s)}</text>`;
const dyL = (x1, y1, x2, y2, c, w = 1.5, dash) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="${w}"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;
const dyB = (x, y, w, h, c, o = 1) => `<rect x="${x}" y="${y}" width="${w}" height="${Math.max(0, h)}" fill="${c}" opacity="${o}"/>`;
const dyP = v => v == null ? "-" : fmt(v, v % 1 || v < 2000 ? 2 : 0), dyDay = d => new Date(d + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }), dyPts = v => fmt(v, v % 1 && v < 100 ? 1 : 0);
// labels keep their order and never sit on each other
function dySpread(ys, gap, lo, hi) {
  const o = ys.map((y, i) => [y, i]).sort((a, b) => a[0] - b[0]), out = [];
  o.forEach((p, k) => { p[0] = Math.max(p[0], k ? o[k - 1][0] + gap : lo); });
  for (let k = o.length - 1; k >= 0; k--) o[k][0] = Math.min(o[k][0], k === o.length - 1 ? hi : o[k + 1][0] - gap);
  o.forEach(([y, i]) => { out[i] = y; });
  return out;
}
// candles from a list of closes, for the little drawings
function dyCandles(pts, w, op = 1) {
  return pts.slice(1).map(([x, y], i) => {
    const y0 = pts[i][1], c = "#fff", up = y <= y0, a = Math.min(y, y0), b = Math.max(y, y0);
    return `<g opacity="${op}">${dyL(x, a - 3, x, b + 3, c, 1)}<rect x="${x - w / 2}" y="${a}" width="${w}" height="${Math.max(1.5, b - a)}" fill="${up ? c : "#000"}" stroke="${c}" stroke-width="1.3"/></g>`;
  }).join("");
}
const DYBULL = `<path d="M-34-26C-40-10-30 0-17 0L-15 14C-14 28-7 36 0 36S14 28 15 14L17 0C30 0 40-10 34-26 32-14 24-11 14-12 6-15-6-15-14-12-24-11-32-14-34-26Z"/><circle cx="-7" cy="5" r="2.4" fill="#000"/><circle cx="7" cy="5" r="2.4" fill="#000"/><ellipse cx="0" cy="26" rx="8" ry="5.5" fill="#000" opacity=".45"/>`;
const DYBEAR = `<circle cx="-19" cy="-17" r="10"/><circle cx="19" cy="-17" r="10"/><circle cx="-19" cy="-17" r="4.5" fill="#000" opacity=".45"/><circle cx="19" cy="-17" r="4.5" fill="#000" opacity=".45"/><path d="M0-25C19-25 28-11 28 4 28 23 15 34 0 34S-28 23-28 4C-28-11-19-25 0-25Z"/><circle cx="-10" cy="-1" r="2.6" fill="#000"/><circle cx="10" cy="-1" r="2.6" fill="#000"/><ellipse cx="0" cy="16" rx="12" ry="9.5" fill="#000" opacity=".35"/><ellipse cx="0" cy="11" rx="5" ry="3.4" fill="#000"/>`;

function dyDial(c) {
  const W = 360, cx = 180, cy = 172, r = 122, ang = v => Math.PI * (1 - (v + 4) / 8), at = (v, q) => [cx + q * Math.cos(ang(v)), cy - q * Math.sin(ang(v))];
  const arc = (a, b, col, on) => { const [x1, y1] = at(a, r), [x2, y2] = at(b, r); return `<path d="M${x1} ${y1}A${r} ${r} 0 0 1 ${x2} ${y2}" fill="none" stroke="${col}" stroke-width="22" opacity="${on ? 1 : .28}"/>`; };
  const [nx, ny] = at(c.score * .94, r - 20), S_ = c.side;
  const head = (x, art, col, on) => `<g transform="translate(${x} 62) scale(.86)" fill="${col}" opacity="${on ? 1 : .3}">${art}</g>`;
  return dySvg(W, 236, arc(-4, -.65, DYS, S_ === "BEAR") + arc(-.55, .55, DYN, S_ === "NONE") + arc(.65, 4, DYG, S_ === "BULL") + head(34, DYBEAR, DYR, S_ === "BEAR") + head(326, DYBULL, DYG, S_ === "BULL")
    + dyL(cx, cy, nx, ny, "#fff", 4) + `<circle cx="${cx}" cy="${cy}" r="8" fill="#fff"/>`
    + dyT(cx, 224, S_ === "NONE" ? "NO SIDE YET" : S_, { a: "middle", s: 38, b: 1, c: S_ === "BULL" ? DYG : S_ === "BEAR" ? DYR : "#E6E6E6" }), `Bull or bear dial: ${S_}`);
}
const dyArr = v => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${v > 0 ? "M12 3L21 14H15V21H9V14H3Z" : "M12 21L3 10H9V3H15V10H21Z"}"/></svg>`;
function dyVotes(c) {
  return `<div class="dy-votes">${c.votes.map(v => `<div class="${v.vote > 0 ? "up" : v.vote < 0 ? "dn" : ""}"><svg viewBox="0 0 24 24" aria-hidden="true">${v.vote ? `<path d="${v.vote > 0 ? "M12 3L21 14H15V21H9V14H3Z" : "M12 21L3 10H9V3H15V10H21Z"}"/>` : '<rect x="4" y="10" width="16" height="4"/>'}</svg><b>${esc(v.name)}</b><span>${esc(v.why)}</span></div>`).join("")}</div>`;
}
function dyFlip(j) {
  const c = j.call, b = c.bull, s = c.bear, W = 360, H = 270;
  if (!b && !s) return note("No clear level near price to change the side.");
  const hiY = 78, loY = 192, top = b ? b.price : null, bot = s ? s.price : null;
  const y = p => top != null && bot != null ? Math.max(16, Math.min(H - 16, loY - (p - bot) / (top - bot) * (loY - hiY))) : 135;
  const nm = x => x.names.slice(0, 2).join(" + "), py = y(j.spot);
  let g = "";
  if (b) g += dyB(0, 0, W, hiY, "#fff") + dyL(0, hiY, W, hiY, DYG, 3) + dyT(12, 32, "BULL ABOVE", { b: 1, s: 17, c: "#000" }) + dyT(12, 64, dyP(top), { b: 1, s: 25, c: "#000" }) + dyT(348, 26, nm(b), { a: "end", s: 12, c: "#333" });
  if (s) g += dyB(0, loY, W, H - loY, DYS, .3) + dyL(0, loY, W, loY, DYR, 3) + dyB(4, loY + 5, 136, 68, "#000") + dyB(340 - nm(s).length * 6.7, 242, nm(s).length * 6.7 + 14, 20, "#000") + dyT(12, 220, dyP(bot), { b: 1, s: 25 }) + dyT(348, 256, nm(s), { a: "end", s: 12, c: "#ddd" }) + dyT(12, 254, "BEAR BELOW", { b: 1, s: 17, c: DYR });
  if (b && s) g += dyT(12, 140, "CHOP", { b: 1, s: 17, c: DYN });
  const cx = 205;
  if (b) g += `<path d="M${cx} ${py}C${cx + 25} ${py} ${cx + 30} ${hiY + 20} ${cx + 44} ${hiY - 16}" fill="none" stroke="#8c8c8c" stroke-width="3" stroke-dasharray="6 4"/><path d="M${cx + 49} ${hiY - 30}l-13 10 14 6z" fill="#000"/>`;
  if (s) g += `<path d="M${cx} ${py}C${cx + 25} ${py} ${cx + 30} ${loY - 20} ${cx + 44} ${loY + 16}" fill="none" stroke="${DYR}" stroke-width="3" stroke-dasharray="6 4"/><path d="M${cx + 49} ${loY + 30}l-13-10 14-6z" fill="${DYR}"/>`;
  g += `<circle cx="${cx}" cy="${py}" r="6" fill="#fff"/>` + dyT(cx - 12, py + 5, dyP(j.spot), { a: "end", b: 1, s: 14 });
  return dySvg(W, H, g, `Bull above ${dyP(top)}, bear below ${dyP(bot)}`);
}
function dyRange(j) {
  const R0 = j.range.rows, W = 360, H = 400, max = R0[3].high, min = R0[3].low, y = v => 18 + (max - v) / (max - min) * (H - 36), x0 = 122, w = 116;
  let g = "";
  [3, 2, 1, 0].forEach((i, k) => { const op = [.16, .26, .42, .75][k]; g += dyB(x0, y(R0[i].high), w, y(j.open) - y(R0[i].high), ["#fff", "#a6a6a6", "#6b6b6b", "#363636"][i]) + dyB(x0, y(j.open), w, y(R0[i].low) - y(j.open), "#000") + dyB(x0, y(j.open), w, y(R0[i].low) - y(j.open), DYS, op) + `<rect x="${x0}" y="${y(j.open)}" width="${w}" height="${y(R0[i].low) - y(j.open)}" fill="none" stroke="#777"/>`; });
  const side = (key, col, lo, hi) => { const ys = R0.map(r => y(r[key])), t = dySpread(ys, 20, lo, hi); return R0.map((r, i) => dyL(x0 + w, ys[i], x0 + w + 14, t[i], col, 1) + dyL(x0, ys[i], x0 - 14, t[i], col, 1) + dyT(x0 + w + 18, t[i] + 5, dyP(r[key]), { b: i === 0 || i === 3, s: i === 0 ? 17 : 14 }) + dyT(x0 - 18, t[i] + 5, r.q * 100 + "%", { a: "end", b: i === 0, s: i === 0 ? 17 : 13, c: col })).join(""); };
  g += side("high", DYG, 16, y(j.open) - 24) + side("low", DYR, y(j.open) + 24, H - 12);
  g += dyL(x0 - 8, y(j.open), x0 + w + 8, y(j.open), DYA, 2.5) + dyT(x0 + w + 18, y(j.open) + 5, dyP(j.open), { c: DYA, b: 1 }) + dyT(x0 - 18, y(j.open) + 5, j.open_is_real ? "Open" : j.locked ? "At lock" : "Now", { a: "end", c: DYA });
  if (j.high != null) { const cx = x0 + w / 2, a = Math.min(y(j.open), y(j.spot)), b = Math.max(y(j.open), y(j.spot)); g += dyL(cx, y(j.high), cx, y(j.low), "#000", 6) + dyL(cx, y(j.high), cx, y(j.low), "#fff", 2) + `<rect x="${cx - 13}" y="${a - 4}" width="26" height="${Math.max(2, b - a) + 8}" fill="#fff" stroke="#000" stroke-width="1.5"/>` + `<rect x="${cx - 9}" y="${a}" width="18" height="${Math.max(2, b - a)}" fill="${j.spot >= j.open ? "#fff" : "#000"}" stroke="#000" stroke-width="3" paint-order="stroke"/>`; }
  return dySvg(W, H, g, `High of day 80 percent ${dyP(R0[0].high)}, low of day 80 percent ${dyP(R0[0].low)}`);
}
function dySetup(s, unit) {
  const W = 360, H = 270, up = s.side === "LONG", lo = Math.min(s.stop, s.target), hi = Math.max(s.stop, s.target), y = v => 24 + (hi - v) / (hi - lo) * (H - 48), e = y(s.entry), st = y(s.stop), t = y(s.target), x = 130, d = up ? 1 : -1;
  const box = (a, b, c, o) => dyB(x, Math.min(a, b), 122, Math.abs(a - b), c, o);
  let g = box(e, t, "#fff", .26) + box(e, st, DYS, .38) + dyL(0, t, 252, t, DYG, 2) + dyL(0, st, 252, st, DYR, 2, "7 5") + dyL(0, e, 252, e, "#fff", 2);
  const k = Math.max(16, Math.abs(e - t) * .28), from = s.kind === "fade" ? -d : d;          // a fade comes back to the level, a break pushes through it
  const pre = [1, .8, .95, .5, .6, .22, 0].map((f, i) => [10 + 17 * i, Math.max(8, Math.min(H - 8, e + from * k * f))]);
  const run = [[112, e], [140, e + (st - e) * .35], [157, e + (t - e) * .15], [174, e + (t - e) * .4], [191, e + (t - e) * .32], [208, e + (t - e) * .7], [225, e + (t - e) * .62], [242, t]];
  g += dyCandles(pre, 10) + dyCandles(run, 10, .85);
  const ty = dySpread([t, e, st].map(v => v + 5), 34, 20, H - 14), lab = [["Target", s.target, DYG], ["Entry", s.entry, "#fff"], ["Stop", s.stop, DYR]];
  g += lab.map(([n, v, c], i) => dyT(260, ty[i] - 5, n, { c, s: 12 }) + dyT(260, ty[i] + 12, dyP(v), { b: 1, s: 17 })).join("");
  return dySvg(W, H, g, `${s.side} entry ${dyP(s.entry)}, stop ${dyP(s.stop)}, target ${dyP(s.target)}`);
}
function dyMap(j) {
  const L = [...j.call.watch.above.map(x => [x, 1]), ...j.call.watch.below.map(x => [x, -1])];
  if (!L.length) return note("No strong level is close to price.");
  const W = 360, H = 90 + L.length * 40, v = [...L.map(([x]) => x.price), j.spot], max = Math.max(...v), min = Math.min(...v), y = p => 24 + (max - p) / (max - min || 1) * (H - 48);
  const t = dySpread([...L.map(([x]) => y(x.price)), y(j.spot)], 36, 20, H - 20), now = t.pop();
  let g = "";
  L.forEach(([x, s], i) => {
    const c = "#8c8c8c", ly = y(x.price);
    g += (x.main ? dyB(0, t[i] - 17, 138, 35, "#fff") + dyB(241, t[i] - 17, W - 241, 35, "#fff") : "") + dyL(150, ly, 226, ly, x.main ? DYA : c, x.main ? 4 : 2.5) + dyL(226, ly, 240, t[i], "#555", 1) + dyT(244, t[i] + 6, dyP(x.price), { b: 1, s: 18, c: x.main ? "#000" : "#fff" })
      + dyL(150, ly, 140, t[i], "#555", 1) + dyT(136, t[i] - 1, x.names[0].slice(0, 20), { a: "end", s: 12.5, b: x.main, c: x.main ? "#000" : "#E6E6E6" }) + dyT(136, t[i] + 14, x.names[1] ? "+ " + x.names[1].slice(0, 18) : x.main ? "Main level" : "", { a: "end", s: 11, c: x.main ? "#333" : "#9a9a9a" });
  });
  const py = y(j.spot);
  g += `<circle cx="188" cy="${py}" r="6" fill="#fff"/>` + dyL(196, py, 240, now, "#777", 1, "3 3") + dyT(244, now + 5, "Now " + dyP(j.spot), { s: 13 });
  return dySvg(W, H, g, "Map of the levels to watch");
}
const dyPic = (up, brk) => { const ly = 46, d = up ? 1 : -1, Y = a => ly + d * a;
    const p = brk ? [[6, Y(30)], [18, Y(20)], [30, Y(25)], [42, Y(10)], [54, Y(-9)], [66, Y(-4)], [78, Y(-20)], [90, Y(-32)]] : [[6, Y(30)], [18, Y(18)], [30, Y(22)], [42, Y(3)], [54, Y(8)], [66, Y(20)], [78, Y(15)], [90, Y(33)]];
    return dySvg(100, 92, dyL(0, ly, 100, ly, DYA, 2) + dyCandles(p, 7), brk ? "Break" : "Hold"); };
// each level twice: what a hold looks like, and what a break looks like
function dyLevel(x, up, unit, next, back) {
  const go = (v, f) => v == null ? f : dyP(v), lean = { HOLD: "Should hold", BREAK: "Should break", CHOP: "Could go either way" }[x.call];
  return `<div class="dy-lv${x.main ? " main" : ""}"><div class="dy-lvh"><b>${dyP(x.price)}</b><span>${esc(x.names.slice(0, 2).join(" + "))}</span><em>${lean}</em></div>${dyAt(x.traded ? "Traded" : "Options", x.at)}
    <div class="dy-two"><figure class="${x.call === "HOLD" ? "on" : ""}">${dyPic(up, false)}<figcaption>Holds: <b>${up ? "short" : "long"}</b> to ${go(back, "the middle")}</figcaption></figure>
    <figure class="${x.call === "BREAK" ? "on" : ""}">${dyPic(up, true)}<figcaption>Breaks: <b>${up ? "long" : "short"}</b> to ${go(next, "open air")}</figcaption></figure></div></div>`;
}

// Regime: trend down the side, wildness along the bottom, today's box lit
function dyRegime(r) {
  const W = 360, x0 = 78, y0 = 10, bw = 90, bh = 58, T = ["up", "mixed", "down"], ti = T.indexOf(r.trend);
  let g = "";
  T.forEach((t, i) => { g += dyT(x0 - 10, y0 + i * bh + 34, ["Uptrend", "Mixed", "Downtrend"][i], { a: "end", s: 12, b: i === ti, c: i === ti ? "#fff" : "#999" });
    [0, 1, 2].forEach(v => { const on = i === ti && v === r.vol, x = x0 + v * bw, y = y0 + i * bh, z = [4, 9, 17][v], d = [-13, 0, 13][i], c = on ? "#000" : "#777";
      const p = [0, 1, 2, 3, 4, 5, 6].map(n => `${x + 14 + n * 10} ${y + 28 + d * (n / 3 - 1) + (n % 2 ? z : -z) * .62}`).join("L");
      g += `<rect x="${x + 2}" y="${y + 2}" width="${bw - 4}" height="${bh - 4}" fill="${on ? "#fff" : "#000"}" stroke="${on ? "#fff" : "#444"}"/><path d="M${p}" fill="none" stroke="${c}" stroke-width="${on ? 3 : 1.6}"/>`; }); });
  g += r.names.map((n, v) => dyT(x0 + v * bw + bw / 2, y0 + 3 * bh + 18, n, { a: "middle", s: 12, b: v === r.vol, c: v === r.vol ? "#fff" : "#999" })).join("");
  return dySvg(W, 206, g, `Regime: ${r.trend} trend, ${r.names[r.vol]}`);
}
// The ten biggest companies: size of the box = weight in QQQ, bar = sales growth, arrow = profit up or down
function dyCompanies(c) {
  const W = 360, rh = 36, cap = 120, big_ = Math.max(...c.rows.map(r => r.weight));
  const g = c.rows.map((r, i) => {
    const y = i * rh + 6, k = 26 * Math.sqrt(r.weight / big_), over = r.growth > cap, w = Math.max(2, Math.min(cap, Math.abs(r.growth)) / cap * 128), up = r.up, ax = 338, ay = y + 14;
    return `<rect x="${14 - k / 2}" y="${y + 14 - k / 2}" width="${k}" height="${k}" fill="#fff"/>` + dyT(34, y + 13, r.ticker, { b: 1, s: 14 }) + dyT(34, y + 27, fmt(r.weight, 1) + "%", { s: 11, c: "#999" })
      + dyB(94, y + 5, w, 18, "#fff") + (over ? `<path d="M${94 + w - 24} ${y + 26}l8-24M${94 + w - 17} ${y + 26}l8-24" stroke="#000" stroke-width="3"/>` : "") + dyT(94 + w + 8, y + 20, (r.growth > 0 ? "+" : "") + r.growth + "%", { b: 1, s: 14 })
      + (up == null ? "" : `<path d="${up ? `M${ax} ${ay - 11}l10 12h-6v9h-8v-9h-6z` : `M${ax} ${ay + 11}l10-12h-6v-9h-8v9h-6z`}" fill="${up ? "#fff" : "#000"}" stroke="#fff" stroke-width="1.6"/>`);
  }).join("");
  return `<div class="dy-ch"><span>Share of QQQ</span><span>Sales growth</span><span>Profit</span></div>` + dySvg(W, c.rows.length * rh + 8, g, "Sales growth and profit direction of the ten biggest companies in QQQ");
}

const DYTYPE = { range: "Range day: fade the edges", trend: "Trend day: trade the breaks", either: "Range or trend: wait for the first break" };
const dyAt = (label, t) => t ? `<time datetime="${esc(t)}">${label ? esc(label) + " " : ""}${stamp(t)}</time>` : "";

Object.assign(R, {
  async day() {
    const j = await api("/analytics/day-sheet", { underlying: S.u, convention: $("conv").value }), c = j.call, s = j.setup, u = j.unit;
    const d = new Date(j.day + "T12:00:00Z").toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", timeZone: "UTC" });
    const type = DYTYPE[c.type];
    const st = { above: ["Price is above the bull line", DYG], below: ["Price is below the bear line", DYR], back: ["Broke a line, now back inside", DYN], between: ["No break yet", DYN] }[j.status];
    const past = [[c.bull, "above", DYG], [c.bear, "below", DYR]].filter(([x]) => x && x.past).map(([x, w, col]) => `<div><b>${Math.round(x.past.held * 100)}%</b><span>closed ${w} it, of ${x.past.n} past days that got this far</span></div>`).join("");
    const a = c.watch.above, b = c.watch.below, px = x => x ? x.price : null, r80 = j.range && j.range.rows[0], rec = j.record, rg = j.regime, co = j.companies, T = j.times;
    const lv = [...a.map((x, i) => dyLevel(x, true, u, px(a[i + 1]), px(a[i - 1] || b[0]))).reverse(), ...b.map((x, i) => dyLevel(x, false, u, px(b[i + 1]), px(b[i - 1] || a[0])))];
    const mult = { NQ: [["MNQ", 2], ["NQ", 20]], ES: [["MES", 5], ["ES", 50]] }[j.root] || [];
    $("view").innerHTML = panel(`Day sheet, ${d}`, j.meta, `<div class="dy">
      ${j.early_close ? '<div class="dy-warn">Early close today at 1:00 PM. The day range is already shrunk for it.</div>' : ""}
      ${j.events.filter(e => e.importance === "high").map(e => `<div class="dy-warn">${esc(e.name)}${e.time ? " at " + hm12("2000-01-01 " + e.time) : ""}. Levels break easier around it.</div>`).join("")}
      ${j.root ? "" : note(`These are ${u} prices. They turn into NQ as soon as a real NQ quote is in.`)}
      <section><h3>Bull or bear</h3>${dyAt("Options", T.options)}${dyDial(c)}<p class="dy-c">${c.side === "NONE" ? "" : c.strength + " lean. "}${type}.</p>${dyVotes(c)}
        <p class="hint">${j.locked ? `Locked ${stamp(c.at)}. It stays the same all day.` : "Draft. The plan locks the first time you open it with fresh data after 8:35 AM, then stays the same all day."} ${rec.n ? `Right on ${rec.right} of ${rec.n} days so far.` : "Its record starts with today."}</p></section>
      <section><h3>Where it changes</h3>${dyAt("NQ", T.nq)}${dyFlip(j)}${st ? `<p class="dy-c"><b>${st[0]}</b></p>` : ""}<p class="hint">A break is a 5-minute close past the line, not a wick.</p>${past ? `<div class="dy-past">${past}</div>` : ""}</section>
      <section><h3>High and low of the day</h3>${j.open_is_real ? dyAt("Open", j.opens) : j.locked ? dyAt("Locked", T.plan) : dyAt("NQ", T.nq)}${j.range ? `${dyRange(j)}<div class="dy-hl"><div><span>HOD, 80% to 100%</span><b>${dyP(r80.high)} to ${dyP(j.range.rows[3].high)}</b></div><div><span>LOD, 80% to 100%</span><b>${dyP(r80.low)} to ${dyP(j.range.rows[3].low)}</b></div></div>
        <p class="hint">80% means 8 days in 10 stayed inside (${Math.round(j.range.rows[0].check * 100)}% on days it had not seen). 100% is the furthest any of ${fmt(j.range.n)} days went. ${j.open_is_real ? "Fixed from the 9:30 open." : j.locked ? "Locked. It moves once, at 9:30, to the real open." : "Draft until the plan locks."}</p>` : note("Loads once the past sessions are in. Give it a minute.")}</section>
      <section><h3>Best setup</h3>${dyAt(j.locked ? "Locked" : "Made", T.plan)}${s ? `<div class="dy-sh"><b>${s.side}</b><span>${s.kind === "fade" ? "at the level" : "on the break"}: ${esc(s.label)}</span><em>Grade ${s.grade}</em></div>${dySetup(s, u)}
        <div class="dy-rr"><div class="risk" style="flex:1"><span>Risk</span><b>${dyPts(s.risk)} pts</b>${mult.map(([n, m]) => `<i>$${fmt(s.risk * m)} a ${n}</i>`).join("")}</div><div class="rew" style="flex:${Math.min(3, Math.max(1, s.r))}"><span>Reward</span><b>${dyPts(s.reward)} pts</b>${mult.map(([n, m]) => `<i>$${fmt(s.reward * m)} a ${n}</i>`).join("")}</div></div>
        <p class="dy-c"><b>${fmt(s.r, 1)} R.</b> ${pc0(s.chance)} chance price reaches the entry${s.p_win == null ? "" : `, then ${pc0(s.p_win)} that it hits the target first`}.</p>
        ${s.grade === "C" ? note("Grade C is weak. Sitting out is a fine trade too.") : ""}${s.against ? note(`This trades against the ${c.side.toLowerCase()} call. Take it smaller or skip it.`) : ""}${s.far ? note("The target is past the 80% line, so take some off before it.") : ""}` : `<div class="dy-none">NO TRADE</div><p class="dy-c">${esc(j.no_setup)}</p>`}</section>
      ${rg ? `<section><h3>Market regime</h3>${dyAt("Close of", rg.at)}${dyRegime(rg)}<p class="dy-c"><b>${esc(rg.say)}</b></p>
        <div class="dy-votes"><div class="${rg.gap50 > 0 ? "up" : "dn"}">${dyArr(rg.gap50)}<b>50-day</b><span>${fmt(Math.abs(rg.gap50) * 100, 1)}% ${rg.gap50 > 0 ? "above" : "below"}</span></div><div class="${rg.gap200 > 0 ? "up" : "dn"}">${dyArr(rg.gap200)}<b>200-day</b><span>${fmt(Math.abs(rg.gap200) * 100, 1)}% ${rg.gap200 > 0 ? "above" : "below"}</span></div></div>
        <p class="hint">${rg.names.map((n, i) => `${n} ${Math.round(rg.odds[i] * 100)}%`).join(", ")}. This one carries into the next day ${Math.round(rg.stay * 100)}% of the time. Volatility is higher than ${rg.index}% of past sessions.</p></section>` : ""}
      ${co ? `<section><h3>Companies in QQQ</h3>${dyAt("Checked", co.made_at)}${dyCompanies(co)}<p class="dy-c"><b>Fundamentals: ${co.read}.</b> ${co.sales_up} of ${co.n} grew sales and ${co.profit_up} of ${co.profit_n} grew profit in their last report.</p>
        <details class="adv" data-k="dy-co"><summary>Each report</summary><div class="body scroll"><table><tr><th>Company</th><th>Sales</th><th>Profit</th></tr>${co.rows.map(r => `<tr><td><b>${esc(r.name)}</b><br><span class="dim">${r.reported_at ? "Reported " + stamp(r.reported_at) : r.reported_day ? "Reported " + dyDay(r.reported_day) : "Quarter to " + dyDay(r.quarter_end)}${r.newer_at ? "<br>New report " + stamp(r.newer_at) + ", numbers follow with its filing" : r.next ? "<br>Next about " + dyDay(r.next) : ""}</span></td><td class="num">$${fmt(r.revenue_bn, 1)}B<br><span class="dim">${r.growth > 0 ? "+" : ""}${r.growth}%</span></td><td class="num">${r.profit_bn == null ? "" : `${r.profit_bn < 0 ? "-" : ""}$${fmt(Math.abs(r.profit_bn), 1)}B`}<br><span class="dim">${r.profit == null ? "" : (r.profit > 0 ? "+" : "") + r.profit + "%"}</span></td></tr>`).join("")}</table></div></details>
        <p class="hint">These ${co.n} are ${fmt(co.weight, 0)}% of QQQ. ${co.first ? "First numbers, from the companies' own releases." : "Q DATA reads their SEC filings by itself, twice every weekday."} This sets the big picture, not today's direction.</p></section>` : `<section><h3>Companies in QQQ</h3>${note("Loading the company reports.")}</section>`}
      <section class="wide"><h3>Levels to watch at the New York open</h3>${dyAt("NQ", T.nq)}${dyMap(j)}${j.traded ? "" : `<p class="hint">Overnight, London and Asia levels ${j.root ? "are not in yet. They come from NQ's own trades on the iPhone app." : "need a real NQ quote."}</p>`}<div class="dy-lvs">${lv.join("")}</div></section>
      <details class="adv" data-k="dy-rule"><summary>How this is worked out</summary><div class="body"><pre style="white-space:pre-wrap;font:inherit" class="dim">${esc(j.rule)}</pre></div></details></div>`);
  },
});
