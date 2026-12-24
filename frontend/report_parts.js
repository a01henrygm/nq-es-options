"use strict";
// Daily report, the contents: every report in the app that has something for the day, as one list of sections. report.js lays them out on pages.
// A block: {t: title, at: time, svg, two, tb: {h, w, r}, l: [[text, bold]], ex: what it means, wide}. All prices in the Day sheet's unit (NQ).
const RPGET = [["map", "/charts/level-map"], ["zero", "/analytics/zerodte"], ["flip", "/analytics/gamma-flip"], ["gex", "/analytics/gex"], ["greeks", "/analytics/greeks"], ["oi", "/analytics/oi"], ["volume", "/analytics/volume"],
  ["pre", "/charts/preopen"], ["levels", "/analytics/levels"], ["moves", "/analytics/moves"], ["iv", "/analytics/iv"], ["vix", "/volatility"], ["models", "/analytics/models"], ["hodlod", "/analytics/hodlod"], ["quant", "/analytics/quant"],
  ["stack", "/analytics/stack-map"], ["plan", "/analytics/game-plan"], ["cases", "/analytics/bias-case"], ["regime", "/analytics/regime"], ["score", "/charts/scorecard"], ["earn", "/earnings"], ["events", "/events"], ["all", "/analytics/bias-overview"],
  ["book", "/analytics/playbook"], ["act", "/analytics/activity"], ["imap", "/charts/intervalmap"], ["session", "/charts/session"], ["bias", "/analytics/bias"], ["weigh", "/analytics/scenarios"], ["react", "/analytics/reactions"], ["today", "/history/day"], ["yest", "/history/day"]];
const RPEXTRA = { events: { days: 7 }, act: { measure: "all" }, imap: { measure: "gex", scope: "all", interval: 30 } };

// ---- drawings, in the Day sheet's black and white ----
// one row per price, highest on top: right = solid white, left = striped
function rpBars(rows, spot, o) {
  const W = 360, rh = 15, top = 20, H = top + (rows.length + 1) * rh + 6, x0 = 64, mid = o.one ? x0 + 4 : 208, wR = W - mid - 6, wL = mid - x0 - 4, max = Math.max(...rows.map(r => Math.max(r.r || 0, r.l || 0))) || 1;
  let g = dyT(mid + 4, 11, o.right, { s: 11, c: "#bbb" }) + (o.one ? "" : dyT(mid - 4, 11, o.left, { s: 11, c: "#bbb", a: "end" })), now = null;
  rows.forEach((r, i) => {
    if (now == null && r.p < spot) now = top + i * rh + rh / 2;
    const y = top + (i + (now == null ? 0 : 1)) * rh;
    const tag = (o.tags || {})[r.k];
    g += dyT(x0 - 4, y + 11, dyP(Math.round(r.p)), { a: "end", s: 11, b: !!tag, c: tag ? "#fff" : "#bbb" }) + (r.r ? dyB(mid, y + 2, Math.max(1, r.r / max * wR), rh - 4, "#fff") : "") + (r.l ? dyB(mid - Math.max(1, r.l / max * wL), y + 2, Math.max(1, r.l / max * wL), rh - 4, "#000") + dyB(mid - Math.max(1, r.l / max * wL), y + 2, Math.max(1, r.l / max * wL), rh - 4, DYS) : "");
    if (tag) { const w = tag.length * 6 + 8, left = (r.r || 0) >= (r.l || 0) && !o.one; g += dyB(left ? mid - w - 6 : W - w, y + 1, w, rh - 2, "#000") + dyT(left ? mid - 9 : W - 4, y + 11, tag, { a: "end", s: 11, b: 1 }); }
  });
  if (now != null) g += dyL(x0, now, W, now, "#fff", 1.2, "4 3") + dyB(0, now - 7, 58, 14, "#fff") + dyT(29, now + 4, "Now", { a: "middle", s: 11, b: 1, c: "#000" });
  return dySvg(W, H, dyL(mid, top, mid, H - 6, "#666", 1) + g, o.label);
}
// lines over an x axis: lines [{p: [[x, y]], dash}], marks [{x, t}], zero = shade above and below 0
function rpLine(lines, o) {
  const W = 360, H = o.h || 170, L = 44, Rr = 10, T = 22, B = 26, all = lines.flatMap(l => l.p), xs = all.map(p => p[0]), ys = all.map(p => p[1]).concat(o.zero ? [0] : []);
  const x1 = Math.min(...xs), x2 = Math.max(...xs), lo = Math.min(...ys), hi = Math.max(...ys), pad = (hi - lo || 1) * .08, y1 = o.floor0 ? 0 : lo - pad, y2 = hi + pad;
  const X = v => L + (v - x1) / (x2 - x1 || 1) * (W - L - Rr), Y = v => T + (y2 - v) / (y2 - y1) * (H - T - B), path = p => p.map(([a, b], i) => (i ? "L" : "M") + X(a).toFixed(1) + " " + Y(b).toFixed(1)).join("");
  let g = dyL(L, H - B, W - Rr, H - B, "#555", 1);
  if (o.zero) {
    const p = lines[0].p, side = s => `M${X(p[0][0])} ${Y(0)}` + p.map(([a, b]) => `L${X(a).toFixed(1)} ${Y(s > 0 ? Math.max(0, b) : Math.min(0, b)).toFixed(1)}`).join("") + `L${X(p[p.length - 1][0])} ${Y(0)}Z`;
    g += `<path d="${side(1)}" fill="#fff" opacity=".35"/><path d="${side(-1)}" fill="${DYS}" opacity=".5"/>` + dyL(L, Y(0), W - Rr, Y(0), "#888", 1) + dyT(L - 5, Y(0) + 4, "0", { a: "end", s: 11, c: "#bbb" });
  } else [lo, hi].forEach(v => { g += dyL(L, Y(v), W - Rr, Y(v), "#333", 1) + dyT(L - 5, Y(v) + 4, o.y(v), { a: "end", s: 11, c: "#bbb" }); });
  g += lines.map(l => `<path d="${path(l.p)}" fill="none" stroke="${l.dash ? "#aaa" : "#fff"}" stroke-width="2.2"${l.dash ? ' stroke-dasharray="5 4"' : ""}/>`).join("");
  const mk = (o.marks || []).filter(m => m.x >= x1 && m.x <= x2).sort((a, b) => a.x - b.x), tx = dySpread(mk.map(m => X(m.x)), 78, L + 30, W - 40);
  mk.forEach((m, i) => { g += dyL(X(m.x), T - 6, X(m.x), H - B, "#ddd", 1, "3 3") + dyT(tx[i], 11, m.t, { a: "middle", s: 11, b: 1 }); });
  g += (o.x || []).map(([v, t], i, a) => dyT(X(v), H - 9, t, { a: i === 0 ? "start" : i === a.length - 1 ? "end" : "middle", s: 11, c: "#bbb" })).join("");
  return dySvg(W, H, g, o.label);
}
// upright bars with a number on each
function rpCols(v, o) {
  const W = 360, H = 150, n = v.length, bw = W / n, max = Math.max(...v.map(x => x.v)) || 1;
  return dySvg(W, H, v.map((x, i) => { const h = x.v / max * (H - 48), X = i * bw + bw * .18; return dyB(X, H - 22 - h, bw * .64, h, x.on === false ? "#777" : "#fff") + dyT(i * bw + bw / 2, H - 27 - h, o.f(x.v), { a: "middle", s: n > 9 ? 10 : 12, b: 1 }) + dyT(i * bw + bw / 2, H - 7, x.t, { a: "middle", s: n > 9 ? 9 : 11, c: "#bbb" }); }).join("") + dyL(0, H - 22, W, H - 22, "#555", 1), o.label);
}
function rpOdds(rows) {          // one bar per row, filled to its chance
  const W = 360, rh = 30;
  return dySvg(W, rows.length * rh + 4, rows.map(([t, v], i) => { const y = i * rh + 2; return dyT(0, y + 17, t, { s: 12.5 }) + dyB(150, y + 5, 158, 16, "#2c2c2c") + dyB(150, y + 5, 158 * v, 16, "#fff") + dyT(W, y + 18, Math.round(v * 100) + "%", { a: "end", b: 1, s: 14 }); }).join(""), "Chances");
}

// a grid of squares: z rows (top first) from -1 to 1 or 0 to 1, solid = high, striped = below zero; txt = a number in each square
function rpGrid(ys, xs, z, o = {}) {
  const W = 360, L = o.left || 62, T = 18, w = (W - L) / xs.length, h = o.rh || 15, H = T + ys.length * h + 4, every = Math.ceil(xs.length / 6);
  let g = xs.map((x, i) => i % every ? "" : dyT(L + (xs.length > 8 ? i * w : i * w + w / 2), 11, x, { s: 11, c: "#bbb", a: xs.length > 8 ? "start" : "middle" })).join("");
  ys.forEach((y, i) => { g += y == null ? "" : dyT(L - 5, T + i * h + h - 4, y, { a: "end", s: 11, c: (o.hot || {})[i] ? "#fff" : "#bbb", b: (o.hot || {})[i] });
    z[i].forEach((v, k) => { if (v == null) return; const X = L + k * w + .5, Y = T + i * h + .5, a = Math.min(1, Math.abs(v)); g += dyB(X, Y, w - 1, h - 1, "#161616") + (a > .02 ? dyB(X, Y, w - 1, h - 1, v < 0 ? DYS : "#fff", Math.max(.08, a).toFixed(2)) : "") + (o.txt ? dyT(X + w / 2, Y + h - 5, o.txt[i][k], { a: "middle", s: 11, b: 1, c: a > .55 ? "#000" : "#fff" }) : ""); }); });
  if (o.now != null) g += dyL(L, T + o.now * h, W, T + o.now * h, "#fff", 1.5, "4 3");
  return dySvg(W, H, g, o.label);
}

// why a point in the case for each side matters
const RPWHY = [[/^More room up/, "Price is nearer the put wall than the call wall."], [/^More room down/, "Price is nearer the call wall than the put wall."], [/^Holding above the gamma/, "Dealers buy dips and sell rallies here, which supports price."],
  [/^Below the gamma/, "Dealers sell drops and buy rallies here, which makes moves faster."], [/gamma is negative/, "Today's options can push a move further instead of fading it."], [/gamma is positive/, "Today's options absorb moves."],
  [/^Above the .* call wall/, "Dealers have to buy as price rises past it."], [/^Below the .* put wall/, "Dealers have to sell as price falls past it."], [/^Put-heavy/, "More puts than calls are trading, which is defensive."], [/^Call-heavy/, "More calls than puts are trading."],
  [/flow tilted to calls/, "Calls led the last hour of trading."], [/flow tilted to puts/, "Puts led the last hour of trading."], [/^Puts added/, "New downside positions were opened overnight."], [/^Calls added/, "New upside positions were opened overnight."],
  [/^Volatility term/, "How near-term volatility is priced against later volatility."], [/^Skew/, "How much more puts cost than calls, against last session."], [/^Already moved/, "The day has used up what options priced for it."]];
// just the time of day, asked for by itself: iPhones write "Dec 24 at 9:36 AM" where Chrome writes "Dec 24, 9:36 AM", so a date and time is never cut apart
const rpHour = t => new Date(t).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" });
const RPDO = { RESPECT: "Hold", CHOP: "Chop", DISRESPECT: "Break" };
const RPTERMS = [["GEX (gamma exposure)", "how much dealers must buy or sell when price moves 1%. Positive slows price down, negative speeds it up."], ["Gamma flip", "the price where dealer gamma changes from positive to negative. Calmer above it, faster below it."],
  ["Call wall", "the price with the most call gamma. It often acts as a ceiling."], ["Put wall", "the price with the most put gamma. It often acts as a floor, and a break of it can run."], ["0DTE", "options that expire today. They matter most for moves inside the day."],
  ["Open interest", "option contracts still open from earlier days."], ["Expected move", "how far options priced the day to go. One SD holds about two days in three."], ["Move edge", "the end of that expected move."], ["Implied volatility (IV)", "how big a move option prices are paying for."],
  ["Skew", "how much more puts cost than calls. A rise means more fear."], ["Charm and vanna", "dealer buying and selling caused by time passing (charm) and by volatility changing (vanna)."], ["R", "reward divided by risk. 2 R makes twice what it risks."],
  ["Grade", "how many of the app's checks agree with a setup. A is the most, C is weak."], ["Bull line and bear line", "a 5-minute close past one of them changes the day's side."]];

async function rpData(params, day, step, alive) {
  const d = {}; let n = 0;
  for (const [k, path] of RPGET) {
    if (!alive()) return null;
    step(++n, RPGET.length);
    if (k === "yest" && !(d.today && (d.today.days || []).length)) continue;
    d[k] = await api(path, { ...params, ...RPEXTRA[k], ...(k === "yest" ? { date: d.today.days.find(x => x < day) } : {}) }).catch(() => null);      // one that fails is listed at the end, the rest go on
  }
  return d;
}

// j = the Day sheet, d = everything else. Returns [{s: section, b: [blocks]}]
function rpSections(j, d) {
  const c = j.call, s = j.setup, T = j.times, rg = j.regime, co = j.companies, k = j.ratio || 1, U = j.unit, out = [], miss = [];
  const at = (n, t) => t ? n + " " + stamp(t) : "", q4 = v => v == null ? null : j.root ? Math.round(v * k * 4) / 4 : v, P = v => dyP(q4(v)), P0 = v => fmt(v * k, 0), pt = v => fmt(v * k, 0), opt = at("Options", T.options), pc = v => Math.round(v * 100) + "%", us = v => "$" + big(Math.abs(v));
  const sec = (name, list) => { const b = list.filter(Boolean); if (b.length) out.push({ s: name, b }); }, need = (ok, name, why) => { if (!ok) miss.push([name, why]); return !!ok; };
  const near = (rows, n = 21) => rows.slice().sort((a, b) => Math.abs(a.strike - sp) - Math.abs(b.strike - sp)).slice(0, n).sort((a, b) => b.strike - a.strike), sp = d.map ? d.map.spot : j.spot / k;
  const a = c.watch.above, b = c.watch.below, px = x => x ? dyP(x.price) : null, r80 = j.range && j.range.rows[0], z = d.zero && d.zero.data && d.zero.data.available ? d.zero.data : null, fl = d.flip && d.flip.data && d.flip.data.found ? d.flip.data : null;
  const side = c.side === "NONE" ? "No side yet: the votes are tied" : `${c.strength} ${c.side === "BULL" ? "bullish" : "bearish"} lean`, tr = c.type;
  const evs = d.events ? d.events.events : [], evToday = j.events || [];

  const none = String(j.no_setup || "").split(/\.\s/)[0].replace(/\.$/, "").replace("has more of the team for it than against it", "has more for it than against it") + ".";      // the rest of it is in index prices

  // 1. the plan
  const brief = [[`${side}. ${DYTYPE[tr]}.`, 1]];
  if (c.bull || c.bear) brief.push([[c.bull && `Bullish above ${dyP(c.bull.price)}`, c.bear && `bearish below ${dyP(c.bear.price)}`].filter(Boolean).join(", ").replace(/^b/, "B") + `${c.bull && c.bear ? ", and choppy in between" : ""}.`]);
  if (r80) brief.push([`On 8 days in 10 the high stays under ${dyP(r80.high)} and the low stays over ${dyP(r80.low)}.`]);
  brief.push([s ? `Best setup: ${s.side.toLowerCase()} at ${dyP(s.entry)}, stop ${dyP(s.stop)}, target ${dyP(s.target)}. That risks ${dyPts(s.risk)} points to make ${dyPts(s.reward)}. Grade ${s.grade}${s.grade === "C" ? ", which is weak" : ""}.` : `Best setup: no trade. ${none}`]);
  if (d.map) brief.push([`Dealers: ${{ long: "long gamma, so moves tend to slow down at levels", short: "short gamma, so breaks tend to run", transition: "price is at the flip, so it can turn either way" }[d.map.regime.state] || "no clear reading"}.`]);
  brief.push([evToday.length ? `Watch the clock: ${evToday.map(e => `${e.name}${e.time ? " at " + hm12("2000-01-01 " + e.time) : ""}`).join(", ")}.` : "No event on the app's calendar today."]);
  const past = [[c.bull, "above"], [c.bear, "below"]].filter(([x]) => x && x.past).map(([x, w]) => [`${pc(x.past.held)} of the ${x.past.n} past days that got this far closed ${w} it.`]);
  sec("The plan", [
    { t: "The day in short", at: at("Made", T.made), wide: 1, big: 1, l: brief },
    { t: "Bull or bear", at: opt, svg: dyDial(c), l: [...c.votes.map(v => [`${v.name}: ${v.vote > 0 ? "up. " + v.why : v.vote < 0 ? "down. " + v.why : "no vote. " + v.why}.`]), [j.locked ? `Locked ${stamp(c.at)}.` : "Not locked yet. It locks at 9:30 AM ET."]],
      ex: "Four separate checks each vote up, down or nothing, and the side with more votes wins. They count the same. One vote in it is a weak lean, so wait for a line to break." },
    { t: "High and low of the day", at: j.open_is_real ? at("Open", j.opens) : at(U, T.nq), ...(j.range ? { svg: dyRange(j), l: [[`HOD, 80% to 100%: ${dyP(j.range.rows[0].high)} to ${dyP(j.range.rows[3].high)}`, 1], [`LOD, 80% to 100%: ${dyP(j.range.rows[0].low)} to ${dyP(j.range.rows[3].low)}`, 1]],
      ex: `80% means 8 days in 10 stayed inside. 100% is the furthest any of ${j.range.n} days went. Take profit before the 80% lines, and don't chase a move already past them.` } : { l: [["Not loaded yet."]] }) },
    c.bull || c.bear ? { t: "Where it changes", at: at(U, T.nq), svg: dyFlip(j), l: past, ex: "A break is a 5-minute close past the line, not a wick. If it breaks and closes back inside, treat the day as choppy again." } : null,
    s ? { t: `Best setup: ${s.side}, grade ${s.grade}`, at: at("Made", T.made), svg: dySetup(s, U), l: [[`Risk ${dyPts(s.risk)} pts. Reward ${dyPts(s.reward)} pts. ${fmt(s.r, 1)} R.`, 1], [`${s.kind === "fade" ? "At the level" : "On the break"}: ${s.label}`], [`${pc(s.chance)} chance price reaches the entry${s.p_win == null ? "" : `, then ${pc(s.p_win)} that it hits the target before the stop`}.`],
        ...(s.against ? [[`This trades against the ${c.side.toLowerCase()} call.`]] : []), ...(s.far ? [["The target is past the 80% line, so take some off before it."]] : [])], ex: s.grade === "C" ? "Grade C is weak. Sitting out is a fine trade too." : "Wait for price to come to the entry. If it never gets there, there is no trade." }
      : { t: "Best setup: no trade", at: at("Made", T.made), l: [[none]], ex: "No trade is a result too. Nothing scored well enough to risk points on." },
  ]);

  // 2. levels
  const card_ = (x, up, next, back) => ({ t: `${dyP(x.price)}  ${x.names.slice(0, 2).join(" + ")}`, at: `${x.main ? "Main level. " : ""}${{ HOLD: "Should hold", BREAK: "Should break", CHOP: "Could go either way" }[x.call]}. ${at(x.traded ? "Traded" : "Options", x.at)}`,
    two: [[dyPic(up, false), `Holds: ${up ? "short" : "long"} to ${back || "the middle"}`], [dyPic(up, true), `Breaks: ${up ? "long" : "short"} to ${next || "open air"}`]] });
  const ses = {}; (j.sessions || []).forEach(x => { ses[x.name] = x; });
  const pair = (n, h, l) => ses[h] || ses[l] ? [n, ses[h] ? dyP(ses[h].price) : "-", ses[l] ? dyP(ses[l].price) : "-"] : null, prow = [pair("Overnight", "Overnight high", "Overnight low"), pair("Asia", "Asia high", "Asia low"), pair("London", "London high", "London low"), pair("Yesterday", "Yesterday's high", "Yesterday's low")].filter(Boolean);
  const one = ["Midnight open", "8:30 open", "Yesterday's close"].filter(n => ses[n]).map(n => [`${n}: ${dyP(ses[n].price)}`]), yc = ses["Yesterday's close"];
  const lm = d.map ? d.map.levels.filter(x => x.futures != null || !j.root) : [], stacks = d.stack ? d.stack.stacks : [];
  const bk = d.book && d.book.scenarios ? d.book : null, plan3 = bk ? ["bullish", "bearish", "choppy"].filter(n => bk.scenarios[n]).map(n => { const x = bk.scenarios[n]; return [n.replace(/^./, m => m.toUpperCase()) + (n === bk.today ? " (today)" : ""), x.trigger || "-", (x.targets || []).slice(0, 3).map(v => dyP(Math.round(v))).join(", ") || "-", x.invalid || "-"]; }) : [];
  const hot = d.act && d.act.data && d.act.data.hot_spots || [];
  need(prow.length, "Overnight, London and Asia highs and lows", "needs NQ's own trades, which the iPhone app loads"); need(lm.length, "Every level", "no options data yet");
  sec("Levels", [
    a.length + b.length ? { t: "Levels for the New York open", at: at(U, T.nq), svg: dyMap(j), ex: "These are the strongest levels close to price. The boxes that follow show what a hold and a break look like at each one, and where price would go next." } : null,
    prow.length ? { t: "Where price already traded", at: at(U, T.nq), tb: { h: ["Session", "High", "Low"], w: [.4, .3, .3], r: prow }, l: [...one, ...(yc ? [[`${U} is ${dyPts(Math.abs(j.spot - yc.price))} points ${j.spot >= yc.price ? "above" : "below"} yesterday's close.`, 1]] : [])], ex: "Real traded prices. Stops sit just past these highs and lows, so price often reaches for them early in the New York session, then either turns or runs." } : null,
    lm.length ? { t: "Every options level, highest first", at: opt, wide: 1, tb: { h: [U, "From price", "What is there", "Expect", "Reaches it today"], w: [.13, .12, .47, .11, .17], r: lm.map(x => { const v = j.root ? x.futures : x.value, dd = v - j.spot; return [dyP(Math.round(v * 4) / 4), (dd > 0 ? "+" : "") + fmt(dd, 0), x.label.split(" / ").slice(0, 4).join(", "), RPDO[x.call] || "-", x.chance == null ? "-" : x.chance < .01 ? "under 1%" : pc(x.chance)]; }), bold: 0 },
      ex: "Hold: price should stall and turn there. Chop: expect wicks both ways, so wait for a clean close away from it. Break: price should go through with little pause. Several names on one price make it stronger. The last column is the chance price touches it today." } : null,
    ...a.map((x, i) => card_(x, true, px(a[i + 1]), px(a[i - 1] || b[0]))).reverse(), ...b.map((x, i) => card_(x, false, px(b[i + 1]), px(b[i - 1] || a[0]))),
    stacks.length ? { t: "Stacked zones", at: opt, wide: stacks.length > 2 ? 1 : 0, tb: { h: ["Zone", "What agrees", "Expect"], w: [.28, .56, .16], r: stacks.slice(0, 6).map(x => [`${dyP(Math.round(x.futures_low ?? x.low))} to ${dyP(Math.round(x.futures_high ?? x.high))}`, x.family_names.slice(0, 4).join(", "), RPDO[x.call] || "-"]), bold: 0 }, ex: "Places where at least three different kinds of level land together. More reasons to react in one spot, so these matter more than a single level." }
      : d.stack ? { t: "Stacked zones", at: opt, l: [["None right now.", 1]], ex: "A stack needs at least three different kinds of level at one price. Without one, treat each level on its own and size down." } : null,
  ]);

  if (plan3.length) out[out.length - 1].b.push({ t: `Playbook: ${bk.today} is the best fit, ${bk.confidence} confidence`, at: at("Made", T.made), wide: 1, tb: { h: ["Plan", "It is on when price", "Targets", "It is off on"], w: [.15, .35, .22, .28], r: plan3.map(x => x.map(v => String(v).replace(/(\d)\.\d\d(?=\))/g, "$1"))), bold: 0 }, l: bk.reasons.slice(0, 5).map(x => [`${x.scenario.replace(/^./, m => m.toUpperCase())}: ${x.reason}`]),
    ex: "Three plans so you are not stuck with one idea. Start with today's plan, and switch when its last column happens. It is scored apart from the bull or bear call, so when the two disagree, trade smaller." });

  // 3. dealers
  const gx = d.gex ? near(d.gex.data.strikes) : [], net = r => ({ k: r.strike, p: r.strike * k, r: r.net_gex > 0 ? r.net_gex : 0, l: r.net_gex < 0 ? -r.net_gex : 0 }), tot = d.gex ? d.gex.data.total_net_gex : 0;
  const big3 = rows => rows.slice().sort((x, y) => Math.abs(y.net_gex) - Math.abs(x.net_gex)).slice(0, 3).map(x => `${P0(x.strike)} (${x.net_gex > 0 ? "positive" : "negative"})`).join(", ");
  const lv = d.levels ? d.levels.levels : [], wall = cat => (lv.find(x => x.category === cat) || {}).value, cw = wall("gex_call_zone"), pw = wall("gex_put_zone"), gk = d.greeks ? d.greeks.data : null, dv = c.votes.find(v => v.name === "Dealers");
  const gc = d.pre && d.pre.gamma_curve && d.pre.gamma_curve.all.length ? d.pre.gamma_curve.all.filter(g => Math.abs(g.price / sp - 1) < .035) : [];
  const im = d.imap && d.imap.available && d.imap.times.length > 1 ? d.imap : null; let igrid = null;
  if (im) {
    const ix = im.strikes.map((v, i) => [v, i]).sort((x, y) => Math.abs(x[0] - sp) - Math.abs(y[0] - sp)).slice(0, 19).sort((x, y) => y[0] - x[0]), mx = Math.max(...ix.flatMap(([, i]) => im.z[i].map(v => Math.abs(v || 0)))) || 1, nw = ix.findIndex(([v]) => v < sp);
    igrid = rpGrid(ix.map(([v]) => P0(v)), im.times.map(t => rpHour(t).replace(/\s[AP]M/, "")), ix.map(([, i]) => im.z[i].map(v => v == null ? null : Math.sign(v) * Math.sqrt(Math.abs(v) / mx))), { now: nw < 0 ? null : nw, label: "Dealer gamma through the day" });
  }
  need(im, "GEX through the day", "needs two half hours of today's data"); need(gx.length, "Gamma by strike", "no options data yet");
  sec("How dealers are positioned", [
    gx.length ? { t: "GEX by strike, every expiry", at: opt, svg: rpBars(gx.map(net), sp * k, { right: "Positive: slows price", left: "Negative: speeds it up", tags: { [cw]: "Call wall", [pw]: "Put wall" }, label: "Dealer gamma by strike" }), l: [[`Total: ${tot >= 0 ? "positive" : "negative"}, ${us(tot)} for each 1% move.`, 1], [`Biggest of all strikes: ${big3(d.gex.data.strikes)}.`], ...(cw || pw ? [[[cw && `Call wall ${P0(cw)}`, pw && `Put wall ${P0(pw)}`].filter(Boolean).join(". ") + "."]] : [])],
      ex: "Long solid bars act like magnets and brakes, so fade moves into them. Long striped bars are places price tends to move through fast." } : null,
    z ? { t: z.is_today ? "0DTE GEX: today's options only" : "GEX: the next expiry only", at: opt, svg: rpBars(near(z.strikes).map(net), sp * k, { right: "Positive", left: "Negative", tags: { [z.call_wall]: "Call wall", [z.put_wall]: "Put wall" }, label: "Same-day dealer gamma by strike" }), l: [[[z.call_wall && `Call wall ${P0(z.call_wall)}`, z.put_wall && `Put wall ${P0(z.put_wall)}`, z.flip && `Flip ${P(z.flip)}`].filter(Boolean).join(". ") + ".", 1], [`${pc(z.gross_share)} of all gamma near price expires ${z.is_today ? "today" : "then"}.`]],
      ex: z.gross_share > .4 ? "Today's options carry a lot of the gamma, so these walls should matter most, more so in the last two hours." : "Longer-dated options still carry most of the gamma, so give the walls in the first chart more weight than these." } : null,
    gc.length > 5 ? { t: "Gamma flip", at: opt, svg: rpLine([{ p: gc.map(g => [g.price * k, g.total_gex]) }], { zero: 1, x: [[gc[0].price * k, P0(gc[0].price)], [gc[gc.length - 1].price * k, P0(gc[gc.length - 1].price)]], marks: [...(fl ? [{ x: fl.flip * k, t: "Flip" }] : []), { x: sp * k, t: "Now" }], label: "Dealer gamma at each price" }),
      l: [[fl ? `Flip ${P(fl.flip)}. Price is ${pt(Math.abs(sp - fl.flip))} points ${sp >= fl.flip ? "above" : "below"} it.` : "No single flip was found near price.", 1]], ex: "Solid is where dealers calm price, striped is where they push it. Crossing the flip is when a range day can turn into a trend day." } : null,
    ...(gk ? [["dex", "Dealer delta by strike", "Long: they own it", "Short: they owe it", "Dealers holding a lot of delta at one strike must trade a lot when price crosses it, so expect heavier trading there."], ["charm", "Charm by strike", "Dealers sell", "Dealers buy", "What time passing alone makes dealers do, by strike. It is strongest on expiring options late in the day."], ["vanna", "Vanna by strike", "Buy if IV falls", "Sell if IV falls", "What a change in volatility makes dealers do. After news, volatility often drops and solid strikes get bought."]].map(([n, t, rt, lt, ex]) => ({ t, at: opt, svg: rpBars(near(gk.strikes).map(x => ({ k: x.strike, p: x.strike * k, r: Math.max(0, x[n]), l: Math.max(0, -x[n]) })), sp * k, { right: rt, left: lt, label: t }), ex })) : []),
    ...(d.weigh ? [{ t: "The flip, measured two ways", at: opt, tb: { h: ["Weighted by", "Flip"], w: [.62, .38], r: d.weigh.data.rows.map(x => [x.label.replace(/ \(.*/, ""), x.found ? P(x.flip) : "Not found"]) }, ex: "One uses positions held, the other what traded today. Close together means the flip is solid. Far apart means trust it less." }] : []),
    igrid ? { t: "GEX through the day", at: at("Options", im.times[im.times.length - 1]), svg: igrid, ex: "Each column is a half hour. Solid is positive gamma and striped is negative. A strike that gets brighter is building, and one that fades is losing its hold on price." } : null,
    gk ? { t: "Dealer flows into the close", at: opt, l: [[dv && dv.vote ? `Time passing (charm): dealers ${dv.vote > 0 ? "buy" : "sell"} about ${us(gk.drift_to_close)} into the close.` : "Time passing (charm): no clear push.", 1], [`Volatility (vanna): if volatility falls, dealers ${gk.totals.vanna > 0 ? "buy" : "sell"}. If it rises, they ${gk.totals.vanna > 0 ? "sell" : "buy"}.`, 1], [`Net delta: dealers are ${gk.totals.dex > 0 ? "long" : "short"} ${us(gk.totals.dex)}.`],
      ...[["Charm is heaviest at", "charm"], ["Vanna is heaviest at", "vanna"]].filter(([, n]) => d.greeks.zones[n] && d.greeks.zones[n].length).map(([t, n]) => [`${t} ${d.greeks.zones[n].slice(0, 2).map(x => P0(x.center)).join(" and ")}.`])], ex: "Modeled, not observed: nobody publishes what dealers really hold. Charm matters most in the last two hours. Vanna matters when volatility moves fast, such as after news." } : null,
  ]);

  // 4. positions
  const oi = d.oi && d.oi.data.strikes.length ? d.oi.data : null, vo = d.volume && d.volume.data.total_calls + d.volume.data.total_puts > 0 ? d.volume : null, oc = d.pre && d.pre.oi_change && d.pre.oi_change.available ? d.pre.oi_change : null;
  const cp = r => ({ k: r.strike, p: r.strike * k, r: r.call, l: r.put }), add = oc ? oc.change_by_strike.map(x => ({ ...x, t: x.call + x.put })).filter(x => Math.abs(x.strike / sp - 1) < .08) : [], ups = add.filter(x => x.t > 0).sort((x, y) => y.t - x.t).slice(0, 6);
  const sum = (f, w) => add.filter(w).reduce((n, x) => n + Math.max(0, x[f]), 0), ca = sum("call", x => x.strike > sp), pb = sum("put", x => x.strike < sp);
  need(vo, "Volume and unusual volume", "no options have traded yet today"); need(ups.length, "New positions overnight", "needs the app's data from the session before");
  sec("Where the contracts are", [
    oi ? { t: "Open interest by strike", at: opt, svg: rpBars(near(oi.strikes).map(cp), sp * k, { right: "Calls", left: "Puts", label: "Open interest by strike" }), l: [[`${fmt(oi.total_puts)} puts and ${fmt(oi.total_calls)} calls open. ${fmt(oi.put_call_ratio, 2)} puts for each call.`, 1], [`Biggest strikes: ${oi.top.slice(0, 4).map(x => `${P0(x.strike)} (${x.call > x.put ? "calls" : "puts"})`).join(", ")}.`]], ex: "Price is often pulled toward a very big strike as it expires. Open interest shows size, not whether the holder bought or sold." } : null,
    ups.length ? { t: "New positions since last session", at: `${stamp(oc.from)} to ${stamp(oc.to)}`, tb: { h: [U, "Calls", "Puts"], w: [.4, .3, .3], r: ups.map(x => [P0(x.strike), (x.call > 0 ? "+" : "") + fmt(x.call), (x.put > 0 ? "+" : "") + fmt(x.put)]), bold: 0 }, l: [[`Added: ${fmt(ca)} calls above price and ${fmt(pb)} puts below it.`, 1]],
      ex: ca > 1.5 * pb ? "More upside than downside was opened. That supports a bullish day a little." : pb > 1.5 * ca ? "More downside than upside was opened. Some of it is protection, so read it as caution more than a sell signal." : "Both sides added about the same, so this gives no lean. The strikes themselves are still worth watching." } : null,
    hot.length ? { t: "Activity hot spots", at: opt, tb: { h: ["Zone", "Heat", "Made of"], w: [.4, .14, .46], r: hot.slice(0, 6).map(x => [`${dyP(Math.round(x.futures_low ?? x.low))} to ${dyP(Math.round(x.futures_high ?? x.high))}`, fmt(x.heat), x.meaning.replace(/^mostly /, "")]), bold: 0 }, ex: "GEX, open interest, volume, new positions, charm, vanna and delta blended into one score out of 100. The hottest zones are where the most is at stake." } : null,
    vo ? { t: "Volume today", at: opt, svg: rpBars(near(vo.data.strikes).map(cp), sp * k, { right: "Calls", left: "Puts", label: "Volume by strike" }), l: [[`${fmt(vo.data.total_calls)} calls and ${fmt(vo.data.total_puts)} puts so far.`, 1], ...(vo.unusual_volume.flagged || []).slice(0, 4).map(f => [`Unusual: ${P0(f.strike)}, ${fmt(f.volume)} contracts, ${fmt(f.times_median, 0)} times a normal strike.`])], ex: "Volume shows where traders are active right now. Unusual strikes are the ones today's traders care about." } : null,
  ]);

  // 5. volatility
  const mo = d.models && d.models.available ? d.models : null, mv = d.moves ? d.moves.rows.slice(0, 5) : [], ed = x => dyDay(x).replace(/, \d+$/, ""), sm = d.iv && d.iv.smiles ? d.iv.smiles.filter(x => x.points.length > 8).slice(0, 2) : [], ts = d.iv ? d.iv.term_structure.filter(x => x.iv).slice(0, 7) : [];
  const dim = n => { const x = d.regime && d.regime.data.dimensions.find(y => y.key === n); return x && x.available ? x.reading : null; }, vx = d.vix && d.vix.available ? d.vix : null, near4 = p => p.filter(x => Math.abs(x.strike / sp - 1) < .04).map(x => [x.strike * k, x.iv * 100]);
  const sk = lv.filter(x => x.category === "iv_vega_wall"), l1 = sm[0] ? near4(sm[0].points) : [], l2 = sm[1] ? near4(sm[1].points) : [], usual = mo && mo.map ? mo.map.usual : null, em = mo && mo.em ? mo.em : [];
  const mny = [.03, .02, .01, 0, -.01, -.02, -.03], sfx = d.iv && d.iv.smiles ? d.iv.smiles.filter(x => x.points.length > 8).slice(0, 5) : [], sfz = sfx.length > 1 ? mny.map(m => sfx.map(x => { const q = x.points.reduce((b, y) => Math.abs(y.strike - sp * (1 + m)) < Math.abs(b.strike - sp * (1 + m)) ? y : b); return Math.abs(q.strike / sp - 1 - m) < .006 ? q.iv : null; })) : [], sfv = sfz.flat().filter(v => v != null), slo = Math.min(...sfv), shi = Math.max(...sfv);
  need(mo && mo.map, "Volatility map and half-hour moves", "only the iPhone app loads those prices");
  const heat = mo ? mo.index < 25 ? "Quiet" : mo.index < 60 ? "Usual" : mo.index < 85 ? "Elevated" : "Stormy" : "";
  need(vx, "VIX, VIX1D, VXN and VVIX", "only the computer app loads them"); need(mo, "Volatility forecast and regime", "past sessions are not loaded yet");
  sec("Volatility: how far it can go", [
    rg ? { t: "Market regime", at: at("Close of", rg.at), svg: dyRegime(rg), l: [[rg.say, 1], [`50-day average: ${fmt(Math.abs(rg.gap50) * 100, 1)}% ${rg.gap50 > 0 ? "above" : "below"}. 200-day: ${fmt(Math.abs(rg.gap200) * 100, 1)}% ${rg.gap200 > 0 ? "above" : "below"}.`], [`${rg.names.map((n, i) => `${n} ${pc(rg.odds[i])}`).join(", ")}. It carries into the next day ${pc(rg.stay)} of the time.`]], ex: "Trend runs down the side and wildness along the bottom. In calm boxes fade the edges. In wild boxes use wider stops and smaller size." } : null,
    d.regime ? { t: `Options regime: ${d.regime.data.label}`, at: opt, l: [[`Confidence: ${d.regime.data.confidence}.`, 1], ...[["Volatility", "vol"], ["Near against later", "term"], ["Skew", "skew"], ["Range today", "range"]].filter(([, n]) => dim(n)).map(([t, n]) => [`${t}: ${dim(n).replace(/ \(rough fixed ranges\)/, "")}.`])], ex: d.regime.data.meaning } : null,
    mv.length ? { t: "Expected move from options", at: opt, tb: { h: ["By", "Points", "Low", "High"], w: [.22, .2, .29, .29], r: mv.map(x => [ed(x.expiry), "± " + pt(x.sd1), P0(x.sd1_levels.down), P0(x.sd1_levels.up)]), bold: 0 }, ex: "One SD from the price now, by each expiry. Price ends inside it about two times in three. The edges are good places to take profit." } : null,
    em.length ? { t: "Fixed SD levels for the day", at: j.open_is_real ? at("From the open", j.opens) : "From price now. They fix at the 9:30 open.", tb: { h: ["SD", "Low", "High"], w: [.3, .35, .35], r: [1, 2, 3].map(n => { const f = v => { const x = em.find(e => e.k === v); return x ? dyP(Math.round(x.futures != null ? x.futures : x.price)) : "-"; }; return [n + " SD", f(-n), f(n)]; }), bold: 0 }, l: [[`One SD is ${fmt(mo.sigma * 100, 2)}% today.`, 1]], ex: "Made from how much the index has really been moving (GARCH), not from options. When these are wider than the options' move, options may be pricing the day too quiet." } : null,
    mo ? { t: `Volatility forecast: ${heat.toLowerCase()}`, at: at("Close of", rg && rg.at), svg: rpLine([{ p: mo.path.slice(-90).map((p, i) => [i, p[1]]) }], { floor0: 1, y: v => fmt(v, 1) + "%", x: [[0, ed(mo.path.slice(-90)[0][0])], [Math.min(90, mo.path.length) - 1, "Today"]], label: "One SD of a day, last 90 sessions" }), l: [[`Higher than ${mo.index}% of the last ${fmt(mo.n)} sessions.`, 1], [`A ${mo.regime.names[mo.regime.now.indexOf(Math.max(...mo.regime.now))].toLowerCase()} day usually covers about ${fmt(mo.regime.range[mo.regime.now.indexOf(Math.max(...mo.regime.now))], 1)}% from low to high.`]], ex: "The line is the size of a normal day. Big days cluster, so when it climbs, widen stops and cut size before you need to." } : null,
    usual ? { t: "How much each half hour moves", at: at("Close of", rg && rg.at), svg: rpCols(usual.map((v, i) => ({ t: mo.map.slots[i], v: v / 100 * j.spot })), { f: v => fmt(v, 0), label: "Usual range of each half hour in points" }), ex: `Usual high to low, in ${U} points, over the last weeks. The taller bars are when targets get hit. The short ones are where trades go nowhere.` } : null,
    l1.length > 5 ? { t: "Volatility by strike (skew)", at: opt, svg: rpLine([{ p: l1 }, ...(l2.length > 5 ? [{ p: l2, dash: 1 }] : [])], { y: v => fmt(v, 0) + "%", x: [[l1[0][0], fmt(l1[0][0], 0)], [l1[l1.length - 1][0], fmt(l1[l1.length - 1][0], 0)]], marks: [{ x: sp * k, t: "Now" }], label: "Implied volatility by strike" }), l: [[`Solid: ${ed(sm[0].expiry)}.${l2.length > 5 ? ` Dashed: ${ed(sm[1].expiry)}.` : ""}`], ...(sk.length ? [[`Vega walls: ${sk.slice(0, 2).map(x => P0(x.value)).join(" and ")}.`, 1]] : [])], ex: "Normally the left side is higher, because traders pay up for crash protection. A steeper left side means more fear. Vega walls are where volatility changes hit dealers hardest." } : null,
    sfz.length ? { t: "Volatility surface", at: opt, svg: rpGrid(mny.map(m => fmt(sp * (1 + m) * k, 0)), sfx.map(x => ed(x.expiry)), sfz.map(q => q.map(v => v == null ? null : .1 + .9 * (v - slo) / (shi - slo || 1))), { txt: sfz.map(q => q.map(v => v == null ? "" : fmt(v * 100, 1))), rh: 21, label: "Implied volatility by strike and expiry" }), ex: "Volatility at each price and date, in percent. Brighter costs more. Bright squares low on the left mean traders are paying up for a fast drop." } : null,
    mo && mo.map ? { t: "Volatility map, half hour by half hour", at: at("Close of", rg && rg.at), svg: rpGrid(mo.map.days.slice(0, 15).map(ed), mo.map.slots, mo.map.z.slice(0, 15).map(q => q.map(v => v == null ? null : Math.min(1, v / 2.5))), { left: 50, label: "How much each half hour moved against its usual" }), ex: "Newest day on top. Brighter squares moved more than that half hour usually does. A bright row was a wild day, and a bright column is a time of day that keeps moving." } : null,
    ts.length > 2 ? { t: "Volatility by expiry", at: opt, svg: rpCols(ts.map(x => ({ t: ed(x.expiry), v: x.iv * 100 })), { f: v => fmt(v, 1), label: "Implied volatility by expiry" }), ex: ts[0].iv > ts[ts.length - 1].iv + .005 ? "Near-term options cost more than later ones. The market expects the action soon, so be ready for faster moves." : "Later options cost the same or more than near ones. That is the normal, calm shape." } : null,
    vx ? { t: `VIX family: ${vx.regime.label.toLowerCase()}`, at: at("Cboe", (vx.rows.find(r => r.name === "VIX") || vx.rows[0] || {}).time), tb: { h: ["Index", "Now", "Change", "1-year rank"], w: [.28, .22, .24, .26], r: vx.rows.map(r => [r.name, fmt(r.value, 2), (r.change > 0 ? "+" : "") + fmt(r.change, 2), r.pct_1y == null ? "-" : pc(r.pct_1y)]), bold: 0 }, l: vx.flags.slice(0, 3).map(f => [f.text]), ex: "VIX1D is today, VIX is 30 days, VXN is the Nasdaq's own and VVIX is how jumpy VIX is. Rank is where it sits in the last year: 90% is unusually high." } : null,
  ]);

  const se = d.session && d.session.open && d.session.price.length > 2 ? d.session : null, mins = t => (new Date(t) - new Date(se.open.t)) / 60000, hr = rpHour, touched = x => x && x.available ? x.touches : [];
  const tbl = x => ({ h: ["Time", "Level", "Result"], w: [.24, .52, .24], r: touched(x).slice(-8).map(y => [hr(y.time), y.label.split(" / ").slice(0, 2).join(", "), y.result.replace(/^./, m => m.toUpperCase())]) });
  need(se, "Today's session", "starts after the 9:30 open");
  if (se) {
    const seen = se.price.filter(q => mins(q.t) >= 0), cone = se.cone.filter((_, i) => i % 3 === 0), last = se.price[se.price.length - 1], lf = se.flow[se.flow.length - 1], fw = se.flow.filter(q => mins(q.t) >= 0), g0 = se.gamma_at_spot.filter(q => mins(q.t) >= 0), xx = [[0, hr(se.open.t)], [mins(last.t), hr(last.t)]];
    sec("Today so far", [
      { t: "Price against the expected move", at: at("Open", se.open.t), svg: rpLine([{ p: seen.map(q => [mins(q.t), q.price * k]) }, ...(cone.length ? [{ p: cone.map(q => [mins(q.t), q.up1 * k]), dash: 1 }, { p: cone.map(q => [mins(q.t), q.dn1 * k]), dash: 1 }] : [])], { y: v => fmt(v, 0), x: [xx[0], ...(cone.length ? [[mins(cone[cone.length - 1].t), hr(cone[cone.length - 1].t)]] : [xx[1]])], label: "Price today with the expected move" }), ex: "Solid is price. The dashed lines are how far options expected it to get by each time. Outside them, the day is running further than priced." },
      fw.length > 2 && lf.calls + lf.puts > 0 ? { t: "Calls minus puts traded", at: at("Options", lf.t), svg: rpLine([{ p: fw.map(q => [mins(q.t), q.net]) }], { zero: 1, x: xx, label: "Calls minus puts traded today" }), l: [[`${fmt(Math.abs(lf.net))} more ${lf.net >= 0 ? "calls" : "puts"} than ${lf.net >= 0 ? "puts" : "calls"} so far.`, 1]], ex: "Rising means calls are leading. It does not say who bought and who sold, so use it to back up price, not to lead it." } : null,
      g0.length > 2 ? { t: "Dealer gamma at price, through the day", at: at("Options", g0[g0.length - 1].t), svg: rpLine([{ p: g0.map(q => [mins(q.t), q.value]) }], { zero: 1, x: xx, label: "Dealer gamma at price today" }), ex: "Above zero dealers are calming price. A drop through zero is a warning that moves can start to run." } : null,
      touched(d.today).length ? { t: "Levels touched today", at: at(U, T.nq), tb: tbl(d.today), l: [[`${d.today.touch_counts.held} held, ${d.today.touch_counts.broke} broke.`, 1]], ex: "If levels are holding, keep fading them. If they are breaking, stop fading and trade the breaks." } : null,
    ]);
  }

  // 6. odds and other setups
  const hd = d.hodlod && d.hodlod.data, ai = hd && hd.already_in, pr = hd && hd.hodlod.available && hd.hodlod.projection.hod_futures ? hd.hodlod.projection : null, mc = d.quant && d.quant.data.monte_carlo && d.quant.data.monte_carlo.available ? d.quant.data.monte_carlo : null, mr = d.quant && d.quant.data.mean_reversion, cs = d.cases && d.cases.case;
  const cards = d.plan && d.plan.available ? [...d.plan.cards, ...(d.plan.more || [])].filter(x => x.f && x.f.entry).slice(0, 5) : [], yl = mo && mo.levels ? mo.levels.cards.filter(x => x.break != null) : [], why = x => (RPWHY.find(([r]) => r.test(x)) || [, ""])[1];
  const lst = (n, x) => x.length ? [[n, 1], ...x.map(p => [`${p.title}. ${why(p.title)}`])] : [[n + " nothing right now.", 1]];
  need(ai, "Is the high or low already in", "starts after the 9:30 open"); need(mr && mr.available, "Mean reversion", "needs about an hour of today's prices");
  sec("Odds and other setups", [
    cards.length > 1 ? { t: "Every setup the app found", at: at("Made", T.made), wide: 1, tb: { h: ["Side", "Where", "Entry", "Stop", "Target", "R", "Gets there", "Grade"], w: [.09, .27, .125, .125, .125, .065, .12, .08], r: cards.map(x => [x.side, x.label, ...["entry", "stop", "target"].map(n => dyP(Math.round(x.f[n] * 4) / 4)), fmt(x.r, 1), pc(x.chance), x.grade]), bold: 0 }, ex: "A fade trades back from the level and a break trades through it. Gets there is the chance price reaches the entry today. A high R with a low grade usually means the target is far away, not that the trade is good." } : null,
    cs ? { t: "The case for each side", at: opt, wide: 1, l: [...lst("For the bulls:", cs.bull), ...lst("For the bears:", cs.bear)], ex: "Read the side you disagree with first. This list weighs options only. The call at the top also counts overnight price, so the two can differ." } : null,
    d.bias ? { t: `Bias signals: ${d.bias.data.verdict.toLowerCase()}`, at: opt, tb: { h: ["Signal", "Leans", "Why it counts"], w: [.27, .15, .58], r: d.bias.data.signals.map(x => [x.name.replace(/ \(.*| vs last session/, ""), !x.scored ? "Info" : x.lean > 0 ? "Up" : x.lean < 0 ? "Down" : "Even", x.why.split(". ")[0].replace(/\.$/, "") + "."]), bold: 0 }, ex: "This is the Options vote in the bull or bear call, taken apart. Even means that signal has nothing to say right now." } : null,
    ai && ai.high != null ? { t: "Is the high or low already in?", at: at(U, T.nq), svg: rpOdds([[`High ${P(ai.high_price)}`, ai.high], [`Low ${P(ai.low_price)}`, ai.low]]), ex: "The chance that today's high or low so far is the final one. It rises as price moves away and as the day runs out. News can still take it out." } : null,
    pr ? { t: "Where the high and low should end", at: at(U, T.nq), tb: { h: ["Chance it stays inside", "Low", "High"], w: [.44, .28, .28], r: [["50%", "p50"], ["80%", "p80"], ["95%", "p95"]].map(([n, q]) => [n, dyP(Math.round(pr.lod_futures[q])), dyP(Math.round(pr.hod_futures[q]))]) }, ex: "Updated with the time left today, so it tightens through the session. The 80% lines on the first page stay fixed from the open." } : null,
    mc ? { t: "Chance a target gets hit", at: at("Made", T.made), tb: { h: ["Target", "Long", "Short"], w: [.4, .3, .3], r: mc.rows.slice(0, 5).map(x => [x.r + " R", pc(x.long.win), pc(x.short.win)]), bold: 0 }, l: [[`Stop of ${fmt(mc.stop_futures, 0)} points. ${fmt(mc.paths)} simulated days.`, 1]], ex: `What luck alone gives you with no skill. A setup has to beat these numbers to be worth taking.${j.early_close ? " Built for a 4:00 PM close, so on this short day they read a bit high." : ""}` } : null,
    yl.length ? { t: "Yesterday's high and low", at: at("Close of", rg && rg.at), svg: rpOdds(yl.map(x => [`${x.name.replace("Yesterday's ", "").replace(/^./, m => m.toUpperCase())} ${dyP(Math.round(x.futures != null ? x.futures : x.price))}`, x.break])), l: [[`Learned from ${fmt(mo.levels.n)} touches.`]], ex: "The chance the day closes past it, if price gets there. " + (mo.levels.skill > .02 ? `It beat a flat ${pc(mo.levels.base)} guess on days it had not seen.` : `On days it had not seen it did no better than a flat ${pc(mo.levels.base)} guess, so lean on it lightly.`) } : null,
    mo && mo.snap ? { t: "Snap-back to VWAP", at: at(U, T.nq), l: [[mo.snap.works ? `A gap to VWAP takes about ${fmt(mo.snap.half_life, 0)} minutes to halve. VWAP is ${dyP(Math.round(mo.snap.vwap.futures ?? mo.snap.vwap.price))}.` : `No reliable pull to VWAP today. VWAP is ${dyP(Math.round(mo.snap.vwap.futures ?? mo.snap.vwap.price))}.`, 1]], ex: "When the pull works, VWAP is a fair target for a fade. When it does not, don't count on price coming back." } : null,
    d.quant && d.quant.data.pca && d.quant.data.pca.available ? { t: "NQ against ES", at: at("Made", T.made), l: [[d.quant.data.pca.read, 1]], ex: "When the two move together, the call is more reliable. When one breaks away alone, that move often comes back." } : null,
    mr && mr.available ? { t: "Mean reversion", at: at(U, T.nq), l: [[mr.verdict + ".", 1], ...(mr.significant && mr.half_life_minutes ? [[`Stretched moves halve in about ${fmt(mr.half_life_minutes, 0)} minutes.`]] : [])], ex: "Tells you whether fading a stretched move has been working today or not." } : null,
  ]);

  // 7. companies, calendar
  const up = d.earn && d.earn.available ? d.earn.upcoming.slice(0, 8) : null, sg = v => (v > 0 ? "+" : "") + v + "%", oth = d.all ? d.all.rows.filter(r => r.usable && r.underlying !== S.u) : [];
  need(co, "Company reports", "not loaded yet"); need(up, "Earnings calendar with NQ points", "only the computer app loads it");
  sec("Companies and calendar", [
    co ? { t: "Companies in QQQ", at: at("Checked", co.made_at), svg: dyCompanies(co).replace(/^.*?(<svg)/s, "$1"), l: [[`Fundamentals: ${co.read}. ${co.sales_up} of ${co.n} grew sales, ${co.profit_up} of ${co.profit_n} grew profit.`, 1]], ex: `Box: share of QQQ. Bar: sales growth. Arrow: profit up or down. These ${co.n} are ${fmt(co.weight, 0)}% of QQQ, so they move NQ the most. This is the big picture, not today's direction.` } : null,
    co ? { t: "Each company's last report", at: at("Checked", co.made_at), tb: { h: ["Company", "Sales", "Growth", "Profit", "Reported"], w: [.25, .2, .175, .165, .21], r: co.rows.map(r => [r.name, `$${fmt(r.revenue_bn, 1)}B`, sg(r.growth), r.profit == null ? r.up == null ? "-" : r.up ? "Up" : "Down" : sg(r.profit), r.reported_at ? ed(etStamp(r.reported_at).slice(0, 10)) : r.reported_day ? ed(r.reported_day) : "-"]), bold: 0 }, ex: "Growth is against the same quarter a year before. When a heavy name reports after the close, NQ can gap overnight, so check the next dates before you hold anything." } : null,
    up ? { t: "Earnings coming up", at: at("Checked", (d.earn.status.jobs.reports || {}).last_ok), ...(up.length ? { tb: { h: ["Company", "Date", "Weight", U + " points"], w: [.32, .26, .2, .22], r: up.map(r => [r.symbol, ed(r.report_date) + (r.estimated ? "*" : ""), fmt(r.weight * 100, 1) + "%", r.nq_points == null ? "-" : "± " + fmt(r.nq_points, 0)]), bold: 0 } } : { l: [["None of the big names report soon.", 1]] }), ex: `Points are what that one stock's expected move would do to ${U} by itself. They fill in three weeks before the report. A star means the date is not confirmed.` } : null,
    { t: "Economic calendar, next 7 days", ...(evs.length ? { tb: { h: ["Day", "Time", "Event"], w: [.24, .24, .52], r: evs.slice(0, 8).map(e => [ed(e.date), e.time ? hm12("2000-01-01 " + e.time) : "-", e.name]) } } : { l: [["Nothing on the app's calendar.", 1]] }), ex: "It shows only what is on the Events tab, so check a full calendar too. Around big releases levels often fail, so wait a few minutes after the number." },
    oth.length ? { t: "Other markets", at: at("Options", oth[0].source_timestamp), tb: { h: ["Market", "Lean", "Day type"], w: [.2, .4, .4], r: oth.map(r => [uName(r.underlying), r.verdict, r.day_type]) }, ex: `When these agree with ${U}, trust the call more. When they disagree, expect more chop.` } : null,
  ]);

  // 8. how it has done
  const rc = j.record, gr = d.plan && d.plan.available && d.plan.record ? d.plan.record.by_grade.filter(x => x.target + x.stop > 0) : [], sc = d.score ? d.score.levels.filter(x => x.measured_30 > 0) : [], days = d.score ? d.score.regime_days.filter(x => x.range != null).slice(0, 5) : [];
  const yd = d.yest && d.yest.available && d.yest.summary.rth_observations ? d.yest : null, stk = d.react ? d.react.stacks.filter(x => x.measured_30 > 0) : [];
  need(yd, "Yesterday's review", "the app was not running yesterday");
  sec("How it has done", [
    yd ? { t: `Last session: ${ed(yd.day)}`, at: `Stored ${ed(yd.day)}`, tb: tbl(yd), l: [[yd.summary.verdict || "Not enough prices to compare it.", 1], [`${yd.touch_counts.held} levels held and ${yd.touch_counts.broke} broke.`]], ex: "The last levels price reached that day. If most of them held, dealers were in control. If most broke, it was a trend day." } : null,
    stk.length ? { t: "Do stacked levels hold better?", at: at("Made", T.made), tb: { h: ["Stack", "Held", "Touches"], w: [.5, .25, .25], r: stk.map(x => [x.stack, pc(x.held_pct_30), fmt(x.measured_30)]) }, ex: "Tests the idea that more kinds of level at one price makes it stronger. If the bigger stacks don't hold more often, stop giving them extra weight." } : null,
    { t: "The bull or bear call", at: at("Made", T.made), l: [[rc && rc.n ? `Right ${rc.right} of ${rc.n} days (${pc(rc.right / rc.n)}).` : "No scored days yet.", 1]], ex: rc && rc.n >= 30 ? "Above 55% over many days would be a real edge." : "Give it at least 30 scored days before you trust it. A day counts only when the call was locked at the open." },
    sc.length ? { t: "How often each level held", at: at("Made", T.made), tb: { h: ["Level", "Held", "Touches"], w: [.5, .25, .25], r: sc.slice(0, 8).map(x => [x.kind, pc(x.held_pct_30), fmt(x.measured_30)]) }, ex: "Held means price was still on its side of the level 30 minutes later, over the last 30 days. Under about 30 touches the number is mostly luck." } : null,
    gr.length ? { t: "How the setups did", at: at("Made", T.made), tb: { h: ["Grade", "Hit target", "Stopped", "Average"], w: [.22, .27, .25, .26], r: gr.map(x => [x.grade, fmt(x.target), fmt(x.stop), x.avg_r == null ? "-" : (x.avg_r > 0 ? "+" : "") + fmt(x.avg_r, 2) + " R"]) }, ex: "Average is what each trade made in R, before fees. A grade that stays below zero is not worth trading." } : null,
    days.length ? { t: "How big past days were", at: at("Made", T.made), tb: { h: ["Day", "Range", "Against expected"], w: [.3, .3, .4], r: days.map(x => [ed(x.date), pt(x.range) + " pts", x.range_vs_move == null ? "-" : fmt(x.range_vs_move, 1) + " times"]) }, ex: "High to low against the move options priced that morning. Over 1 means the day ran further than expected." } : null,
  ]);
  sec("Words used in this report", [{ t: "What the terms mean", wide: 1, cols: RPTERMS }, miss.length ? { t: "Not in this report", wide: 1, l: miss.map(([n, w]) => [`${n}: ${w}.`]) } : null]);
  return out;
}
