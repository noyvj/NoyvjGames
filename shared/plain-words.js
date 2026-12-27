/*
 * R4-XG-11: the "Plain words" setting. Off by default, chosen under any game's Tools button, and then used by every
 * game: long or formal words in the explanation text are swapped for short ones, and a game may give a simpler
 * sentence for any element (shared/plain-words.json, or data-plain="..." in its own HTML). Switching it off puts the
 * original text back. Only text on screen changes: never a button's action, a number, a save or a rule.
 */
(function () {
  "use strict";
  const extras = window.NoyvjExtras;
  if (!extras || window.NoyvjPlain) return;

  const SCOPES = ".tagline, .context-blurb, #howto-panel, #info-page-panel, #settings-panel p";
  const originals = new Map();                  // element -> its child nodes before a whole-sentence swap
  const texts = new Map();                      // text node -> {before, after}
  let data = null;
  let pattern = null;
  const enabled = () => Boolean(extras.get("plain", false));

  const keepCase = (from, to) => (from.charAt(0) === from.charAt(0).toUpperCase() ? to.charAt(0).toUpperCase() + to.slice(1) : to);

  function sentences() {
    const list = [];
    document.querySelectorAll("[data-plain]").forEach((node) => list.push([node, node.getAttribute("data-plain")]));
    const own = (data && data.games && data.games[extras.slug]) || {};
    Object.keys(own).forEach((selector) => {
      const node = document.querySelector(selector);
      if (node) list.push([node, own[selector]]);
    });
    return list;
  }

  function apply() {
    if (!data || !enabled()) return;
    sentences().forEach(([node, text]) => {
      if (originals.has(node) && node.textContent === text) return;
      originals.set(node, Array.from(node.childNodes));
      node.textContent = text;
    });
    document.querySelectorAll(SCOPES).forEach((scope) => {
      const walker = document.createTreeWalker(scope, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        const seen = texts.get(node);
        if (seen && node.nodeValue === seen.after) continue;
        const after = node.nodeValue.replace(pattern, (found) => keepCase(found, data.words[found.toLowerCase()]));
        if (after === node.nodeValue) continue;
        texts.set(node, { before: node.nodeValue, after });
        node.nodeValue = after;
      }
    });
  }

  function restore() {
    texts.forEach((value, node) => { if (node.nodeValue === value.after) node.nodeValue = value.before; });
    texts.clear();
    originals.forEach((children, node) => { node.textContent = ""; children.forEach((child) => node.appendChild(child)); });
    originals.clear();
  }

  function change(on) {
    if (on) apply(); else restore();
    document.documentElement.toggleAttribute("data-plain-words", on);
  }

  function start(loaded) {
    data = loaded && loaded.words ? loaded : { words: {}, games: {} };
    const words = Object.keys(data.words).sort((a, b) => b.length - a.length);
    pattern = new RegExp(`(?<![\\w-])(${words.join("|") || "(?!)"})(?![\\w-])`, "gi");
    let queued = false;
    const later = () => { if (queued || !enabled()) return; queued = true; setTimeout(() => { queued = false; apply(); }, 100); };
    const main = document.getElementById("game") || document.body;
    new MutationObserver(later).observe(main, { childList: true, subtree: true });
    change(enabled());
  }

  window.NoyvjPlain = { apply: () => change(enabled()), enabled };
  extras.toggle({ id: "plain", label: "Plain words (shorter, simpler text)", order: 91, key: "plain", fallback: false, onChange: change });
  extras.ready(() => {
    fetch(extras.base + "plain-words.json").then((res) => (res.ok ? res.json() : {})).then(start).catch(() => {});
  });
})();
