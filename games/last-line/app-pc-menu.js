/* Last Line, Desktop: the right-click menu on a plinth (Build with the towers listed, Upgrade, Sell). The Menu key and Shift+F10 open it on a
   focused plinth; arrows move, Enter chooses, Esc closes. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (!A.isPc) return;
  var $ = A.$, el = A.el;
  var menu = $("pad-menu"), opener = null;

  A.closePadMenu = function (refocus) {
    if (menu.hidden) return;
    menu.hidden = true;
    if (refocus && opener && document.contains(opener)) opener.focus({ preventScroll: true });
  };

  function item(label, enabled, run, testid) {
    var b = A.button("menu-item", label, function () { A.closePadMenu(true); run(); });
    b.setAttribute("role", "menuitem");
    b.disabled = !enabled;
    b.setAttribute("data-testid", testid);
    menu.appendChild(b);
  }

  function open(cell, node, x, y) {
    var pad = A.padAt(cell);
    if (!pad || A.replay) return;
    opener = node;
    if (A.hideCard) A.hideCard();
    A.select(cell);
    var over = Boolean(A.view.run.over), gold = A.view.run.gold, t = pad.tower;
    menu.textContent = "";
    menu.appendChild(el("strong", "menu-title", "Plinth " + pad.letter + (t ? " · " + t.name + " " + t.level : "")));
    if (!t) {
      A.view.shop.forEach(function (s) {
        item("Build " + s.name + " (" + s.cost + " gold)", !over && s.cost <= gold,
          function () { A.send({ action: "build", pad: cell, kind: s.id }); }, "last-line-menu-build-" + s.id);
      });
    } else {
      item(t.next ? "Upgrade (" + t.upgrade_cost + " gold)" : "Upgrade (top level)", !over && Boolean(t.next) && t.upgrade_cost <= gold,
        function () { A.send({ action: "upgrade", pad: cell }); }, "last-line-menu-upgrade");
      item("Sell (" + t.sell + " gold)", !over, function () { A.askSell(pad); }, "last-line-menu-sell");
    }
    item("Close", true, function () {}, "last-line-menu-close");
    menu.hidden = false;
    menu.style.left = Math.max(4, Math.min(x, window.innerWidth - menu.offsetWidth - 4)) + "px";
    menu.style.top = Math.max(4, Math.min(y, window.innerHeight - menu.offsetHeight - 4)) + "px";
    var first = menu.querySelector("button:not([disabled])");
    if (first) first.focus({ preventScroll: true });
  }

  function onContext(e) {
    var node = e.target.closest ? e.target.closest("button[data-cell]") : null;
    if (!node) return;
    e.preventDefault();
    var r = node.getBoundingClientRect();
    var byKeys = !e.clientX && !e.clientY;
    open(Number(node.getAttribute("data-cell")), node, byKeys ? r.right : e.clientX, byKeys ? r.top : e.clientY);
  }
  $("board").addEventListener("contextmenu", onContext);
  $("pad-chips").addEventListener("contextmenu", onContext);

  menu.addEventListener("keydown", function (e) {
    var list = Array.prototype.filter.call(menu.querySelectorAll("button"), function (b) { return !b.disabled; });
    var at = list.indexOf(document.activeElement);
    if (e.key === "Escape" || e.key === "Tab") { A.closePadMenu(true); }
    else if (e.key === "ArrowDown") list[(at + 1) % list.length].focus();
    else if (e.key === "ArrowUp") list[(at + list.length - 1) % list.length].focus();
    else if (e.key === "Enter" || e.key === " ") { e.stopPropagation(); return; }   // the button's own click
    e.preventDefault();
    e.stopPropagation();
  });
  menu.addEventListener("contextmenu", function (e) { e.preventDefault(); });
  document.addEventListener("pointerdown", function (e) { if (!menu.contains(e.target)) A.closePadMenu(false); }, true);
  window.addEventListener("resize", function () { A.closePadMenu(false); });
  A.renderers.push(function () { if (A.replay) A.closePadMenu(false); });
})();
