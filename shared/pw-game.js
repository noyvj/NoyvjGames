/*
 * The "made for you" features inside a game (planning/TODO-NEXT.md section PW). shared/site-extras.js loads it after
 * shared/pw-core.js. Every one has an entry in the Tools dialog and can be switched off; none of them is timed.
 *
 *   suggest   R4-PW-19: "Would you like a suggestion?" answers only when you press it
 *   comfort   R4-PW-20: the four comfort ticks (text size, motion, contrast, simple words), also on the hub
 *   preset    R4-PW-8: "How I play" (calm, collector, speed), also on the hub
 *   checklist R4-PW-30: "What 100% means", the whole achievement list with every requirement written out
 *
 * The game's achievements come from shared/next-achievement-auto.js, which already reads them (the panel's rows, or
 * the game's achievements_summary()). This file only reads them: no game state or save is changed.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  const pw = window.NoyvjPW;
  if (!extras || !pw || window.NoyvjPWGame) return;

  const slug = extras.slug;
  let lastList = null;

  document.addEventListener("noyvj-achievements", (event) => {
    lastList = event.detail && Array.isArray(event.detail.list) ? event.detail.list : lastList;
  });

  /** This game's achievements as [{id, label, description, earned, have, need, hidden}], or [] while loading. */
  function achievements() {
    const reader = window.NoyvjNextUpAuto;
    const now = reader && reader.read ? reader.read() : null;
    return now || lastList || [];
  }

  const done = (a) => a.earned === true || (a.need > 0 && a.have >= a.need);
  const name = (a) => a.label || a.id;

  // The open goals nearest to done, never a secret one.
  function nearest(list, limit) {
    return list.map((a, order) => ({ a, order })).filter(({ a }) => !done(a) && !a.hidden && !/^\s*(\?{2,}|a mystery)\s*$/i.test(name(a)))
      .sort((x, y) => ratio(y.a) - ratio(x.a) || x.order - y.order).slice(0, limit).map(({ a }) => a);
  }
  const ratio = (a) => (a.need > 0 ? Math.min(1, (a.have || 0) / a.need) : 0);
  const progressText = (a) => (a.need > 1 ? `${a.have || 0} of ${a.need}` : "");

  // ---- R4-PW-19 ------------------------------------------------------------------------------------------------

  function suggestions() {
    const out = nearest(achievements(), 5).map((a) => {
      const extra = [a.description, progressText(a)].filter(Boolean).join(" ");
      return `Try for "${name(a)}".${extra ? ` ${extra}` : ""}`;
    });
    out.push("Open How to play and pick one idea you have not tried yet.");
    out.push("Save, then do one thing the opposite way round to see what happens.");
    return out;
  }

  function openSuggestion() {
    const panel = extras.dialog("A suggestion");
    const list = suggestions();
    let at = 0;
    const text = extras.el("p", { class: "noyvj-suggestion", role: "status" }, list[0]);
    const another = extras.el("button", { type: "button", class: "noyvj-suggestion-another" }, "Another");
    another.addEventListener("click", () => { at = (at + 1) % list.length; text.textContent = list[at]; });
    panel.body.append(text, another);
  }

  extras.tool({ id: "suggest", label: "Would you like a suggestion?", order: 15, run: openSuggestion });

  // ---- R4-PW-30 ------------------------------------------------------------------------------------------------

  let catalogPromise = null;
  // The game's own list (achievements.json beside the page): the thing 100% is measured against.
  function catalog() {
    if (!catalogPromise) {
      catalogPromise = fetch("achievements.json").then((res) => (res.ok ? res.json() : null))
        .then((data) => (data && Array.isArray(data.achievements) ? data.achievements.filter((a) => a && a.id && a.label) : []))
        .catch(() => []);
    }
    return catalogPromise;
  }

  const secretIds = (list) => new Set(list.filter((a) => a.hidden).map((a) => a.id));

  function openChecklist() {
    const panel = extras.dialog("What 100% means");
    const status = extras.el("p", { role: "status" }, "Reading the list\u2026");
    panel.body.appendChild(status);
    catalog().then((all) => {
      if (!all.length) { status.textContent = "This game has no achievement list to show."; return; }
      const mine = achievements();
      const earned = new Set(mine.filter(done).map((a) => a.id).concat(pw.game(slug).earned));
      const secret = secretIds(mine);
      const have = all.filter((a) => earned.has(a.id)).length;
      status.textContent = `100% is all ${all.length} of these. You have ${have}.`;
      panel.body.appendChild(extras.el("p", {}, "Nothing else is required: no hidden conditions, no time limits and no daily visits."));
      const items = extras.el("ul", { class: "noyvj-checklist" });
      items.style.paddingLeft = "0";
      items.style.listStyle = "none";
      let hiddenCount = 0;
      all.forEach((a) => {
        const item = extras.el("li", { "data-checklist-id": a.id });
        item.style.margin = "0.4rem 0";
        const got = earned.has(a.id);
        item.append(extras.el("strong", {}, `${got ? "\u2713 Done: " : "\u25cb To do: "}${a.label}. `));
        const need = extras.el("span", {}, a.description || "");
        if (secret.has(a.id) && !got) { need.hidden = true; need.setAttribute("data-secret", ""); hiddenCount += 1; }
        item.appendChild(need);
        items.appendChild(item);
      });
      panel.body.appendChild(items);
      if (hiddenCount) {
        const reveal = extras.el("button", { type: "button", class: "noyvj-reveal" }, `Show the ${hiddenCount} secret requirement${hiddenCount === 1 ? "" : "s"}`);
        reveal.addEventListener("click", () => { items.querySelectorAll("[data-secret]").forEach((n) => { n.hidden = false; }); reveal.remove(); });
        panel.body.insertBefore(reveal, items);
      }
    });
  }

  extras.tool({ id: "checklist", label: "What 100% means", order: 16, run: openChecklist,
    when: () => Boolean(document.getElementById("achievements-toggle-button")) });

  extras.tool({ id: "comfort", label: "Comfort: text, motion, contrast, words", order: 18, run: () => {
    const panel = extras.dialog("Comfort");
    panel.body.append(extras.el("p", {}, "These apply to every game and page on this device."), pw.comfortList());
  }, when: () => Boolean(window.NoyvjReadable) });

  extras.tool({ id: "preset", label: "How I play: calm, collector or speed", order: 19, run: () => {
    const panel = extras.dialog("How I play");
    panel.body.appendChild(extras.el("p", {}, "One choice flips the hint, effect and display settings in every game. Some take effect the next time a game opens."));
    fetch(extras.base + "../game-manifest.json").then((res) => (res.ok ? res.json() : {})).catch(() => ({}))
      .then((manifest) => panel.body.appendChild(pw.presetList((manifest.achievements || []).concat(slug))));
  } });

  window.NoyvjPWGame = { openSuggestion, achievements, nearest, done, progressText, suggestions, catalog };
})();
