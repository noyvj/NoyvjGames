/* Robot Line: draws the belt, its stations and the jobs still to place. Glue only: every judgement is the engine's answer (rules.py, balance.py). */
(function () {
  "use strict";
  var picked = null, levelKey = "";

  function jobWords(j) { return j.name + " · " + j.skill + " " + j.work + (j.needs.length ? " · after: " + j.needs.join(", ") : ""); }

  function beltPicture(api, b) {
    var n = window.NoyvjBench.node, W = 320;
    var root = n("svg", { viewBox: "0 0 " + W + " 74", "class": "bench-svg belt-picture", role: "img" });
    root.setAttribute("aria-label", "A belt with " + b.stations.length + " of " + b.belt + " places filled, " + b.made + " of " + b.jobs + " jobs placed.");
    n("rect", { x: 6, y: 52, width: W - 12, height: 10, rx: 5, "class": "band" }, root);
    for (var r = 0; r < 12; r++) n("circle", { cx: 16 + r * 26, cy: 67, r: 4, "class": "roller" }, root);
    var slot = (W - 12) / b.belt;
    for (var i = 0; i < b.belt; i++) {
      var x = 6 + i * slot + 2, s = b.stations[i];
      n("rect", { x: x, y: 8, width: slot - 4, height: 40, rx: 4, "class": s ? (s.over ? "machine over" : "machine") : "empty" }, root);
      if (s) n("text", { x: x + (slot - 4) / 2, y: 33, "text-anchor": "middle" }, root).textContent = i + 1;
    }
    var part = n("g", { "class": "product", transform: "translate(" + (8 + (W - 44) * b.made / b.jobs) + " 40)" }, root);
    n("rect", { x: 0, y: 0, width: 24, height: 12, rx: 3 }, part);
    n("circle", { cx: 6, cy: 6, r: 2.5, "class": "eye" }, part);
    if (b.done) n("circle", { cx: 18, cy: 6, r: 2.5, "class": "eye" }, part);
    return root;
  }

  function draw(holder, view, api) {
    var b = view.board, marks = b.marks || {}, wanted = marks.jobs || [];
    if (levelKey !== view.level.id) { levelKey = view.level.id; picked = null; }
    if (picked && !b.tray.some(function (j) { return j.id === picked; })) picked = null;
    holder.appendChild(beltPicture(api, b));
    holder.appendChild(api.el("p", "note strong", "Cost " + b.cost + ". " + b.stations.length + " of " + b.belt + " stations on the belt."));

    var tray = api.el("div", "tray jobs");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Jobs to place");
    b.tray.forEach(function (j) {
      var button = api.el("button", wanted.indexOf(j.id) !== -1 ? "suggested" : "", jobWords(j));
      button.type = "button";
      button.dataset.key = "job-" + j.id;
      button.dataset.job = j.id;
      button.setAttribute("aria-pressed", String(picked === j.id));
      button.addEventListener("click", function () { picked = picked === j.id ? null : j.id; api.redraw(); });
      tray.appendChild(button);
    });
    if (!b.tray.length) tray.appendChild(api.el("p", "note", "Every job is on the belt."));
    holder.appendChild(tray);

    var list = api.el("ol", "stations");
    b.stations.forEach(function (s, i) {
      var li = api.el("li", "station" + (s.over ? " over" : "") + (marks.at === i ? " suggested-card" : ""));
      li.appendChild(api.el("strong", null, (i + 1) + ". " + s.name + " · costs " + s.cost));
      li.appendChild(api.el("div", "note", s.skills.join(", ") + " · work " + s.load + " of " + s.capacity + (s.over ? " — too much!" : "")));
      var jobs = api.el("div", "chips");
      s.jobs.forEach(function (j) {
        var chip = api.el("button", j.early ? "early" : "", j.name + " " + j.work + (j.early ? " — too early!" : "") + " ×");
        chip.type = "button";
        chip.dataset.key = "on-" + j.id;
        chip.setAttribute("aria-label", "Take back " + j.name + (j.early ? ", placed before a job it needs" : ""));
        chip.addEventListener("click", function () { api.move({ do: "unassign", job: j.id }); });
        jobs.appendChild(chip);
      });
      li.appendChild(jobs);
      var row = api.el("div", "chips");
      function button(key, words, label, enabled, run) {
        var x = api.el("button", null, words);
        x.type = "button";
        x.dataset.key = key + "-" + i;
        x.setAttribute("aria-label", label);
        x.disabled = !enabled;
        x.addEventListener("click", run);
        row.appendChild(x);
      }
      button("put", "Put here", "Put the picked job on station " + (i + 1), picked !== null && s.takes.indexOf(picked) !== -1, function () {
        var job = picked;
        picked = null;
        api.move({ do: "assign", job: job, at: i });
      });
      button("earlier", "◂", "Move station " + (i + 1) + " earlier", i > 0, function () { api.move({ do: "shift", at: i, by: -1 }); });
      button("later", "▸", "Move station " + (i + 1) + " later", i < b.stations.length - 1, function () { api.move({ do: "shift", at: i, by: 1 }); });
      button("off", "Remove", "Remove station " + (i + 1), true, function () { api.move({ do: "remove", at: i }); });
      li.appendChild(row);
      list.appendChild(li);
    });
    holder.appendChild(list);

    var add = api.el("div", "tray kinds");
    add.setAttribute("role", "group");
    add.setAttribute("aria-label", "Stations to add");
    b.kinds.forEach(function (k) {
      var button = api.el("button", marks.kind === k.id && marks.at === b.stations.length ? "suggested" : "");
      button.type = "button";
      button.dataset.key = "add-" + k.id;
      button.disabled = b.stations.length >= b.belt;
      button.appendChild(api.el("span", null, "+ " + k.name));
      button.appendChild(api.el("span", "note", "costs " + k.cost + " · holds " + k.capacity + " · " + k.skills.join(", ")));
      button.addEventListener("click", function () { api.move({ do: "add", kind: k.id }); });
      add.appendChild(button);
    });
    holder.appendChild(add);
  }

  window.NoyvjBench.start({
    slug: "bench-line",
    modules: ["balance.py", "levels.py", "rules.py"],
    words: { done: "The belt runs.", locked: "Not yet made" },
    draw: draw,
    tutorial: [
      { title: "The line", text: "Set up stations on the belt, give them the jobs, spend as little as you can. Skip any time." },
      { selector: "#board", title: "Stations", text: "Add a station from the buttons at the bottom of the bench. Each holds only so much work." },
      { selector: "#board", title: "Jobs", text: "Tap a job to pick it up, then Put here on a station. A job cannot come before what it needs." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge names a problem, then a station of a cheapest belt. Only when you ask." },
      { title: "Begin", text: "Start with the thumb. Your work is saved as you go." }
    ]
  });
})();
