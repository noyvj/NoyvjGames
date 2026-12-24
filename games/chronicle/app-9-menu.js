/* Chronicle, extra part 9: the right-click menu on a claim (Show sources, Add note, Report a problem) and the small
 * note box. The keyboard's menu key or Shift+F10 opens the same menu. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, announce = A.announce, openReport = A.openReport,
      showToast = A.showToast, kit = A.kit;
  var menu = el("div", "context-menu");
  menu.id = "claim-menu";
  menu.hidden = true;
  menu.setAttribute("role", "menu");
  document.body.appendChild(menu);
  var opener = null, noteClaim = null;

  function hide(back) {
    if (menu.hidden) return;
    menu.hidden = true;
    if (back && opener && document.body.contains(opener)) opener.focus();
  }

  function addNote(claim) {
    noteClaim = claim || null;
    $("note-about").textContent = claim ? claim.text : "A note on this set.";
    $("note-text").value = "";
    $("note-error").textContent = "";
    var dlg = $("note-dialog");
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
    $("note-text").focus();
  }

  function open(box, x, y) {
    var claim = box.chronicleClaim;
    opener = document.activeElement;
    clear(menu);
    [["Show sources", function () {
      var d = box.querySelector("details.sources");
      if (d) { d.open = true; d.querySelector("summary").focus(); d.scrollIntoView({ block: "nearest" }); }
    }], ["Add note", function () { addNote(claim); }],
    ["Report a problem", function () { openReport(claim, box.querySelector(".claim-actions button")); }]].forEach(function (item) {
      var b = el("button", "menu-item", item[0]);
      b.type = "button";
      b.setAttribute("role", "menuitem");
      b.addEventListener("click", function () { hide(false); item[1](); });
      menu.appendChild(b);
    });
    menu.hidden = false;
    menu.style.left = Math.max(8, Math.min(x, window.innerWidth - menu.offsetWidth - 8)) + "px";
    menu.style.top = Math.max(8, Math.min(y, window.innerHeight - menu.offsetHeight - 8)) + "px";
    menu.firstChild.focus();
  }

  document.addEventListener("contextmenu", function (ev) {
    var box = ev.target.closest ? ev.target.closest(".claim") : null;
    // a link keeps the browser's own menu (copy the address, open in a new tab)
    if (!box || !box.chronicleClaim || ev.target.closest("a") || !kit.isPC()) return;
    ev.preventDefault();
    var r = ev.target.getBoundingClientRect();
    open(box, ev.clientX || r.left, ev.clientY || r.bottom);
  });
  menu.addEventListener("keydown", function (ev) {
    var items = Array.prototype.slice.call(menu.querySelectorAll("button"));
    var i = items.indexOf(document.activeElement);
    if (ev.key === "Escape" || ev.key === "Tab") { ev.preventDefault(); ev.stopPropagation(); hide(true); return; }
    if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
      ev.preventDefault();
      items[(i + (ev.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
    }
    ev.stopPropagation();
  });
  document.addEventListener("pointerdown", function (ev) { if (!menu.contains(ev.target)) hide(false); });
  window.addEventListener("resize", function () { hide(false); });

  $("note-save-button").addEventListener("click", function () {
    var req = { action: "note_add", text: $("note-text").value };
    if (noteClaim) { req.set = noteClaim.set; req.claim = noteClaim.id; }
    var resp = act(req, { render: false });
    if (!resp) return;
    if (!resp.ok) { $("note-error").textContent = resp.error; return; }
    $("note-dialog").close();
    A.afterRender();
    showToast("Note saved.");
    announce("Note saved.");
  });
  $("note-dialog").addEventListener("close", function () { if (opener && document.body.contains(opener)) opener.focus(); });

  // what the other parts use (see the File map in CLAUDE.md)
  A.addNote = addNote;
})();
