// R4-SO-15: colour themes named after worlds, picked in Settings (per device). A theme changes accent and tint
// colours only; the light or dark choice stays yours.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const el = ft.el;
  const KEY = "sol-skin";
  const extra = []; // skins that need no unlocking: [value, label]
  let select = null;

  function apply() {
    const value = ui.get(KEY, "");
    if (value) document.documentElement.dataset.skin = value;
    else delete document.documentElement.dataset.skin;
  }

  function options() {
    if (!select || document.activeElement === select) return;
    const themes = ft.read("themes").themes;
    const list = [["", "Default"], ...extra, ...themes.map((t) => [t.key, t.open ? t.name : t.name + " (finish this world)", !t.open])];
    const json = JSON.stringify(list);
    if (select.dataset.json !== json) {
      select.dataset.json = json;
      select.replaceChildren(...list.map(([value, label, locked]) => {
        const option = el("option", { value: value, text: label });
        option.disabled = !!locked;
        return option;
      }));
    }
    select.value = ui.get(KEY, "");
  }

  extra.push(["mission", "Mission control"]); // R4-PS-21: always available
  window.SolSkins = { extra };

  ui.ready.then(() => {
    const panel = document.getElementById("settings-panel");
    const reset = document.getElementById("settings-reset-button");
    select = el("select", { id: "sol-skin-select" });
    panel.insertBefore(el("div", { class: "settings-row" }, [el("label", { for: "sol-skin-select", class: "settings-label", text: "World theme" }), select]),
      reset.closest(".settings-row"));
    select.addEventListener("change", () => { ui.set(KEY, select.value); apply(); });
    reset.addEventListener("click", () => { ui.set(KEY, ""); apply(); options(); });
    apply();
    ft.every(options);
    options();
  });
})();
