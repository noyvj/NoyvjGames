/* AI Mistakes view, part 1: draws the case the engine sent. Glue only: it decides nothing about answers, marks or mistakes. */
(function () {
  "use strict";
  var A = (window.AIM = window.AIM || {});

  A.$ = function (id) { return document.getElementById(id); };
  A.el = function (tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  A.setText = function (node, text) { if (node.textContent !== text) node.textContent = text; };
  var $ = A.$, el = A.el, setText = A.setText;

  // Lists are rebuilt after a press; the same control gets the focus back.
  function keepFocus(holder, fill) {
    var active = document.activeElement;
    var key = active && holder.contains(active) ? active.getAttribute("data-testid") : null;
    fill();
    if (!key) return;
    var again = holder.querySelector('[data-testid="' + key + '"]');
    if (again && !again.disabled) again.focus({ preventScroll: true });
    else { var other = holder.querySelector("button:not([disabled])"); if (other) other.focus({ preventScroll: true }); }
  }

  function chips(holder, list) {
    holder.textContent = "";
    list.forEach(function (c) {
      var chip = el("span", "chip");
      chip.appendChild(el("b", null, c.label + ":"));
      chip.appendChild(document.createTextNode(c.value));
      holder.appendChild(chip);
    });
  }

  function lines(holder, list) {
    holder.textContent = "";
    list.forEach(function (text) { holder.appendChild(el("li", null, text)); });
  }

  function renderHead(c) {
    setText($("case-kicker"), c.chapter + " - case " + c.number + " of 6 - " + c.position + " of " + c.of + (c.best ? " - best mark " + c.best_name : ""));
    setText($("case-title"), c.title);
    setText($("case-story"), c.story);
    setText($("case-question"), c.question);
    setText($("pip-label"), c.answer.label);
    $("conf-bar").value = c.answer.conf;
    setText($("conf-words"), c.answer.conf + "% - Pip is " + c.answer.words);
    $("pip").setAttribute("data-lights", String(c.answer.lights));
    setText($("pip-title"), "Pip, a small desk lamp. " + c.answer.lights + " of its 3 lights are on: it is " + c.answer.words + ".");
    setText($("input-name"), c.text ? "\u201C" + c.input.name + "\u201D" : c.input.name);
    chips($("input-chips"), c.input.chips);
    $("case-note").hidden = !c.note;
    setText($("case-note"), c.note ? "Note: " + c.note : "");
    setText($("model-line"), "How Pip thinks here (" + c.model.toLowerCase() + "): " + c.model_about);
    lines($("working-list"), c.working);
  }

  function renderAfter(c) {
    var after = c.after;
    $("after-box").hidden = !after;
    if (!after) return;
    setText($("after-change"), "You chose to " + after.text + ".");
    setText($("after-says"), "Pip now says: " + after.label + " (" + after.conf + "%, " + after.words + "). Before: " + c.answer.label + " (" + c.answer.conf + "%).");
    lines($("after-working"), after.working);
  }

  function tileNode(t, spare) {
    var cls = "tile" + (t.removed ? " removed" : "") + (t.was ? " changed" : "") + (t.added ? " added" : "") + (t.hinted ? " hinted" : "");
    var li = el("li", cls);
    li.appendChild(el("span", "tile-name", t.name));
    if (t.chips.length) { var row = el("div", "chips"); chips(row, t.chips); li.appendChild(row); }
    var label = el("span", "tile-label", "Filed as ");
    label.appendChild(el("strong", null, t.label));
    li.appendChild(label);
    if (t.when) li.appendChild(el("span", "note", t.when));
    if (t.was) li.appendChild(el("span", "tag", "Label changed (was " + t.was + ")"));
    if (t.removed) li.appendChild(el("span", "tag", "Removed"));
    if (t.added) li.appendChild(el("span", "tag", "Added"));
    if (t.hinted) li.appendChild(el("span", "tag", "Hint: look here"));
    var buttons = el("div", "button-row");
    function button(text, op, aria) {
      var b = el("button", null, text);
      b.type = "button";
      b.setAttribute("aria-label", aria);
      b.setAttribute("data-testid", "aim-" + op + "-" + t.id);
      b.addEventListener("click", function () { A.send({ action: "change", op: op, id: t.id }); });
      buttons.appendChild(b);
    }
    if (spare) button(t.added ? "Take it out" : "Add", "add", (t.added ? "Take out " : "Add ") + t.name);
    else {
      button(t.removed ? "Put back" : "Remove", "remove", (t.removed ? "Put back " : "Remove ") + t.name);
      button("Relabel", "relabel", "Change the label on " + t.name + ", now " + t.label);
    }
    li.appendChild(buttons);
    return li;
  }

  function renderTiles(c) {
    setText($("train-summary"), "What Pip learned from (" + c.train.length + " examples)");
    var train = $("train-list");
    keepFocus(train, function () {
      train.textContent = "";
      c.train.forEach(function (t) { train.appendChild(tileNode(t, false)); });
    });
    $("spare-details").hidden = !c.spares.length;
    setText($("spare-summary"), "Add an example (" + c.spares.length + " spare)");
    var spare = $("spare-list");
    keepFocus(spare, function () {
      spare.textContent = "";
      c.spares.forEach(function (t) { spare.appendChild(tileNode(t, true)); });
    });
    if (c.rung >= 2) $("train-details").open = true;
  }

  function renderVerdict(c) {
    $("fine-button").disabled = c.solved || c.verdict_ok;
    $("mistake-button").disabled = c.solved || c.verdict_ok;
    $("kind-box").hidden = !c.choices.length;
    var list = $("kind-list");
    keepFocus(list, function () {
      list.textContent = "";
      c.choices.forEach(function (k, i) {
        var li = el("li");
        var b = el("button", "kind");
        b.type = "button";
        b.setAttribute("data-testid", "aim-kind-" + k.id);
        b.disabled = c.solved || k.tried;
        b.appendChild(el("span", "key", String(i + 1)));
        var words = el("span", "kwords");
        words.appendChild(el("span", "kname", k.name));
        if (k.tried) words.appendChild(el("span", "tried", c.solved && c.result && c.result.kind === k.id ? "Yes, this one" : "Tried"));
        words.appendChild(el("span", "kabout", k.about));
        b.appendChild(words);
        b.addEventListener("click", function () { A.send({ action: "kind", kind: k.id }); });
        li.appendChild(b);
        list.appendChild(li);
      });
    });
  }

  function renderResult(c) {
    var r = c.result;
    $("result-card").hidden = !r;
    if (!r) return;
    setText($("result-title"), r.mark_name + ": " + r.mark_why);
    setText($("result-kind"), (r.fine ? "No mistake. " : "The mistake: " + r.kind_name + ". ") + "The careful answer: " + r.truth + ".");
    setText($("result-why"), r.why);
    setText($("result-fix"), r.try_fix ? "A change that shows it: " + r.try_fix + "." : "Taking any one example away changes nothing.");
  }

  A.renderCase = function (view) {
    var c = view.case;
    renderHead(c);
    renderAfter(c);
    renderTiles(c);
    renderVerdict(c);
    renderResult(c);
    $("show-me-button").hidden = !c.can_show || c.solved;
  };
})();
