/* Undersleep, phone layout: everyone's days as full-screen pages you flick between. Looking changes nothing; on ordinary days a
   button on a page switches to that person. Glue only. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var overlay = $("pages-overlay"), track = $("pages-track");
  document.body.appendChild(overlay);

  function count() { return track.children.length; }
  function current() { return track.clientWidth ? Math.round(track.scrollLeft / track.clientWidth) : 0; }
  function sync() {
    var at = Math.max(0, Math.min(count() - 1, current()));
    setText($("pages-count"), (at + 1) + " of " + count());
    $("pages-back").setAttribute("aria-disabled", String(at === 0));
    $("pages-next").setAttribute("aria-disabled", String(at === count() - 1));
  }
  function show(at, smooth) {
    var still = !smooth || document.documentElement.getAttribute("data-reduced-motion") === "true";
    track.scrollTo({ left: Math.max(0, Math.min(count() - 1, at)) * track.clientWidth, behavior: still ? "auto" : "smooth" });
  }

  function close() {
    if (overlay.hidden) return;
    overlay.hidden = true;
    A.want.compare = false;
    document.body.classList.remove("pages-open");
    $("pages-button").focus({ preventScroll: true });
  }

  function page(who) {
    var v = A.view;
    var node = el("article", "page");
    var head = el("div", "page-head");
    var face = el("span", "who-portrait");
    face.innerHTML = who.portrait;
    head.appendChild(face);
    var text = el("div");
    text.appendChild(el("h3", null, who.name + (who.today ? " (on your ring)" : "")));
    text.appendChild(el("p", "note", who.chronotype + ". Day " + who.day + ". Wakes around " + who.wake + "."));
    head.appendChild(text);
    node.appendChild(head);
    node.appendChild(el("p", "strong", "Rhythm " + who.rhythm + ", energy " + who.energy + ", mood " + who.mood));
    var ring = el("div", "page-ring");
    ring.innerHTML = who.ring;
    node.appendChild(ring);
    var list = el("ul", "page-list");
    who.blocks.forEach(function (t) { list.appendChild(el("li", null, t)); });
    node.appendChild(list);
    if (!who.today && (v.mode === "days" || v.mode === "sandbox")) {
      node.appendChild(A.button("primary", "Plan " + who.name + "'s day", "pg-" + who.id, function () {
        close();
        A.selected = null;
        A.forgetDebrief();
        A.send({ action: "set_character", id: who.id });
      }));
    }
    return node;
  }

  $("pages-button").addEventListener("click", function () {
    A.want.compare = true;
    if (!A.send({ action: "open" }) || !A.view.compare) return;
    track.textContent = "";
    var start = 0;
    A.view.compare.forEach(function (who, n) {
      track.appendChild(page(who));
      if (who.today) start = n;
    });
    overlay.hidden = false;
    document.body.classList.add("pages-open");
    show(start, false);
    sync();
    track.focus({ preventScroll: true });
  });
  $("pages-close").addEventListener("click", close);
  $("pages-back").addEventListener("click", function () { show(current() - 1, true); });
  $("pages-next").addEventListener("click", function () { show(current() + 1, true); });
  track.addEventListener("scroll", sync, { passive: true });
  overlay.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { e.stopPropagation(); close(); }
    else if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      show(current() + (e.key === "ArrowRight" ? 1 : -1), true);
    } else if (e.key === "Tab") {
      var items = [].slice.call(overlay.querySelectorAll("button, #pages-track"));
      var at = items.indexOf(document.activeElement);
      e.preventDefault();
      items[(at + (e.shiftKey ? items.length - 1 : 1)) % items.length].focus();
    } else if (e.key === "r" || e.key === "h") e.stopPropagation();     // no running a day from behind the pages
  });
  A.renderers.push(function () { if (!A.isPhone()) close(); });
})();
