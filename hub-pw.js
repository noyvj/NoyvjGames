/*
 * The hub's "made for you" strip (planning/TODO-NEXT.md section PW), loaded on index.html after script.js. It fills
 * #pw-hub with small optional things, each with its own off switch (here or on corner.html, localStorage
 * "noyvj-extras:pw-*"):
 *   greeting  R4-PW-18: a friendly line by the time of day, never about how often or how long you play
 *   shelf     R4-PW-17: the low-energy shelf, one row of games you can play half asleep
 * Nothing is timed, nothing counts days, and nothing is sent anywhere.
 */
(function () {
  "use strict";
  const pw = window.NoyvjPW;
  if (!pw || window.HubPW) return;

  const GREETINGS = [
    { from: 0, to: 5, lines: ["Up late? Nothing here needs finishing tonight.", "Quiet hours. Everything keeps until you want it.",
      "Hello, night owl. Take any pace you like, or none."] },
    { from: 5, to: 12, lines: ["Good morning. Whatever pace suits.", "Good morning. There is no hurry on this page."] },
    { from: 12, to: 18, lines: ["Good afternoon.", "Good afternoon. Pick anything that looks nice."] },
    { from: 18, to: 22, lines: ["Good evening.", "Good evening. A small visit is a fine visit."] },
    { from: 22, to: 24, lines: ["Late evening. It is all right to stop whenever you like.", "Nice to see you. No rush tonight."] },
  ];

  // One line for this hour; the same all day, a different one the next day.
  function greetingFor(date) {
    const when = date || new Date();
    const band = GREETINGS.find((g) => when.getHours() >= g.from && when.getHours() < g.to) || GREETINGS[0];
    return band.lines[(when.getDate() + when.getMonth()) % band.lines.length];
  }

  const host = () => document.getElementById("pw-hub");
  const sections = {};
  const ORDER = ["greeting", "shelf"];

  // Puts a section into the strip (or takes it out), keeping the fixed order.
  function place(name, node) {
    const root = host();
    if (!root) return;
    if (sections[name]) sections[name].remove();
    delete sections[name];
    if (node) {
      sections[name] = node;
      const after = ORDER.slice(ORDER.indexOf(name) + 1).find((other) => sections[other]);
      root.insertBefore(node, after ? sections[after] : null);
    }
    root.hidden = !root.children.length;
  }

  function greeting() {
    if (!pw.get("greeting", true)) return place("greeting", null);
    const row = pw.el("div", { class: "pw-greeting" });
    row.appendChild(pw.el("p", { id: "pw-greeting-text" }, greetingFor()));
    const off = pw.el("button", { type: "button", class: "pw-quiet", "aria-label": "Turn off greetings" }, "\u00d7");
    off.addEventListener("click", () => { pw.set("greeting", false); greeting(); });
    row.appendChild(off);
    place("greeting", row);
  }

  // The lobby's own title cards, so there is one game list.
  function cards() {
    return Array.from(document.querySelectorAll(".title-card")).map((card) => {
      const widget = card.querySelector(".review-widget");
      const link = card.querySelector(".title-card-link");
      const name = card.querySelector(".title-card-name");
      return widget && link && name ? { slug: widget.dataset.gameSlug, name: name.textContent.trim(),
        href: link.getAttribute("href"), tags: (card.dataset.tags || "").split(/\s+/).filter(Boolean) } : null;
    }).filter(Boolean);
  }

  const calmSlugs = () => (window.NoyvjCalm && window.NoyvjCalm.CALM_GAMES) || [];

  // A heading, a "hide" button and whatever goes under it.
  function block(className, title, key, rerender) {
    const section = pw.el("section", { class: className, "aria-label": title });
    const head = pw.el("div", { class: "pw-head" });
    head.appendChild(pw.el("h2", {}, title));
    const off = pw.el("button", { type: "button", class: "pw-quiet", "aria-label": `Hide ${title.toLowerCase()}` }, "Hide");
    off.addEventListener("click", () => { pw.set(key, false); rerender(); });
    head.appendChild(off);
    section.appendChild(head);
    return section;
  }

  function shelf() {
    const calm = calmSlugs();
    const list = cards().filter((g) => calm.indexOf(g.slug) >= 0);
    if (!pw.get("shelf", true) || !list.length) return place("shelf", null);
    const section = block("pw-shelf", "Low-energy shelf", "shelf", shelf);
    section.appendChild(pw.el("p", { class: "pw-note" }, "Gentle games you can play half asleep."));
    const row = pw.el("ul", { class: "pw-row" });
    list.forEach((game) => {
      const item = pw.el("li");
      item.appendChild(pw.el("a", { href: game.href }, game.name));
      row.appendChild(item);
    });
    section.appendChild(row);
    place("shelf", section);
  }

  function render() {
    greeting();
    shelf();
  }

  window.HubPW = { render, place, greetingFor, cards, block, calmSlugs };
  pw.ready(render);
})();
