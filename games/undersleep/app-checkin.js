/* Undersleep, the optional check-in. Off until turned on in Settings; until then checkin.py is never even loaded.
   PRIVACY: what is typed here lives under its own browser storage key and nowhere else. This file never hands it to the game engine
   (A.send is only ever asked to redraw), never logs it and never sends it anywhere. The one way out is the player's own file export.
   Glue only: the rules and words are checkin.py's. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var KEY = "undersleep_checkin_v1";
  var mod = null, loading = null;
  var draft = {};              // the answers on screen, not yet saved
  var picked = false;          // the player chose a day themselves
  var filled = false;

  function read() { try { return window.localStorage.getItem(KEY) || ""; } catch (e) { return ""; } }
  function write(store) {
    try { window.localStorage.setItem(KEY, JSON.stringify(store)); return true; } catch (e) { return false; }
  }
  function enabled() { try { return JSON.parse(read()).enabled === true; } catch (e) { return false; } }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function today() {           // the calendar date only labels a check-in; the game itself never reads a clock
    var d = new Date();
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
  }
  function status(text) { setText($("checkin-status"), text); }

  function load() {
    if (mod) return Promise.resolve(mod);
    if (!loading) {
      loading = fetch("checkin.py", { cache: "no-cache" }).then(function (r) {
        if (!r.ok) throw new Error("checkin.py did not load");
        return r.text();
      }).then(function (source) {
        A.pyodide.FS.writeFile("checkin.py", source, { encoding: "utf8" });
        A.pyodide.pyimport("importlib").invalidate_caches();
        mod = A.pyodide.pyimport("checkin");
        return mod;
      }).catch(function (error) { loading = null; throw error; });
    }
    return loading;
  }

  function ask(request) {
    var v = A.view;
    request.view = { char: v.char, wake: v.wake, rhythm: v.rhythm_card.rhythm };
    if (request.date === undefined) request.date = $("checkin-date").value;
    var out = JSON.parse(mod.handle(read(), JSON.stringify(request)));
    if (out.failed) { status(out.message); return null; }
    var changes = ["set", "save", "delete", "delete_all", "import"].indexOf(request.action) !== -1;
    if (changes && out.ok && !write(out.store)) {
      status("This browser would not keep that. Check that site storage is allowed.");
      return null;
    }
    return out;
  }

  // ---- what the check-in adds to the picture (mirror mode and the Rhythm extra): drawn on top, nothing underneath changes ----
  function clearEffects() {
    Array.prototype.forEach.call(document.querySelectorAll("#ring-holder .us-you, #meters .us-you"), function (node) { node.remove(); });
    $("who-portrait").removeAttribute("data-you-mood");
    $("checkin-effects").hidden = true;
  }

  function drawEffects(effects) {
    clearEffects();
    var svg = $("ring-holder").querySelector("svg");
    var meter = $("meters").children[A.view.meters.map(function (m) { return m.id; }).indexOf("rhythm")];
    if (meter && effects.meter) {
      var extra = el("i", "us-you us-you-extra");
      extra.style.left = effects.meter[0] + "%";
      extra.style.width = (effects.meter[1] - effects.meter[0]) + "%";
      meter.querySelector(".bar").appendChild(extra);
      meter.querySelector(".meter-note").appendChild(el("span", "us-you", " +" + effects.bonus + " check-in"));
    }
    if (svg && effects.marker) svg.insertAdjacentHTML("beforeend", effects.marker);
    if (effects.mood) $("who-portrait").setAttribute("data-you-mood", String(effects.mood));
    var box = $("checkin-effects");
    box.hidden = !effects.lines.length;
    setText(box, effects.lines.join(" "));
  }

  // ---- the form ----
  function pressed(button, on) { button.setAttribute("aria-pressed", String(on)); }

  function showDraft() {
    $("checkin-bed").value = draft.bed || "";
    $("checkin-wake").value = draft.wake || "";
    $("checkin-note").value = draft.note || "";
    Array.prototype.forEach.call($("checkin-scales").querySelectorAll("button"), function (b) {
      pressed(b, draft[b.getAttribute("data-field")] === Number(b.getAttribute("data-value")));
    });
    Array.prototype.forEach.call($("checkin-tags").querySelectorAll("button"), function (b) {
      pressed(b, (draft.tags || []).indexOf(b.getAttribute("data-tag")) !== -1);
    });
    $("checkin-more").open = Boolean(draft.note || (draft.tags || []).length);
  }

  function buildChoices(out) {
    var scales = $("checkin-scales");
    if (scales.childNodes.length) return;
    out.scales.forEach(function (scale) {
      var row = el("div", "checkin-scale");
      row.setAttribute("role", "group");
      row.setAttribute("aria-label", scale.label + ", 1 to 5");
      row.appendChild(el("span", "checkin-label", scale.label));
      scale.words.forEach(function (word, i) {
        var b = A.button("", "", "ci-" + scale.field + "-" + (i + 1), function () {
          draft[scale.field] = draft[scale.field] === i + 1 ? undefined : i + 1;      // press again to leave it blank
          Array.prototype.forEach.call(row.querySelectorAll("button"), function (other) {
            pressed(other, draft[scale.field] === Number(other.getAttribute("data-value")));
          });
        });
        b.appendChild(el("span", "checkin-number", String(i + 1)));
        b.appendChild(el("span", null, word));
        b.setAttribute("data-field", scale.field);
        b.setAttribute("data-value", String(i + 1));
        row.appendChild(b);
      });
      scales.appendChild(row);
    });
    out.tags.forEach(function (tag) {
      var b = A.button("", tag, "ci-tag-" + tag, function () {
        var tags = (draft.tags || []).filter(function (t) { return t !== tag; });
        if (tags.length === (draft.tags || []).length) tags.push(tag);
        draft.tags = tags;
        pressed(b, tags.indexOf(tag) !== -1);
      });
      b.setAttribute("data-tag", tag);
      $("checkin-tags").appendChild(b);
    });
  }

  function showSaved(out) {
    setText($("checkin-past-summary"), "Saved check-ins (" + out.total + ")");
    var list = $("checkin-list");
    list.textContent = "";
    out.rows.forEach(function (row) {
      var li = el("li");
      li.appendChild(el("strong", null, row.date));
      li.appendChild(el("span", "note", row.words));
      var tools = el("span", "nav-row");
      var edit = A.button("", "Change", "ci-edit-" + row.date, function () {
        $("checkin-date").value = row.date;
        picked = true;
        fill("");
        $("checkin-date").focus();
      });
      edit.setAttribute("aria-label", "Change the check-in for " + row.date);
      var drop = A.button("", "Delete", "ci-del-" + row.date, function () {
        A.askThen("undersleep-checkin-delete", "Delete the check-in for " + row.date + "? This cannot be undone.", "Delete it",
          function () { change({ action: "delete", date: row.date }); });
      });
      drop.setAttribute("aria-label", "Delete the check-in for " + row.date);
      tools.appendChild(edit);
      tools.appendChild(drop);
      li.appendChild(tools);
      list.appendChild(li);
    });
    setText($("checkin-older"), out.total > out.rows.length
      ? "Showing the newest " + out.rows.length + ". Choose a day above to see or change an older one." : "");
  }

  function showAll(out) {
    var store = out.store;
    buildChoices(out);
    $("checkin-mirror").checked = store.mirror;
    $("checkin-rhythm").checked = store.rhythm;
    $("checkin-pause").checked = store.paused;
    $("checkin-form").hidden = store.paused;
    $("checkin-paused-note").hidden = !store.paused;
    showSaved(out);
    drawEffects(out.effects);
  }

  /* Read the chosen day back into the form. */
  function fill(message) {
    var out = ask({ action: "view" });
    if (!out) return;
    draft = out.entry ? JSON.parse(JSON.stringify(out.entry)) : {};
    showAll(out);
    showDraft();
    status(message);
  }

  /* Only a change to the answers on screen reads them back, so a switch or a deletion elsewhere never wipes what is half typed. */
  function change(request) {
    var day = $("checkin-date").value;
    var out = ask(request);
    if (!out) return;
    if (!out.ok) { status(out.message); return; }
    if (request.action === "set" || (request.action === "delete" && request.date !== day)) { showAll(out); status(out.message); }
    else fill(out.message);
  }

  function save() {
    draft.bed = $("checkin-bed").value;
    draft.wake = $("checkin-wake").value;
    draft.note = $("checkin-note").value;
    change({ action: "save", entry: draft });
  }

  function sameTimes() {
    var out = ask({ action: "view" });
    if (!out || !out.last) { status("There are no earlier times to copy yet."); return; }
    ["bed", "wake"].forEach(function (k) { if (out.last[k]) $("checkin-" + k).value = out.last[k]; });
    status("Times copied. Press Save check-in to keep them.");
  }

  function download(format) {
    var out = ask({ action: "export", format: format });
    if (!out) return;
    status(out.message);
    if (!out.ok) return;
    var link = el("a");
    link.href = URL.createObjectURL(new Blob([out.export], { type: format === "csv" ? "text/csv" : "application/json" }));
    link.download = "undersleep-check-in-" + today() + "." + format;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(function () { URL.revokeObjectURL(link.href); }, 4000);
  }

  function bringIn(file) {
    if (file.size > 1000000) { status("That file is too big to be a check-in export."); return; }
    var reader = new FileReader();
    reader.onload = function () {
      var text = String(reader.result);
      var check = ask({ action: "import_check", text: text });
      if (!check) return;
      if (!check.ok) { status(check.message); return; }
      A.askThen("undersleep-checkin-import", check.message + " Bring them in?", "Bring them in",
        function () { change({ action: "import", text: text }); });
    };
    reader.readAsText(file);
  }

  // ---- showing and hiding ----
  var unavailable = "The check-in could not load just now. Reload to try again.";

  function show() {
    load().then(function () {
      if (!enabled()) return;
      $("checkin-details").hidden = false;
      if (filled) {
        var out = ask({ action: "view" });
        if (out) drawEffects(out.effects);
        return;
      }
      filled = true;
      $("checkin-date").value = today();
      fill("");
    }).catch(function () { $("checkin-enable-note").textContent = unavailable; });
  }

  function hide() {
    $("checkin-details").hidden = true;
    clearEffects();
  }

  function turn(on) {
    var box = $("checkin-enable-checkbox");
    if (!A.engine) { box.checked = enabled(); return; }
    load().then(function () {
      var out = ask({ action: "set", field: "enabled", on: on, date: "" });
      if (!out || !out.ok) { box.checked = enabled(); return; }
      setText($("checkin-enable-note"), on ? "It is now under Make it you." : "Hidden again. Anything saved stays on this device until you delete it.");
      if (on) { $("you-details").open = false; show(); $("checkin-details").open = true; } else hide();
    }).catch(function () { box.checked = false; $("checkin-enable-note").textContent = unavailable; });
  }

  $("checkin-enable-checkbox").checked = enabled();
  $("checkin-enable-checkbox").addEventListener("change", function () { turn($("checkin-enable-checkbox").checked); });
  $("checkin-date").max = today();
  $("checkin-date").addEventListener("change", function () { picked = true; fill(""); });
  $("checkin-details").addEventListener("toggle", function () {
    if (!$("checkin-details").open || !mod || !A.view) return;
    $("checkin-date").max = today();
    if (!picked && $("checkin-date").value !== today()) { $("checkin-date").value = today(); fill(""); }
  });
  $("checkin-save").addEventListener("click", save);
  $("checkin-same").addEventListener("click", sameTimes);
  $("checkin-mirror").addEventListener("change", function () { change({ action: "set", field: "mirror", on: $("checkin-mirror").checked }); });
  $("checkin-rhythm").addEventListener("change", function () { change({ action: "set", field: "rhythm", on: $("checkin-rhythm").checked }); });
  $("checkin-pause").addEventListener("change", function () { change({ action: "set", field: "paused", on: $("checkin-pause").checked }); });
  $("checkin-export-json").addEventListener("click", function () { download("json"); });
  $("checkin-export-csv").addEventListener("click", function () { download("csv"); });
  $("checkin-import").addEventListener("click", function () { $("checkin-file").click(); });
  $("checkin-file").addEventListener("change", function () {
    var file = $("checkin-file").files[0];
    if (file) bringIn(file);
    $("checkin-file").value = "";
  });
  $("checkin-delete-all").addEventListener("click", function () {
    A.askThen("undersleep-checkin-delete-all", "Delete every check-in on this device? This cannot be undone. Export first if you want a copy.",
      "Delete them all", function () { change({ action: "delete_all" }); });
  });

  A.renderers.push(function () { if (enabled()) show(); });
})();
