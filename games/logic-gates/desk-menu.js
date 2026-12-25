/* Logic Gates, Desktop page only (R4-LGPC-4): the chip menu (right-click, the M key, or the button on a chip's card in Parts)
   with Open inside, Duplicate and Delete, and the window that shows a built chip's own circuit. The engine draws that circuit;
   Delete can be taken back with Undo. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var menu = null, chipId = null, opener = null;

  function $(id) { return document.getElementById(id); }
  function page() { return window.LogicGatesPage; }
  function view() { return page() ? page().view() : null; }
  function select() { return window.LogicGatesSelect; }
  function item(text, run) {
    var b = document.createElement("button");
    b.type = "button";
    b.setAttribute("role", "menuitem");
    b.textContent = text;
    b.addEventListener("click", function () { close(); run(); });
    menu.appendChild(b);
    return b;
  }
  function close() {
    if (!menu) return;
    menu.remove();
    menu = null;
    if (opener && document.contains(opener)) opener.focus();
  }

  function openInside(request) {
    var result = page().send(request);
    if (result && result.inside) {
      $("inside-panel").hidden = false;
      $("inside-close-button").setAttribute("aria-expanded", "true");
    }
  }
  function open(id, x, y) {
    var v = view(), chip = v && v.board.chips.filter(function (c) { return c.id === id; })[0];
    if (!chip) return false;
    close();
    chipId = id;
    opener = document.activeElement;
    if (select().picked().indexOf(id) === -1) select().select([id], true);
    var built = v.palette.some(function (p) { return p.type === chip.type && p.built; });
    menu = document.createElement("div");
    menu.className = "lg-chip-menu";
    menu.id = "lg-chip-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", "Chip " + id + ", " + chip.label);
    var first = item("Open inside", function () { openInside({ action: "inside", id: chipId }); });
    if (!built) {
      first.setAttribute("aria-disabled", "true");
      first.title = "A basic gate has nothing inside.";
    }
    item("Duplicate", function () { select().paste(select().clipOf([chipId])); });
    item("Delete", function () { page().send({ action: "remove", id: chipId }); });
    document.body.appendChild(menu);
    menu.style.left = Math.max(4, Math.min(x, window.innerWidth - menu.offsetWidth - 4)) + "px";
    menu.style.top = Math.max(4, Math.min(y, window.innerHeight - menu.offsetHeight - 4)) + "px";
    first.focus();
    return true;
  }

  function draw(inside) {
    var panel = $("inside-panel");
    if (!inside) { panel.hidden = true; return; }
    $("inside-heading").textContent = "Inside " + inside.label + (inside.id === null ? "" : " #" + inside.id);
    var values = inside.inputs.map(function (i) { return i.pin + " = " + i.value; }).join(", ");
    $("inside-note").textContent = inside.label + (inside.id === null ? "" : " #" + inside.id) + ". A fresh copy of this circuit with " + (inside.id === null ? "every input at 0" : "the inputs the chip has now (" + values + ")") + ". Solid wires carry 1, dashed wires carry 0.";
    var holder = $("inside-board");
    // the engine's own markup, made inert: no ids shared with the main board and no pins to pick
    holder.innerHTML = inside.svg.replace(/ (id|aria-labelledby|data-pin|data-flip|data-chip)="[^"]*"/g, "");
    holder.querySelector("svg").setAttribute("aria-label", "The circuit inside " + inside.label + ", described below");
    var list = $("inside-words");
    list.textContent = "";
    inside.text.forEach(function (line) {
      var li = document.createElement("li");
      li.textContent = line;
      list.appendChild(li);
    });
  }

  // a button on every chip card in Parts, so the menu does not need the right mouse button
  function cardButtons(v) {
    Array.prototype.forEach.call($("chip-cards").children, function (card, i) {
      var chip = v.board.chips[i], head = card.querySelector("header");
      if (!chip || !head) return;
      var b = document.createElement("button");
      b.type = "button";
      b.id = "chip-menu-" + chip.id;
      b.textContent = "\u22ef";
      b.setAttribute("aria-label", "Open inside, duplicate or delete chip " + chip.id + ", " + chip.label);
      b.setAttribute("aria-haspopup", "menu");
      b.addEventListener("click", function (e) {
        e.stopPropagation();
        var r = b.getBoundingClientRect();
        b.focus();
        open(chip.id, r.left, r.bottom + 2);
      });
      head.appendChild(b);
    });
  }

  function onView(e) {
    var v = e.detail.view;
    close();
    cardButtons(v);
    if (!$("inside-panel").hidden || v.inside) draw(v.inside);
  }

  $("board-scroll").addEventListener("contextmenu", function (e) {
    var chip = e.target.closest && e.target.closest("[data-chip]");
    if (!chip) return;
    e.preventDefault();
    open(+chip.getAttribute("data-chip"), e.clientX, e.clientY);
  });
  document.addEventListener("pointerdown", function (e) { if (menu && !menu.contains(e.target)) close(); }, true);
  document.addEventListener("keydown", function (e) {
    if (!menu || (e.key !== "ArrowDown" && e.key !== "ArrowUp")) return;
    e.preventDefault();
    e.stopPropagation();
    var items = Array.prototype.slice.call(menu.children), at = items.indexOf(document.activeElement);
    items[(at + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
  }, true);
  window.addEventListener("blur", close);
  document.addEventListener("lg:view", onView);
  $("inside-close-button").addEventListener("click", function () {
    $("inside-panel").hidden = true;
    $("inside-close-button").setAttribute("aria-expanded", "false");
    if (view() && view().inside) page().send({ action: "inside" });
  });

  window.LogicGatesKeys.add("close-menu", "Close the chip menu", ["escape"], function () {
    if (!menu) return false;
    close();
  }, true);
  window.LogicGatesKeys.add("chip-menu", "Menu for the picked chip", ["m"], function () {
    var id = select().picked()[0], g = id !== undefined && document.querySelector("#lg-board [data-chip='" + id + "']");
    if (!g || window.LogicGatesKeys.dialogOpen()) return false;
    var r = g.getBoundingClientRect();
    return open(id, r.left + 10, r.top + 20);
  });
})();
