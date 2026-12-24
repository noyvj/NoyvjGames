/* Chronicle, extra part 14: Ctrl+P prints the found timeline of the current set as a plain poster. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, timeline = A.timeline, announce = A.announce;

  function build() {
    var data = timeline.load();
    var box = clear($("poster"));
    if (!data || !data.rows.length) return false;
    box.appendChild(el("h1", null, data.title));
    box.appendChild(el("p", "poster-sub", "My timeline: " + data.rows.length + " of " + data.total + " moments, made with Chronicle"));
    var ol = el("ol", "poster-line");
    data.rows.forEach(function (r) {
      var li = el("li", r.lane === "set" ? "main" : "else");
      li.appendChild(el("strong", null, r.date_label));
      li.appendChild(el("span", null, r.title + (r.lane === "set" ? "" : " (" + r.lane + ")")));
      var names = r.sources.map(function (s) { return s.institution; }).filter(function (n, i, all) { return all.indexOf(n) === i; });
      li.appendChild(el("small", null, "Sources: " + names.join("; ")));
      ol.appendChild(li);
    });
    box.appendChild(ol);
    return true;
  }

  window.addEventListener("beforeprint", function () { document.body.classList.toggle("printing-poster", build()); });
  window.addEventListener("afterprint", function () { document.body.classList.remove("printing-poster"); });
  $("poster-button").addEventListener("click", function () {
    if (!build()) { announce("Nothing to print yet. Place some moments first."); $("poster-message").textContent = "Nothing to print yet. Place some moments first."; return; }
    $("poster-message").textContent = "";
    window.print();
  });
})();
