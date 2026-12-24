/* Circuit Playground, part 4: the job picker, the job card with its checklist and hint ladder, and the Workshop Wall. Glue only. */
(function () {
  "use strict";

  var A = window.CircuitApp;
  var $ = A.$, el = A.el, send = A.send, setText = A.setText;

  function renderJobList() {
    var body = $("jobs-body");
    var sig = JSON.stringify(A.view.job_sets);
    if (body.dataset.sig === sig) return;
    body.dataset.sig = sig;
    body.textContent = "";
    A.view.job_sets.forEach(function (set) {
      body.appendChild(el("h3", null, set.name + " (" + set.done + "/" + set.jobs.length + ")"));
      var ul = el("ul", "job-grid");
      set.jobs.forEach(function (j) {
        var li = document.createElement("li");
        var btn = el("button", "job-btn" + (j.done ? " done" : "") + (j.current ? " current" : ""));
        btn.type = "button";
        btn.setAttribute("data-job", j.id);
        btn.setAttribute("data-testid", "circuit-playground-job-" + j.id);
        btn.appendChild(el("span", "jname", j.name));
        btn.appendChild(el("span", "jmeta", j.done ? "Done" : (j.current ? "On the bench" : "Open")));
        li.appendChild(btn);
        ul.appendChild(li);
      });
      body.appendChild(ul);
    });
  }

  function renderJob() {
    var job = A.view.job;
    $("job-card").hidden = !job;
    if (!job) return;
    setText($("job-heading"), job.set + " job: " + job.name);
    setText($("job-brief"), job.brief);
    var list = $("job-checks");
    var sig = job.id + job.checks.map(function (c) { return c.met ? 1 : 0; }).join("");
    if (list.dataset.sig !== sig) {
      list.dataset.sig = sig;
      list.textContent = "";
      job.checks.forEach(function (c) {
        var li = el("li", c.met ? "met" : "");
        li.appendChild(el("span", "tick", c.met ? "\u2713" : "\u25cb"));
        li.appendChild(el("span", "sr-only", c.met ? "Met: " : "Not yet: "));
        li.appendChild(el("span", null, c.words));
        list.appendChild(li);
      });
    }
    $("job-done").hidden = !job.done;
    setText($("job-done"), job.done ? "Job done. Its tag is on the wall." : "");
    var h = job.hint;
    var btn = $("hint-button");
    btn.hidden = !h.can_ask;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint: half a board" : "Another hint: the whole board"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("place-answer-button").hidden = !h.place;
    if ($("hint-ghost").dataset.sig !== job.id + h.rung + A.view.cols) {
      $("hint-ghost").dataset.sig = job.id + h.rung + A.view.cols;
      $("hint-ghost").innerHTML = h.ghost;
      $("hint-lines").textContent = "";
      h.lines.forEach(function (t) { $("hint-lines").appendChild(el("li", null, t)); });
    }
  }

  function renderWall() {
    var w = A.view.wall;
    var sig = JSON.stringify([w.percent, w.drawer.map(function (d) { return d.met; }), w.discoveries.map(function (d) { return d.found; }), A.view.totals.jobs]);
    var box = $("wall-drawer");
    if (box.dataset.sig === sig) return;
    box.dataset.sig = sig;
    setText($("wall-percent"), "The wall is " + w.percent + "% full: parts, discoveries and job tags.");
    box.textContent = "";
    w.drawer.forEach(function (d) {
      var li = el("li", "wall-card" + (d.met ? " met" : ""));
      var pic = el("span", "wall-pic");
      pic.innerHTML = d.icon;
      li.appendChild(pic);
      li.appendChild(el("strong", null, d.name));
      li.appendChild(el("span", "note", d.met ? (d.card || "In the drawer") : "Not met yet"));
      box.appendChild(li);
    });
    var found = $("wall-discoveries");
    found.textContent = "";
    w.discoveries.forEach(function (d) {
      var li = el("li", "wall-card" + (d.found ? " met" : ""));
      li.appendChild(el("strong", null, (d.found ? "\u2605 " : "\u2606 ") + d.name));
      li.appendChild(el("span", "note", d.text));
      found.appendChild(li);
    });
    var tags = $("wall-tags");
    tags.textContent = "";
    A.view.job_sets.forEach(function (set) {
      set.jobs.forEach(function (j) {
        tags.appendChild(el("li", j.done ? "tag done" : "tag", (j.done ? "\u2713 " : "") + j.name));
      });
    });
  }

  function nextJob() {
    var all = [];
    A.view.job_sets.forEach(function (s) { all = all.concat(s.jobs); });
    var at = all.map(function (j) { return j.id; }).indexOf(A.view.job.id);
    var order = all.slice(at + 1).concat(all.slice(0, at + 1));
    var open = order.filter(function (j) { return !j.done && j.id !== A.view.job.id; })[0] || order[0];
    send({ action: "job", id: open.id });
    if (window.NOYVJ_LAYOUT !== "pc") $("job-card").scrollIntoView({ block: "start" });
  }

  A.wirePanels = function () {
    A.wirePanelToggle("jobs-toggle-button", "jobs-panel");
    A.wirePanelToggle("wall-toggle-button", "wall-panel");
    $("jobs-body").addEventListener("click", function (e) {
      var node = e.target.closest ? e.target.closest("[data-job]") : null;
      if (!node) return;
      send({ action: "job", id: node.getAttribute("data-job") });
      $("jobs-toggle-button").click();                                   // puts the list (or its window) away
      if (window.NOYVJ_LAYOUT !== "pc") $("job-card").scrollIntoView({ block: "start" });   // the Desktop layout never scrolls the page
    });
    $("job-fresh-button").addEventListener("click", function () { A.selected = null; send({ action: "job_fresh" }); });
    $("job-next-button").addEventListener("click", nextJob);
    $("job-leave-button").addEventListener("click", function () { send({ action: "job_leave" }); });
    $("hint-button").addEventListener("click", function () {
      send({ action: "hint" });
      if ($("hint-button").hidden) $("place-answer-button").focus();
    });
    $("place-answer-button").addEventListener("click", function () {
      A.askThen("circuit-playground-place-answer", "Put the suggested board on the bench? It replaces what is there now, and Undo brings yours back.", "Place it", function () {
        A.selected = null;
        send({ action: "place_answer" });
      });
    });
  };
  A.renderers.push(renderJobList, renderJob, renderWall);
})();
