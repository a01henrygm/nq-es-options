"use strict";
// Daily report: the Day sheet drawn on pages and saved as one PDF. Made on this device; nothing is uploaded.
const RPW = 816, RPH = 1056, RPM = 30, RPG = 18, RPC = (RPW - 2 * RPM - RPG) / 2, RPF = 'Inter, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif';

const RPFLAG = '<svg class="dy-svg" viewBox="0 0 220 160"><rect width="220" height="160" fill="#fff"/><path d="M0 15H220V40H0ZM0 120H220V145H0Z" fill="#0038b8"/><path d="M110 48L137.7 96H82.3ZM110 112L82.3 64H137.7Z" fill="none" stroke="#0038b8" stroke-width="5.5"/></svg>';
// the photo beside the flag: chosen on this device and kept only here
const RPKEY = "qdata.reportpic";
const rpPhoto = () => new Promise(ok => { let s = null; try { s = localStorage.getItem(RPKEY); } catch (e) { /* storage is off */ } s = s || S.rpPic; if (!s) return ok(null); const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = s; });
function rpPick(file) {
  const url = URL.createObjectURL(file), i = new Image();
  i.onload = () => {
    const h = Math.min(400, i.naturalHeight), c = document.createElement("canvas"); c.height = h; c.width = Math.round(i.naturalWidth * h / i.naturalHeight);
    c.getContext("2d").drawImage(i, 0, 0, c.width, c.height); URL.revokeObjectURL(url); S.rpPic = c.toDataURL("image/jpeg", .9);
    try { localStorage.setItem(RPKEY, S.rpPic); } catch (e) { toast("The photo is in this report, but this device could not keep it for next time."); }
    R.report();
  };
  i.onerror = () => { URL.revokeObjectURL(url); toast("That file is not a photo this device can open."); };
  i.src = url;
}
function rpImage(svg, w) {
  const [, , vw, vh] = svg.match(/viewBox="([^"]+)"/)[1].split(" ").map(Number), h = w * vh / vw;
  const src = svg.replace('<svg class="dy-svg"', `<svg xmlns="http://www.w3.org/2000/svg" width="${w * 2}" height="${h * 2}" font-family='${RPF}'`);
  return new Promise((ok, no) => { const i = new Image(); i.onload = () => ok({ i, w, h }); i.onerror = () => no(new Error("A drawing could not be made.")); i.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(src); });
}
// what goes in, top to bottom: {t: title, at: time, svg, l: [[text, bold]], two: [[svg, caption], [svg, caption]]}
function rpBlocks(j) {
  const c = j.call, s = j.setup, T = j.times, rg = j.regime, co = j.companies, at = (n, t) => t ? n + " " + stamp(t) : "", out = [];
  const pr = [[c.bull, "above"], [c.bear, "below"]].filter(([x]) => x && x.past).map(([x, w]) => [`${Math.round(x.past.held * 100)}% of the ${x.past.n} past days that got this far closed ${w} it.`]);
  out.push({ t: "Bull or bear", at: at("Options", T.options), svg: dyDial(c), l: [[(c.side === "NONE" ? "" : c.strength + " lean. ") + DYTYPE[c.type] + ".", 1], ...c.votes.map(v => [`${v.name}: ${v.vote > 0 ? "up. " + v.why : v.vote < 0 ? "down. " + v.why : "no vote. " + v.why}.`]), [j.locked ? `Locked ${stamp(c.at)}.` : "Not locked yet. It locks at 9:30 AM ET."]] });
  out.push({ t: "High and low of the day", at: j.open_is_real ? at("Open", j.opens) : at("NQ", T.nq), ...(j.range ? { svg: dyRange(j), l: [[`HOD, 80% to 100%: ${dyP(j.range.rows[0].high)} to ${dyP(j.range.rows[3].high)}`, 1], [`LOD, 80% to 100%: ${dyP(j.range.rows[0].low)} to ${dyP(j.range.rows[3].low)}`, 1], [`80% means 8 days in 10 stayed inside. 100% is the furthest any of ${j.range.n} days went.`]] } : { l: [["Not loaded yet."]] }) });
  if (c.bull || c.bear) out.push({ t: "Where it changes", at: at("NQ", T.nq), svg: dyFlip(j), l: [["A break is a 5-minute close past the line, not a wick."], ...pr] });
  out.push(s ? { t: `Best setup: ${s.side}, grade ${s.grade}`, at: at("Made", T.made), svg: dySetup(s, j.unit), l: [[`Risk ${dyPts(s.risk)} pts. Reward ${dyPts(s.reward)} pts. ${fmt(s.r, 1)} R.`, 1], [`${s.kind === "fade" ? "At the level" : "On the break"}: ${s.label}`], ...(s.grade === "C" ? [["Grade C is weak. Sitting out is a fine trade too."]] : []), ...(s.against ? [[`This trades against the ${c.side.toLowerCase()} call.`]] : []), ...(s.far ? [["The target is past the 80% line."]] : [])] }
    : { t: "Best setup: no trade", at: at("Made", T.made), l: [[j.no_setup]] });
  if (rg) out.push({ t: "Market regime", at: at("Close of", rg.at), svg: dyRegime(rg), l: [[rg.say, 1], [`50-day average: ${fmt(Math.abs(rg.gap50) * 100, 1)}% ${rg.gap50 > 0 ? "above" : "below"}. 200-day: ${fmt(Math.abs(rg.gap200) * 100, 1)}% ${rg.gap200 > 0 ? "above" : "below"}.`]] });
  if (co) out.push({ t: "Companies in QQQ", at: at("Checked", co.made_at), svg: dyCompanies(co).replace(/^.*?(<svg)/s, "$1"), l: [[`Fundamentals: ${co.read}. ${co.sales_up} of ${co.n} grew sales, ${co.profit_up} of ${co.profit_n} grew profit.`, 1], ["Box: share of QQQ. Bar: sales growth. Arrow: profit up or down."]] });
  const a = c.watch.above, b = c.watch.below, px = x => x ? dyP(x.price) : null;
  if (a.length + b.length) out.push({ t: "Levels for the New York open", at: at("NQ", T.nq), svg: dyMap(j) });
  const card_ = (x, up, next, back) => ({ t: `${dyP(x.price)}  ${x.names.slice(0, 2).join(" + ")}`, at: `${x.main ? "Main level. " : ""}${{ HOLD: "Should hold", BREAK: "Should break", CHOP: "Could go either way" }[x.call]}. ${at(x.traded ? "Traded" : "Options", x.at)}`,
    two: [[dyPic(up, false), `Holds: ${up ? "short" : "long"} to ${back || "the middle"}`], [dyPic(up, true), `Breaks: ${up ? "long" : "short"} to ${next || "open air"}`]] });
  out.push(...a.map((x, i) => card_(x, true, px(a[i + 1]), px(a[i - 1] || b[0]))).reverse(), ...b.map((x, i) => card_(x, false, px(b[i + 1]), px(b[i - 1] || a[0]))));
  return out;
}
async function rpPages(j) {
  const cv = [], day = new Date(j.day + "T12:00:00Z").toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
  let x, col;
  const flag = await rpImage(RPFLAG, 72), pic = await rpPhoto(), fh = flag.h, pw = pic ? Math.min(110, pic.naturalWidth * fh / pic.naturalHeight) : 0;
  const text = (s, X, Y, size, o = {}) => { x.font = `${o.b ? 700 : 400} ${size}px ${RPF}`; x.fillStyle = o.c || "#fff"; x.textAlign = o.a || "left"; x.fillText(s, X, Y); };
  const wrap = (s, size, b, w) => { x.font = `${b ? 700 : 400} ${size}px ${RPF}`; const out = []; let cur = ""; for (const k of String(s).split(/\s+/)) { const n = cur ? cur + " " + k : k; if (x.measureText(n).width > w && cur) { out.push(cur); cur = k; } else cur = n; } if (cur) out.push(cur); return out; };
  const page = () => {
    const c = document.createElement("canvas"); c.width = RPW * 2; c.height = RPH * 2; x = c.getContext("2d"); x.scale(2, 2); x.fillStyle = "#000"; x.fillRect(0, 0, RPW, RPH); cv.push(c);
    text("Daily report", RPM, 48, 25, { b: 1 }); text(day, RPM, 68, 13, { c: "#aaa" }); text(`${j.unit} ${dyP(j.spot)}`, RPW - RPM, 48, 25, { b: 1, a: "right" }); text(stamp(j.times.nq), RPW - RPM, 68, 13, { c: "#aaa", a: "right" });
    const fx = (RPW - flag.w - (pw ? pw + 8 : 0)) / 2;
    x.drawImage(flag.i, fx, 18, flag.w, fh);
    if (pic) { const sw = pw * pic.naturalHeight / fh; x.drawImage(pic, (pic.naturalWidth - sw) / 2, 0, sw, pic.naturalHeight, fx + flag.w + 8, 18, pw, fh); }
    x.fillStyle = "#fff"; x.fillRect(RPM, 80, RPW - 2 * RPM, 2); col = [96, 96];
    if (j.early_close && cv.length === 1) { text("Early close today at 1:00 PM ET. The day range is already shrunk for it.", RPM, 101, 13, { b: 1 }); col = [114, 114]; }
  };
  page();
  const pad = 12, iw = RPC - 2 * pad;
  for (const b of rpBlocks(j)) {
    const ti = wrap(b.t, 15, 1, iw), wt = wrap(b.at || "", 11, 0, iw), pic = b.svg ? await rpImage(b.svg, Math.min(iw, 330)) : null, two = b.two ? await Promise.all(b.two.map(([s]) => rpImage(s, 118))) : null;
    const ln = (b.l || []).flatMap(([s, bold]) => wrap(s, 12, bold, iw).map(k => [k, bold])), cap = b.two ? b.two.map(([, s]) => wrap(s, 11, 0, iw / 2 - 6)) : null;
    const h = pad * 2 + ti.length * 19 + wt.length * 15 + (pic ? pic.h + 10 : 0) + (two ? two[0].h + 6 + 14 * Math.max(...cap.map(k => k.length)) : 0) + ln.length * 17;
    let k = col[0] <= col[1] ? 0 : 1;
    if (col[k] + h > RPH - 36) { page(); k = 0; }
    const X = RPM + k * (RPC + RPG); let Y = col[k];
    x.strokeStyle = "#444"; x.lineWidth = 1; x.strokeRect(X + .5, Y + .5, RPC - 1, h - 1); Y += pad;
    ti.forEach(s => { text(s, X + pad, Y + 13, 15, { b: 1 }); Y += 19; }); wt.forEach(s => { text(s, X + pad, Y + 10, 11, { c: "#aaa" }); Y += 15; });
    if (pic) { x.drawImage(pic.i, X + (RPC - pic.w) / 2, Y + 4, pic.w, pic.h); Y += pic.h + 10; }
    if (two) { two.forEach((p, i) => { const cx = X + pad + iw * (i ? .75 : .25); x.drawImage(p.i, cx - p.w / 2, Y, p.w, p.h); cap[i].forEach((s, n) => text(s, cx, Y + p.h + 12 + n * 14, 11, { a: "center" })); }); }
    ln.forEach(([s, bold]) => { text(s, X + pad, Y + 12, 12, { b: bold, c: bold ? "#fff" : "#ccc" }); Y += 17; });
    col[k] += h + 12;
  }
  cv.forEach((c, i) => { x = c.getContext("2d"); text("Q DATA. Decision support, not a prediction.", RPM, RPH - 14, 10, { c: "#999" }); text(`Page ${i + 1} of ${cv.length}`, RPW - RPM, RPH - 14, 10, { c: "#999", a: "right" }); });
  return cv;
}
// a PDF with one picture per page (Letter)
async function rpPdf(cv) {
  const enc = new TextEncoder(), parts = [], at = []; let n = 0;
  const put = d => { const b = typeof d === "string" ? enc.encode(d) : d; parts.push(b); n += b.length; }, obj = (i, d) => { at[i] = n; put(`${i} 0 obj\n${d}\nendobj\n`); };
  put("%PDF-1.4\n%\u00e2\u00e3\n"); obj(1, "<</Type/Catalog/Pages 2 0 R>>"); obj(2, `<</Type/Pages/Count ${cv.length}/Kids[${cv.map((_, i) => `${3 + i * 3} 0 R`).join(" ")}]>>`);
  for (let i = 0; i < cv.length; i++) {
    const blob = await new Promise(ok => cv[i].toBlob(ok, "image/jpeg", .92)), img = new Uint8Array(await blob.arrayBuffer()), o = 3 + i * 3, draw = "q 612 0 0 792 0 0 cm /I Do Q";
    obj(o, `<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Resources<</XObject<</I ${o + 2} 0 R>>>>/Contents ${o + 1} 0 R>>`); obj(o + 1, `<</Length ${draw.length}>>stream\n${draw}\nendstream`);
    at[o + 2] = n; put(`${o + 2} 0 obj\n<</Type/XObject/Subtype/Image/Width ${cv[i].width}/Height ${cv[i].height}/ColorSpace/DeviceRGB/BitsPerComponent 8/Filter/DCTDecode/Length ${img.length}>>stream\n`); put(img); put("\nendstream\nendobj\n");
  }
  const x = n, k = 3 + cv.length * 3;
  put(`xref\n0 ${k}\n0000000000 65535 f \n${Array.from({ length: k - 1 }, (_, i) => String(at[i + 1]).padStart(10, "0") + " 00000 n \n").join("")}trailer\n<</Size ${k}/Root 1 0 R>>\nstartxref\n${x}\n%%EOF`);
  return new Blob(parts, { type: "application/pdf" });
}
async function rpSave(blob, name) {
  const f = new File([blob], name, { type: "application/pdf" });
  if (IS_TOUCH && navigator.canShare && navigator.canShare({ files: [f] })) { try { await navigator.share({ files: [f] }); } catch (e) { if (e.name !== "AbortError") throw e; } return; }      // iPhone: Save to Files
  try {
    const b64 = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result.split(",")[1]); r.onerror = no; r.readAsDataURL(blob); });
    const r = await fetch("/api/desktop/save-file", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ name, text: b64, b64: true }) });
    if (r.ok) { const j = await r.json(); if (j.ok) toast(`Saved ${j.name} in ${j.folder}`); else alert("Could not save the file: " + (j.reason || "unknown error")); return; }
  } catch (e) { /* not the desktop app: a browser download */ }
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

Object.assign(R, {
  async report() {
    const j = await api("/analytics/day-sheet", { underlying: S.u, convention: $("conv").value });
    if (S.tab !== "report") return;
    const cv = await rpPages(j), blob = await rpPdf(cv), name = `${j.unit} daily report ${j.day}.pdf`;
    if (S.tab !== "report") return;
    $("view").innerHTML = panel("Daily report", j.meta, `<div class="rp"><button class="go big" id="rp_dl">Download report</button> <button id="rp_pic">${await rpPhoto() ? "Change" : "Add"} photo next to the flag</button><input id="rp_file" type="file" accept="image/*" hidden>
      <p class="hint">${esc(name)}, ${cv.length} page${cv.length > 1 ? "s" : ""}. Made ${stamp(j.times.made)}. ${j.live ? "" : "It updates until 9:30, so download it as close to the open as you can."}</p><div class="rp-pages"></div></div>`);
    cv.forEach((c, i) => { c.setAttribute("role", "img"); c.setAttribute("aria-label", `Page ${i + 1} of the report`); document.querySelector(".rp-pages").appendChild(c); });
    $("rp_pic").onclick = () => $("rp_file").click(); $("rp_file").onchange = e => { if (e.target.files[0]) rpPick(e.target.files[0]); };
    $("rp_dl").onclick = () => rpSave(blob, name).catch(e => alert("Could not save the report: " + (e.message || e)));
  },
});
