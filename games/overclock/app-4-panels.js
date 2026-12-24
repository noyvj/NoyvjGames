/* Overclock, part 4: the sector chart, the module shelf and ships, the goals, the totals and the skill tree. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var tree = null;

  function renderStats(v) {
    setText($("stat-cleared"), v.map.cleared + "/" + v.map.sectors_total);
    setText($("stat-medals"), v.map.medals + "/" + v.map.medals_total);
    setText($("stat-cores"), String(v.tree.left));
    setText($("stat-score"), String(v.map.total_score));
    setText($("tree-toggle-button"), v.tree.can_buy ? "Unlocks (" + v.tree.can_buy + " ready)" : "Unlocks");
    var goals = $("goals-list");
    A.rebuild(goals, JSON.stringify(v.goals), function () {
      v.goals.forEach(function (g) {
        var li = el("li");
        var bar = el("span", "bar");
        var fill = el("span", "bar-fill");
        fill.style.width = (g.need ? Math.min(100, g.have / g.need * 100) : 0) + "%";
        bar.appendChild(fill);
        li.appendChild(bar);
        li.appendChild(el("span", "goal-count", g.have + "/" + g.need));
        li.appendChild(el("span", "goal-text", g.text));
        goals.appendChild(li);
      });
    });
  }

  function startSector(id) {
    var go = function () { A.ui.selected = null; A.send({ action: "start", sector: id }); A.scrollTo("mission-panel"); };
    if (A.view.run && A.view.phase !== "cleared") A.askThen("overclock-new-run", "Start this sector and drop the run in progress?", "Start", go);
    else go();
  }

  function renderChart(v) {
    $("chart-panel").hidden = v.phase !== "map";
    var holder = $("chart");
    A.rebuild(holder, JSON.stringify(v.map), function () {
      v.map.regions.forEach(function (region) {
        holder.appendChild(el("h3", null, region.name));
        var list = el("ul", "sectors");
        region.sectors.forEach(function (s) {
          var li = el("li");
          var b = A.button("sector" + (s.medals[0].earned ? " done" : "") + (s.id === v.map.next ? " next" : ""), undefined, function () { startSector(s.id); });
          b.setAttribute("data-key", "sector-" + s.id);
          b.setAttribute("data-sector", s.id);
          b.appendChild(el("strong", "sector-name", s.name));
          var stars = el("span", "medals");
          s.medals.forEach(function (m) { stars.appendChild(el("span", "medal" + (m.earned ? " earned" : ""), (m.earned ? "★ " : "☆ ") + m.name)); });
          b.appendChild(stars);
          b.appendChild(el("span", "note sector-foes", s.enemies.join(", ")));
          b.appendChild(el("span", "note", (s.best ? "Best " + s.best.score + " (" + s.best.difficulty + ")" : "Not cleared") + " · par " + s.par));
          li.appendChild(b);
          list.appendChild(li);
        });
        holder.appendChild(list);
      });
    });
  }

  function renderShelf(v) {
    var editing = v.phase === "map" || v.phase === "refit";
    $("shelf-panel").hidden = !editing;
    if (!editing) return;
    var hangar = v.hangar;
    var ships = $("ship-row");
    A.rebuild(ships, v.phase + hangar.ship + hangar.ships.map(function (s) { return s.owned; }).join(), function () {
      hangar.ships.forEach(function (s) {
        var b = A.button("ship", s.name + (s.owned ? "" : " (locked)"), function () { A.ui.selected = null; A.send({ action: "ship", ship: s.id }); });
        b.setAttribute("data-key", "ship-" + s.id);
        b.setAttribute("aria-pressed", String(s.id === hangar.ship));
        b.setAttribute("aria-disabled", String(!s.owned || (v.phase !== "map" && s.id !== hangar.ship)));
        b.title = s.text;
        ships.appendChild(b);
      });
    });
    var shelf = $("shelf");
    A.rebuild(shelf, hangar.modules.map(function (m) { return m.owned + ":" + m.used; }).join(), function () {
      hangar.modules.forEach(function (m) {
        var li = el("li");
        var b = A.button("module kind-" + m.kind, undefined, function () { place(m); });
        b.setAttribute("data-key", "module-" + m.id);
        b.setAttribute("data-module", m.id);
        b.setAttribute("aria-disabled", String(!m.owned || m.used >= m.max));
        b.appendChild(A.glyph(m.id));
        b.appendChild(el("strong", null, m.name));
        b.appendChild(el("span", "note", m.owned ? m.used + " of " + m.max + " on the ring" : "Locked: see Unlocks"));
        b.appendChild(el("span", "note module-text", m.text));
        li.appendChild(b);
        shelf.appendChild(li);
      });
    });
    var presets = $("preset-row");
    presets.hidden = !hangar.presets;
    if (hangar.presets) {
      A.rebuild(presets, JSON.stringify(hangar.presets), function () {
        hangar.presets.forEach(function (ring, n) {
          var group = el("div", "preset");
          group.appendChild(el("strong", null, "Preset " + (n + 1)));
          group.appendChild(el("span", "note", ring ? ring.join(", ") : "empty"));
          var save = A.button(null, "Save", function () { A.send({ action: "preset_save", n: n }); });
          save.setAttribute("data-key", "save-" + n);
          save.setAttribute("aria-label", "Save preset " + (n + 1));
          var load = A.button(null, "Load", function () { A.send({ action: "preset_load", n: n }); });
          load.setAttribute("data-key", "load-" + n);
          load.setAttribute("aria-label", "Load preset " + (n + 1));
          load.setAttribute("aria-disabled", String(!ring));
          group.appendChild(save);
          group.appendChild(load);
          presets.appendChild(group);
        });
      });
    }
  }

  function place(m) {
    if (!m.owned) { A.showToast("Unlock " + m.name + " first."); return; }
    if (A.ui.selected === null) { A.showToast("Pick a slot on the ring first, then a module."); return; }
    var slot = A.ui.selected;
    var result = A.send({ action: "set", slot: slot, module: m.id });
    if (result && result.hangar.ring[slot] === m.id) {
      A.ui.selected = (slot + 1) % result.hangar.ring.length;
      A.render();
    } else if (result) A.showToast(result.message);
  }

  function renderTree(v) {
    var data = v.tree;
    if (!window.NoyvjSkillTree) return;
    if (!tree) {
      tree = window.NoyvjSkillTree.render($("tree-holder"), {
        tree: data.tree, owned: data.owned, earned: data.earned, heading: "Engineering bay",
        onBuy: function (id, node) {
          A.send({ action: "buy", node: id });
          A.sound("success");
          if (A.view.tree.owned.indexOf(id) !== -1) A.showToast("Unlocked " + node.label + ".");
        }
      });
    } else tree.update({ owned: data.owned, earned: data.earned });
  }

  A.scrollTo = function (id) {
    if (window.NOYVJ_LAYOUT === "pc") return;          // the Desktop layout has no page to scroll: every panel is in view
    var node = $(id);
    if (node && !node.hidden && node.scrollIntoView) node.scrollIntoView({ block: "start" });
  };

  function render() {
    var v = A.view;
    renderStats(v);
    renderChart(v);
    renderShelf(v);
    renderTree(v);
  }

  A.wirePanels = function () { A.wirePanelToggle("tree-toggle-button", "tree-panel"); };
  A.renderers.push(render);
})();
