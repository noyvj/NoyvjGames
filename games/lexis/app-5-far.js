/* Lexis, the farther worlds: planet 4 (the tally moon) and planet 5 (the turning world). Draws what the engine returns. */
(function () {
  "use strict";

  var A = window.LexisApp;
  var $ = A.$, attachLongPress = A.attachLongPress, fillOnce = A.fillOnce, noteScenes = A.noteScenes,
      ordinalIn = A.ordinalIn, partSvg = A.partSvg, setEnabled = A.setEnabled, setText = A.setText,
      stockDiff = A.stockDiff, syncNotebookValues = A.syncNotebookValues, guard = A.guard;
  var FAR = ["tally", "turning"];
  var MAX_NUMBER_SIGNS = 2, MAX_SHAPES = 2;
  var numberOut = "";                       // planet 4: the number signs being built
  var turnOut = { sign: "", number: "" };   // planet 5: two shapes, then the number

  // ---- drawing ---------------------------------------------------------------------------------
  // Names are positions ("number sign 2", "shape 1"), never the engine's letters.
  function codeName(code) {
    var shape = ordinalIn(A.view.shapes, code), n = ordinalIn(A.view.digits, code);
    return shape ? "shape " + shape : n ? "number sign " + n : "a sign";
  }
  function codesNode(codes, className) {
    var span = document.createElement("span");
    span.className = "glyph " + className;
    span.dataset.sign = codes;
    span.setAttribute("role", "img");
    span.setAttribute("aria-label", codes.split("").map(codeName).join(" then "));
    codes.split("").forEach(function (code) { span.appendChild(partSvg(code)); });
    return span;
  }
  function messageNode(message) {
    var wrap = document.createElement("span");
    wrap.className = "message";
    var tokens = message.split(" ");
    if (tokens.length > 1) {
      wrap.appendChild(codesNode(tokens[0], "shapes"));
      wrap.appendChild(codesNode(tokens[1], "number"));
    } else {
      wrap.appendChild(codesNode(tokens[0], A.view.planet === "tally" ? "number" : "shapes"));
    }
    return wrap;
  }
  function tilesText(n) { return n === 0 ? "no tiles lit" : n === 1 ? "1 tile lit" : n + " tiles lit"; }

  function sceneList(id, message, what) {
    var list = $(id);
    list.textContent = "";
    A.view.scenes.forEach(function (scene, index) {
      var li = document.createElement("li");
      li.className = "scene";
      var head = document.createElement("div");
      var label = document.createElement("strong");
      label.textContent = "Transmission " + (index + 1) + " ";
      head.appendChild(label);
      var node = messageNode(message(scene));
      head.appendChild(node);
      attachLongPress(node, message(scene));
      var line = document.createElement("div");
      line.className = "what";
      line.textContent = what(scene);
      li.appendChild(head);
      li.appendChild(line);
      list.appendChild(li);
    });
    noteScenes(A.view.planet, list);
  }
  function sceneStatus(prefix, more) {
    setEnabled(prefix + "next-scene-button", A.view.scenes.length < A.view.scenes_total);
    var status = A.view.scenes.length + " of " + A.view.scenes_total + " received.";
    if (A.view.settled) status += more;
    setText($(prefix + "scene-status"), status);
  }

  // One notebook row per entry the player has been shown: {key, node, name, hint}.
  function notebook(listId, rows, planet, emptyText) {
    var list = $(listId);
    fillOnce(list, rows.map(function (r) { return r.key; }).join(",") || "-", function () {
      rows.forEach(function (row) {
        var li = document.createElement("li");
        var box = document.createElement("input");
        box.type = "checkbox";
        box.dataset.token = row.key;
        box.setAttribute("aria-label", "Include " + row.name + " in the check");
        var input = document.createElement("input");
        input.type = "text";
        input.dataset.token = row.key;
        input.placeholder = row.hint;
        input.setAttribute("aria-label", "Your guess for " + row.name);
        input.addEventListener("change", function () { A.send({ action: "write", planet: planet, form: row.key, gloss: input.value }); });
        li.appendChild(box);
        li.appendChild(row.node());
        li.appendChild(input);
        list.appendChild(li);
      });
      if (!rows.length) {
        var empty = document.createElement("li");
        empty.className = "note";
        empty.textContent = emptyText;
        list.appendChild(empty);
      }
    });
    syncNotebookValues(list);
  }

  function signButton(code) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.appendChild(partSvg(code));
    btn.setAttribute("aria-label", "Add " + codeName(code));
    btn.addEventListener("click", function () { addFar(code); });
    return btn;
  }
  function buttonRow(id, codes) {
    fillOnce($(id), codes.join(",") || "-", function (holder) {
      codes.forEach(function (code) { holder.appendChild(signButton(code)); });
      if (!codes.length) holder.textContent = "None yet.";
    });
  }
  function outgoing(prefix, message) {
    var out = $(prefix + "outgoing");
    out.textContent = "";
    if (message) out.appendChild(messageNode(message)); else out.textContent = "Nothing yet.";
    ["send-button", "back-button", "clear-button"].forEach(function (id) { setEnabled(prefix + id, Boolean(message)); });
  }
  function turningMessage() { return (turnOut.sign + " " + turnOut.number).trim(); }

  // ---- planet 4 ---------------------------------------------------------------------------------
  function renderTally() {
    var wall = $("t-wall");
    wall.textContent = "";
    for (var i = 0; i < A.view.wall_max; i++) {
      var tile = document.createElement("span");
      tile.className = "tile" + (i < A.view.wall ? " lit" : "");
      wall.appendChild(tile);
    }
    wall.setAttribute("aria-label", tilesText(A.view.wall));
    setText($("t-wall-text"), A.view.wall_text);
    sceneList("t-scene-list", function (s) { return s.token; }, function (s) { return "The wall: " + tilesText(s.after) + "."; });
    sceneStatus("t-", " You have seen enough to work out every number. Try one you were never shown.");
    notebook("t-notebook-list", A.view.digits.map(function (code, index) {
      return { key: code, name: "number sign " + (index + 1), hint: "which number is this?", node: function () { return codesNode(code, "number"); } };
    }), "tally", "Receive a transmission and its signs will appear here.");
    outgoing("t-", numberOut);
    buttonRow("t-sign-buttons", A.view.digits);
  }

  // ---- planet 5 ---------------------------------------------------------------------------------
  function renderTurning() {
    var store = $("u-store");
    store.textContent = "";
    A.view.store.forEach(function (item) {
      var chip = document.createElement("span");
      chip.className = "stock-chip";
      var name = document.createElement("span");
      name.textContent = item.label;
      var count = document.createElement("span");
      count.className = "stock-count";
      count.textContent = "× " + item.count;
      chip.appendChild(name);
      chip.appendChild(count);
      store.appendChild(chip);
    });
    if (!A.view.store.length) store.textContent = "Empty.";
    setText($("u-store-text"), A.view.store_text);
    sceneList("u-scene-list", function (s) { return s.message; }, function (s) { return "The store: " + stockDiff(s.before, s.after); });
    sceneStatus("u-", " You have seen enough to work out every shape. Try a sign you were never shown.");
    notebook("u-notebook-list", A.view.places.map(function (p) {
      var where = p.place === "front" ? "in front" : "behind";
      return {
        key: p.key, name: codeName(p.shape) + " " + where, hint: "what does it mean " + where + "?",
        node: function () {
          var wrap = document.createElement("span");
          wrap.className = "placed";
          wrap.appendChild(codesNode(p.shape, "shapes"));
          wrap.appendChild(document.createTextNode(" " + where));
          return wrap;
        }
      };
    }), "turning", "Receive a transmission and its shapes will appear here.");
    outgoing("u-", turningMessage());
    buttonRow("u-shape-buttons", A.view.shapes);
    buttonRow("u-sign-buttons", A.view.digits);
  }

  function renderFar() { if (A.currentPlanet === "tally") renderTally(); else renderTurning(); }

  // ---- building and sending ------------------------------------------------------------------------
  function addFar(code) {
    if (A.currentPlanet === "tally") {
      if (numberOut.length < MAX_NUMBER_SIGNS) numberOut += code;
    } else if (ordinalIn(A.view.shapes, code)) {
      if (turnOut.sign.length < MAX_SHAPES) turnOut.sign += code;
    } else if (turnOut.number.length < MAX_NUMBER_SIGNS) {
      turnOut.number += code;
    }
    renderFar();
  }
  // A transmission long-pressed on a phone is copied into the transmit line.
  function copyFar(message) {
    var tokens = message.split(" ");
    if (A.currentPlanet === "tally") numberOut = tokens[0];
    else turnOut = { sign: tokens[0], number: tokens[1] || "" };
    renderFar();
  }
  var builders = {
    tally: { keys: {},
             back: function () { numberOut = numberOut.slice(0, -1); renderFar(); },
             clear: function () { numberOut = ""; renderFar(); } },
    turning: { keys: {},
               back: function () {
                 if (turnOut.number) turnOut.number = turnOut.number.slice(0, -1); else turnOut.sign = turnOut.sign.slice(0, -1);
                 renderFar();
               },
               clear: function () { turnOut = { sign: "", number: "" }; renderFar(); } }
  };

  function wireFar(wireCheck) {
    FAR.forEach(function (planet) {
      var prefix = planet === "tally" ? "t-" : "u-";
      $("tab-" + planet).addEventListener("click", function () { A.currentPlanet = planet; A.send({ action: "open" }); });
      guard(prefix + "next-scene-button", function () { A.send({ action: "next_scene" }); });
      guard(prefix + "back-button", builders[planet].back);
      guard(prefix + "clear-button", builders[planet].clear);
      guard(prefix + "send-button", function () {
        var message = planet === "tally" ? numberOut : turningMessage();
        if (!message) return;
        var result = A.send({ action: "speak", message: message });
        if (result && result.reaction) $(prefix + "reaction").textContent = result.reaction.text;
        builders[planet].clear();
      });
      wireCheck(prefix + "check-button", prefix + "notebook-list", prefix + "check-result");
    });
  }

  // what the other parts use (see the File map in CLAUDE.md)
  A.addFar = addFar; A.copyFar = copyFar; A.farBuilders = builders; A.farSignButton = signButton;
  A.renderFar = renderFar; A.wireFar = wireFar;
})();
