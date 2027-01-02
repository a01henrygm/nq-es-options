// The 3D globe of the Globe tab. Built into frontend/vendor/qglobe.js (see globe/README.md). Draws what backend/globe.py hands over and invents nothing:
// a ship or plane only ever glides between two positions that were received.
import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { mesh, feature } from "topojson-client";
import { geoEquirectangular, geoPath } from "d3-geo";
import W from "world-atlas/countries-50m.json";
const RAD = Math.PI / 180, V = T.Vector3;
const ll = (lat, lon, r = 1, o = new V()) => { const a = lat * RAD, b = lon * RAD; return o.set(r * Math.cos(a) * Math.sin(b), r * Math.sin(a), r * Math.cos(a) * Math.cos(b)); };
export const COL = { oil: "#FF8A1F", gas: "#35D6E8", cargo: "#8A96A3", box: "#5AA9FF", bulk: "#C9AE7C", navy: "#7CE07C", planes: "#F4F4F4", conflict: "#FF4D4D", energy: "#FFC233", policy: "#4DA3FF", disaster: "#C77DFF", world: "#C9D1D9", quakes: "#C77DFF" };
const COLORSPACE = "\n#include <colorspace_fragment>\n";

function landTexture(size) {
  const c = document.createElement("canvas"); c.width = size; c.height = size / 2; const g = c.getContext("2d");
  g.fillStyle = "#04080F"; g.fillRect(0, 0, size, size / 2);
  const p = geoEquirectangular().translate([size / 2, size / 4]).scale(size / (2 * Math.PI));
  g.beginPath(); geoPath(p, g)(feature(W, W.objects.land)); g.fillStyle = "#1B2129"; g.fill();
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
}
function borders(ml, color, opacity) {
  const v = [], a = new V(), b = new V(); for (const l of ml.coordinates) for (let i = 1; i < l.length; i++) { ll(l[i - 1][1], l[i - 1][0], 1, a); ll(l[i][1], l[i][0], 1, b); v.push(a.x, a.y, a.z, b.x, b.y, b.z); }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(v, 3));
  return new T.LineSegments(g, new T.LineBasicMaterial({ color, transparent: true, opacity }));
}
const HULL = [[-.3, -1.1], [.3, -1.1], [.36, .55], [-.3, -1.1], [.36, .55], [-.36, .55], [-.36, .55], [.36, .55], [0, 1.35]], HOUSE = [[-.24, -.95], [.24, -.95], [.24, -.5], [-.24, -.95], [.24, -.5], [-.24, -.5]], DECK = [[-.07, -.35], [.07, -.35], [.07, .7], [-.07, -.35], [.07, .7], [-.07, .7]];
const WAKE = [[-.3, -4.6], [.3, -4.6], [.3, -1.1], [-.3, -4.6], [.3, -1.1], [-.3, -1.1]];
const PLANE = [[0, 1.3], [-.22, -.9], [.22, -.9], [0, .45], [-1.1, -.25], [1.1, -.25], [0, -.5], [-.5, -1], [.5, -1]];
const shape = parts => { const p = [], s = []; for (const [P, a, z] of parts) for (const q of P) { p.push(q[0], q[1], z); s.push(a); } return [new T.Float32BufferAttribute(p, 3), new T.Float32BufferAttribute(s, 1)]; };
const SHIP = () => shape([[WAKE, 3, 0], [HULL, 1, 1], [DECK, .45, 2], [HOUSE, 2, 3]]), JET = () => shape([[PLANE, 1, 1]]);

// A fleet: things with a position, a heading and a colour. Positions glide from the last report to the new one.
function fleet(make, size, uni, glide) {
  const mat = new T.ShaderMaterial({ side: T.DoubleSide, transparent: true, depthWrite: false, uniforms: { s: uni.sh, t: uni.t, h: uni.lift, z: { value: size } },
    vertexShader: "attribute vec3 c,d,k;attribute float sh,w;uniform float s,z,h;varying float q,v,m;varying vec3 o;void main(){q=sh;o=k;m=w;v=position.y;vec3 x=cross(d,c);vec3 p=c*(1.+h*(1.+position.z*.03))+(d*position.y+x*position.x)*s*z;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}",
    fragmentShader: "uniform float t;varying float q,v,m;varying vec3 o;void main(){if(q>2.5){if(m<.05)discard;float e=(v+4.6)/3.5,f=fract(v*1.1+t*(.5+m*1.3));float a=smoothstep(.0,.25,f)*smoothstep(.6,.3,f)*e*e*.8;if(a<.02)discard;gl_FragColor=vec4(mix(o,vec3(1.),.35),a);}else gl_FragColor=vec4(q>1.5?mix(o,vec3(1.),.75):o*q,1.);" + COLORSPACE + "}" });
  const m = new T.Mesh(new T.InstancedBufferGeometry(), mat); m.frustumCulled = false; m.renderOrder = 2;
  let rows = [], from = new Map(), t0 = 0, moving = false, A, D, U; const a = new V(), b = new V(), n = new V(), e = new V(), q = new T.Color();
  const put = (i, p, hdg) => { A.setXYZ(i, p.x, p.y, p.z); n.set(0, 1, 0).addScaledVector(p, -p.y).normalize(); e.crossVectors(n, p); const g = (hdg || 0) * RAD; D.setXYZ(i, n.x * Math.cos(g) + e.x * Math.sin(g), n.y * Math.cos(g) + e.y * Math.sin(g), n.z * Math.cos(g) + e.z * Math.sin(g)); };
  m.rows = () => rows;
  m.at = i => [A.getX(i), A.getY(i), A.getZ(i)];
  m.set = (list, now) => {
    const old = new Map(); rows.forEach((r, i) => old.set(r.id, new V(...m.at(i))));
    rows = list; from = new Map(); moving = false; t0 = now;
    const g = new T.InstancedBufferGeometry(), [p, s] = make(), N = list.length, K = new Float32Array(N * 3); g.setAttribute("position", p); g.setAttribute("sh", s);
    A = new T.InstancedBufferAttribute(new Float32Array(N * 3), 3); D = new T.InstancedBufferAttribute(new Float32Array(N * 3), 3); U = new T.InstancedBufferAttribute(new Float32Array(N), 1);
    list.forEach((r, i) => { q.set(COL[r.kind || "planes"]); K.set([q.r, q.g, q.b], i * 3); U.setX(i, Math.min(1, (r.sog || 0) / 16)); ll(r.lat, r.lon, 1, a); const o = old.get(r.id); if (o && o.distanceTo(a) > 1e-6 && o.distanceTo(a) < .05) { from.set(i, o); moving = true; } put(i, o && from.has(i) ? o : a, r.hdg); });
    g.setAttribute("c", A); g.setAttribute("d", D); g.setAttribute("w", U); g.setAttribute("k", new T.InstancedBufferAttribute(K, 3)); g.instanceCount = N; m.geometry.dispose(); m.geometry = g;
  };
  m.step = now => { if (!moving) return; const u = Math.min(1, (now - t0) / glide); from.forEach((o, i) => { const r = rows[i]; ll(r.lat, r.lon, 1, b); put(i, a.copy(o).lerp(b, u).normalize(), r.hdg); }); A.needsUpdate = D.needsUpdate = true; if (u >= 1) moving = false; };
  // the past: each ship between the two reports around time t, hidden before its first and after its last
  m.past = (tr, t) => { moving = false; rows.forEach((r, i) => { const P = tr[r.id]; if (!P || t < P[0][0] || t > P[P.length - 1][0] + 2400) { A.setXYZ(i, 0, 0, 0); D.setXYZ(i, 0, 0, 0); U.setX(i, 0); return; }
      let lo = 0, hi = P.length - 1; while (hi - lo > 1) { const x = (lo + hi) >> 1; P[x][0] <= t ? lo = x : hi = x; }
      const u = Math.min(1, Math.max(0, (t - P[lo][0]) / (P[hi][0] - P[lo][0] || 1))); ll(P[lo][1], P[lo][2], 1, a); ll(P[hi][1], P[hi][2], 1, b); const d = a.distanceTo(b), go = d > 2e-4; e.copy(b).sub(a); const A0 = P[lo][1] * RAD, A1 = P[hi][1] * RAD, dl = (P[hi][2] - P[lo][2]) * RAD;
      const h = go ? Math.atan2(Math.sin(dl) * Math.cos(A1), Math.cos(A0) * Math.sin(A1) - Math.sin(A0) * Math.cos(A1) * Math.cos(dl)) / RAD : r.hdg; put(i, a.lerp(b, u).normalize(), h); U.setX(i, go ? .7 : 0); }); A.needsUpdate = D.needsUpdate = U.needsUpdate = true; };
  m.now = () => { rows.forEach((r, i) => { put(i, ll(r.lat, r.lon, 1, a), r.hdg); U.setX(i, Math.min(1, (r.sog || 0) / 16)); }); if (A) A.needsUpdate = D.needsUpdate = U.needsUpdate = true; };
  m.set([], 0); return m;
}
// Where ships have been: straight lines between their own reports, fading over six hours. uT hides what had not happened yet in a replay.
function trails(uni) {
  const m = new T.LineSegments(new T.BufferGeometry(), new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { u: uni.past, h: uni.lift }, vertexShader: "attribute float a;attribute vec3 k;uniform float h;varying float q;varying vec3 o;void main(){q=a;o=k;gl_Position=projectionMatrix*modelViewMatrix*vec4(position*(1.+h*.8),1.);}",
    fragmentShader: "uniform float u;varying float q;varying vec3 o;void main(){float e=u-q;if(e<0.||e>6.)discard;gl_FragColor=vec4(o,(1.-e/6.)*.75);" + COLORSPACE + "}" })); m.frustumCulled = false; m.renderOrder = 1;
  m.set = (ships, tr, t0) => { const p = [], a = [], k = [], q = new T.Color(), x = new V(), y = new V(); for (const s of ships) { const P = tr[s.id]; if (!P) continue; q.set(COL[s.kind]); for (let i = 1; i < P.length; i++) { ll(P[i - 1][1], P[i - 1][2], 1, x); ll(P[i][1], P[i][2], 1, y); if (x.distanceTo(y) < 2e-5) continue; p.push(x.x, x.y, x.z, y.x, y.y, y.z); a.push((P[i - 1][0] - t0) / 3600, (P[i][0] - t0) / 3600); k.push(q.r, q.g, q.b, q.r, q.g, q.b); } }
    const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(p, 3)); g.setAttribute("a", new T.Float32BufferAttribute(a, 1)); g.setAttribute("k", new T.Float32BufferAttribute(k, 3)); m.geometry.dispose(); m.geometry = g; };
  return m;
}
// News and quakes: a dot with a ring going out at an exact place, a wide hollow ring where only a country or sea was named.
function pulses(uni) {
  const m = new T.Mesh(new T.InstancedBufferGeometry(), new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, uniforms: { s: uni.s, t: uni.t, h: uni.lift },
    vertexShader: "attribute vec3 c,k;attribute vec3 w;uniform float s,h;varying vec3 v;varying vec2 q;varying float f,g;void main(){v=k;q=position.xy;f=w.y;g=w.z;vec3 n=normalize(vec3(c.z,0.,-c.x)+vec3(1e-5));vec3 u=cross(c,n);vec3 p=c*(1.+h*1.2)+(n*position.x+u*position.y)*s*w.x*3.4;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}",
    fragmentShader: "varying vec3 v;varying vec2 q;varying float f,g;uniform float t;void main(){float r=length(q),a;if(g>.5){a=smoothstep(.07,.03,abs(r-.62))*.9+.10*smoothstep(.66,.6,r);}else{a=smoothstep(.25,.2,r);float e=fract(t*.45+f),R=.25+.72*e;a=max(a,smoothstep(.07,.0,abs(r-R))*(1.-e)*.9);a=max(a,.16*smoothstep(1.,.2,r));}if(a<.01)discard;gl_FragColor=vec4(v,a);" + COLORSPACE + "}" }));
  m.frustumCulled = false; m.renderOrder = 3; m.list = [];
  m.set = list => { m.list = list; const g = new T.InstancedBufferGeometry(), c = [], k = [], w = [], a = new V(), q = new T.Color(); g.setAttribute("position", new T.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    list.forEach((s, i) => { ll(s.lat, s.lon, 1, a); c.push(a.x, a.y, a.z); q.set(COL[s.kind]); k.push(q.r, q.g, q.b); w.push(s.size || 1, i * .37 % 1, s.area ? 1 : 0); });
    g.setAttribute("c", new T.InstancedBufferAttribute(new Float32Array(c), 3)); g.setAttribute("k", new T.InstancedBufferAttribute(new Float32Array(k), 3)); g.setAttribute("w", new T.InstancedBufferAttribute(new Float32Array(w), 3)); g.instanceCount = list.length; m.geometry.dispose(); m.geometry = g; };
  m.set([]); return m;
}

// Lines on the ground (pipelines, lanes, borders): each row is [what it is, packed line, packed line...]; a packed line is its first point and then steps, in 1/q degree.
const unpack = (P, q) => { const o = []; let x = 0, y = 0; for (let i = 0; i < P.length; i += 2) { x += P[i]; y += P[i + 1]; o.push([x / q, y / q]); } return o; };
function ground(rows, q, color, opacity, dash, uni) {
  const v = [], l = [], a = new V(), b = new V(), c = new V(), d = new V();
  for (const r of rows) for (const P of r.lines) { const L = P.length && Array.isArray(P[0]) ? P : unpack(P, q); let run = 0; for (let i = 1; i < L.length; i++) { ll(L[i - 1][1], L[i - 1][0], 1, a); ll(L[i][1], L[i][0], 1, b); const D = a.distanceTo(b), n = Math.max(1, Math.ceil(D / .018)); c.copy(a);
    for (let k = 1; k <= n; k++) { d.copy(a).lerp(b, k / n).normalize(); v.push(c.x, c.y, c.z, d.x, d.y, d.z); l.push(run + D * (k - 1) / n, run + D * k / n); c.copy(d); } run += D; } }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(v, 3)); g.setAttribute("l", new T.Float32BufferAttribute(l, 1));
  const m = new T.LineSegments(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: new T.Color(color) }, o: { value: opacity }, d: { value: dash ? 1 : 0 }, s: uni.s, h: uni.lift }, vertexShader: "attribute float l;uniform float h;varying float q;void main(){q=l;gl_Position=projectionMatrix*modelViewMatrix*vec4(position*(1.+h*.6),1.);}",
    fragmentShader: "uniform vec3 k;uniform float o,d,s;varying float q;void main(){if(d>.5&&fract(q/(s*1.6))>.58)discard;gl_FragColor=vec4(k,o);" + COLORSPACE + "}" }));
  m.frustumCulled = false; m.renderOrder = 1; return m;
}

export function mount(canvas, over, o = {}) {
  const small = canvas.clientWidth < 600, R = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" }); R.setPixelRatio(Math.min(2, devicePixelRatio || 1));
  const sc = new T.Scene(), cam = new T.PerspectiveCamera(32, 1, .01, 12), uni = { s: { value: .01 }, sh: { value: .01 }, t: { value: 0 }, lift: { value: .002 }, past: { value: 0 } }, sun = new V(0, 0, 1);
  sc.add(new T.Mesh(new T.SphereGeometry(1, 160, 110), new T.ShaderMaterial({ uniforms: { m: { value: landTexture(small ? 4096 : 8192) }, l: { value: sun } },
    vertexShader: "varying vec3 n;varying vec3 e;void main(){n=position;vec4 p=modelViewMatrix*vec4(position,1.);e=normalize(-p.xyz);gl_Position=projectionMatrix*p;}",
    fragmentShader: "uniform sampler2D m;uniform vec3 l;varying vec3 n;varying vec3 e;void main(){vec3 N=normalize(n);vec2 u=vec2(atan(N.x,N.z)/6.2831853+.5,asin(N.y)/3.14159265+.5);vec2 X=dFdx(u),Y=dFdy(u);if(abs(X.x)>.4)X=vec2(0.);if(abs(Y.x)>.4)Y=vec2(0.);vec3 c=textureGrad(m,u,X,Y).rgb;float d=smoothstep(-.2,.35,dot(N,l));c*=mix(.72,1.55,d);vec3 V=normalize((viewMatrix*vec4(N,0.)).xyz);float f=pow(1.-max(dot(V,e),0.),3.);c+=vec3(.10,.22,.42)*f*.75;gl_FragColor=vec4(c,1.);" + COLORSPACE + "}" })));
  sc.add(new T.Mesh(new T.SphereGeometry(1.06, 96, 64), new T.ShaderMaterial({ side: T.BackSide, transparent: true, depthWrite: false, vertexShader: "varying vec3 n;varying vec3 e;void main(){n=normalize(normalMatrix*normal);vec4 p=modelViewMatrix*vec4(position,1.);e=normalize(-p.xyz);gl_Position=projectionMatrix*p;}", fragmentShader: "varying vec3 n;varying vec3 e;void main(){float a=pow(max(dot(-n,e),0.)*2.4,2.6);gl_FragColor=vec4(.25,.5,.95,min(a,1.)*.42);}" })));
  const C = W.objects.countries, edge = new T.Group(), shore = borders(mesh(W, C, (a, b) => a === b), "#9AA7B4", .85); edge.add(borders(mesh(W, C, (a, b) => a !== b), "#6B7682", .8), shore); sc.add(edge);
  const KIND = ["cargo", "bulk", "box", "gas", "oil", "navy"], G = { lines: trails(uni), sky: trails(uni), news: pulses(uni), quakes: pulses(uni), planes: fleet(JET, 1.15, uni, 15000) }; for (const k of KIND) G[k] = fleet(SHIP, ["cargo", "bulk", "box"].includes(k) ? .95 : 1.3, uni, 4000); for (const k in G) sc.add(G[k]);
  const ct = new OrbitControls(cam, canvas); ct.enablePan = false; ct.enableDamping = true; ct.minDistance = 1.02; ct.maxDistance = 6; ct.zoomSpeed = .7;
  // the page keeps scrolling over the globe until the globe has been tapped; a tap anywhere else gives the page back
  const arm = yes => { ct.enableZoom = yes; canvas.style.touchAction = yes ? "none" : "pan-y"; if (o.onArm) o.onArm(yes); }, away = e => { if (o.held && o.held()) return; if (!canvas.isConnected) document.removeEventListener("pointerdown", away, true); else if (e.target !== canvas) arm(false); };
  arm(false); document.addEventListener("pointerdown", away, true);
  const calm = matchMedia("(prefers-reduced-motion: reduce)"), on = Object.assign({ news: true, quakes: true, oil: true, gas: true, cargo: true, planes: true, chokes: true, box: true, bulk: true, navy: true }, o.on);
  const LN = {}, ICON = o.icons || {}; let det = null, asked = false, pts = [], heads = [], level = null, seenAt = 0, seenKey = "";
  let D = { ships: [], trails: {}, straits: [] }, w = 0, h = 0, run = true, pick = null, replay = null, last = 0, told = 0, t0 = 0, fly = null, spin = o.spin !== false && !calm.matches;
  cam.position.copy(ll(o.lat ?? 22, o.lon ?? 50, o.dist ?? (small ? 5.1 : 3.8))); ct.update();
  ct.addEventListener("start", () => { spin = false; fly = null; });
  const show = () => { for (const k in on) if (G[k]) G[k].visible = on[k]; G.sky.visible = on.planes && !replay; for (const k in LN) LN[k].mesh.visible = !!on[k]; };
  const ctx = over.getContext("2d"), F = "'IBM Plex Mono', Consolas, monospace", v = new V(), p3 = new V(), pos = new V();
  const scr = p => { if (p.dot(cam.position) < 1.0) return null; v.copy(p).project(cam); return [(v.x + 1) / 2 * w, (1 - v.y) / 2 * h]; }, at = (a, b) => scr(ll(a, b, 1, p3));
  const wherePick = () => { if (!pick) return null; if (pick.fleet) { const i = G[pick.fleet].rows().findIndex(r => r.id === pick.id); if (i < 0) return null; p3.set(...G[pick.fleet].at(i)); return p3.lengthSq() > .5 ? scr(p3) : null; } return at(pick.lat, pick.lon); };
  function labels() {
    const dp = R.getPixelRatio(); if (over.width !== Math.round(w * dp) || over.height !== Math.round(h * dp)) { over.width = Math.round(w * dp); over.height = Math.round(h * dp); } ctx.setTransform(dp, 0, 0, dp, 0, 0); ctx.clearRect(0, 0, w, h); ctx.lineWidth = 1;
    const icons = [], used = [], alt = cam.position.length() - 1, hits = (L, b) => L.some(u => b[0] < u[2] && b[2] > u[0] && b[1] < u[3] && b[3] > u[1]), free = b => !hits(used, b) && !hits(icons, b);
    const box = (p, top, bot, col, strong) => { ctx.font = `600 12px ${F}`; const a = ctx.measureText(top).width; ctx.font = `500 11px ${F}`; const W2 = Math.max(a, bot ? ctx.measureText(bot).width : 0) + 14, H2 = bot ? 36 : 21;
      for (const over of strong ? [0, 1] : [0]) for (const [dx, dy] of [[16, -H2 - 10], [-W2 - 16, -H2 - 10], [16, 12], [-W2 - 16, 12], [34, -H2 - 34], [-W2 - 34, -H2 - 34], [34, 34], [-W2 - 34, 34]]) { const x = p[0] + dx, y = p[1] + dy, B = [x - 3, y - 3, x + W2 + 3, y + H2 + 3]; if (B[0] < 2 || B[2] > w - 2 || B[1] < 2 || B[3] > h - 2 || (over ? hits(used, B) : !free(B))) continue; used.push(B);
        ctx.strokeStyle = col; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(dx > 0 ? x : x + W2, dy > 0 ? y : y + H2); ctx.stroke(); ctx.fillStyle = "rgba(0,0,0,.86)"; ctx.fillRect(x, y, W2, H2); ctx.globalAlpha = strong === true ? 1 : .55; ctx.strokeRect(x + .5, y + .5, W2 - 1, H2 - 1); ctx.globalAlpha = 1;
        ctx.textBaseline = "top"; ctx.fillStyle = col; ctx.font = `600 12px ${F}`; ctx.fillText(top, x + 7, y + 5); if (bot) { ctx.fillStyle = "#E8E8E8"; ctx.font = `500 11px ${F}`; ctx.fillText(bot, x + 7, y + 20); } return; } };
    const named = marks(alt, icons), P = wherePick(); if (P) { ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5; ctx.strokeRect(P[0] - 13, P[1] - 13, 26, 26); ctx.lineWidth = 1; if (pick.top) box(P, pick.top, pick.bot, "#FFFFFF", true); }
    if (on.chokes) for (const c of D.straits) { const q = at(c.lat, c.lon); if (!q) continue; ctx.fillStyle = "#FFA028"; ctx.beginPath(); ctx.moveTo(q[0], q[1] - 6); ctx.lineTo(q[0] + 6, q[1]); ctx.lineTo(q[0], q[1] + 6); ctx.lineTo(q[0] - 6, q[1]); ctx.fill(); if (w > 500 && (c.note || alt < 1.5) || alt < .9 || c.top) box(q, c.name.toUpperCase(), c.note, "#FFA028", c.top ? 2 : false); }
    tags(named, free, used); if (det) places(alt, used, free);
  }
  // Markers: the more important one of a crowd stands for it, with the number behind it. Recounted when the zoom or the data changes, so turning the globe never reshuffles them.
  function group(alt) {
    const lv = Math.round(Math.log(alt) / Math.log(1.25)); if (lv === level) return; level = lv;
    const rad = Math.pow(1.25, lv) * .573 / Math.max(300, h) * (small ? 38 : 28), H = new Map(), key = (x, y, z) => x + "," + y + "," + z; heads = [];
    for (const m of pts) { const x = Math.floor(m.v.x / rad), y = Math.floor(m.v.y / rad), z = Math.floor(m.v.z / rad); let best = null, bd = rad;
      for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (let k = -1; k < 2; k++) for (const c of H.get(key(x + i, y + j, z + k)) || []) { const d = c.v.distanceTo(m.v); if (d < bd) { bd = d; best = c; } }
      if (best) { best.all.push(m); continue; } const c = { m, v: m.v, all: [m], q: null }; heads.push(c); const K = key(x, y, z); H.has(K) ? H.get(K).push(c) : H.set(K, [c]); }
  }
  const SP = new Map(), sprite = (icon, color, round) => { const dp = R.getPixelRatio(), K = icon + color + round + dp; if (SP.has(K)) return SP.get(K); const Z = 20, c = document.createElement("canvas"); c.width = c.height = Math.ceil(Z * dp); const g = c.getContext("2d"); g.scale(dp, dp);
    g.fillStyle = "rgba(0,0,0,.88)"; g.strokeStyle = color; g.lineWidth = 1; g.beginPath(); round ? g.arc(Z / 2, Z / 2, Z / 2 - .8, 0, 7) : g.rect(.8, .8, Z - 1.6, Z - 1.6); g.fill(); g.globalAlpha = .8; g.stroke(); g.globalAlpha = 1; g.translate(3.4, 3.4); g.scale(.825, .825); g.lineWidth = 1.5; g.lineJoin = g.lineCap = "round"; g.stroke(new Path2D(ICON[icon] || "M8 3v10M3 8h10")); SP.set(K, c); return c; };
  function marks(alt, used) {
    group(alt); const name = [];
    for (const c of heads) { c.q = null; if (c.v.dot(cam.position) < 1.02) continue; const q = scr(c.v); if (!q || q[0] < -12 || q[0] > w + 12 || q[1] < -12 || q[1] > h + 12) continue; c.q = q; used.push([q[0] - 11, q[1] - 11, q[0] + 11, q[1] + 11]); }
    for (let i = heads.length - 1; i >= 0; i--) { const c = heads[i], q = c.q; if (!q) continue; ctx.drawImage(sprite(c.m.icon, c.m.color, c.m.round), q[0] - 10, q[1] - 10, 20, 20);
      if (c.all.length > 1) { const n = c.all.length > 99 ? "99+" : String(c.all.length); ctx.font = `600 10px ${F}`; const L = ctx.measureText(n).width + 6; ctx.fillStyle = "#E8E8E8"; ctx.fillRect(q[0] + 5, q[1] - 15, L, 12); ctx.fillStyle = "#000"; ctx.textBaseline = "middle"; ctx.fillText(n, q[0] + 8, q[1] - 8.5); } else if (alt < .32 && c.m.label) name.push(c); }
    return name;
  }
  function tags(name, free, used) {
    ctx.font = `500 11px ${F}`; ctx.textBaseline = "middle"; let n = 0;
    for (const c of name) { if (n > 50) break; const t = c.m.label.length > 30 ? c.m.label.slice(0, 29) + "\u2026" : c.m.label, L = ctx.measureText(t).width, q = c.q, B = [q[0] + 12, q[1] - 8, q[0] + 18 + L, q[1] + 8]; if (B[2] > w || !free(B)) continue; used.push(B); n++; text(t, q[0] + 14, q[1], "#E6E6E6"); }
  }
  const text = (t, x, y, col) => { ctx.strokeStyle = "rgba(0,0,0,.85)"; ctx.lineWidth = 3; ctx.lineJoin = "round"; ctx.strokeText(t, x, y); ctx.fillStyle = col; ctx.fillText(t, x, y); };
  // Names by zoom: countries, then states and provinces, then cities, the biggest first.
  function places(alt, used, free) {
    const lim = .999 - Math.min(.6, alt * .9), dir = pos.copy(cam.position).normalize(); let n = 0; ctx.textBaseline = "middle";
    const put = (L, max, font, col, dot, caps, cap) => { ctx.font = font; for (let i = 0, k = 0; i < L.n.length && k < cap; i++) { if (L.r[i] > max) break; const x = L.p[i * 3], y = L.p[i * 3 + 1], z = L.p[i * 3 + 2]; if (x * dir.x + y * dir.y + z * dir.z < Math.min(lim, .97)) continue; const q = scr(p3.set(x, y, z)); if (!q || q[0] < 4 || q[0] > w - 4 || q[1] < 8 || q[1] > h - 8) continue;
        const t = L.n[i], W2 = L.w[i] || (L.w[i] = ctx.measureText(t).width), fit = (dot ? [[6, 0], [-W2 - 6, 0], [-W2 / 2, 13], [-W2 / 2, -13]] : [[-W2 / 2, 0]]).find(([dx, dy]) => free([q[0] + dx - 2, q[1] + dy - 8, q[0] + dx + W2 + 2, q[1] + dy + 8])); if (!fit) continue; const x0 = q[0] + fit[0], y0 = q[1] + fit[1], B = [x0 - 3, y0 - 8, x0 + W2 + 3, y0 + 8]; used.push(B); k++; n++; if (dot) { ctx.fillStyle = "#000"; ctx.fillRect(q[0] - 3, q[1] - 3, 6, 6); ctx.fillStyle = L.c && L.c[i] ? "#FFD98F" : "#D6DCE3"; ctx.fillRect(q[0] - 2, q[1] - 2, 4, 4); } text(t, x0, y0, col); } };
    const z = x => Math.log2(x / alt);
    if (alt < 1.7) put(det.countries, 2 + z(1.7) * 2, `600 12px ${F}`, "#AEB9C5", false, true, 40);
    if (alt < 1.3) put(det.cities, Math.min(10, z(1.3) * 1.9), `500 12px ${F}`, "#EDEFF2", true, false, small ? 30 : 70);
    if (alt < .6) put(det.states, 2 + z(.6) * 2.4, `500 11px ${F}`, "#8FA3B8", false, true, 50);
  }
  function tapped(x, y) {
    let best = null, bd = small ? 22 : 16; const tryIt = (d, r) => { if (d < bd) { bd = d; best = r; } };
    for (const c of heads) if (c.q) tryIt(Math.hypot(c.q[0] - x, c.q[1] - y) - 4, c.all.length > 1 ? { what: "many", row: { lat: c.m.lat, lon: c.m.lon }, all: c.all } : { what: "point", row: c.m });
    if (on.chokes) for (const c of D.straits) { const q = at(c.lat, c.lon); if (q) tryIt(Math.hypot(q[0] - x, q[1] - y) - 3, { what: "strait", row: c }); }
    for (const k of ["news", "quakes"]) if (on[k]) for (const s of G[k].list) { const q = at(s.lat, s.lon); if (q) tryIt(Math.hypot(q[0] - x, q[1] - y) - 2, { what: k, row: s }); }
    for (const k of ["planes", ...KIND]) if (on[k] && !(replay && k === "planes")) G[k].rows().forEach((r, i) => { p3.set(...G[k].at(i)); if (p3.lengthSq() < .5) return; const q = scr(p3); if (q) tryIt(Math.hypot(q[0] - x, q[1] - y), { what: k === "planes" ? k : "ship", fleet: k, row: r }); });
    if (!best) { let ld = small ? 14 : 9; for (const k in LN) if (on[k] && LN[k].pick) for (const r of LN[k].rows) for (const P of r.lines) { const L = Array.isArray(P[0]) ? P : unpack(P, LN[k].q); let a = null; for (const p of L) { const b = at(p[1], p[0]); if (a && b) { const dx = b[0] - a[0], dy = b[1] - a[1], n = dx * dx + dy * dy, t = n ? Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / n)) : 0, d = Math.hypot(a[0] + t * dx - x, a[1] + t * dy - y); if (d < ld) { ld = d; best = { what: "line", layer: k, row: { ...r, lat: p[1], lon: p[0] } }; } } a = b; } } }
    if (o.onPick) o.onPick(best);
  }
  let dn = null; canvas.addEventListener("pointerdown", e => dn = [e.clientX, e.clientY]);
  canvas.addEventListener("pointerup", e => { if (dn && Math.hypot(e.clientX - dn[0], e.clientY - dn[1]) < 6) { arm(true); const b = canvas.getBoundingClientRect(); tapped(e.clientX - b.left, e.clientY - b.top); } dn = null; });
  const api = {
    set(d, ms = performance.now()) {
      D = d; t0 = d.now - 86400;
      for (const k of KIND) G[k].set(d.ships.filter(s => s.kind === k), ms);
      G.planes.set(d.planes, ms); G.news.set(d.pins); G.quakes.set(d.quakes.map(q => ({ ...q, kind: "quakes", size: .5 + Math.max(0, q.mag - 4) * .45 }))); G.lines.set(d.ships, d.trails, t0); G.sky.set(d.planes.map(p => ({ id: p.id, kind: "planes" })), d.flown || {}, t0);
      const s = new Date(d.now * 1000), day = (Date.UTC(s.getUTCFullYear(), s.getUTCMonth(), s.getUTCDate()) - Date.UTC(s.getUTCFullYear(), 0, 0)) / 864e5; ll(-23.44 * Math.cos(2 * Math.PI * (day + 10) / 365), 180 - (s.getUTCHours() + s.getUTCMinutes() / 60) * 15, 1, sun);
      if (replay) for (const k of KIND) G[k].past(D.trails, replay.t); else uni.past.value = 24.2;
    },
    arm, points(list) { pts = list.map(m => ({ ...m, v: ll(m.lat, m.lon, 1, new V()) })).sort((a, b) => (b.pri || 0) - (a.pri || 0)); level = null; },
    lines(k, rows, c) { const old = LN[k]; if (old) { sc.remove(old.mesh); old.mesh.geometry.dispose(); old.mesh.material.dispose(); } const m = ground(rows, c.q || 100, c.color, c.opacity || .8, c.dash, uni); m.visible = !!on[k]; sc.add(m); LN[k] = { mesh: m, rows, q: c.q || 100, pick: c.pick !== false }; },
    detail(d) { const pack = (L, name, rank, cap) => { const P = new Float32Array(L.length * 3), a = new V(); L.forEach((r, i) => { ll(r[1], r[2], 1, a); P.set([a.x, a.y, a.z], i * 3); }); return { n: L.map(name), r: L.map(rank), c: cap && L.map(cap), p: P, w: [] }; };
      det = { countries: pack(d.countries, r => r[0].toUpperCase(), r => r[3]), states: pack(d.stateNames, r => r[0], r => r[3]), cities: pack(d.cities, r => r[0], r => r[3], r => r[4]) };
      det.lines = borders({ coordinates: d.states.map(P => unpack(P, 1000)) }, "#4E5D6E", .8); det.coast = borders({ coordinates: d.coast.map(P => unpack(P, 1000)) }, "#9AA7B4", .85); det.lines.visible = det.coast.visible = false; edge.add(det.lines, det.coast); },
    show(k, yes) { on[k] = yes; show(); }, pick(p) { pick = p; },
    go(lat, lon, dist) { spin = false; fly = { a: cam.position.clone().normalize(), b: ll(lat, lon, 1, new V()), d0: cam.position.length(), d1: dist, t: performance.now(), ms: calm.matches ? 1 : 1100 }; },
    replay(from, to, secs = 40) { spin = false; replay = { t: from, from, to, rate: (to - from) / secs }; G.planes.visible = G.sky.visible = false; },
    live() { replay = null; uni.past.value = 24.2; for (const k of KIND) G[k].now(); show(); }, get replaying() { return !!replay; },
    stop() { if (!run) return; run = false; ct.dispose(); sc.traverse(x => { if (x.geometry) x.geometry.dispose(); if (x.material) x.material.dispose(); }); R.dispose(); R.forceContextLoss(); },
    step: o.manual ? ms => frame(ms) : null
  };
  function frame(ms) {
    if (!run) return; if (!canvas.isConnected) return api.stop(); if (!o.manual) requestAnimationFrame(frame);
    const W3 = canvas.clientWidth, H3 = canvas.clientHeight; if (!W3 || !H3 || document.hidden) { last = ms; return; }
    if (W3 !== w || H3 !== h) { w = W3; h = H3; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); }
    const dt = Math.min(.1, (ms - last) / 1000); last = ms;
    if (fly) { const q = Math.min(1, (performance.now() - fly.t) / fly.ms), e = q * q * (3 - 2 * q); cam.position.copy(fly.a).lerp(fly.b, e).normalize().multiplyScalar(fly.d0 + (fly.d1 - fly.d0) * e + Math.sin(Math.PI * e) * .25 * fly.a.distanceTo(fly.b)); if (q >= 1) fly = null; }
    ct.autoRotate = spin && !replay; ct.autoRotateSpeed = .25; ct.rotateSpeed = Math.min(1, (cam.position.length() - 1) * .33); ct.update();
    const alt = cam.position.length() - 1; cam.near = alt * .2; cam.updateProjectionMatrix(); uni.lift.value = Math.min(.0025, alt * .01); edge.scale.setScalar(1 + uni.lift.value * .5);
    if (!asked && alt < 1.9 && o.onNeed) { asked = true; o.onNeed(); } if (det) { det.lines.visible = alt < .75; det.lines.material.opacity = Math.min(.8, (.75 - alt) * 2); det.coast.visible = alt < .3; shore.visible = !det.coast.visible; }
    if (o.onView && ms - seenAt > 500) { seenAt = ms; const d = pos.copy(cam.position).normalize(), K = d.x.toFixed(2) + d.y.toFixed(2) + d.z.toFixed(2) + alt.toFixed(2); if (K !== seenKey) { seenKey = K; const half = Math.min(Math.acos(1 / (1 + alt)), alt * .287 * Math.max(1, w / h)); o.onView({ lat: Math.asin(d.y) / RAD, lon: Math.atan2(d.x, d.z) / RAD, deg: half / RAD, alt }); } }
    uni.s.value = Math.min(.02, alt * 3.1 / h + alt * .0003); uni.sh.value = uni.s.value * (1 - .42 * Math.min(1, Math.max(0, (alt - .6) / 1.6))); uni.t.value = calm.matches ? .6 : ms / 1000 % 1000;
    if (replay) { replay.t += dt * replay.rate; if (replay.t > replay.to) replay.t = replay.t > replay.to + replay.rate * 2 ? replay.from : replay.t; const t = Math.min(replay.t, replay.to); uni.past.value = (t - t0) / 3600; for (const k of KIND) G[k].past(D.trails, t); if (o.onTime && ms - told > 200) { told = ms; o.onTime(t); } }
    else for (const k of ["planes", ...KIND]) G[k].step(ms);
    R.render(sc, cam); labels();
  }
  show(); if (!o.manual) requestAnimationFrame(frame);
  return api;
}
