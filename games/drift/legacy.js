// GI-9: draws the Legacy tree with the shared skill-tree component. The rules live in Python (drift_legacy.py): a buy or
// a refund calls back into it, and it calls update() again after every redraw.
window.DriftLegacy = (function () {
  "use strict";
  let view = null;

  function call(name, arg) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (fn) { if (arg === undefined) { fn(); } else { fn(arg); } }
  }

  return {
    update(treeJson, ownedJson, earned) {
      const box = document.getElementById("legacy-tree");
      if (!box || !window.NoyvjSkillTree) return;
      const state = { owned: JSON.parse(ownedJson), earned };
      if (!view) {
        view = window.NoyvjSkillTree.render(box, {
          tree: JSON.parse(treeJson), owned: state.owned, earned,
          onBuy: (id) => call("on_legacy_buy", id), onRefundAll: () => call("on_legacy_refund"),
        });
      } else {
        view.update(state);
      }
    },
  };
})();
