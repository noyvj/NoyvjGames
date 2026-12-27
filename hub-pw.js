/*
 * The hub's "made for you" strip (planning/TODO-NEXT.md section PW), loaded on index.html after script.js. It fills
 * #pw-hub with small optional things, each with its own off switch (here or on corner.html, localStorage
 * "noyvj-extras:pw-*"):
 *   greeting  R4-PW-18: a friendly line by the time of day, never about how often or how long you play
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
  const ORDER = ["greeting"];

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

  function render() {
    greeting();
  }

  window.HubPW = { render, place, greetingFor };
  pw.ready(render);
})();
