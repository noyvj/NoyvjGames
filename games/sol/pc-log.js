// Desktop: on screens wider than 1600px the captain's log stays open as a side strip with its last 30 lines.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const WIDTH = 300;
  const wide = window.matchMedia("(min-width: 1601px)");
  const list = el("ol", { id: "sol-log-lines" });
  const strip = el("aside", { id: "sol-log-strip", "aria-label": "Captain's log, last 30 lines" },
    [el("h2", { text: "📜 Captain's log" }), list]);
  strip.hidden = true;

  function mirror() {
    const source = byId("captains-log-list");
    list.textContent = "";
    [...source.children].slice(0, 30).forEach((line) => list.append(el("li", { text: line.textContent }))); // newest first
    if (!list.children.length) list.append(el("li", { text: "Nothing logged yet." }));
  }
  function place() {
    strip.hidden = !wide.matches;
    ui.docks.reserved = wide.matches ? WIDTH : 0;
    document.documentElement.classList.toggle("sol-log-open", wide.matches);
    ui.docks.layout();
  }

  ui.ready.then(() => {
    document.body.append(strip);
    mirror();
    new MutationObserver(mirror).observe(byId("captains-log-list"), { childList: true });
    wide.addEventListener("change", place);
    place();
  });
})();
