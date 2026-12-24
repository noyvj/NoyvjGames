// Phone "Five-minute set": one button that picks the right number of due words, asks them one after another on the
// question card and ends with a summary. Each answer waters its plot and counts in the practice ledger.
(function () {
  "use strict";
  const api = window.ChampUI;
  let summary = null;

  function show(title, lines, again) {
    summary.querySelector("h2").textContent = title;
    const body = summary.querySelector(".champ-summary-body");
    body.textContent = "";
    lines.forEach((line) => body.appendChild(api.el("p", "", line)));
    summary.querySelector(".champ-summary-again").hidden = !again;
    summary.hidden = false;
    summary.querySelector("button").focus({ preventScroll: true });
  }

  function start() {
    summary.hidden = true;
    if (!api.py("desk_five_start")) show("🌤️ Nothing due", ["Every planted word is resting. Review is there if you want more."], false);
  }

  function draw() {
    const set = api.json("desk_five_state");
    const next = document.getElementById("practice-next-button");
    const wanted = !set.active ? "Next plot" : set.at >= set.total ? "See the summary" : "Next (" + (set.at + 1) + " of " + set.total + ")";
    if (next.textContent !== wanted) next.textContent = wanted;
    if (!set.done || !summary.hidden) return;
    show("🌾 Set complete", [set.right + " of " + set.answered + " right", set.watered + " plot" + (set.watered === 1 ? "" : "s") + " watered",
      "Counted in your practice score under Five-minute set."], true);
  }

  function finish() {
    summary.hidden = true;
    api.py("desk_five_dismiss");
  }

  api.ready(() => {
    summary = api.el("div", "champ-summary champ-overlay");
    summary.id = "champ-five-summary";
    summary.hidden = true;
    summary.setAttribute("role", "dialog");
    summary.setAttribute("aria-label", "Five-minute set summary");
    const card = api.el("div", "champ-summary-card");
    card.appendChild(api.el("h2", ""));
    card.appendChild(api.el("div", "champ-summary-body"));
    card.appendChild(api.button("Done", finish, "primary"));
    card.appendChild(api.button("Another set", () => { finish(); start(); }, "secondary champ-summary-again"));
    summary.appendChild(card);
    document.body.appendChild(summary);
    api.phone.extraStudy.push({ label: "⏱️ Five-minute set", run: start });
    api.onRender(draw);
  });
})();
