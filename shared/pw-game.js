/*
 * The "made for you" features inside a game (planning/TODO-NEXT.md section PW). shared/site-extras.js loads it after
 * shared/pw-core.js. Every one has an entry in the Tools dialog and can be switched off; none of them is timed.
 *
 *   suggest   R4-PW-19: "Would you like a suggestion?" answers only when you press it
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

  window.NoyvjPWGame = { achievements, nearest, done, progressText, suggestions };
})();
