/* Material Match, part 3: the shelf of material cards, sorting and filtering. Glue only: the engine orders and filters. */
(function () {
  "use strict";

  var A = window.MaterialMatchApp;
  var $ = A.$, el = A.el, setText = A.setText, button = A.button;

  function fillSelects() {
    var sort = $("sort-by");
    if (sort.options.length || !A.catalog) return;
    sort.appendChild(new Option("Name", "name"));
    $("filter-prop").appendChild(new Option("(any figure)", ""));
    A.catalog.props.forEach(function (p) {
      sort.appendChild(new Option(p.name, p.id));
      $("filter-prop").appendChild(new Option(p.name + " (" + p.unit + ")", p.id));
    });
    $("filter-family").appendChild(new Option("Every family", ""));
    A.catalog.families.forEach(function (f) { $("filter-family").appendChild(new Option(f.name + " (" + f.shape + ")", f.id)); });
    setText($("shelf-note"), A.catalog.typical + " " + A.catalog.price_note + " Figures read " + A.catalog.read + ".");
  }

  function figureList(mid) {
    var m = A.catalog.materials[mid];
    var box = el("div", "figures");
    var dl = el("dl");
    m.figures.forEach(function (f) {
      dl.appendChild(el("dt", null, f.label));
      var dd = el("dd");
      dd.appendChild(el("span", "figure-value", f.text + (f.note ? " (" + f.note + ")" : "")));
      var a = el("a", "figure-source", f.source);
      a.href = f.url; a.target = "_blank"; a.rel = "noopener noreferrer";
      dd.appendChild(document.createTextNode(" "));
      dd.appendChild(a);
      dd.appendChild(document.createTextNode(", read " + f.read));
      dl.appendChild(dd);
    });
    box.appendChild(dl);
    return box;
  }

  function card(data) {
    var li = el("li", "card fam-" + data.family);
    li.setAttribute("data-material", data.id);
    var top = el("div", "card-top");
    top.appendChild(A.svg(A.catalog.materials[data.id].svg));
    var head = el("div", "card-head");
    head.appendChild(el("h3", null, data.name));
    head.appendChild(el("p", "note card-family", data.family_name + " · " + data.price + " (shelf tag)"));
    top.appendChild(head);
    li.appendChild(top);
    var rows = el("ul", "card-rows");
    data.rows.forEach(function (row) {
      var item = el("li", row.relevant ? "relevant" : "");
      item.appendChild(el("span", "row-label", row.label));
      item.appendChild(el("span", "row-text", row.text));
      var bar = el("span", "row-bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(row.frac * 100) + "%";
      bar.appendChild(fill);
      item.appendChild(bar);
      rows.appendChild(item);
    });
    li.appendChild(rows);
    if (data.flags.length) li.appendChild(el("p", "card-flags", data.flags.join(" · ")));
    li.appendChild(el("p", "card-on"));
    li.appendChild(el("p", "card-grey note"));
    var put = button("card-put", "", function () { A.send({ action: "put", material: data.id }); });
    put.setAttribute("data-testid", "material-match-put-" + data.id);
    li.appendChild(put);
    var details = el("details", "card-more");
    details.appendChild(el("summary", null, "All figures and sources"));
    details.addEventListener("toggle", function () {
      if (details.open && !details.querySelector(".figures")) details.appendChild(figureList(data.id));
    });
    li.appendChild(details);
    return li;
  }

  function renderShelf() {
    fillSelects();
    var v = A.view, f = v.filter;
    $("sort-by").value = v.sort;
    $("sort-direction").setAttribute("aria-pressed", String(v.descending));
    setText($("sort-direction"), v.sort === "name" ? (v.descending ? "Z to A" : "A to Z") : (v.descending ? "Highest first" : "Lowest first"));
    $("filter-family").value = f.family;
    $("filter-clear").checked = f.clear;
    $("filter-insulator").checked = f.insulator;
    if (f.prop) { $("filter-prop").value = f.prop; $("filter-op").value = f.op; $("filter-limit").value = f.limit; }
    setText($("shelf-count"), v.hidden ? "Showing " + v.shelf.length + " materials; " + v.hidden + " hidden by the filters." : "All " + v.shelf.length + " materials.");
    var list = $("shelf-list");
    var sig = v.shelf.map(function (c) { return c.id + ":" + c.rows.map(function (r) { return r.prop + r.relevant; }).join(); }).join(";");
    if (A.changed(list, sig)) v.shelf.forEach(function (c) { list.appendChild(card(c)); });
    var active = v.brief.parts.filter(function (p) { return p.active; })[0] || v.brief.parts[0];
    var nodes = list.children;
    v.shelf.forEach(function (c, i) {
      var li = nodes[i];
      li.classList.toggle("chosen", c.on.length > 0);
      li.classList.toggle("greyed", c.greyed);
      setText(li.querySelector(".card-on"), c.on.length ? "✓ On the " + c.on.join(" and ").toLowerCase() : "");
      setText(li.querySelector(".card-grey"), c.greyed ? "Misses the first limit" : "");
      var put = li.querySelector(".card-put");
      setText(put, "Put on the " + active.name.toLowerCase());
      put.setAttribute("aria-label", "Put " + c.name + " on the " + active.name.toLowerCase());
    });
  }

  function sendFilter() {
    var prop = $("filter-prop").value, limit = parseFloat($("filter-limit").value);
    var request = { action: "filter", family: $("filter-family").value, clear: $("filter-clear").checked, insulator: $("filter-insulator").checked };
    if (prop && !isNaN(limit)) { request.prop = prop; request.op = $("filter-op").value; request.limit = limit; }
    A.send(request);
  }

  A.wireShelf = function () {
    $("sort-by").addEventListener("change", function () { A.send({ action: "sort", by: $("sort-by").value, descending: A.view.descending }); });
    $("sort-direction").addEventListener("click", function () { A.send({ action: "sort", by: A.view.sort, descending: !A.view.descending }); });
    ["filter-family", "filter-clear", "filter-insulator"].forEach(function (id) { $(id).addEventListener("change", sendFilter); });
    $("filter-apply").addEventListener("click", sendFilter);
    $("filter-limit").addEventListener("keydown", function (e) { if (e.key === "Enter") sendFilter(); });
    $("filter-clear-all").addEventListener("click", function () {
      $("filter-prop").value = ""; $("filter-limit").value = "";
      A.send({ action: "clearfilter" });
    });
  };
  A.renderers.push(renderShelf);
})();
