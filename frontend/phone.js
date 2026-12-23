// 1.45.0: Q DATA as an iPhone app (added to the Home Screen). Only acts on touch screens; the computer version is unchanged.
(function () {
  if (!IS_TOUCH) return;
  // iOS freezes an app in the background: load fresh data as soon as it is opened again, and go to the sign-in page if the session ended
  let left = 0;
  document.addEventListener("visibilitychange", async () => {
    if (document.hidden) { left = Date.now(); return; }
    if (!left || Date.now() - left < 15000) return;
    try { const r = await fetch("/api/status" + (S.src ? "?source=" + encodeURIComponent(S.src) : "")); if (r.status === 401) { location.href = "/login"; return; } if (r.ok) setState(await r.json()); } catch (e) { /* no signal: the page keeps the last data */ }
    render();
  });
  // keep the open page's button in view in the strip under the header
  const sync = syncNav;
  syncNav = function () { sync(); const b = $("tabs").querySelector(".on"); if (b) $("tabs").scrollLeft = b.offsetLeft - ($("tabs").clientWidth - b.offsetWidth) / 2; };
})();
