/*
 * R4-XG-7: a small dot on any toolbar button added since this player's last visit, which goes once the button is
 * opened. A first visit marks everything as already known, so nobody starts with a toolbar full of dots. Which buttons
 * exist is remembered per game in localStorage; nothing is sent anywhere. Off switch under the Tools button.
 * Any other element can take part with data-feature="some-id".
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjDots) return;

  const KEY = "features:" + extras.slug;
  const SKIP = ["noyvj-tools-button"];
  const enabled = () => Boolean(extras.get("dots", true));
  const stored = extras.get(KEY, null);
  const firstVisit = !Array.isArray(stored);
  const known = new Set(firstVisit ? [] : stored);

  const idOf = (node) => node.getAttribute("data-feature") || node.id;
  const candidates = () => Array.from(document.querySelectorAll(".game-toolbar > button[id], [data-feature]"))
    .filter((node) => SKIP.indexOf(node.id) === -1 && !node.classList.contains("theme-toggle") && node.id !== "story-toggle");

  function remember(id) { known.add(id); extras.set(KEY, Array.from(known)); }

  function unmark(node) {
    node.classList.remove("noyvj-new");
    const badge = node.querySelector(":scope > .noyvj-dot");
    if (badge) badge.remove();
  }

  function mark(node) {
    if (node.querySelector(":scope > .noyvj-dot")) return;
    node.classList.add("noyvj-new");
    const badge = extras.el("span", { class: "noyvj-dot" });
    badge.appendChild(extras.el("span", { class: "noyvj-dot-label" }, " (new)"));
    node.appendChild(badge);
  }

  function scan() {
    candidates().forEach((node) => {
      const id = idOf(node);
      if (known.has(id) || !enabled()) { if (node.classList.contains("noyvj-new")) unmark(node); return; }
      if (firstVisit) { remember(id); return; }
      mark(node);               // games rewrite button labels, which removes the dot: it is put back here
    });
  }

  extras.ready(() => {
    const style = extras.el("style", { id: "noyvj-dots-style" });
    style.textContent = ".noyvj-new { position: relative; }\n" +
      ".noyvj-dot { position: absolute; top: -3px; left: -3px; width: 11px; height: 11px; border-radius: 50%;" +
      " background: #ff9f43; border: 2px solid #14162a; box-sizing: border-box; pointer-events: none; }\n" +
      ".noyvj-dot-label { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }";
    document.head.appendChild(style);
    document.addEventListener("click", (event) => {
      const node = event.target.closest && event.target.closest(".noyvj-new");
      if (!node) return;
      remember(idOf(node));
      unmark(node);
    }, true);
    scan();
    let queued = false;
    const later = () => { if (queued) return; queued = true; setTimeout(() => { queued = false; scan(); }, 100); };
    document.querySelectorAll(".game-toolbar").forEach((bar) => new MutationObserver(later).observe(bar, { childList: true, subtree: true }));
    setTimeout(scan, 3000);    // buttons a game adds once it has started
  });

  window.NoyvjDots = { scan };
  extras.toggle({ id: "dots", label: "Dots on new buttons", order: 93, key: "dots", fallback: true, onChange: scan });
})();
