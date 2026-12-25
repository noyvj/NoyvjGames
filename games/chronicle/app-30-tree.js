/* Chronicle, extra part 30: the Historian's Tree and the views it opens. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, send = A.send, announce = A.announce, panel = A.panel,
      button = A.button, exercise = A.exercise;

  var looking = null;           // the node whose view is showing

  function show() {
    var box = clear($("tree-lens"));
    if (!looking) return;
    var res = send({ action: "lens", node: looking });
    if (!res || !res.ok) { looking = null; return; }
    var lens = res.lens;
    box.appendChild(el("h3", null, lens.name));
    box.appendChild(el("p", "note", lens.about));
    if (!lens.rows.length) box.appendChild(el("p", "note", "Nothing to show in this set yet."));
    var ul = el("ul", "note-list");
    lens.rows.forEach(function (row) {
      var li = el("li");
      li.appendChild(el("strong", null, row.head));
      row.lines.forEach(function (line) { li.appendChild(el("p", null, line)); });
      if (row.sources.length) li.appendChild(exercise.sources(row.sources));
      ul.appendChild(li);
    });
    box.appendChild(ul);
  }

  panel("tree-toggle-button", "tree-panel", function () {
    var t = A.view.tree, box = clear($("tree-body"));
    box.appendChild(el("p", "checklist-total", "Reputation: " + t.rank + ". Points to spend: " + t.points + ". Open: " + t.open + " of " + t.total + "."));
    if (t.next_rank) box.appendChild(el("p", "note", t.next_rank.name + " at " + t.next_rank.at + " things understood."));
    t.branches.forEach(function (branch) {
      var part = el("section", "tree-branch");
      part.appendChild(el("h3", null, branch.name + ": " + branch.have + " " + branch.words));
      var ul = el("ul", "tree-nodes");
      branch.nodes.forEach(function (node) {
        var li = el("li", "tree-node depth-" + node.depth);
        var label = node.state === "open" ? "View: " + node.name : (node.state === "ready" ? "Open " + node.name + " (" + node.cost + " points)" : node.name + " (locked)");
        var b = button(label, "tree-" + node.id, function () {
          if (node.state === "locked") { announce(node.why); return; }
          if (node.state === "ready") {
            var res = act({ action: "tree_unlock", node: node.id });
            if (!res || !res.ok) return;
            announce(node.name + " is open.");
          }
          looking = node.id;
          show();
          $("tree-lens").scrollIntoView({ block: "nearest" });
        }, node.state === "ready" ? "primary" : null);
        if (node.state === "locked") b.setAttribute("aria-disabled", "true");
        li.appendChild(b);
        li.appendChild(el("span", "source-meta", node.state === "locked" ? node.about + " " + node.why : node.about));
        ul.appendChild(li);
      });
      part.appendChild(ul);
      box.appendChild(part);
    });
    show();
  });
})();
