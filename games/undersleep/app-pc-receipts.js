/* Undersleep, Desktop layout only: the docked, scrolling list of past days. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$, el = A.el;
  A.want.receipts = true;

  A.renderers.push(function () {
    var data = A.view.receipts, list = $("receipts-list");
    if (!data) return;
    $("receipts-empty").hidden = data.length > 0;
    list.hidden = !data.length;
    if (!A.changed(list, JSON.stringify(data))) return;
    data.forEach(function (r) {
      var item = el("li", "receipt");
      item.appendChild(el("strong", null, r.name + ", day " + r.day + "  " + "\u2605\u2605\u2605".slice(0, r.stars) + "\u2606\u2606\u2606".slice(0, 3 - r.stars)));
      r.lines.forEach(function (t) { item.appendChild(el("p", null, t)); });
      list.appendChild(item);
    });
    list.scrollTop = 0;
  });
})();
