/*
 * R4-XG-8: try next. A small card (at the end of the run report card, and under Tools) that suggests one other game on
 * the site: one that shares a subject with this one and that you have not opened on this device, using the hub's own
 * game list. Nothing is sent anywhere.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjNext) return;

  const root = extras.base.replace(/shared\/$/, "");
  let games = null;

  function catalogue() {
    if (!games) {
      games = extras.load("../hub-games.js")
        .then(() => fetch(root + "index.html"))
        .then((res) => (res.ok ? res.text() : ""))
        .then((html) => (window.HubGames ? window.HubGames.parse(html) : []))
        .catch(() => []);
    }
    return games;
  }

  const playedAt = (slug) => { try { return Number(localStorage.getItem("last-played:" + slug)) || 0; } catch (e) { return 0; } };

  // Every other game, the best suggestion first: unplayed before played, then the most shared subjects, then the
  // one left longest.
  function ranked(list, slug) {
    const here = list.filter((g) => g.slug === slug)[0];
    // "quick" and "deep-systems" say how long a game is, not what it is about.
    const tags = (here ? here.tags : []).filter((t) => t !== "quick" && t !== "deep-systems");
    return list.filter((g) => g.slug !== slug)
      .map((g) => ({ game: g, shared: g.tags.filter((t) => tags.indexOf(t) >= 0), played: playedAt(g.slug) }))
      .sort((a, b) => Boolean(a.played) - Boolean(b.played) || b.shared.length - a.shared.length || a.played - b.played);
  }

  function card(container) {
    const holder = extras.el("div", { class: "noyvj-next" });
    holder.appendChild(extras.el("h3", {}, "Try next"));
    container.appendChild(holder);
    catalogue().then((list) => {
      const order = ranked(list, extras.slug);
      if (!order.length) { holder.appendChild(extras.el("p", {}, "The game list could not be read just now.")); return; }
      let at = 0;
      const text = extras.el("p");
      const another = extras.el("button", { type: "button", class: "noyvj-next-another" }, "Another suggestion");
      const paint = () => {
        const { game, shared, played } = order[at];
        text.textContent = "";
        const link = extras.el("a", { href: root + game.href, class: "noyvj-next-link" }, game.name);
        const why = shared.length ? `Also about ${shared.join(" and ").replace(/-/g, " ")}.` : "Something different.";
        text.append(link, document.createTextNode(`: ${game.blurb} ${why}${played ? "" : " You have not opened it here yet."}`));
      };
      another.addEventListener("click", () => { at = (at + 1) % Math.min(order.length, 8); paint(); });
      paint();
      holder.append(text, another);
    });
  }

  function open() { card(extras.dialog("Try another game").body); }

  window.NoyvjNext = { card, open, ranked };
  extras.tool({ id: "next", label: "Try another game", order: 60, run: open });
})();
