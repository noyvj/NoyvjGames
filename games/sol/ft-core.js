// The "More" dialog that holds the round-4 features, and the small helpers they share. Every feature keeps its
// rules in Python (ft_data / ft_action); this file only draws. Loaded on both layouts, after ui-common.js.
(function () {
  "use strict";
  const ui = window.SolUI;
  const el = ui.el;
  const features = [];
  const everySecond = [];
  let open = null; // the feature being shown, or "" for the list
  let lastJson = "";
  let opener = null;

  const read = (id) => JSON.parse(ui.call("ft_data", id));
  function act(id, action, argument) {
    const result = JSON.parse(ui.call("ft_action", id, action, argument === undefined ? "" : String(argument)));
    const status = document.getElementById("sol-more-status");
    if (status) status.textContent = result.message || "";
    refresh(true);
    return result;
  }

  // One word for the worlds whose full names are longer, for button labels.
  const SHORT = { AsteroidBelt: "Belt", JupiterMoons: "Jupiter", SaturnMoons: "Saturn" };
  const short = (key, name) => SHORT[key] || name;

  // A button: action(label, onclick, {key, pressed, disabled, title}).
  function button(label, onclick, options) {
    const o = options || {};
    const node = el("button", { type: "button", class: "secondary ft-button", text: label, onclick: onclick });
    if (o.key) node.setAttribute("data-key", o.key);
    if (o.pressed !== undefined) node.setAttribute("aria-pressed", String(!!o.pressed));
    if (o.disabled) node.disabled = true;
    if (o.title) node.title = o.title;
    return node;
  }
  const para = (text, cls) => el("p", { class: cls || "ft-text", text: text });
  const card = (children, cls) => el("div", { class: "ft-card" + (cls ? " " + cls : "") }, children);
  const heading = (text) => el("h3", { class: "ft-heading", text: text });
  const meter = (value, max, label) => el("progress", { class: "ft-meter", max: String(max), value: String(value), "aria-label": label });

  function dialog() {
    let box = document.getElementById("sol-more");
    if (box) return box;
    const close = button("Close", () => hide());
    const back = button("Back", () => show(""));
    back.id = "sol-more-back";
    close.id = "sol-more-close";
    box = el("div", { id: "sol-more", class: "sol-modal ft-modal", role: "dialog", "aria-modal": "true", "aria-labelledby": "sol-more-title", hidden: "" }, [
      el("div", { class: "ft-window" }, [
        el("div", { class: "ft-bar" }, [back, el("h2", { id: "sol-more-title" }), close]),
        el("p", { id: "sol-more-status", class: "ft-status", role: "status", "aria-live": "polite" }),
        el("div", { id: "sol-more-body" }),
      ]),
    ]);
    box.addEventListener("click", (e) => { if (e.target === box) hide(); });
    document.addEventListener("keydown", (e) => {
      if (box.hidden) return;
      if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); if (open) show(""); else hide(); }
    }, true);
    document.body.appendChild(box);
    return box;
  }

  function show(id) {
    const box = dialog();
    if (box.hidden) opener = document.activeElement;
    box.hidden = false;
    open = id;
    lastJson = "";
    document.getElementById("sol-more-status").textContent = "";
    const body = document.getElementById("sol-more-body");
    body.replaceChildren();
    document.getElementById("sol-more-back").hidden = !id;
    refresh(true);
    const first = body.querySelector("button, input, select, a") || document.getElementById("sol-more-close");
    first.focus();
  }

  function hide() {
    const box = dialog();
    const feature = features.find((f) => f.id === open);
    box.hidden = true;
    open = null;
    if (feature && feature.closed) feature.closed();
    if (opener && opener.focus) opener.focus();
  }

  function refresh(force) {
    if (open === null) return;
    const body = document.getElementById("sol-more-body");
    const title = document.getElementById("sol-more-title");
    if (!open) {
      title.textContent = "More";
      if (body.childElementCount) return;
      const groups = new Map();
      features.filter((f) => f.title).forEach((f) => {
        if (!groups.has(f.group)) groups.set(f.group, []);
        groups.get(f.group).push(f);
      });
      groups.forEach((list, group) => {
        body.append(heading(group), el("div", { class: "ft-tiles" }, list.map((f) => {
          const tile = button(f.title, () => show(f.id), { key: "tile-" + f.id, title: f.about });
          tile.append(el("span", { class: "ft-about", text: f.about }));
          return tile;
        })));
      });
      return;
    }
    const feature = features.find((f) => f.id === open);
    title.textContent = feature.title || feature.heading;
    const data = feature.data ? feature.data() : read(feature.id);
    const json = JSON.stringify(data);
    if (!force && json === lastJson) return;
    // Never pull a control out from under someone who is typing in it.
    if (!force && body.contains(document.activeElement) && /^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName)) return;
    lastJson = json;
    const focused = body.contains(document.activeElement) && document.activeElement.getAttribute("data-key");
    const scroller = body.closest(".ft-window");
    const top = scroller.scrollTop;
    body.replaceChildren();
    feature.render(body, data, (action, argument) => act(feature.id, action, argument));
    scroller.scrollTop = top;
    if (focused) {
      const again = body.querySelector('[data-key="' + focused + '"]');
      if (again) again.focus();
    }
  }

  // register({id, title (one word), group, about, render(body, data, act), data?, closed?})
  function register(spec) { features.push(spec); }

  function toolbarButton(id, label, onclick) {
    let node = document.getElementById(id);
    if (!node) {
      node = el("button", { id: id, type: "button", class: "secondary", text: label });
      document.querySelector(".game-toolbar").appendChild(node);
    }
    node.addEventListener("click", onclick);
    return node;
  }

  // The world whose view is on screen, and a jump to one control on it.
  const viewId = (world) => world.toLowerCase() + "-view";
  const prefix = (world) => (world === "Earth" ? "" : world.toLowerCase() + "-");
  function goTo(world, selector) {
    hide();
    ui.call("ui_travel", world);
    const target = document.querySelector(selector);
    if (!target) return;
    target.scrollIntoView({ block: "center" });
    target.focus();
    target.classList.add("ft-flash");
    setTimeout(() => target.classList.remove("ft-flash"), 1600);
  }

  // Sent after every refresh of the game's facts, about once a second.
  function every(fn) { everySecond.push(fn); }

  ui.ready.then(() => {
    toolbarButton("more-toggle-button", "More", () => show(""));
    everySecond.forEach((fn) => fn());
    setInterval(() => {
      everySecond.forEach((fn) => fn());
      refresh(false);
    }, 1000);
  });

  window.SolFt = { short, register, read, act, show, hide, button, para, card, heading, meter, toolbarButton, goTo, prefix, viewId, every, el };
  ui.commands.push({ label: "More features", run: () => show("") });
})();
