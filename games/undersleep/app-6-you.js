/* Undersleep, part 6: Make it you. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;

  function touch(field, value) {
    var r = A.send({ action: "touch", field: field, value: value });
    if (r && !r.ok) A.showToast(r.message);
  }

  function options(select, list, current) {
    if (A.changed(select, JSON.stringify(list))) {
      list.forEach(function (o) {
        var opt = el("option", null, String(o.label));
        opt.value = String(o.value);
        select.appendChild(opt);
      });
    }
    select.value = String(current);
  }

  function renderYou() {
    var you = A.view.you;
    A.svg($("you-portrait"), you.portrait);
    var name = $("you-name");
    if (document.activeElement !== name) name.value = you.name;
    name.placeholder = you.shown_name;
    var looks = $("you-looks");
    if (A.changed(looks, JSON.stringify(you.looks))) {
      you.looks.forEach(function (look) {
        var label = el("label", "field", look.label + " ");
        var select = el("select");
        select.setAttribute("data-key", "lk-" + look.field);
        look.options.forEach(function (text, i) {
          var opt = el("option", null, text);
          opt.value = String(i);
          select.appendChild(opt);
        });
        select.value = String(look.value);
        select.addEventListener("change", function () { touch(look.field, Number(select.value)); });
        label.appendChild(select);
        looks.appendChild(label);
      });
      A.restoreFocus(looks);
    }
    options($("you-pet"), you.pets, you.pet);
    options($("you-meal"), you.meals, you.meal);
    options($("you-comfort"), you.comforts, you.comfort);
    options($("you-wake"), you.wakes, you.wake);
    var presets = $("you-presets");
    if (A.changed(presets, JSON.stringify(you.presets))) {
      you.presets.forEach(function (p) {
        var b = A.button("", (p.on ? "\u2713 " : "") + p.label, "yp-" + p.id, function () { A.send({ action: "preset", id: p.id }); });
        b.setAttribute("aria-pressed", String(p.on));
        b.title = p.blurb;
        presets.appendChild(b);
      });
      A.restoreFocus(presets);
    }
    var box = $("keepsake-text");
    box.hidden = !you.keepsake;
    if (you.keepsake) box.value = you.keepsake;
  }

  A.wireYou = function () {
    $("you-name-button").addEventListener("click", function () { touch("name", $("you-name").value); });
    $("you-name").addEventListener("keydown", function (e) { if (e.key === "Enter") touch("name", $("you-name").value); });
    ["pet", "meal", "comfort"].forEach(function (field) {
      $("you-" + field).addEventListener("change", function () { touch(field, $("you-" + field).value); });
    });
    $("you-wake").addEventListener("change", function () {
      var v = $("you-wake").value;
      touch("wake", v === "" ? "" : Number(v));
    });
    $("keepsake-button").addEventListener("click", function () {
      if (!A.send({ action: "keepsake" })) return;
      var box = $("keepsake-text");
      var done = function () { A.showToast("Keepsake copied."); };
      var manual = function () { box.focus(); box.select(); A.showToast("Keepsake made: select and copy the card below."); };
      try { navigator.clipboard.writeText(box.value).then(done, manual); } catch (e) { manual(); }
    });
  };
  A.renderers.push(renderYou);
})();
