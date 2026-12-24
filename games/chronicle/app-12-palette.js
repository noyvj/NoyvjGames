/* Chronicle, extra part 12: the jump list (Ctrl+K or Cmd+K): type a few letters of a set, a found moment or a found
 * person, then Enter. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, act = A.act, send = A.send, announce = A.announce,
      openArchive = A.openArchive;
  var entries = [], shown = [], at = 0;

  function matches(e, words) {
    var text = (e.title + " " + e.sub).toLowerCase();
    return words.every(function (w) { return text.indexOf(w) >= 0; });
  }

  function draw() {
    var words = $("palette-input").value.toLowerCase().split(/\s+/).filter(Boolean);
    shown = entries.filter(function (e) { return matches(e, words); }).slice(0, 12);
    at = Math.min(at, Math.max(0, shown.length - 1));
    var list = clear($("palette-list"));
    shown.forEach(function (e, i) {
      var li = el("li", "palette-item" + (i === at ? " chosen" : ""));
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", String(i === at));
      li.setAttribute("data-option", String(i));
      li.appendChild(el("strong", null, e.title));
      li.appendChild(el("span", "source-meta", e.sub));
      li.addEventListener("click", function () { choose(i); });
      list.appendChild(li);
    });
    $("palette-note").textContent = shown.length ? "Moments and people appear here as you find them." : "Nothing found by that name.";
  }

  function openDialog() {
    if (!A.engineReady) { A.startEngine(); return; }
    var resp = send({ action: "index" });
    if (!resp || !resp.ok) return;
    entries = resp.index;
    at = 0;
    $("palette-input").value = "";
    draw();
    var dlg = $("palette-dialog");
    if (!dlg.open) { if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", ""); }
    $("palette-input").focus();
  }

  function choose(i) {
    var e = shown[i];
    if (!e) return;
    $("palette-dialog").close();
    if (A.view.set.id !== e.set) act({ action: "choose_set", set: e.set });
    if (e.kind === "set") { $("set-select").focus(); announce(e.title + " chosen."); return; }
    if ($("archive-panel").hidden) $("archive-toggle-button").click();
    else openArchive();
    var tile = document.querySelector('#archive-body [data-fk="tile-' + e.id + '"]');
    if (tile) tile.click();
    announce("Opened " + e.title + " in the archive.");
  }

  $("palette-toggle-button").addEventListener("click", openDialog);
  $("palette-input").addEventListener("input", function () { at = 0; draw(); });
  $("palette-input").addEventListener("keydown", function (ev) {
    if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
      ev.preventDefault();
      if (shown.length) at = (at + (ev.key === "ArrowDown" ? 1 : shown.length - 1)) % shown.length;
      draw();
    } else if (ev.key === "Enter") { ev.preventDefault(); choose(at); }
  });
  document.addEventListener("keydown", function (ev) {
    if (!(ev.ctrlKey || ev.metaKey) || ev.altKey || ev.shiftKey || ev.key.toLowerCase() !== "k") return;
    if (document.querySelector("dialog[open]:not([hidden]):not(#palette-dialog)")) return;
    ev.preventDefault();
    openDialog();
  });
})();
