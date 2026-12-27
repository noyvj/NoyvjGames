/* Seed Trays: draws the beds, the seed packets and the clues. Glue only: every judgement is the engine's answer (rules.py, trays.py). */
(function () {
  "use strict";
  var chosen = -1, shown = "";
  var LIGHT = { sunny: "☀", shady: "☾" }, SOIL = { sandy: "∴", loam: "▒", clay: "▮" }, SEASON = { spring: "❀", summer: "✹", autumn: "❦" };

  function line(api, parent, mark, word, bad) {
    parent.appendChild(api.el("span", "need" + (bad ? " bad" : ""), mark + " " + word + (bad ? " ✗" : "")));
  }
  function needs(api, parent, wants) {
    ["light", "soil", "season"].forEach(function (key) {
      if (wants[key]) line(api, parent, { light: LIGHT, soil: SOIL, season: SEASON }[key][wants[key]], wants[key], false);
    });
  }

  function pick(api, i) {
    chosen = chosen === i ? -1 : i;
    api.redraw();
    api.announce(chosen < 0 ? "Packet put down" : "Packet " + api.view().board.seeds[chosen].name);
  }

  function draw(holder, view, api) {
    var board = view.board;
    holder.classList.add("beside");              // wide Desktop windows put the pieces beside the board
    if (shown !== view.level.id) { shown = view.level.id; chosen = -1; }
    if (chosen >= board.seeds.length) chosen = -1;
    var suggested = (board.marks && board.marks.beds) || [];
    var tray = api.el("div", "tray packets");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Seed packets");
    board.seeds.forEach(function (seed, i) {
      var b = api.el("button", "packet" + (seed.bed !== null ? " used" : ""));
      b.type = "button";
      b.id = "packet-" + i;
      b.dataset.key = b.id;
      b.appendChild(api.el("strong", null, (i + 1) + " " + seed.name + (seed.bed !== null ? " ✓" : "")));
      needs(api, b, seed.wants);
      b.setAttribute("aria-pressed", String(chosen === i));
      b.addEventListener("click", function () { pick(api, i); });
      tray.appendChild(b);
    });
    holder.appendChild(tray);
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var bed = board.beds[r * board.cols + c];
      var mark = suggested.indexOf(r * board.cols + c) >= 0;
      return { cls: "bedcell " + bed.light + " soil-" + bed.soil + (bed.seed >= 0 ? " sown" : "") + (bed.unhappy.length ? " unhappy" : "") + (mark ? " mark" : ""),
        label: "Bed at row " + (r + 1) + ", column " + (c + 1) + ", " + bed.light + ", " + bed.soil + " soil, " + bed.season
          + (bed.seed >= 0 ? ", sown with " + bed.name + (bed.unhappy.length ? ", which wants another " + bed.unhappy.join(" and ") : "") : ", empty") + (mark ? ", suggested" : "") };
    }, function (r, c) {
      var at = r * board.cols + c, bed = board.beds[at];
      if (chosen >= 0) {
        var seed = chosen;
        chosen = -1;
        api.move({ do: "sow", seed: seed, bed: at });
      } else if (bed.seed >= 0) api.move({ do: "lift", bed: at });
      else api.toast("Choose a packet first, then tap a bed.");
    }, "The beds");
    box.classList.add("beds");
    Array.prototype.forEach.call(box.children, function (b) {
      var bed = board.beds[+b.dataset.r * board.cols + +b.dataset.c];
      line(api, b, LIGHT[bed.light], bed.light, bed.unhappy.indexOf("light") >= 0);
      line(api, b, SOIL[bed.soil], bed.soil, bed.unhappy.indexOf("soil") >= 0);
      line(api, b, SEASON[bed.season], bed.season, bed.unhappy.indexOf("season") >= 0);
      b.appendChild(api.el("span", "sown-name", bed.seed >= 0 ? "❧ " + bed.name : "empty"));
    });
    if (board.clues.length) {
      holder.appendChild(api.el("h3", null, "Clues"));
      var list = api.el("ul", "clues");
      board.clues.forEach(function (clue) {
        var li = api.el("li", "clue " + clue.state.replace(" ", "-"));
        li.appendChild(api.el("span", "clue-mark", clue.state === "met" ? "✓" : clue.state === "not met" ? "✗" : "·"));
        li.appendChild(api.el("span", null, " " + clue.text));
        li.appendChild(api.el("span", "sr-only", " (" + clue.state + ")"));
        list.appendChild(li);
      });
      holder.appendChild(list);
    }
  }

  window.NoyvjFarm.start({
    slug: "farm-seeds",
    modules: ["trays.py", "levels.py", "rules.py"],
    words: { done: "Up come the shoots.", locked: "Not yet sown" },
    draw: draw,
    key: function (event, api) {
      var i = "12345678".indexOf(event.key);
      if (i >= 0 && api.view() && i < api.view().board.seeds.length) { pick(api, i); return true; }
      return false;
    },
    tutorial: [
      { title: "Sow the tray", text: "Put every packet in the bed that suits it. Skip any time." },
      { selector: "#board", title: "Packets and beds", text: "Tap a packet, then tap a bed. Each packet lists what it needs." },
      { selector: "#board", title: "Clues", text: "The clues under the beds say who sits near whom. A tick shows one that is met." },
      { selector: "#undo-button", title: "Free to change", text: "Tap a sown bed to take the packet back. Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge names a packet, then shows its bed. Only when you ask." },
      { title: "Begin", text: "Start with the window box. Your work is saved as you go." }
    ]
  });
})();
