/* Space Museum, part 3: the tray of objects (filters, new arrivals) and the card of the object in hand. Glue only. */
(function () {
  "use strict";

  var A = window.SpaceMuseumApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var PAGE = 24;
  var limit = PAGE;

  function filters() {
    return { theme: $("filter-theme").value, size: $("filter-size").value, source: $("filter-source").value,
      text: $("filter-text").value.trim().toLowerCase(), fresh: $("filter-new").checked };
  }

  function fillSelect(select, values, all) {
    var keep = select.value;
    if (!changed(select, all + values.join("|"))) return;
    [""].concat(values).forEach(function (v) {
      var o = el("option", null, v || all);
      o.value = v;
      select.appendChild(o);
    });
    if (values.indexOf(keep) !== -1) select.value = keep;
  }

  function matching() {
    var f = filters();
    return A.view.objects.filter(function (o) {
      return !o.at && (!f.theme || o.theme === f.theme) && (!f.size || o.size === f.size) && (!f.source || o.source === f.source) &&
        (!f.fresh || o.new) && (!f.text || (o.name + " " + o.why).toLowerCase().indexOf(f.text) !== -1);
    }).sort(function (a, b) { return (b.new ? 1 : 0) - (a.new ? 1 : 0); });
  }

  function renderTray() {
    var v = A.view;
    var sources = v.objects.map(function (o) { return o.source; }).filter(function (s, i, all) { return all.indexOf(s) === i; }).sort();
    fillSelect($("filter-source"), sources, "Every source");
    var list = matching();
    var fresh = v.objects.filter(function (o) { return o.new; }).length;
    setText($("tray-summary"), list.length + " in the tray shown here, " + v.objects.length + " in the collection" + (fresh ? ", " + fresh + " new" : "") + ".");
    $("seen-button").hidden = !fresh;
    var holder = $("tray-list");
    var shown = list.slice(0, limit);
    var focused = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute("data-object");
    if (changed(holder, "t" + shown.map(function (o) { return o.id + (o.new ? "n" : "") + (o.helps ? "h" : ""); }).join(","))) {
      shown.forEach(function (o) {
        var li = el("li");
        var b = A.button("", "tray-item");
        b.setAttribute("data-object", o.id);
        b.appendChild(A.icon(o));
        var words = el("span", "tray-words");
        words.appendChild(el("span", "tray-name", o.name));
        words.appendChild(el("span", "tray-tags", o.theme + " · " + o.size + " · " + o.source));
        if (o.new) words.appendChild(el("span", "badge", "New arrival"));
        if (o.helps) words.appendChild(el("span", "badge helps", "Would help here"));
        b.appendChild(words);
        li.appendChild(b);
        holder.appendChild(li);
      });
      if (!shown.length) holder.appendChild(el("li", "note", "Nothing in the tray matches these filters."));
    }
    holder.querySelectorAll("[data-object]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-object") === A.selected));
    });
    if (focused) { var again = holder.querySelector('[data-object="' + focused + '"]'); if (again && document.activeElement !== again) again.focus({ preventScroll: true }); }
    $("more-button").hidden = list.length <= limit;
    setText($("more-button"), "Show " + Math.min(PAGE, list.length - limit) + " more");
  }

  function renderCard() {
    var obj = A.selected ? A.objectById(A.selected) : null;
    if (A.selected && !obj) A.selected = "";
    $("card-panel").hidden = !obj;
    if (!obj) return;
    var pic = $("card-icon");
    if (changed(pic, obj.id)) pic.appendChild(A.icon(obj));
    setText($("card-name"), obj.name);
    setText($("card-line"), obj.line);
    setText($("card-tags"), obj.theme + " · " + obj.size + " · " + obj.era + " era");
    setText($("card-source"), obj.game ? "From " + obj.source + (obj.day ? ", arrived " + obj.day : "") : "From " + obj.source + ", part of the museum");
    setText($("card-why"), obj.why ? "Earned for: " + obj.why : "");
    setText($("card-where"), obj.at ? "On display: " + obj.at : "In the tray");
    $("card-remove").hidden = !obj.at;
    $("card-place").hidden = !A.view.room.slots.some(function (s) { return !s.object; }) || obj.room === A.view.room.id;
  }

  A.wireTray = function () {
    var holder = $("tray-list");
    holder.addEventListener("click", function (e) {
      var b = e.target.closest("[data-object]");
      if (!b || A.suppressClick) return;
      var id = b.getAttribute("data-object");
      A.selected = A.selected === id ? "" : id;
      A.render();
      var obj = A.objectById(A.selected);
      A.announce(obj ? obj.name + " picked up. Choose a place in the room for it." : "Put down.");
    });
    holder.addEventListener("pointerdown", function (e) {
      var b = e.target.closest("[data-object]");
      if (b) A.dragStart(e, b.getAttribute("data-object"));
    });
    ["filter-theme", "filter-size", "filter-source", "filter-text", "filter-new"].forEach(function (id) {
      $(id).addEventListener("input", function () { limit = PAGE; A.render(); });
    });
    $("more-button").addEventListener("click", function () { limit += PAGE; A.render(); });
    $("seen-button").addEventListener("click", function () { $("filter-new").checked = false; A.send({ action: "seen" }); });
    $("card-remove").addEventListener("click", function () { A.removeObject(A.selected); });
    $("card-place").addEventListener("click", function () { A.placeSelected(); });
    $("card-close").addEventListener("click", function () { A.selected = ""; A.render(); });
  };

  A.renderers.push(renderTray, renderCard);
})();
