// Desktop: Ctrl+K (rebindable) opens a command palette. Type a world, resource, window, setting or research node.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  let items = [];
  let shown = [];
  let at = 0;
  let back = null;

  const input = el("input", { id: "sol-palette-input", type: "text", autocomplete: "off", "aria-label": "Search worlds, windows, settings and research",
    placeholder: "Go to a world, window, setting or research…", role: "combobox", "aria-expanded": "true", "aria-controls": "sol-palette-list" });
  const list = el("ul", { id: "sol-palette-list", role: "listbox" });
  const box = el("div", { id: "sol-palette", class: "sol-modal", role: "dialog", "aria-modal": "true", "aria-label": "Command palette" },
    [el("div", { class: "sol-palette-card" }, [input, list])]);
  box.hidden = true;

  function collect() {
    const out = [];
    const data = ui.data();
    data.worlds.forEach((world) => out.push({
      label: world.name, hint: world.unlocked ? "World" : "World (locked)", words: world.resource + " world travel " + world.key,
      run: () => (world.unlocked ? ui.call("ui_travel", world.key) : ui.toast(world.name + " is still locked")),
    }));
    (window.NOYVJ_PC_WINDOWS || []).forEach((w) => {
      const toggle = byId(w.toggle);
      if (toggle && toggle.hidden) return;
      out.push({ label: w.title, hint: "Window", words: "window open", run: () => ui.openPanel(w.toggle, w.panel) });
    });
    (window.NOYVJ_PC_COMPOSITES || []).forEach((c) => out.push({
      label: c.title, hint: "Window", words: "window open", run: () => { byId(c.id).hidden = false; },
    }));
    document.querySelectorAll("#settings-panel .settings-row label").forEach((label) => {
      const field = label.querySelector("input");
      if (!field) return;
      out.push({ label: label.textContent.replace(/\s*\(.*$/s, "").trim(), hint: "Setting", words: "setting " + label.textContent, run: () => {
        ui.openPanel("settings-toggle-button", "settings-panel");
        const display = byId("settings-panel").querySelector(".sol-tabs button");
        if (display) display.click();
        field.focus();
      } });
    });
    out.push({ label: "Rebind keys", hint: "Setting", words: "setting controls hotkey keyboard", run: () => {
      ui.openPanel("settings-toggle-button", "settings-panel");
      byId("settings-panel").querySelectorAll(".sol-tabs button")[1].click();
    } });
    ui.commands.forEach((c) => out.push({ label: c.label, hint: "Command", words: c.words, run: c.run }));
    data.research.forEach((node) => out.push({
      label: node.name, hint: "Research, " + node.status, words: "research node", run: () => {
        byId("pc-research-panel").hidden = false;
        const button = document.querySelector('#research-node-list [data-node="' + node.id + '"]');
        if (button) { button.scrollIntoView({ block: "center" }); button.focus(); }
      },
    }));
    return out;
  }

  function draw() {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    // A world named by its own name or resource comes first, then labels that start with what you typed.
    const starts = (text) => text.toLowerCase().startsWith(words[0] || "");
    const rank = (item) => (item.hint.startsWith("World") && (starts(item.label) || starts(item.words)) ? 0 : starts(item.label) ? 1 : 2);
    shown = items.filter((item) => words.every((w) => (item.label + " " + item.words).toLowerCase().includes(w)))
      .sort((a, b) => rank(a) - rank(b)).slice(0, 10);
    at = Math.max(0, Math.min(at, shown.length - 1));
    list.textContent = "";
    shown.forEach((item, i) => list.append(el("li", {
      id: "sol-palette-item-" + i, role: "option", "aria-selected": String(i === at), onclick: () => choose(i),
    }, [el("span", { text: item.label }), el("small", { text: item.hint })])));
    if (!shown.length) list.append(el("li", { text: "Nothing matches." }));
    input.setAttribute("aria-activedescendant", shown.length ? "sol-palette-item-" + at : "");
  }

  function close(refocus) {
    if (box.hidden) return;
    box.hidden = true;
    if (refocus && back && back.focus) back.focus();
  }
  function choose(i) {
    const item = shown[i];
    if (!item) return;
    close(false);
    item.run();
  }
  function open() {
    if (!box.hidden) { close(true); return; }
    back = document.activeElement;
    const menu = byId("pc-menu-panel");
    if (menu) menu.hidden = true;
    items = collect();
    input.value = "";
    at = 0;
    box.hidden = false;
    draw();
    input.focus();
  }

  input.addEventListener("input", () => { at = 0; draw(); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      at = (at + (e.key === "ArrowDown" ? 1 : -1) + shown.length) % (shown.length || 1);
      draw();
    } else if (e.key === "Enter") {
      e.preventDefault();
      choose(at);
    } else if (e.key === "Tab") {
      e.preventDefault();
    }
  });
  box.addEventListener("pointerdown", (e) => { if (e.target === box) close(true); });
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !box.hidden) { e.preventDefault(); e.stopImmediatePropagation(); close(true); }
  }, true);

  ui.ready.then(() => {
    document.body.append(box);
    ui.keys.register({ id: "palette", label: "Command palette", def: "Ctrl+K", whenTyping: true, run: open });
    const help = [...document.querySelectorAll("#pc-menu-panel .pc-menu-group")].find((g) => g.querySelector("h3").textContent === "Help");
    if (help) help.append(el("button", { type: "button", class: "secondary", id: "sol-palette-button", text: "Search everything (Ctrl+K)",
      onclick: () => setTimeout(open, 0) }));
  });
})();
