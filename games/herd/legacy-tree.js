// GF-2: the legacy perks drawn as a tree with the shared skill-tree component. Python owns the state:
// legacy_tree_json() gives {tree, owned, earned}; buy_legacy_node(id) buys and returns the same JSON.
(function () {
  "use strict";
  var view = null;
  function call(name, arg) {
    var fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) { return null; }
    return JSON.parse(arg === undefined ? fn() : fn(arg));
  }
  function draw() {
    var box = document.getElementById("legacy-tree");
    var panel = document.getElementById("succession-panel");
    if (!box || !panel || panel.hidden || !window.NoyvjSkillTree) { return; }
    var data = call("legacy_tree_json");
    if (!data) { return; }
    if (view) { view.update({ owned: data.owned, earned: data.earned }); return; }
    view = window.NoyvjSkillTree.render(box, {
      tree: data.tree, owned: data.owned, earned: data.earned,
      onBuy: function (id) {
        var after = call("buy_legacy_node", id);
        if (!after) { return; }
        view.update({ owned: after.owned, earned: after.earned });
        var render = window.pyodide.globals.get("render");
        if (render) { render(); }
      }
    });
  }
  var display = document.getElementById("succession-display");
  if (display) {
    new MutationObserver(draw).observe(display, { childList: true, characterData: true, subtree: true });
  }
})();
