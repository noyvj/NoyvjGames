/* Undersleep, Desktop layout only: the block menu (right-click, the row's More button, or the Menu / Shift+F10 keys). Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var el = A.el;

  var menu = el("div", "block-menu");
  menu.id = "block-menu";
  menu.setAttribute("role", "menu");
  menu.hidden = true;
  document.body.appendChild(menu);
  var opener = null;

  function close(refocus) {
    if (menu.hidden) return;
    menu.hidden = true;
    if (refocus && opener) {
      var again = opener.isConnected ? opener : document.querySelector('.block-row[data-i="' + menu.dataset.i + '"]');
      if (again) again.focus();
    }
  }
  A.closeBlockMenu = close;

  function open(i, x, y, from) {
    var block = A.view.blocks.filter(function (b) { return b.i === i; })[0];
    if (!block || A.view.pending) return;
    if (A.hideCard) A.hideCard();
    opener = from;
    menu.dataset.i = String(i);
    menu.textContent = "";
    menu.setAttribute("aria-label", block.label + " " + block.time);
    menu.appendChild(el("p", "note strong", block.icon + " " + block.label + ", " + block.time));
    [["duplicate", "Duplicate to tomorrow"], ["lock", block.pinned ? "Unlock" : "Lock"], ["split", "Split in two"]].forEach(function (job) {
      var item = A.button("", job[1], "job-" + job[0], function () {
        close(false);
        A.selected = i;
        var result = A.send({ action: job[0], i: i });
        if (result) A.showToast(result.message);
        var row = document.querySelector('.block-row[data-i="' + i + '"]');
        if (row) row.focus({ preventScroll: true });
      });
      item.setAttribute("role", "menuitem");
      menu.appendChild(item);
    });
    menu.hidden = false;
    menu.style.left = Math.max(4, Math.min(window.innerWidth - menu.offsetWidth - 4, x)) + "px";
    menu.style.top = Math.max(4, Math.min(window.innerHeight - menu.offsetHeight - 4, y)) + "px";
    menu.querySelector("button").focus();
  }

  function blockOf(target) {
    var node = target && target.closest ? target.closest(".us-block[data-i], .block-row[data-i]") : null;
    var i = node ? Number(node.getAttribute("data-i")) : -1;
    return i >= 0 ? { node: node, i: i } : null;
  }
  function below(node) { var box = node.getBoundingClientRect(); return { x: box.left + 12, y: box.top + Math.min(box.height, 40) }; }

  document.addEventListener("contextmenu", function (event) {
    var hit = blockOf(event.target);
    if (!hit || !A.view) return;
    event.preventDefault();
    var at = event.clientX || event.clientY ? { x: event.clientX, y: event.clientY } : below(hit.node);
    open(hit.i, at.x, at.y, hit.node);
  });
  document.addEventListener("click", function (event) {
    var more = event.target.closest ? event.target.closest(".more-button") : null;
    if (more) {
      var hit = blockOf(more);
      var at = below(more);
      if (hit) open(hit.i, at.x, at.y, more);
    } else if (!menu.contains(event.target)) close(false);
  });
  document.addEventListener("keydown", function (event) {
    if (menu.hidden && event.shiftKey && event.key === "F10") {
      var hit = blockOf(event.target);
      if (!hit) return;
      event.preventDefault();
      var at = below(hit.node);
      open(hit.i, at.x, at.y, event.target);
    }
  });
  // In the capture phase on the window, so that Escape closes this menu and nothing else (the Desktop Menu also listens for it).
  window.addEventListener("keydown", function (event) {
    if (menu.hidden) return;
    var items = [].slice.call(menu.querySelectorAll("button"));
    var at = items.indexOf(document.activeElement);
    if (event.key === "Escape") { close(true); }
    else if (event.key === "ArrowDown") items[(at + 1) % items.length].focus();
    else if (event.key === "ArrowUp") items[(at + items.length - 1) % items.length].focus();
    else if (event.key === "Tab") { close(true); return; }
    else return;
    event.preventDefault();
    event.stopPropagation();
  }, true);
})();
