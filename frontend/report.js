"use strict";
// Daily report: every report in the app (report_parts.js) drawn on pages and saved as one PDF. Made on this device; nothing is uploaded.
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
    if (S.rp) S.rp.at = 0;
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
// Lays the sections out in two columns (wide blocks take both), then draws one page at a time so a phone never holds them all. Returns [{jpg, w, h}].
async function rpPages(j, d) {
  const day = new Date(j.day + "T12:00:00Z").toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
  let x = document.createElement("canvas").getContext("2d");
  const flag = await rpImage(RPFLAG, 72), photo = await rpPhoto(), fh = flag.h, pw = photo ? Math.min(110, photo.naturalWidth * fh / photo.naturalHeight) : 0, pad = 12, bottom = RPH - 34;
  const font = (size, b) => { x.font = `${b ? 700 : 400} ${size}px ${RPF}`; };
  const text = (s, X, Y, size, o = {}) => { font(size, o.b); x.fillStyle = o.c || "#fff"; x.textAlign = o.a || "left"; x.fillText(s, X, Y); };
  const wrap = (s, size, b, w) => { font(size, b); const out = []; let cur = ""; for (const k of String(s).split(/\s+/)) { const n = cur ? cur + " " + k : k; if (x.measureText(n).width > w && cur) { out.push(cur); cur = k; } else cur = n; } if (cur) out.push(cur); return out; };
  // a block, measured: its height and a list of things to draw at (X, Y)
  const measure = async b => {
    const W = b.wide ? RPW - 2 * RPM : RPC, iw = W - 2 * pad, ops = []; let y = pad;
    const lines = (s, size, lh, o = {}, w = iw, dx = 0) => wrap(s, size, o.b, w).forEach(t => { const Y = y + size; ops.push((X, Y0) => text(t, X + pad + dx, Y0 + Y, size, o)); y += lh; });
    lines(b.t, 15, 19, { b: 1 }); if (b.at) lines(b.at, 11, 15, { c: "#aaa" });
    if (b.svg) { const p = await rpImage(b.svg, Math.min(iw, 330)), Y = y + 4; ops.push((X, Y0) => x.drawImage(p.i, X + (W - p.w) / 2, Y0 + Y, p.w, p.h)); y += p.h + 10; }
    if (b.two) {
      const ps = await Promise.all(b.two.map(([s]) => rpImage(s, 118))), cap = b.two.map(([, s]) => wrap(s, 11, 0, iw / 2 - 6)), Y = y;
      ops.push((X, Y0) => ps.forEach((p, i) => { const cx = X + pad + iw * (i ? .75 : .25); x.drawImage(p.i, cx - p.w / 2, Y0 + Y, p.w, p.h); cap[i].forEach((s, n) => text(s, cx, Y0 + Y + p.h + 12 + n * 14, 11, { a: "center" })); }));
      y += ps[0].h + 6 + 14 * Math.max(...cap.map(k => k.length));
    }
    if (b.tb) {
      const t = b.tb, xs = t.w.map((_, i) => iw * t.w.slice(0, i).reduce((n, v) => n + v, 0)); y += 4;
      [t.h, ...t.r].forEach((row, ri) => {
        const cell = row.map((v, i) => wrap(v, ri ? 12 : 11, ri && i === t.bold, iw * t.w[i] - 8)), Y = y; y += Math.max(...cell.map(k => k.length)) * 15 + 5;
        const end = y;
        ops.push((X, Y0) => { cell.forEach((ls, i) => ls.forEach((s, n) => text(s, X + pad + xs[i], Y0 + Y + 12 + n * 15, ri ? 12 : 11, { b: ri && i === t.bold, c: ri ? "#eee" : "#aaa" }))); x.fillStyle = ri ? "#2b2b2b" : "#777"; x.fillRect(X + pad, Y0 + end - 2, iw, 1); });
      });
      y += 5;
    }
    (b.l || []).forEach(([s, bold]) => lines(s, b.big ? 14 : 12, b.big ? 20 : 17, { b: bold, c: bold ? "#fff" : b.big ? "#eee" : "#ccc" }));
    if (b.cols) {
      const w = (iw - 24) / 2, y0 = y + 2, half = Math.ceil(b.cols.length / 2); let most = 0;
      [0, 1].forEach(c => { y = y0; b.cols.slice(c * half, (c + 1) * half).forEach(([n, m]) => { lines(n, 12, 16, { b: 1 }, w, c * (w + 24)); lines(m, 11.5, 15, { c: "#ccc" }, w, c * (w + 24)); y += 5; }); most = Math.max(most, y); }); y = most;
    }
    if (b.ex) { const Y = y + 3; ops.push((X, Y0) => { x.fillStyle = "#fff"; x.fillRect(X + pad, Y0 + Y + 2, 2, n * 15.5 - 2); }); y += 3; const from = y; let n = 0; wrap(b.ex, 11.5, 0, iw - 10).forEach(t => { const Y2 = y + 11.5; ops.push((X, Y0) => text(t, X + pad + 10, Y0 + Y2, 11.5, { c: "#ddd" })); y += 15.5; }); n = (y - from) / 15.5; }
    return { h: Math.ceil(y + pad - 2), W, wide: b.wide, draw: (X, Y) => { x.strokeStyle = "#444"; x.lineWidth = 1; x.strokeRect(X + .5, Y + .5, W - 1, Math.ceil(y + pad - 2) - 1); ops.forEach(f => f(X, Y)); } };
  };
  // placing: the next block goes in the shorter column; when it does not fit, a later one of the same section may fill the gap
  const pages = []; let col;
  const newPage = () => { pages.push([]); const t = j.early_close && pages.length === 1 ? 114 : 94; col = [t, t]; };
  const put = (Y, X, f) => pages[pages.length - 1].push(() => f(X, Y));
  newPage();
  for (const sec of rpSections(j, d)) {
    const left = []; for (const b of sec.b) left.push(await measure(b));
    const head = first => { const y = Math.max(...col); put(y, RPM, (X, Y) => { x.fillStyle = "#fff"; x.fillRect(X, Y, RPW - 2 * RPM, 24); text(sec.s, X + pad, Y + 17, 14, { b: 1, c: "#000" }); }); col = [y + 34, y + 34]; };
    const spot_ = m => { if (m.wide) { const y = Math.max(...col); return y + m.h <= bottom ? [0, y] : null; } const o = col[0] <= col[1] ? [0, 1] : [1, 0]; const k = o.find(i => col[i] + m.h <= bottom); return k == null ? null : [k, col[k]]; };
    if (!left.some(m => Math.max(...col) + 34 + m.h <= bottom)) newPage();
    head();
    while (left.length) {
      let i = 0, at = spot_(left[0]);
      if (!at) { i = left.findIndex(m => spot_(m)); if (i >= 0) at = spot_(left[i]); }
      if (!at) { newPage(); i = 0; at = spot_(left[0]) || [0, col[0]]; }
      const [m] = left.splice(i, 1), [k, y] = at;
      put(y, RPM + k * (RPC + RPG), m.draw);
      if (m.wide) col = [y + m.h + 10, y + m.h + 10]; else col[k] = y + m.h + 10;
    }
    col = [Math.max(...col) + 4, Math.max(...col) + 4];
  }
  const out = [];
  for (const [i, ops] of pages.entries()) {
    const c = document.createElement("canvas"); c.width = RPW * 2; c.height = RPH * 2; x = c.getContext("2d"); x.scale(2, 2); x.fillStyle = "#000"; x.fillRect(0, 0, RPW, RPH);
    text("Daily report", RPM, 48, 25, { b: 1 }); text(day, RPM, 68, 13, { c: "#aaa" }); text(`${j.unit} ${dyP(j.spot)}`, RPW - RPM, 48, 25, { b: 1, a: "right" }); text(stamp(j.times.nq), RPW - RPM, 68, 13, { c: "#aaa", a: "right" });
    const fx = (RPW - flag.w - (pw ? pw + 8 : 0)) / 2;
    x.drawImage(flag.i, fx, 18, flag.w, fh);
    if (photo) { const sw = pw * photo.naturalHeight / fh; x.drawImage(photo, (photo.naturalWidth - sw) / 2, 0, sw, photo.naturalHeight, fx + flag.w + 8, 18, pw, fh); }
    x.fillStyle = "#fff"; x.fillRect(RPM, 80, RPW - 2 * RPM, 2);
    if (j.early_close && !i) text("Early close today at 1:00 PM ET. The day range is already shrunk for it.", RPM, 101, 13, { b: 1 });
    ops.forEach(f => f());
    text("Q DATA. Decision support, not a prediction.", RPM, RPH - 14, 10, { c: "#999" }); text(`Page ${i + 1} of ${pages.length}`, RPW - RPM, RPH - 14, 10, { c: "#999", a: "right" });
    out.push({ jpg: await new Promise(ok => c.toBlob(ok, "image/jpeg", .9)), w: c.width, h: c.height }); c.width = c.height = 0;
  }
  return out;
}
// a PDF with one picture per page (Letter)
async function rpPdf(cv) {
  const enc = new TextEncoder(), parts = [], at = []; let n = 0;
  const put = d => { const b = typeof d === "string" ? enc.encode(d) : d; parts.push(b); n += b.length; }, obj = (i, d) => { at[i] = n; put(`${i} 0 obj\n${d}\nendobj\n`); };
  put("%PDF-1.4\n%\u00e2\u00e3\n"); obj(1, "<</Type/Catalog/Pages 2 0 R>>"); obj(2, `<</Type/Pages/Count ${cv.length}/Kids[${cv.map((_, i) => `${3 + i * 3} 0 R`).join(" ")}]>>`);
  for (let i = 0; i < cv.length; i++) {
    const img = new Uint8Array(await cv[i].jpg.arrayBuffer()), o = 3 + i * 3, draw = "q 612 0 0 792 0 0 cm /I Do Q";
    obj(o, `<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Resources<</XObject<</I ${o + 2} 0 R>>>>/Contents ${o + 1} 0 R>>`); obj(o + 1, `<</Length ${draw.length}>>stream\n${draw}\nendstream`);
    at[o + 2] = n; put(`${o + 2} 0 obj\n<</Type/XObject/Subtype/Image/Width ${cv[i].w}/Height ${cv[i].h}/ColorSpace/DeviceRGB/BitsPerComponent 8/Filter/DCTDecode/Length ${img.length}>>stream\n`); put(img); put("\nendstream\nendobj\n");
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

// One build at a time, in the background, so the other tabs stay usable. It is kept for five minutes and made again when it is older.
const RPOLD = 300000;
async function rpBuild(key) {
  const on = () => S.tab === "report" && S.rpKey === key, say = (n, of) => { const b = $("rp_say"); if (b && on()) b.textContent = `Putting the report together, ${n} of ${of}`; }, params = { underlying: S.u, convention: $("conv").value };
  const [j] = await Promise.all([api("/analytics/day-sheet", params)]), d = await rpData(params, j.day, say, on);
  if (!d || !on()) return;
  const pages = await rpPages(j, d), blob = await rpPdf(pages);
  if (S.rp) S.rp.urls.forEach(u => URL.revokeObjectURL(u));
  S.rp = { key, at: Date.now(), j, blob, urls: pages.map(p => URL.createObjectURL(p.jpg)), name: `${j.unit} daily report ${j.day}.pdf` };
  if (on()) await rpShow();
}
async function rpShow() {
  const { j, blob, urls, name } = S.rp;
  $("view").innerHTML = panel("Daily report", j.meta, `<div class="rp"><button class="go big" id="rp_dl">Download report</button> <button id="rp_new">Update now</button> <button id="rp_pic">${await rpPhoto() ? "Change" : "Add"} photo next to the flag</button><input id="rp_file" type="file" accept="image/*" hidden>
    <p class="hint">${esc(name)}, ${urls.length} page${urls.length > 1 ? "s" : ""}. Made ${stamp(j.times.made)}. ${j.live ? "" : "Tap Update now close to 9:30, then download it."} <b id="rp_say"></b></p><div class="rp-pages">${urls.map((u, i) => `<img src="${u}" alt="Page ${i + 1} of the report">`).join("")}</div></div>`);
  $("rp_new").onclick = () => { S.rp.at = 0; $("rp_say").textContent = "Putting the report together"; R.report(); };
  $("rp_pic").onclick = () => $("rp_file").click(); $("rp_file").onchange = e => { if (e.target.files[0]) rpPick(e.target.files[0]); };
  $("rp_dl").onclick = () => rpSave(blob, name).catch(e => alert("Could not save the report: " + (e.message || e)));
}
Object.assign(R, {
  async report() {
    const key = [S.src, S.u, $("conv").value].join("|"), have = S.rp && S.rp.key === key, shown = !!document.querySelector(".rp-pages");
    if (have && !(shown && S.rpKey === key)) await rpShow();
    else if (!have) $("view").innerHTML = panel("Daily report", null, `<p class="rp-wait" id="rp_say">Putting the report together</p>`);
    if (have && Date.now() - S.rp.at < RPOLD || S.rpBusy === key) { S.rpKey = key; return; }
    S.rpKey = S.rpBusy = key;
    rpBuild(key).catch(e => { if (S.tab !== "report" || S.rpKey !== key) return; if (have) $("rp_say").textContent = "Could not update it. This is the last one."; else showError(e); }).finally(() => { if (S.rpBusy === key) S.rpBusy = null; });
  },
});
