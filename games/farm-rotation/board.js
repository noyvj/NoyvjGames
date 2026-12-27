/* Bed Turns: draws the beds, the seasons and the crop tray. Glue only: every judgement is the engine's answer (rules.py, crops.py). */
(function () {
  "use strict";
  var tool = 0;                                     // index into the level's crops
  var MARKS = { bean: "❀", pea: "❀", carrot: "▾", onion: "●", cabbage: "✿", potato: "⬢", squash: "◍", clover: "☘" };

  function signed(n) { return (n > 0 ? "+" : "") + n; }

  function setTool(api, i) {
    tool = i;
    api.redraw();
    api.announce("Crop: " + api.view().board.crops[i].name);
  }

  function strip(api, holder, cls, cols, make) {
    var row = api.el("div", "bed-strip " + cls);
    row.style.setProperty("--cols", cols);
    for (var i = 0; i < cols; i++) row.appendChild(make(i));
    holder.appendChild(row);
  }

  function draw(holder, view, api) {
    var board = view.board;
    holder.classList.add("beside");              // wide Desktop windows put the pieces beside the board
    if (tool >= board.crops.length) tool = 0;
    var suggested = (board.marks && board.marks.cells) || [];
    var tools = api.el("div", "tools tray");
    tools.setAttribute("role", "group");
    tools.setAttribute("aria-label", "Crop to sow");
    board.crops.forEach(function (crop, i) {
      var b = api.el("button", "crop crop-" + crop.id);
      b.type = "button";
      b.id = "tool-" + crop.id;
      b.dataset.key = b.id;
      b.appendChild(api.el("span", "crop-name", MARKS[crop.id] + " " + crop.name + " (" + (i + 1) + ")"));
      b.appendChild(api.el("span", "crop-facts", "soil " + signed(crop.change) + (crop.need ? " · order " + crop.have + "/" + crop.need : " · " + crop.family)));
      b.setAttribute("aria-pressed", String(tool === i));
      b.addEventListener("click", function () { setTool(api, i); });
      tools.appendChild(b);
    });
    holder.appendChild(tools);
    strip(api, holder, "heads", board.cols, function (i) {
      var bed = board.beds[i];
      var box = api.el("div", "bed-head");
      box.appendChild(api.el("strong", null, "Bed " + (i + 1)));
      box.appendChild(api.el("span", null, "soil " + bed.start));
      if (bed.last) box.appendChild(api.el("span", null, "last " + bed.last));
      return box;
    });
    var box = api.grid(holder, board.seasons, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var crop = board.crops.filter(function (x) { return x.id === cell.crop; })[0];
      var words = crop ? crop.name + (cell.soil === null ? "" : ", soil after " + cell.soil) : "empty";
      if (cell.fault) words += ", " + cell.fault;
      return { cls: "plot" + (crop ? " sown crop-" + crop.id : "") + (cell.fixed ? " fixed" : "") + (cell.fault ? " fault" : "") + (mark ? " mark" : ""),
        label: "Season " + (r + 1) + ", bed " + (c + 1) + ", " + words + (cell.fixed ? ", already sown" : "") + (mark ? ", suggested" : "") };
    }, function (r, c) {
      api.move({ do: "plant", season: r, bed: c, crop: board.crops[tool].id });
    }, "Beds by season");
    box.classList.add("plots");
    Array.prototype.forEach.call(box.children, function (b) {
      var cell = board.cells[+b.dataset.r][+b.dataset.c];
      b.appendChild(api.el("span", "season-tag", "S" + (+b.dataset.r + 1)));
      if (cell.crop) {
        var crop = board.crops.filter(function (x) { return x.id === cell.crop; })[0];
        b.appendChild(api.el("span", "plot-mark", MARKS[crop.id]));
        b.appendChild(api.el("span", "plot-name", crop.name));
        b.appendChild(api.el("span", "plot-soil", cell.fault ? "✗ " + cell.fault : cell.soil === null ? "" : "soil " + cell.soil));
      }
      if (cell.fixed) b.appendChild(api.el("span", "pin", "■"));
    });
    strip(api, holder, "ends", board.cols, function (i) {
      var bed = board.beds[i];
      var ok = bed.end !== null && bed.end >= bed.target;
      return api.el("div", "bed-end" + (ok ? " ok" : ""), (bed.end === null ? "needs " + bed.target : "ends " + bed.end + "/" + bed.target) + (ok ? " ✓" : ""));
    });
    board.bans.forEach(function (text) { holder.appendChild(api.el("p", "note ban", text)); });
  }

  window.NoyvjFarm.start({
    slug: "farm-rotation",
    modules: ["crops.py", "levels.py", "rules.py"],
    words: { done: "Packed.", locked: "Not yet packed" },
    draw: draw,
    key: function (event, api) {
      var i = "12345".indexOf(event.key);
      if (i >= 0 && api.view() && i < api.view().board.crops.length) { setTool(api, i); return true; }
      return false;
    },
    tutorial: [
      { title: "Plan the year", text: "Give every bed a crop for every season, fill the order and keep the soil. Skip any time." },
      { selector: "#board", title: "Crops and soil", text: "Pick a crop, then tap a season square. Each crop takes from the soil or gives back." },
      { selector: "#board", title: "Turns", text: "No bed grows the same family two seasons running. Beans and clover put soil back." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a square, then names the crop. Only when you ask." },
      { title: "Begin", text: "Start with the kitchen plot. Your work is saved as you go." }
    ]
  });
})();
