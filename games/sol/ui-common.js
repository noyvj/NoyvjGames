// Shared helpers for the extra page scripts. All game facts come from sol_ui.py (ui_data_json); nothing here
// reads or writes a save. Settings kept here are per device (localStorage).
(function () {
  "use strict";
  const byId = (id) => document.getElementById(id);

  function el(tag, props, children) {
    const node = document.createElement(tag);
    Object.entries(props || {}).forEach(([key, value]) => {
      if (key === "text") node.textContent = value;
      else if (key === "onclick") node.addEventListener("click", value);
      else node.setAttribute(key, value);
    });
    (children || []).forEach((child) => node.append(child));
    return node;
  }

  function get(key, fallback) {
    try {
      const value = JSON.parse(localStorage.getItem(key));
      return value === null || value === undefined ? fallback : value;
    } catch (e) {
      return fallback;
    }
  }
  function set(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* not remembered */ }
  }

  function call(name, ...args) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return null;
    try {
      return fn(...args);
    } finally {
      if (fn.destroy) fn.destroy();
    }
  }
  const data = () => JSON.parse(call("ui_data_json"));

  // Resolves once the Python engine is up and the game's buttons are wired.
  const ready = new Promise((resolve) => {
    (function check() {
      const button = byId("click-button");
      if (window.pyodide && button && !button.disabled && window.pyodide.globals.get("ui_data_json")) resolve();
      else setTimeout(check, 150);
    })();
  });

  const BLOCKERS = "#opening-screen, #confirm-dialog-overlay:not([hidden]), #tutorial-card:not([hidden]), " +
    "#kb-shortcuts-panel:not([hidden]), .sol-modal:not([hidden]), .save-widget-chooser";
  const modalOpen = () => [...document.querySelectorAll(BLOCKERS)].some((n) => n.getBoundingClientRect().width > 0);
  const typing = (target) => !!target && (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName || "") || target.isContentEditable);

  // Opens a panel through its own button, so the game's state stays the source of truth.
  function openPanel(toggleId, panelId) {
    const panel = byId(panelId);
    const toggle = byId(toggleId);
    if (panel && panel.hidden && toggle) toggle.click();
    else if (panel && panel.hidden) panel.hidden = false;
  }

  let toastTimer = null;
  function toast(message, actionLabel, action) {
    let box = byId("sol-toast");
    if (!box) {
      box = el("div", { id: "sol-toast", role: "status", "aria-live": "polite" });
      document.body.appendChild(box);
    }
    box.textContent = message;
    if (actionLabel) {
      box.append(" ", el("button", { type: "button", text: actionLabel, onclick: () => { box.hidden = true; action(); } }));
    }
    box.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { box.hidden = true; }, actionLabel ? 6000 : 3000);
  }

  // A checkbox row in the Settings panel for a per-device preference; "Reset to Default" resets it too.
  function addSetting(key, label, fallback, apply, note) {
    const panel = byId("settings-panel");
    const field = el("input", { type: "checkbox", id: key + "-checkbox" });
    field.checked = get(key, fallback);
    const text = el("label", { class: "settings-checkbox-label", for: key + "-checkbox" }, [field, " " + label]);
    const row = el("div", { class: "settings-row" }, [text]);
    if (note) row.append(el("span", { class: "sol-setting-note", text: note }));
    panel.insertBefore(row, byId("settings-reset-button").closest(".settings-row"));
    field.addEventListener("change", () => { set(key, field.checked); apply(field.checked); });
    byId("settings-reset-button").addEventListener("click", () => {
      field.checked = fallback;
      set(key, fallback);
      apply(fallback);
    });
  }

  const commands = []; // extra entries for the Desktop command palette
  window.SolUI = { commands, el, byId, get, set, call, data, ready, modalOpen, typing, openPanel, toast, addSetting, pc: window.NOYVJ_LAYOUT === "pc" };
})();
