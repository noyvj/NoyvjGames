// R4-THMO-9: on a phone, "Skip ahead 3 rounds" plays three ordinary rounds, buying what you bought before, and shows
// one summary at the end. The game does the work (thaw_handlers.skip_ahead); this file is the button and the sheet.
(function () {
  "use strict";
  var advance = document.getElementById("advance-round-button");
  var preview = document.getElementById("easy-preview");
  if (!advance || !preview) return;

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  var box = make("div", "skip-ahead");
  box.id = "skip-ahead";
  var button = make("button", "secondary", "⏩ Skip ahead 3 rounds");
  button.type = "button";
  button.id = "skip-ahead-button";
  var plan = make("p", "skip-ahead-plan");
  plan.id = "skip-ahead-plan";
  button.setAttribute("aria-describedby", "skip-ahead-plan");
  box.appendChild(button);
  box.appendChild(plan);
  preview.parentNode.insertBefore(box, preview.nextSibling);

  var sheet = make("div", "skip-sheet");
  sheet.id = "skip-sheet";
  sheet.hidden = true;
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-labelledby", "skip-title");
  document.body.appendChild(sheet);

  function engine(name) {
    return window.pyodide && window.pyodide.globals.get(name);
  }

  function refresh() {
    var text = engine("skip_plan_text");
    if (text) plan.textContent = text();
  }

  function shut() {
    if (sheet.hidden) return;
    sheet.hidden = true;
    button.focus({ preventScroll: true });
  }

  function show(summary) {
    sheet.textContent = "";
    var title = make("h2", "", summary.ran === 1 ? "Skipped 1 round" : "Skipped " + summary.ran + " rounds");
    title.id = "skip-title";
    sheet.appendChild(title);
    sheet.appendChild(make("p", "", "From round " + summary.from + " to round " + summary.to + ". " + summary.plan +
      (summary.short ? " Funds ran short, so not everything was bought every time." : "") +
      (summary.over ? " The run is over." : "")));
    summary.rows.forEach(function (row) {
      var card = make("div", "skip-card");
      card.appendChild(make("h3", "", row.name + ": " + row.status));
      card.appendChild(make("p", "", "Temperature " + row.temperature));
      card.appendChild(make("p", "", "Dampening " + row.dampening));
      card.appendChild(make("p", "", "Funds " + row.funds));
      card.appendChild(make("p", "", "Bought " + row.bought));
      sheet.appendChild(card);
    });
    if (summary.log.length) {
      sheet.appendChild(make("h3", "", "New in the scientist's log"));
      var list = make("ul");
      summary.log.forEach(function (line) { list.appendChild(make("li", "", line)); });
      sheet.appendChild(list);
    }
    var done = make("button", "secondary", "Back to the game");
    done.type = "button";
    done.id = "skip-close";
    done.addEventListener("click", shut);
    sheet.appendChild(done);
    sheet.hidden = false;
    sheet.scrollTop = 0;
    done.focus({ preventScroll: true });
  }

  button.addEventListener("click", function () {
    var skip = engine("skip_ahead");
    if (!skip) return;
    var summary = JSON.parse(skip());
    refresh();
    if (summary.ran) show(summary);
    else plan.textContent = "The run is over, so there is nothing to skip.";
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !sheet.hidden) {
      event.preventDefault();
      event.stopImmediatePropagation();
      shut();
    }
  }, true);

  // The plan line follows the game: it redraws whenever a round passes or anything is bought.
  var watcher = new MutationObserver(refresh);
  ["round-display", "funds-display", "b-funds-display", "c-funds-display"].forEach(function (id) {
    var node = document.getElementById(id);
    if (node) watcher.observe(node, { childList: true, characterData: true, subtree: true });
  });
})();
