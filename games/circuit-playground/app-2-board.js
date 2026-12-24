/* Circuit Playground, part 2: the board itself (clicks, keys and dragging), the part drawer and the selected part's card. Glue only. */
(function () {
  "use strict";

  var A = window.CircuitApp;
  var $ = A.$, el = A.el, send = A.send;
  var drag = null, held = null;

  function card(slot) {
    return A.view.cards.filter(function (c) { return c.slot === slot; })[0] || null;
  }
  function endLabel(id) {
    var found = A.view.ends.filter(function (e) { return e.id === id; })[0];
    return found ? found.label : id;
  }
  function prompt() {
    var text = "";
    if (A.from) text = "Wire from " + endLabel(A.from) + ". Pick the other end (Esc cancels).";
    else if (A.moving !== null && card(A.moving)) text = "Moving " + card(A.moving).label + ". Pick a space (Esc cancels).";
    A.setText($("board-prompt"), text);
  }

  // ---- drawing: the engine's SVG goes in, then the page's own marks (selected, wire start) go on top ----
  function focusKey(node) {
    if (!node || !node.getAttribute) return null;
    if (node.getAttribute("data-t")) return '[data-t="' + node.getAttribute("data-t") + '"]';
    if (node.getAttribute("data-slot") !== null) return '[data-slot="' + node.getAttribute("data-slot") + '"]';
    return null;
  }

  function marks() {
    var holder = $("board-holder");
    holder.querySelectorAll(".selected, .picked").forEach(function (n) { n.classList.remove("selected", "picked"); });
    if (A.selected !== null) {
      var node = holder.querySelector('[data-slot="' + A.selected + '"]');
      if (node) node.classList.add("selected");
    }
    if (A.from) {
      var end = holder.querySelector('[data-t="' + A.from + '"]');
      if (end) end.classList.add("picked");
    }
    holder.classList.toggle("moving", A.moving !== null);
    holder.querySelectorAll(".cp-slot").forEach(function (n) { n.setAttribute("tabindex", A.moving !== null ? "0" : "-1"); });
    prompt();
  }

  function renderBoard() {
    var holder = $("board-holder");
    if (A.from && !A.view.ends.some(function (e) { return e.id === A.from; })) A.from = null;
    if (A.moving !== null && !card(A.moving)) A.moving = null;
    var key = holder.contains(document.activeElement) ? focusKey(document.activeElement) : null;
    holder.innerHTML = A.view.svg;
    marks();
    if (key) {
      var again = holder.querySelector(key);
      if (again) again.focus({ preventScroll: true });
    }
    A.setText($("board-count"), A.view.used + " of " + A.view.slots + " parts, " + A.view.wires + (A.view.wires === 1 ? " wire." : " wires."));
    $("undo-button").disabled = !A.view.can_undo;
    $("clear-button").disabled = !A.view.used;
    $("step-button").disabled = !A.view.has_capacitor;
  }

  // ---- picking things ----
  A.cancel = function () { A.from = null; A.moving = null; if (A.view) marks(); renderCard(); };

  function pickEnd(id) {
    if (A.moving !== null) return;
    if (!A.from) { A.from = id; marks(); A.announce("Wire started at " + endLabel(id) + ". Pick the other end."); return; }
    var from = A.from;
    A.from = null;
    if (from === id) { marks(); A.announce("Wire cancelled."); return; }
    send({ action: "wire", a: from, b: id });
  }

  function pickSpace(slot) {
    if (A.moving !== null) {
      var from = A.moving;
      A.moving = null;
      if (from !== slot) { send({ action: "move", slot: from, to: slot }); focusSpace(slot); return; }
    }
    A.selected = slot;
    marks();
    renderCard();
    if (!card(slot)) A.announce("Space " + (slot + 1) + " chosen. Pick a part from the drawer.");
  }

  function focusSpace(slot) {
    var node = $("board-holder").querySelector('[data-slot="' + slot + '"]');
    if (node) node.focus({ preventScroll: true });
  }

  function activate(node, synthetic) {
    var end = node.closest("[data-t]");
    if (end) { pickEnd(end.getAttribute("data-t")); return; }
    var space = node.closest("[data-slot]");
    if (space) {
      var slot = Number(space.getAttribute("data-slot"));
      var c = card(slot);
      var moving = A.moving !== null;
      pickSpace(slot);
      if (!moving && c && c.kind === "switch") { A.sound(c.closed ? "click_low" : "click_high"); send({ action: "toggle", slot: slot }); }
      else if (!moving && c && c.kind === "button" && synthetic) send({ action: "toggle", slot: slot });
      return;
    }
    var wire = node.closest("[data-w]");
    if (wire) {
      var ends = wire.getAttribute("data-w").split("-");
      send({ action: "unwire", a: ends[0], b: ends[1] });
    }
  }

  function highlight(net) {
    $("board-holder").querySelectorAll("[data-net]").forEach(function (n) { n.classList.toggle("lit", net !== null && n.getAttribute("data-net") === net); });
  }

  function wireBoard() {
    var holder = $("board-holder");
    holder.addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest("[data-t], [data-slot], [data-w]") : null;
      if (node) activate(node, e.detail === 0);
    });
    holder.addEventListener("keydown", function (e) {
      if (e.key !== "Enter" && e.key !== " ") return;
      var node = e.target.closest ? e.target.closest("[data-t], [data-slot]") : null;
      if (!node) return;
      e.preventDefault();
      activate(node, true);
    });
    holder.addEventListener("pointerdown", function (e) {
      var end = e.target.closest ? e.target.closest("[data-t]") : null;
      if (end) { drag = end.getAttribute("data-t"); return; }
      var space = e.target.closest ? e.target.closest("[data-slot]") : null;
      if (!space || A.moving !== null) return;
      var slot = Number(space.getAttribute("data-slot"));
      var c = card(slot);
      if (c && c.kind === "button") {                 // held down for as long as the finger is
        e.preventDefault();
        held = slot;
        A.selected = slot;
        send({ action: "hold", slot: slot, down: true });
      }
    });
    function release() {
      if (held === null) return;
      var slot = held;
      held = null;
      send({ action: "hold", slot: slot, down: false });
    }
    window.addEventListener("pointercancel", function () { drag = null; release(); });
    window.addEventListener("pointerup", function (e) {
      release();
      if (!drag) return;
      var start = drag;
      drag = null;
      var under = document.elementFromPoint(e.clientX, e.clientY);
      var end = under && under.closest ? under.closest("#board-holder [data-t]") : null;
      if (end && end.getAttribute("data-t") !== start) { A.from = null; send({ action: "wire", a: start, b: end.getAttribute("data-t") }); }
    });
    ["mouseover", "focusin"].forEach(function (type) {
      holder.addEventListener(type, function (e) {
        var node = e.target.closest ? e.target.closest("[data-net]") : null;
        highlight(node ? node.getAttribute("data-net") : null);
      });
    });
    holder.addEventListener("mouseleave", function () { highlight(null); });
  }

  // ---- the drawer of parts ----
  function renderDrawer() {
    var list = $("drawer-list");
    var sig = A.view.drawer.map(function (d) { return d.met ? 1 : 0; }).join("");
    if (list.dataset.sig === sig) return;
    var focused = document.activeElement && list.contains(document.activeElement) ? document.activeElement.getAttribute("data-kind") : null;
    list.dataset.sig = sig;
    list.textContent = "";
    A.view.drawer.forEach(function (d) {
      if (!d.placeable) return;
      var li = document.createElement("li");
      var btn = el("button", "drawer-btn" + (d.met ? " met" : ""));
      btn.type = "button";
      btn.setAttribute("data-kind", d.kind);
      btn.setAttribute("data-testid", "circuit-playground-add-" + d.kind);
      btn.innerHTML = d.icon;
      btn.appendChild(el("span", null, d.name));
      li.appendChild(btn);
      list.appendChild(li);
      if (focused === d.kind) btn.focus({ preventScroll: true });
    });
  }

  function placeKind(kind) {
    var request = { action: "place", kind: kind };
    if (A.selected !== null && !card(A.selected)) request.slot = A.selected;
    send(request);
  }

  // ---- the selected part's card: readings, value, controls and its wires (also the list way to wire) ----
  function button(text, act, testid) {
    var b = el("button", null, text);
    b.type = "button";
    b.setAttribute("data-act", act);
    b.setAttribute("data-testid", "circuit-playground-" + (testid || act));
    return b;
  }

  function select(labelText, options, value, act, testid) {
    var label = el("label", "card-field", labelText + " ");
    var sel = document.createElement("select");
    sel.setAttribute("data-act", act);
    sel.setAttribute("data-testid", "circuit-playground-" + testid);
    options.forEach(function (o) {
      var opt = el("option", null, o.text);
      opt.value = o.value;
      sel.appendChild(opt);
    });
    sel.value = value;
    label.appendChild(sel);
    return label;
  }

  function renderCard() {
    if (!A.view) return;
    var body = $("card-body");
    var c = A.selected === null ? null : card(A.selected);
    var key = body.contains(document.activeElement) ? document.activeElement.getAttribute("data-testid") : null;
    body.textContent = "";
    A.setText($("card-heading"), c ? c.label : "No part chosen");
    if (!c) {
      body.appendChild(el("p", "note", A.selected === null ? "Pick a part on the board to see its readings, or add one from the drawer."
        : "Space " + (A.selected + 1) + " is empty. The next part from the drawer goes here."));
      return;
    }
    var dl = el("p", "card-readings");
    dl.textContent = c.kind === "ground" ? "Ground: every Ground pin is the same point, 0 V." :
      c.word + ". " + c.volts + " across, " + c.amps + " through, " + c.power + (c.kind === "battery" ? " supplied." : ".");
    body.appendChild(dl);
    body.appendChild(el("p", "note", c.about));
    if (c.bands) body.appendChild(el("p", "note", "Colour bands: " + c.bands + "."));
    if (c.kind === "capacitor") body.appendChild(el("p", "note", "Stored charge: " + c.charge + ". Press Step to move it on."));
    if (c.kind === "button") body.appendChild(el("p", "note", "Hold it on the board, or use the button below. It lets go when you wire something."));
    var row = el("div", "card-row");
    if (c.values.length) row.appendChild(select("Value", c.values, c.value, "value", "value"));
    if (c.kind === "switch") row.appendChild(button(c.closed ? "Open it" : "Close it", "toggle"));
    if (c.kind === "button") row.appendChild(button(c.closed ? "Let go" : "Hold down", "toggle"));
    if (c.kind === "pot") {
      var dial = [];
      for (var i = 0; i <= 10; i++) dial.push({ value: String(i), text: i + " of 10" });
      row.appendChild(select("Dial", dial, String(c.pos), "pot", "dial"));
    }
    if (c.kind === "capacitor") row.appendChild(button("Empty it", "discharge"));
    body.appendChild(row);
    var ends = el("ul", "card-ends");
    c.ends.forEach(function (end) {
      var li = document.createElement("li");
      li.appendChild(el("strong", null, end.name + ": "));
      li.appendChild(el("span", null, end.volts + ". "));
      end.links.forEach(function (link) {
        var b = button("Remove wire to " + link.label, "unwire", "unwire-" + end.id + "-" + link.id);
        b.setAttribute("data-a", end.id);
        b.setAttribute("data-b", link.id);
        li.appendChild(b);
      });
      var others = A.view.ends.filter(function (o) { return o.id !== end.id && !end.links.some(function (l) { return l.id === o.id; }); });
      if (others.length) {
        var options = [{ value: "", text: "choose an end" }].concat(others.map(function (o) { return { value: o.id, text: o.label }; }));
        var field = select("Wire to", options, "", "connect", "connect-" + end.id);
        field.querySelector("select").setAttribute("data-a", end.id);
        li.appendChild(field);
      }
      ends.appendChild(li);
    });
    body.appendChild(ends);
    var tools = el("div", "card-row");
    tools.appendChild(button("Move", "move"));
    if (c.kind !== "ground") tools.appendChild(button("Turn round", "flip"));
    tools.appendChild(button("Remove", "remove"));
    body.appendChild(tools);
    if (key) {
      var again = body.querySelector('[data-testid="' + key + '"]');
      if (again) again.focus({ preventScroll: true });
    }
  }

  function cardAct(node) {
    var act = node.getAttribute("data-act"), slot = A.selected;
    if (act === "unwire") send({ action: "unwire", a: node.getAttribute("data-a"), b: node.getAttribute("data-b") });
    else if (act === "connect") { if (node.value) send({ action: "wire", a: node.getAttribute("data-a"), b: node.value }); }
    else if (act === "value") send({ action: "value", slot: slot, value: node.value });
    else if (act === "pot") send({ action: "pot", slot: slot, pos: Number(node.value) });
    else if (act === "move") { A.from = null; A.moving = slot; marks(); focusSpace(slot); A.announce("Moving. Pick a space."); }
    else if (act === "remove") { send({ action: "remove", slot: slot }); }
    else if (act) send({ action: act, slot: slot });
  }

  function wireControls() {
    $("drawer-list").addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest("[data-kind]") : null;
      if (node) placeKind(node.getAttribute("data-kind"));
    });
    $("card-body").addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest("button[data-act]") : null;
      if (node) cardAct(node);
    });
    $("card-body").addEventListener("change", function (e) {
      if (e.target.tagName === "SELECT") cardAct(e.target);
    });
    $("undo-button").addEventListener("click", function () { send({ action: "undo" }); });
    $("step-button").addEventListener("click", function () { send({ action: "step" }); });
    $("clear-button").addEventListener("click", function () {
      A.askThen("circuit-playground-clear", "Clear the board? Everything you have found stays, and Undo brings the board back.", "Clear it", function () {
        A.selected = null;
        send({ action: "clear" });
      });
    });
    document.addEventListener("keydown", function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey || !A.view) return;
      var tag = e.target && e.target.tagName;
      if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
      var k = e.key.toLowerCase();
      if (k === "escape") { if (A.from || A.moving !== null) { e.preventDefault(); A.cancel(); } return; }
      if (k === "u") send({ action: "undo" });
      else if (k === "s") send({ action: "step" });
      else if ((k === "delete" || k === "backspace") && A.selected !== null && card(A.selected)) { e.preventDefault(); send({ action: "remove", slot: A.selected }); }
      else if (k === "m" && A.selected !== null && card(A.selected)) { A.from = null; A.moving = A.selected; marks(); A.announce("Moving. Pick a space."); }
      else if (k === "f" && A.selected !== null && card(A.selected)) send({ action: "flip", slot: A.selected });
    });
  }

  // ---- how many spaces across: 3 on a phone, 4 on a tablet or small window, 6 when the board is wide ----
  A.fitColumns = function () {
    var width = $("board-holder").clientWidth || window.innerWidth;
    var cols = width < 430 ? 3 : (width < 700 ? 4 : 6);
    if (A.engine && (!A.view || A.view.cols !== cols)) send({ action: "layout", cols: cols });
  };

  A.wireBoard = function () {
    wireBoard();
    wireControls();
    var pending = null;
    window.addEventListener("resize", function () {
      if (pending) clearTimeout(pending);
      pending = setTimeout(A.fitColumns, 150);
    });
  };
  A.renderers.push(renderBoard, renderDrawer, renderCard);
})();
