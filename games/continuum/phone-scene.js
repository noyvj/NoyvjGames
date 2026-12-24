/* Continuum, phone layout -- R4-COMO-1: the 3D settlement full-screen in portrait. One finger orbits, two pinch to
 * zoom (render3d.js), a tap on a building opens its sheet (phone-sheet.js), and "Buildings" lists them all for
 * anyone who would rather not tap the model. "Town" goes back to the full panels. Without 3D (no WebGL, or the
 * low-power 2D view) the panels or the flat map are used instead.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI || !window.ContinuumPhone) return;
  const UI = window.ContinuumUI;
  const Phone = window.ContinuumPhone;
  const VIEW_KEY = "continuum-phone-view";
  let view = "scene";
  let on = false;
  let anchor = null;
  let bar = null;
  let toggle = null;
  let framed = false;
  let shownKey = "";
  const listeners = [];

  try { if (localStorage.getItem(VIEW_KEY) === "town") view = "town"; } catch (err) { /* default */ }

  const stage = () => document.getElementById("visual-stage");
  const flat = () => !!(window.ContinuumFlat && window.ContinuumFlat.on());
  const has3d = () => !!(window.ContinuumScene && window.ContinuumScene.is3dVisible());
  const possible = () => Phone.active() && (flat() || has3d());

  function setView(name) {
    view = name;
    try { localStorage.setItem(VIEW_KEY, name); } catch (err) { /* not kept */ }
    apply();
    if (on && bar) bar.querySelector("button").focus({ preventScroll: true });
    else if (toggle && UI.visible(toggle)) toggle.focus({ preventScroll: true });
  }

  function enter() {
    const node = stage();
    anchor = document.createComment("cx-scene-anchor");
    node.parentNode.insertBefore(anchor, node);
    document.body.appendChild(node); // out of the panel, so position:fixed means the screen
  }
  function leave() {
    const node = stage();
    if (anchor && anchor.parentNode) { anchor.parentNode.insertBefore(node, anchor); anchor.remove(); }
    anchor = null;
  }

  function stations() {
    if (!window.ContinuumHamlet || !window.ContinuumHamlet.phoneStations) return;
    const rows = on && !flat() ? UI.json("inspect_station_list") : null;
    window.ContinuumHamlet.phoneStations(rows ? rows.map((r) => ({ id: r.id, shape: r.shape, x: r.x, z: r.z, count: r.count })) : null);
  }

  function apply() {
    if (!stage()) return;
    const want = view === "scene" && possible() && Phone.tab() === "city" && !Phone.tutorialOpen();
    const changed = want !== on;
    const key = String(want) + String(flat());
    const redraw = key !== shownKey;
    shownKey = key;
    if (changed) {
      on = want;
      if (on) enter(); else { leave(); if (window.ContinuumSheet) window.ContinuumSheet.hide(); }
      document.body.classList.toggle("cx-scene", on);
    }
    if (bar) bar.hidden = !on;
    if (toggle) toggle.hidden = !(possible() && !on);
    stations();
    if (redraw) {
      if (window.ContinuumScene) window.ContinuumScene.resize();
      if (on && !framed && !flat() && window.ContinuumCamera) { framed = true; window.ContinuumCamera.preset("hamlet"); }
      listeners.forEach((fn) => fn(on));
    }
  }

  // A tap (not a drag or a pinch) on a building opens its sheet.
  let down = null;
  function watchTaps(container) {
    container.addEventListener("pointerdown", (e) => {
      down = e.isPrimary ? { x: e.clientX, y: e.clientY, at: e.timeStamp } : null;
    });
    container.addEventListener("pointerup", (e) => {
      const start = down;
      down = null;
      if (!on || !start || !e.isPrimary || e.timeStamp - start.at > 600 || Math.hypot(e.clientX - start.x, e.clientY - start.y) > 8) return;
      const hit = window.ContinuumScene.pick(e.clientX, e.clientY, window.ContinuumHamlet.buildings());
      const id = hit && hit.userData && hit.userData.stationId;
      if (id) window.ContinuumSheet.show(id);
    });
  }

  function build() {
    bar = UI.el("div", "cx-scenebar");
    bar.id = "cx-scenebar";
    bar.hidden = true;
    const town = UI.button("\ud83c\udfd8 Town", () => setView("town"));
    town.id = "cx-scene-town";
    town.setAttribute("aria-label", "Town panels: work, building and status");
    const list = UI.button("\ud83c\udfe0 Buildings", () => window.ContinuumSheet.showList());
    list.id = "cx-scene-list";
    bar.append(town, list);
    stage().appendChild(bar);
    toggle = UI.button("\ud83c\udfde Full-screen scene", () => setView("scene"), "secondary");
    toggle.id = "cx-scene-toggle";
    toggle.hidden = true;
    const toolbar = document.querySelector(".game-toolbar");
    if (toolbar) toolbar.insertBefore(toggle, toolbar.firstChild);
    const container = document.getElementById("visual3d-container");
    if (container) watchTaps(container);
  }

  UI.ready(() => {
    build();
    Phone.onChange(apply);
    UI.onRender(apply);
    if (window.ContinuumScene) window.ContinuumScene.onChange(() => { if (!on && view === "scene" && possible()) setTimeout(apply, 0); });
    apply();
    setTimeout(apply, 500);
  });

  window.ContinuumScenePhone = {
    on: () => on,
    bar: () => bar,
    apply,
    setView,
    onChange: (fn) => listeners.push(fn),
  };
})();
