// Desktop: a file-style "Load game" screen. Files on this computer (localStorage "sol-files") and, when signed in,
// the three account save slots, each with play time, worlds finished and a skyline of terraforming; rename and
// duplicate on both.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const STORE = "sol-files";
  const MAX_FILES = 12;
  const API = "https://noyvjgames.fastapicloud.dev";
  const WORLDS = ["Earth", "Moon", "Mars", "Venus", "AsteroidBelt", "Pluto", "JupiterMoons", "SaturnMoons"];

  const signedIn = () => typeof window.hubGetBearerToken === "function" && !!window.hubGetBearerToken();
  const files = () => ui.get(STORE, []);
  const currentState = () => JSON.parse(ui.call("get_save_state_json"));
  const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

  function meta(data) {
    const worlds = (data && data.planet_state) || {};
    const seconds = Math.floor((Number(data && data.total_ticks) || 0) / 10);
    const heights = WORLDS.map((key) => Number(worlds[key] && worlds[key].terraform_progress) || 0);
    const time = seconds >= 3600 ? Math.floor(seconds / 3600) + " h " + Math.floor((seconds % 3600) / 60) + " min"
      : Math.floor(seconds / 60) + " min";
    return { time, finished: heights.filter((h) => h >= 100).length, heights };
  }

  function skyline(info) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 96 32");
    svg.setAttribute("class", "sol-skyline");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Terraforming by world: " + info.heights.map((h) => Math.floor(h) + "%").join(", "));
    info.heights.forEach((height, i) => {
      const bar = document.createElementNS(ns, "rect");
      const tall = 2 + (height / 100) * 28;
      Object.entries({ x: i * 12 + 1, y: 32 - tall, width: 9, height: tall, class: height >= 100 ? "done" : "" })
        .forEach(([k, v]) => bar.setAttribute(k, v));
      svg.append(bar);
    });
    return svg;
  }

  const list = el("div", { class: "sol-files-list" });
  const status = el("p", { class: "sol-files-status", role: "status" });
  const box = el("div", { id: "sol-files", class: "sol-modal", role: "dialog", "aria-modal": "true", "aria-label": "Load game" },
    [el("div", { class: "sol-files-card" }, [
      el("header", {}, [el("h2", { text: "Load game" }), el("button", { type: "button", class: "secondary", id: "sol-files-close", text: "Close", onclick: () => close() })]),
      status, list,
    ])]);
  box.hidden = true;
  let slots = null; // account rows by slot number, or null when signed out / unreachable
  let back = null;

  const ask = (message, confirmLabel, run) => {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: "sol-files", message, confirmLabel, allowSkip: false, onConfirm: run });
    else run();
  };

  function saveFiles(next) {
    ui.set(STORE, next);
    draw();
  }
  function addFile(name, data) {
    const all = files();
    if (all.length >= MAX_FILES) { status.textContent = "That is " + MAX_FILES + " files already. Delete one first."; return false; }
    all.unshift({ id: newId(), name, updated: Date.now(), data });
    saveFiles(all);
    return true;
  }

  function loadFile(file) {
    ask("Load \"" + file.name + "\"? The game on screen is replaced (a snapshot is kept in the save panel's earlier states). If autosave is on, it will save this game next.",
      "Load it", () => {
        if (window.NoyvjSaveWidget) window.NoyvjSaveWidget.snapshotNow("load-file");
        const ok = ui.call("load_save_state_json", JSON.stringify(file.data));
        close();
        ui.toast(ok === false ? "That file could not be read" : "Loaded " + file.name);
      });
  }

  async function putSlot(number, data, name) {
    const response = await fetch(API + "/users/me/saves/sol/slots/" + number, {
      method: "PUT",
      headers: Object.assign({ "Content-Type": "application/json" }, window.hubAuthHeaders()),
      body: JSON.stringify({ save_data: data, name }),
    });
    if (!response.ok) throw new Error("status " + response.status);
  }
  async function fetchSlots() {
    if (!signedIn()) return null;
    const response = await fetch(API + "/users/me/saves", { headers: window.hubAuthHeaders(), cache: "no-store" });
    if (!response.ok) throw new Error("status " + response.status);
    const rows = {};
    (await response.json()).filter((r) => r.game_id === "sol" && r.slot).forEach((r) => { rows[r.slot] = r; });
    return rows;
  }
  function refreshSlots() {
    return fetchSlots().then((rows) => { slots = rows; draw(); }, () => { slots = null; status.textContent = "Couldn't reach your account saves."; draw(); });
  }
  const failed = () => { status.textContent = "That didn't reach your account. Try again."; };

  // A card's name becomes a text box with a Save button.
  function renameIn(card, name, run) {
    const input = el("input", { type: "text", maxlength: "40", value: name, "aria-label": "New name" });
    const go = () => { const next = input.value.trim(); if (next) run(next); else draw(); };
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
    card.querySelector("h3").replaceWith(el("div", { class: "sol-rename" }, [input, el("button", { type: "button", class: "secondary", text: "Save name", onclick: go })]));
    input.focus();
    input.select();
  }

  function card(title, subtitle, data, actions, testid) {
    const node = el("article", { class: "sol-file", "data-testid": testid });
    node.append(el("h3", { text: title }));
    if (data) {
      const info = meta(data);
      node.append(skyline(info), el("p", { text: "Played " + info.time + " · " + info.finished + " of 8 worlds finished" }));
    }
    node.append(el("p", { class: "sol-file-date", text: subtitle }));
    node.append(el("div", { class: "sol-file-actions" }, actions.map(([text, run]) =>
      el("button", { type: "button", class: "secondary", text, onclick: () => run(node) }))));
    return node;
  }

  function draw() {
    if (box.hidden) return;
    list.textContent = "";
    list.append(el("h3", { class: "sol-files-heading", text: "On this computer" }));
    list.append(card("New file", "The game as it is now", currentState(), [["Save to a new file", () => {
      if (addFile("Colony " + (files().length + 1), currentState())) status.textContent = "Saved to a new file.";
    }]], "sol-file-new"));
    files().forEach((file) => list.append(card(file.name, new Date(file.updated).toLocaleString(), file.data, [
      ["Load", () => loadFile(file)],
      ["Save over", () => ask("Replace \"" + file.name + "\" with the game on screen?", "Replace", () => {
        saveFiles(files().map((f) => (f.id === file.id ? Object.assign({}, f, { data: currentState(), updated: Date.now() }) : f)));
      })],
      ["Rename", (node) => renameIn(node, file.name, (name) => saveFiles(files().map((f) => (f.id === file.id ? Object.assign({}, f, { name }) : f))))],
      ["Duplicate", () => addFile(file.name + " copy", file.data)],
      ["Delete", () => ask("Delete \"" + file.name + "\"? This can't be undone.", "Delete", () => saveFiles(files().filter((f) => f.id !== file.id)))],
    ], "sol-file")));

    list.append(el("h3", { class: "sol-files-heading", text: "Account slots" }));
    if (!signedIn()) { list.append(el("p", { text: "Sign in on the hub to see your three account slots here." })); return; }
    if (!slots) { list.append(el("p", { text: "Not loaded." })); return; }
    [1, 2, 3].forEach((number) => {
      const row = slots[number];
      if (!row) { list.append(card("Slot " + number + " (empty)", "Use Save Progress in the save panel", null, [], "sol-slot")); return; }
      const name = row.slot_name || "Save " + number;
      list.append(card(number + ". " + name, new Date(row.updated_at || row.created_at).toLocaleString(), row.save_data, [
        ["Load", () => {
          // The save widget's own Load button keeps its idea of the active slot right (autosave writes there).
          const button = document.querySelector('[data-testid="save-widget-slot-' + number + '-load"]');
          if (button) { close(); button.click(); } else status.textContent = "Open the save panel once, then try again.";
        }],
        ["Rename", (node) => renameIn(node, name, (next) => putSlot(number, row.save_data, next).then(refreshSlots, failed))],
        ["Duplicate", () => {
          const free = [1, 2, 3].find((n) => !slots[n]);
          if (free) putSlot(free, row.save_data, (name + " copy").slice(0, 40)).then(refreshSlots, failed);
          else if (addFile(name + " copy", row.save_data)) status.textContent = "All slots are full, so the copy is a file on this computer.";
        }],
      ], "sol-slot"));
    });
    list.append(el("p", { class: "sol-file-date", text: "Renaming a slot counts as a save, so it becomes your latest one." }));
  }

  function open() {
    back = document.activeElement;
    const menu = byId("pc-menu-panel");
    if (menu) menu.hidden = true;
    status.textContent = "";
    box.hidden = false;
    draw();
    refreshSlots();
    byId("sol-files-close").focus();
  }
  function close() {
    box.hidden = true;
    if (back && back.focus) back.focus();
  }
  window.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || box.hidden || document.querySelector("#confirm-dialog-overlay:not([hidden])")) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    close();
  }, true);

  ui.ready.then(() => {
    document.body.append(box);
    const group = [...document.querySelectorAll("#pc-menu-panel .pc-menu-group")].find((g) => g.querySelector("h3").textContent === "Game");
    group.prepend(el("button", { type: "button", class: "secondary", id: "sol-files-button", text: "📂 Load game", onclick: () => setTimeout(open, 0) }));
    ui.commands.push({ label: "Load game", words: "save file slot rename duplicate", run: open });
    ui.keys.register({ id: "files", label: "Load game screen", run: open });
  });
})();
