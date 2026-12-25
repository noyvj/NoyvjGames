// GG-3: Station upgrades. Python (thaw_station.py) owns the state and hands it over after every redraw through
// window.thawStation(json); this file draws the tree (shared/skill-tree.js) under Run setup and adds the fourth
// preset button to Regions B and C while that upgrade is owned.
(function () {
  "use strict";
  let box = null, note = null, view = null, drawn = "";

  function call(name, arg) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return;
    if (arg === undefined) fn(); else fn(arg);
  }
  function change(name, arg) {
    call(name, arg);
    call("render");
  }

  function build() {
    const setup = document.getElementById("run-setup");
    if (!setup || box) return !!box;
    const section = document.createElement("details");
    section.id = "station-section";
    const summary = document.createElement("summary");
    summary.textContent = "Station upgrades";
    note = document.createElement("p");
    note.id = "station-note";
    note.className = "comparison-message";
    box = document.createElement("div");
    box.id = "station-tree";
    section.append(summary, note, box);
    setup.appendChild(section);  // beside #run-setup-body, which Python rewrites
    return true;
  }

  function presets(titles) {
    for (const prefix of ["b", "c"]) {
      const custom = document.getElementById(prefix + "-preset-custom-button");
      let button = document.getElementById(prefix + "-preset-steady-button");
      if (!button) {
        if (!titles || !custom) continue;
        button = document.createElement("button");
        button.id = prefix + "-preset-steady-button";
        button.type = "button";
        button.className = "secondary region-preset-button";
        button.textContent = "Preset: Steady";
        button.addEventListener("click", () => call("apply_station_preset", prefix));
        custom.parentNode.insertBefore(button, custom);
      }
      button.hidden = !titles;
      if (titles) button.title = titles[prefix];
    }
  }

  window.thawStation = function (json) {
    const data = JSON.parse(json);
    presets(data.preset);
    if (!build()) return;
    note.textContent = data.note;
    const state = JSON.stringify([data.owned, data.earned]);
    if (!window.NoyvjSkillTree || state === drawn) return;
    drawn = state;
    if (view) {
      view.update({ owned: data.owned, earned: data.earned });
      return;
    }
    view = window.NoyvjSkillTree.render(box, {
      tree: data.tree, owned: data.owned, earned: data.earned, refundNodes: true,
      onBuy: (id) => change("buy_station_node", id),
      onRefund: (id) => change("refund_station_node", id),
      onRefundAll: () => change("refund_station_all"),
    });
  };
})();
