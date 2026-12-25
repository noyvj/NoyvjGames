// R4-HEPC, Desktop only: a greyed "grow unchecked" pasture beside yours, round by round, with a handle between the two
// (HEPC-5). Opt-in from a button under the pasture; the choice and the handle position stay in this browser.
(function () {
  "use strict";
  const desk = window.HerdDesk;
  if (!desk) return;
  const { el, fixed } = desk;

  const ON_KEY = "herd-desk-compare", SPLIT_KEY = "herd-desk-compare-split";
  let on = desk.load(ON_KEY, false) === true;
  let split = Math.max(25, Math.min(75, Number(desk.load(SPLIT_KEY, 50)) || 50));
  let data = null, shown = null; // shown: the round on view, null = the newest
  let wrap = null, button = null;

  const cows = el("div", { class: "desk-ghost-cows", "aria-hidden": "true" });
  const haze = el("div", { class: "desk-ghost-haze", "aria-hidden": "true" });
  const title = el("strong", { text: "Grown unchecked" });
  const figures = el("p", { class: "desk-ghost-figures", role: "status" });
  const slider = el("input", { type: "range", "aria-label": "Round to compare" });
  const stepTo = (n) => {
    const rows = data.rows;
    const at = Math.max(0, Math.min(rows.length - 1, n));
    shown = at === rows.length - 1 ? null : rows[at].round;
    draw();
  };
  const step = (by) => el("button", {
    type: "button", class: "secondary", text: by < 0 ? "\u25C0" : "\u25B6", "aria-label": by < 0 ? "Earlier round" : "Later round",
    onclick: () => stepTo(Number(slider.value) + by),
  });
  slider.addEventListener("input", () => stepTo(Number(slider.value)));
  const ghost = el("div", { id: "desk-ghost", class: "desk-ghost", role: "group", "aria-label": "Grow unchecked farm" },
    haze, cows, title, figures, el("div", { class: "desk-ghost-steps" }, step(-1), slider, step(1)));
  const handle = el("div", {
    id: "desk-split", class: "desk-split", role: "separator", tabindex: "0", "aria-orientation": "vertical",
    "aria-label": "Width of your farm compared with the unchecked farm (left and right arrows)",
    "aria-valuemin": "25", "aria-valuemax": "75",
  });

  function setSplit(value) {
    split = Math.max(25, Math.min(75, value));
    handle.setAttribute("aria-valuenow", String(Math.round(split)));
    if (wrap) wrap.style.setProperty("--desk-split", split + "%");
    desk.store(SPLIT_KEY, Math.round(split));
  }
  handle.addEventListener("keydown", (e) => {
    const to = { ArrowLeft: split - 5, ArrowRight: split + 5, Home: 25, End: 75 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    setSplit(to);
  });
  // Dragging only moves the divider: nothing in the game changes.
  handle.addEventListener("pointerdown", (e) => { e.preventDefault(); handle.setPointerCapture(e.pointerId); handle.focus(); });
  handle.addEventListener("pointermove", (e) => {
    if (!handle.hasPointerCapture(e.pointerId)) return;
    const box = wrap.getBoundingClientRect();
    setSplit(((e.clientX - box.left) / box.width) * 100);
  });

  function draw() {
    if (!wrap) return;
    data = desk.py("desk_baseline");
    if (!data) return;
    const rows = data.rows;
    cows.textContent = "";
    slider.parentNode.hidden = rows.length < 2;
    if (data.hidden || !rows.length) {
      figures.textContent = data.hidden ? "Hidden during your blind run. Reveal it from the Baseline Farm card." : "No rounds to compare yet.";
      haze.style.opacity = "0";
      return;
    }
    let at = shown === null ? rows.length - 1 : rows.findIndex((r) => r.round === shown);
    if (at < 0) at = rows.length - 1;
    const row = rows[at];
    slider.min = "0";
    slider.max = String(rows.length - 1);
    slider.value = String(at);
    slider.setAttribute("aria-valuetext", "Round " + row.round);
    for (let i = 0; i < Math.min(row.herd, 40); i++) cows.append(el("span", { class: "desk-ghost-cow" }));
    haze.style.opacity = String(row.pressure);
    figures.textContent = `Round ${row.round}${at === rows.length - 1 ? " (now)" : ""}, ${row.herd} head. `
      + `Unchecked: methane ${fixed(row.methane)}, funds ${fixed(row.funds)}, ${Math.round(row.pressure * 100)}% of income lost. `
      + `Yours: methane ${fixed(row.yourMethane)}, funds ${fixed(row.yourFunds)}.`;
  }

  function apply() {
    const pasture = document.getElementById("pasture-visual");
    if (!pasture) return;
    button.textContent = on ? "\u{1FA9E} Close the unchecked farm" : "\u{1FA9E} Unchecked farm beside yours";
    button.setAttribute("aria-pressed", on ? "true" : "false");
    if (on && !wrap) {
      wrap = el("div", { id: "desk-compare", class: "desk-compare" });
      pasture.parentNode.insertBefore(wrap, pasture);
      wrap.append(pasture, handle, ghost);
      setSplit(split);
      draw();
    } else if (!on && wrap) {
      wrap.parentNode.insertBefore(pasture, wrap);
      wrap.remove();
      wrap = null;
    }
  }

  window.addEventListener("load", () => {
    const row = document.querySelector(".cow-chat");
    if (!row) return;
    button = el("button", { type: "button", id: "desk-compare-button", class: "secondary" });
    button.addEventListener("click", () => { on = !on; desk.store(ON_KEY, on); apply(); });
    row.append(button);
    apply();
  });
  desk.onRender(draw);
})();

// R4-HEPC-6: the Report Card docked beside the pasture, at a width you set. The docked card is the same text the
// Report Card window shows, redrawn as you play. Opt-in; the choice and width stay in this browser.
(function () {
  "use strict";
  const desk = window.HerdDesk;
  if (!desk) return;
  const { el } = desk;

  const ON_KEY = "herd-desk-dock", WIDTH_KEY = "herd-desk-dock-width";
  const MIN = 200, MAX = 520;
  let on = desk.load(ON_KEY, false) === true;
  let width = Math.max(MIN, Math.min(MAX, Number(desk.load(WIDTH_KEY, 290)) || 290));
  let row = null;

  const body = el("div", { class: "desk-dock-body", tabindex: "0" });
  const dock = el("section", { id: "desk-dock", class: "desk-dock report-card-panel", "aria-label": "Docked Report Card" },
    el("div", { class: "desk-dock-head" }, el("strong", { text: "Report Card" }),
      el("button", { type: "button", class: "secondary", text: "Undock", onclick: () => set(false) })),
    body);
  const handle = el("div", {
    id: "desk-dock-handle", class: "desk-split", role: "separator", tabindex: "0", "aria-orientation": "vertical",
    "aria-label": "Width of the docked Report Card (left arrow wider, right arrow narrower)",
    "aria-valuemin": String(MIN), "aria-valuemax": String(MAX),
  });

  function setWidth(value) {
    width = Math.round(Math.max(MIN, Math.min(MAX, value)));
    handle.setAttribute("aria-valuenow", String(width));
    if (row) row.style.setProperty("--desk-dock", width + "px");
    desk.store(WIDTH_KEY, width);
  }
  handle.addEventListener("keydown", (e) => {
    const to = { ArrowLeft: width + 20, ArrowRight: width - 20, Home: MIN, End: MAX }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    setWidth(to);
  });
  handle.addEventListener("pointerdown", (e) => { e.preventDefault(); handle.setPointerCapture(e.pointerId); handle.focus(); });
  handle.addEventListener("pointermove", (e) => {
    if (handle.hasPointerCapture(e.pointerId)) setWidth(row.getBoundingClientRect().right - e.clientX);
  });

  function draw() {
    const html = window.pyodide && window.pyodide.globals.get("report_card_html");
    if (!row || !html) return;
    body.innerHTML = html();
    // A second copy of the card must not repeat the window's ids.
    body.querySelectorAll("[id]").forEach((node) => node.removeAttribute("id"));
  }

  function apply() {
    const pasture = document.getElementById("pasture-visual");
    if (!pasture) return;
    if (on && !row) {
      const block = document.getElementById("desk-compare") || pasture;
      row = el("div", { id: "desk-dockrow", class: "desk-dockrow" });
      block.parentNode.insertBefore(row, block);
      row.append(block, handle, dock);
      setWidth(width);
      draw();
    } else if (!on && row) {
      const block = document.getElementById("desk-compare") || pasture;
      row.parentNode.insertBefore(block, row);
      row.remove();
      row = null;
    }
  }
  function set(value) {
    on = value;
    desk.store(ON_KEY, on);
    apply();
  }

  window.addEventListener("load", () => {
    const panel = document.getElementById("report-card-panel");
    const frame = panel && panel.closest(".pc-window-frame");
    if (!frame) return;
    const button = el("button", { type: "button", id: "desk-dock-button", class: "desk-dock-button", text: "\u{1F4CC} Dock beside the pasture" });
    button.addEventListener("click", () => {
      if (!panel.hidden) document.getElementById("report-card-toggle-button").click(); // close the window
      set(true);
      dock.querySelector("button").focus();
    });
    const bar = frame.querySelector(".pc-window-bar");
    bar.insertBefore(button, bar.querySelector(".pc-window-close"));
    apply();
  });
  desk.onRender(draw);
})();

// R4-HEPC-9: on a wide monitor, a live graph of herd, methane and funds fills the lower centre. Each line has its own
// scale (the figures differ too much to share one) and its own dash pattern; CSS shows it only when there is room.
(function () {
  "use strict";
  const desk = window.HerdDesk;
  if (!desk) return;
  const { el, fixed } = desk;
  const NS = "http://www.w3.org/2000/svg";
  const svg = (tag, attrs, text) => {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, v));
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const LINES = [["herd", "Herd"], ["methane", "Methane"], ["funds", "Funds"]];
  const W = 900, H = 220;

  const legend = el("div", { class: "desk-live-legend" });
  const art = el("div", { class: "desk-live-art" });
  const graph = el("section", { id: "desk-live", class: "desk-live", "aria-label": "Herd, methane and funds, round by round" }, legend, art);

  function draw() {
    if (!graph.isConnected || !graph.offsetWidth) return; // hidden on a narrower window
    const rows = desk.py("desk_series");
    if (!rows) return;
    const first = rows[0], last = rows[rows.length - 1];
    const x = (round) => 6 + ((round - first.round) / Math.max(1, last.round - first.round)) * (W - 12);
    const picture = svg("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", role: "img" });
    const words = [];
    legend.textContent = "";
    LINES.forEach(([key, name]) => {
      const values = rows.map((r) => r[key]);
      const top = Math.max(1, ...values), low = Math.min(0, ...values);
      const points = rows.map((r) => `${x(r.round).toFixed(1)},${(H - 8 - ((r[key] - low) / (top - low)) * (H - 16)).toFixed(1)}`);
      picture.append(svg("polyline", { class: "desk-live-line desk-live--" + key, points: points.join(" ") }));
      const swatch = svg("svg", { viewBox: "0 0 30 8", "aria-hidden": "true", class: "desk-live-swatch" });
      swatch.append(svg("line", { class: "desk-live-line desk-live--" + key, x1: 0, y1: 4, x2: 30, y2: 4 }));
      legend.append(el("span", null, swatch, ` ${name} ${fixed(last[key])} (top of its scale ${fixed(top)})`));
      words.push(`${name} from ${fixed(first[key])} to ${fixed(last[key])}`);
    });
    legend.append(el("span", { class: "desk-hint", text: `Rounds ${first.round} to ${last.round}` }));
    picture.setAttribute("aria-label", `Rounds ${first.round} to ${last.round}: ${words.join("; ")}.`);
    art.textContent = "";
    art.append(picture);
  }

  window.addEventListener("load", () => {
    const stage = document.getElementById("pc-stage");
    if (!stage) return;
    stage.append(graph);
    draw();
  });
  window.addEventListener("resize", () => desk.refresh());
  desk.onRender(draw);
})();
