// GH-4: draws the Loop Lab's skill tree (shared/skill-tree.js) from the data Python hands over (loop_lab.py).
// Python calls window.loopLabTree(json) on every render; buying goes back through pyodide.globals.get("on_lab_buy").
(function () {
  "use strict";
  let view = null;
  let last = "";
  window.loopLabTree = function (text) {
    const host = document.getElementById("lab-tree");
    if (!host || !window.NoyvjSkillTree || text === last) return;
    last = text;
    const data = JSON.parse(text);
    if (view) {
      view.update({ owned: data.owned, earned: data.earned });
      return;
    }
    view = window.NoyvjSkillTree.render(host, {
      tree: data.tree, owned: data.owned, earned: data.earned, refundNodes: false,
      onBuy: (id) => { window.pyodide.globals.get("on_lab_buy")(id); },
    });
  };
})();
