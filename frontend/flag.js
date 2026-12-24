"use strict";
// The photo next to the flag: chosen on this device and kept only here. Tap it to change it.
(function () {
  const KEY = "qdata.flagpic", b = $("flagpic"), f = $("flagfile");
  const show = src => { const i = new Image(); i.alt = "Photo next to the flag"; i.onload = () => b.replaceChildren(i); i.onerror = () => { b.textContent = "Add photo"; }; i.src = src; };
  try { const s = localStorage.getItem(KEY); if (s) show(s); } catch (e) { /* storage is off */ }
  b.onclick = () => f.click();
  f.onchange = () => {
    const file = f.files[0]; f.value = ""; if (!file) return;
    const url = URL.createObjectURL(file), i = new Image();
    i.onload = () => {
      const h = Math.min(320, i.naturalHeight), c = document.createElement("canvas"); c.height = h; c.width = Math.round(i.naturalWidth * h / i.naturalHeight);
      c.getContext("2d").drawImage(i, 0, 0, c.width, c.height); URL.revokeObjectURL(url);
      const s = c.toDataURL("image/jpeg", .88); show(s);
      try { localStorage.setItem(KEY, s); } catch (e) { toast("The photo shows now, but this device could not keep it."); }
    };
    i.onerror = () => { URL.revokeObjectURL(url); toast("That file is not a photo this device can open."); };
    i.src = url;
  };
})();
