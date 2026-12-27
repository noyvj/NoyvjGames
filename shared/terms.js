/*
 * R4-XG-1: term popovers. A word from shared/terms-data.json ("*" for every game, plus the game's own list) is
 * underlined the first time it appears in the game's explanation text; tapping it (or Enter on it) shows a one-line
 * plain definition without leaving the screen. Escape, a tap elsewhere or a second tap closes it.
 *
 *   <span data-term="methane">methane</span>        mark a word anywhere yourself
 *   NoyvjTerms.define({"word": "definition"})       add words from a game's own code
 *
 * Off switch under the game's Tools button. Only the page is read; nothing is stored but the switch.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjTerms) return;

  const SCOPES = ".tagline, .context-blurb, #howto-panel, #info-page-panel";
  const SKIP = "a, button, input, select, textarea, label, summary, h1, script, style, svg, .noyvj-term, .noyvj-info-footer";
  const terms = {};
  let pattern = null;
  let pop = null;
  let openFor = null;
  const enabled = () => Boolean(extras.get("terms", true));

  function define(more) {
    Object.keys(more || {}).forEach((key) => { terms[key.toLowerCase()] = String(more[key]); });
    const words = Object.keys(terms).sort((a, b) => b.length - a.length).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    pattern = words.length ? new RegExp(`(?<![\\w-])(${words.join("|")})(?![\\w-])`, "i") : null;
  }

  function button(node, key) {
    node.classList.add("noyvj-term");
    node.setAttribute("data-term", key);
    node.setAttribute("role", "button");
    node.setAttribute("tabindex", "0");
    node.setAttribute("aria-expanded", "false");
    node.setAttribute("data-touch-exempt", "");       // a word inside a sentence, like a link
  }

  function markScope(scope) {
    if (!pattern || !enabled()) return;
    const done = new Set(Array.from(scope.querySelectorAll(".noyvj-term")).map((n) => n.getAttribute("data-term")));
    const walker = document.createTreeWalker(scope, NodeFilter.SHOW_TEXT);
    const texts = [];
    while (walker.nextNode()) texts.push(walker.currentNode);
    texts.forEach((text) => {
      let node = text;
      let from = 0;
      while (node && node.parentElement && !node.parentElement.closest(SKIP)) {
        const match = pattern.exec(node.nodeValue.slice(from));
        if (!match) return;
        const at = from + match.index;
        const key = match[1].toLowerCase();
        if (done.has(key)) { from = at + match[1].length; continue; }
        const word = node.splitText(at);
        const rest = word.splitText(match[1].length);
        const span = document.createElement("span");
        button(span, key);
        word.parentNode.replaceChild(span, word);
        span.appendChild(word);
        done.add(key);
        node = rest;
        from = 0;
      }
    });
  }

  function unmark() {
    close();
    document.querySelectorAll(".noyvj-term").forEach((node) => {
      if (node.hasAttribute("data-term-own")) return;
      const parent = node.parentNode;
      while (node.firstChild) parent.insertBefore(node.firstChild, node);
      node.remove();
      parent.normalize();
    });
  }

  function scan() {
    if (!enabled()) return;
    document.querySelectorAll("[data-term]:not(.noyvj-term)").forEach((node) => {
      const key = (node.getAttribute("data-term") || "").toLowerCase();
      if (!terms[key]) return;
      node.setAttribute("data-term-own", "");
      button(node, key);
    });
    document.querySelectorAll(SCOPES).forEach(markScope);
  }

  function close() {
    if (openFor) { openFor.setAttribute("aria-expanded", "false"); openFor.removeAttribute("aria-describedby"); }
    openFor = null;
    if (pop) pop.remove();
    pop = null;
  }

  function show(node) {
    if (openFor === node) { close(); return; }
    close();
    const key = node.getAttribute("data-term");
    if (!terms[key]) return;
    pop = extras.el("div", { id: "noyvj-term-pop", role: "tooltip" });
    pop.append(extras.el("strong", {}, key.charAt(0).toUpperCase() + key.slice(1) + ": "), document.createTextNode(terms[key]));
    document.body.appendChild(pop);
    const word = node.getBoundingClientRect();
    const box = pop.getBoundingClientRect();
    const width = document.documentElement.clientWidth;
    const left = Math.max(8, Math.min(width - box.width - 8, word.left + word.width / 2 - box.width / 2));
    const below = word.bottom + 6;
    const top = below + box.height > window.innerHeight - 8 ? Math.max(8, word.top - box.height - 6) : below;
    pop.style.left = `${left}px`;
    pop.style.top = `${top}px`;
    node.setAttribute("aria-expanded", "true");
    node.setAttribute("aria-describedby", "noyvj-term-pop");
    openFor = node;
  }

  function start(data) {
    define(data["*"]);
    define(data[extras.slug]);
    const style = extras.el("style", { id: "noyvj-terms-style" });
    style.textContent = ".noyvj-term { text-decoration: underline dotted; text-underline-offset: 0.18em; cursor: help; }\n" +
      "#noyvj-term-pop { position: fixed; z-index: 100000; box-sizing: border-box; max-width: min(19rem, calc(100vw - 16px));" +
      " padding: 0.55rem 0.75rem; border-radius: 10px; border: 1px solid rgba(140, 160, 255, 0.55); background: #171a2b;" +
      " color: #eaeaf0; font-size: 0.85rem; line-height: 1.45; text-align: left; box-shadow: 0 8px 26px rgba(0, 0, 0, 0.55); }\n" +
      "html[data-theme=\"light\"] #noyvj-term-pop { background: #fff; color: #1b2033; }";
    document.head.appendChild(style);
    document.addEventListener("click", (event) => {
      const node = event.target.closest && event.target.closest(".noyvj-term");
      if (node) { event.preventDefault(); show(node); }
      else if (pop && !pop.contains(event.target)) close();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && pop) { const node = openFor; close(); if (node) node.focus(); return; }
      if ((event.key === "Enter" || event.key === " ") && event.target.classList && event.target.classList.contains("noyvj-term")) {
        event.preventDefault();
        show(event.target);
      }
    });
    window.addEventListener("scroll", close, { passive: true });
    let queued = false;
    const later = () => { if (queued) return; queued = true; setTimeout(() => { queued = false; scan(); }, 150); };
    const watched = new WeakSet();
    const watch = () => document.querySelectorAll(SCOPES).forEach((scope) => {
      if (watched.has(scope)) return;
      watched.add(scope);
      new MutationObserver(later).observe(scope, { childList: true, characterData: true, subtree: true });
    });
    watch();
    scan();
    setTimeout(() => { watch(); scan(); }, 3000);
  }

  window.NoyvjTerms = { define, scan, close };
  extras.toggle({ id: "terms", label: "Explain underlined words", order: 90, key: "terms", fallback: true,
    onChange: (on) => { if (on) scan(); else unmark(); } });
  extras.ready(() => {
    fetch(extras.base + "terms-data.json").then((res) => (res.ok ? res.json() : {})).then(start).catch(() => {});
  });
})();
