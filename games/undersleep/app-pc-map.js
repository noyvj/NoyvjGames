/* Undersleep, Desktop layout only: a little floor plan of the house. Choosing a room jumps the home view to it. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$, el = A.el, setText = A.setText;

  var ROOMS = [
    { id: "living", icon: "\uD83D\uDECB\uFE0F", name: "Living room", to: "room-holder", count: function (v) { return v.home.placed.length + " things out"; } },
    { id: "shelf", icon: "\uD83E\uDDF8", name: "Shelf", to: "things-details", open: "things-details", count: function (v) { return v.home.things.length + " things"; } },
    { id: "shop", icon: "\uD83D\uDECD\uFE0F", name: "Shop", to: "shop-goods", open: "shop-details",
      count: function (v) { return v.shop.goods.filter(function (g) { return !g.owned && g.can; }).length + " to buy"; } },
    { id: "study", icon: "\uD83D\uDCBC", name: "Study", to: "shop-jobs", open: "shop-details",
      count: function (v) { return v.shop.jobs.filter(function (j) { return j.on; })[0].name; } },
    { id: "garden", icon: "\uD83C\uDF3F", name: "Garden", to: "more-details", open: "more-details",
      count: function (v) { return v.shop.seasons.filter(function (s) { return s.on; })[0].name; } }
  ];

  var map = $("house-map");
  ROOMS.forEach(function (room) {
    var b = A.button("house-room room-" + room.id, "", "hm-" + room.id, function () {
      if (room.open) $(room.open).open = true;
      var target = $(room.to);
      target.scrollIntoView({ block: "nearest" });
      var focus = room.open ? $(room.open).querySelector("summary") : target;
      if (!room.open) target.tabIndex = -1;
      focus.focus({ preventScroll: true });
      [].forEach.call(map.children, function (other) { other.removeAttribute("aria-current"); });
      b.setAttribute("aria-current", "true");
    });
    var icon = el("span", "house-icon", room.icon);
    icon.setAttribute("aria-hidden", "true");
    b.appendChild(icon);
    b.appendChild(el("span", "strong", room.name));
    b.appendChild(el("span", "note", ""));
    map.appendChild(b);
  });
  A.renderers.push(function () {
    ROOMS.forEach(function (room, n) { setText(map.children[n].lastChild, room.count(A.view)); });
  });
})();
