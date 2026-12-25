/* Chronicle, extra part 7: the Desktop hover card on an event (date, sources and who published them, or only the
 * publishers while the moment is not found yet). Keyboard: press I on a focused event. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, clear = A.clear, el = A.el, kit = A.kit, send = A.send, announce = A.announce;
  var TARGETS = ".card[data-card], .slot[data-slot], .lane-card[data-event], .tile.found";
  var box = el("div", "hover-card");
  box.id = "hover-card";
  box.hidden = true;
  box.setAttribute("role", "group");
  box.setAttribute("aria-label", "Evidence for this moment");
  document.body.appendChild(box);
  var timer = null, shownFor = null;

  // the event a page element stands for, or null
  function eventId(node) {
    if (!node || !A.view || !A.view.puzzle) return null;
    if (node.hasAttribute("data-card")) return node.getAttribute("data-card");
    if (node.hasAttribute("data-event")) return node.getAttribute("data-event");
    if (node.hasAttribute("data-slot")) {
      var s = A.view.puzzle.slots[parseInt(node.getAttribute("data-slot"), 10)];
      return s ? s.card : null;
    }
    var fk = node.getAttribute("data-fk") || "";
    return fk.indexOf("tile-") === 0 ? fk.slice(5) : null;
  }

  function hide() { clearTimeout(timer); box.hidden = true; shownFor = null; }

  function show(node, id) {
    if (!A.engineReady) return;
    var resp = send({ action: "card", event: id });
    if (!resp || !resp.ok || !resp.card) return;          // a person or place tile has no card
    var c = resp.card;
    clear(box);
    box.appendChild(el("strong", null, c.title));
    if (c.found) {
      box.appendChild(el("p", "lane-date", c.date_label));
      var ul = el("ul", "source-list");
      c.sources.forEach(function (s) {
        var li = el("li");
        var a = el("a", null, s.title);
        a.href = s.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        li.appendChild(a);
        li.appendChild(el("span", "source-meta", "Published by " + s.institution));
        ul.appendChild(li);
      });
      box.appendChild(ul);
    } else {
      box.appendChild(el("p", "note", "The date and sources open once you place this moment correctly. Checked against:"));
      var pubs = el("ul", "source-list");
      c.publishers.forEach(function (name) { pubs.appendChild(el("li", null, name)); });
      box.appendChild(pubs);
    }
    shownFor = node;
    box.hidden = false;
    var r = node.getBoundingClientRect();
    var left = Math.max(8, Math.min(r.left, window.innerWidth - box.offsetWidth - 8));
    var top = r.bottom + 6;
    if (top + box.offsetHeight > window.innerHeight - 8) top = Math.max(8, r.top - box.offsetHeight - 6);
    box.style.left = left + "px";
    box.style.top = top + "px";
    return c;
  }

  document.addEventListener("mouseover", function (ev) {
    if (!kit.isPC() || box.contains(ev.target)) { clearTimeout(timer); return; }
    var node = ev.target.closest ? ev.target.closest(TARGETS) : null;
    clearTimeout(timer);
    if (node && node === shownFor) return;
    var id = node ? eventId(node) : null;
    timer = setTimeout(function () { if (id && document.body.contains(node)) show(node, id); else hide(); }, id ? 350 : 500);
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && !box.hidden) { hide(); return; }
    if (ev.ctrlKey || ev.metaKey || ev.altKey || (ev.key !== "i" && ev.key !== "I")) return;
    var node = ev.target.closest ? ev.target.closest(TARGETS) : null;
    var id = node ? eventId(node) : null;
    if (!id) return;
    ev.preventDefault();
    var c = show(node, id);
    if (c) announce(c.title + ". " + (c.found ? c.date_label + ". " : "Not dated yet. ") + "Publishers: " + c.publishers.join(", ") + ".");
  });
  document.addEventListener("scroll", function (ev) { if (!box.hidden && ev.target !== box && !box.contains(ev.target)) hide(); }, true);
  document.addEventListener("click", function (ev) { if (!box.contains(ev.target)) hide(); });
  A.hooks.push(function () { if (shownFor && !document.body.contains(shownFor)) hide(); });

  // what the other parts use (see the File map in CLAUDE.md)
  A.hideHover = hide;
})();
