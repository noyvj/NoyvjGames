/* Robot Script, R4-RSPC-6 (Desktop page): a drawer of snippets. Save the routine you are editing, then drag it onto a gap in any room
   (pc-drag.js) or press Insert. A snippet is the list as text, kept on this device (never in the save); the engine checks it against the
   room's toolbox when it is put in. Glue only; it talks to the page through events. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var KEY = "robot-script:snippets";
  var MAX = 12;
  var $ = function (id) { return document.getElementById(id); };
  var drawer = $("snippets-drawer");
  if (!drawer) return;
  var view = null;
  drawer.hidden = false;

  function load() {
    try {
      var list = JSON.parse(localStorage.getItem(KEY));
      return Array.isArray(list) ? list.filter(function (s) { return s && typeof s.name === "string" && typeof s.code === "string" && s.code.length <= 1000; }).slice(0, MAX) : [];
    } catch (e) { return []; }
  }
  function store(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list)); return true; } catch (e) { return false; }
  }
  function message(text) { $("snippet-message").textContent = text; }
  function active() {
    var p = view.program;
    return p.routines.filter(function (r) { return r.name === p.active; })[0] || p.routines[0];
  }
  function button(text, label, handler) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = text;
    b.setAttribute("aria-label", label);
    b.addEventListener("click", handler);
    return b;
  }
  function insert(code, name) {
    var detail = { request: { action: "insert_text", text: code }, edit: true };
    document.dispatchEvent(new CustomEvent("robotScriptSend", { detail: detail }));
    message(detail.result && detail.result.ok ? name + " added." : (detail.result ? detail.result.message : "Not ready yet."));
  }
  function render() {
    var list = $("snippet-list");
    list.textContent = "";
    var all = load();
    all.forEach(function (s, i) {
      var li = document.createElement("li");
      var chip = document.createElement("span");
      chip.className = "snippet-chip";
      chip.setAttribute("data-snippet", s.code);
      chip.title = "Drag onto a gap in the list";
      var name = document.createElement("strong");
      name.textContent = s.name;
      var code = document.createElement("code");
      code.textContent = s.code;
      chip.appendChild(name);
      chip.appendChild(code);
      li.appendChild(chip);
      li.appendChild(button("Insert", "Insert " + s.name + " at the marked gap", function () { insert(s.code, s.name); }));
      li.appendChild(button("×", "Delete the snippet " + s.name, function () {
        var next = load();
        next.splice(i, 1);
        store(next);
        render();
        message("Deleted " + s.name + ".");
      }));
      list.appendChild(li);
    });
    if (!all.length) {
      var empty = document.createElement("li");
      empty.className = "note";
      empty.textContent = "No snippets yet.";
      list.appendChild(empty);
    }
  }

  $("snippet-save-button").addEventListener("click", function () {
    if (!view) return;
    var routine = active();
    if (!routine.code) { message("This list is empty: add a step first."); return; }
    var list = load();
    var name = $("snippet-name").value.trim() || "Snippet " + (list.length + 1);
    var at = list.map(function (s) { return s.name; }).indexOf(name);
    if (at >= 0) list[at] = { name: name, code: routine.code };
    else if (list.length >= MAX) { message("The drawer holds " + MAX + " snippets: delete one first."); return; }
    else list.push({ name: name, code: routine.code });
    if (!store(list)) { message("This browser would not keep it."); return; }
    $("snippet-name").value = "";
    render();
    message("Saved " + routine.label + " as " + name + ".");
  });
  document.addEventListener("robotScriptRendered", function (e) { view = e.detail; });
  render();
})();
