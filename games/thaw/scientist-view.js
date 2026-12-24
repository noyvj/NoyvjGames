// G-9: the scientist view's one real-world figure. Nothing is bundled: the sentence is read from the English Wikipedia
// article "Permafrost" while the view is on screen and shown word for word with the article named. If it cannot be read,
// no figure is shown.
(function () {
  "use strict";
  var panel = document.getElementById("climate-scientist-panel");
  if (!panel) return;
  var PAGE = "https://en.wikipedia.org/wiki/Permafrost";
  var API = "https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles=Permafrost&format=json&origin=*";
  var cache = null; // {text} once read, {failed: true} after a failure (tried again when the panel is next opened)
  var pending = false;

  function findSentence(extract) {
    var sentences = String(extract).split(/\n+|(?<=[.!?])\s+/);
    for (var i = 0; i < sentences.length; i++) {
      if (/billion (metric )?(tons|tonnes) of (pure )?carbon\b(?! dioxide)/i.test(sentences[i]) && sentences[i].length <= 400) {
        return sentences[i].trim();
      }
    }
    return "";
  }

  function fill() {
    var node = panel.querySelector('[data-live="permafrost-carbon"]');
    if (!node || !cache || node.dataset.filled === "true") return;
    node.dataset.filled = "true";
    node.textContent = "";
    if (cache.failed) {
      node.textContent = "The live figure could not be read just now, so no figure is shown.";
      return;
    }
    var quote = document.createElement("blockquote");
    quote.textContent = cache.text;
    var link = document.createElement("a");
    link.href = PAGE;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "Wikipedia, \u201CPermafrost\u201D";
    var credit = document.createElement("p");
    credit.className = "climate-scientist-source";
    credit.append(link, ", read live on " + cache.date + " (text under CC BY-SA).");
    node.append(quote, credit);
  }

  function read() {
    if (pending || (cache && !cache.failed) || typeof fetch !== "function") return fill();
    pending = true;
    cache = null;
    fetch(API).then(function (response) {
      if (!response.ok) throw new Error("status " + response.status);
      return response.json();
    }).then(function (data) {
      var pages = data && data.query && data.query.pages;
      var page = pages && pages[Object.keys(pages)[0]];
      var text = findSentence(page && page.extract);
      if (!text) throw new Error("no figure");
      cache = { text: text, date: new Date().toISOString().slice(0, 10) };
    }).catch(function () {
      cache = { failed: true };
    }).then(function () {
      pending = false;
      fill();
    });
  }

  var shown = false;
  new MutationObserver(function () {
    var node = panel.querySelector('[data-live="permafrost-carbon"]');
    var visible = Boolean(node) && !panel.hidden;
    if (visible && !shown) read();
    else if (visible) fill();
    shown = visible;
  }).observe(panel, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });

  // The panel is rebuilt on every redraw, so put the keyboard back on the toggle after it was used.
  panel.addEventListener("click", function (event) {
    if (!event.target.closest || !event.target.closest('[data-action="scientist-view"]')) return;
    setTimeout(function () {
      var button = document.getElementById("scientist-view-toggle");
      if (button) button.focus();
    }, 0);
  });
})();
