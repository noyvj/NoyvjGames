// G-10: a keyboard player never loses their place. When a button pressed from the keyboard disables, hides or replaces
// itself (the money ran out, a one-time choice was made, a list was redrawn), focus would fall to the top of the page;
// it moves to the same button again if there is one, else to the next control beside it, else to Advance Round.
(function () {
  "use strict";
  var CONTROLS = "button, input, select, textarea, summary, a[href], [tabindex='0']";

  function usable(element) {
    return Boolean(element) && element.isConnected && !element.disabled && element.getClientRects().length > 0;
  }

  function nearby(places) {
    // `places` is the pressed button's ancestors, nearest first, each with the controls it held, the later ones first.
    for (var i = 0; i < places.length; i++) {
      for (var j = 0; j < places[i].length; j++) {
        if (places[i][j].tagName === "BUTTON" && usable(places[i][j])) return places[i][j];
      }
    }
    return null;
  }

  // The same button in a redrawn list, found by its id or the data attribute its listener reads.
  function again(button) {
    var names = ["data-pin-index", "data-action"];
    if (button.id) return document.getElementById(button.id);
    for (var i = 0; i < names.length; i++) {
      var value = button.getAttribute(names[i]);
      if (value !== null) return document.querySelector("[" + names[i] + '="' + CSS.escape(value) + '"]');
    }
    return null;
  }

  function neighbours(button) {
    var places = [];
    for (var box = button.parentElement; box && box.id !== "game" && box !== document.body; box = box.parentElement) {
      var list = Array.prototype.slice.call(box.querySelectorAll(CONTROLS));
      var at = list.indexOf(button);
      places.push(list.slice(at + 1).concat(list.slice(0, Math.max(at, 0)).reverse()));
    }
    return places;
  }

  document.addEventListener("click", function (event) {
    if (event.detail !== 0 || !event.target.closest) return; // detail 0: the click came from Enter or Space
    var button = event.target.closest("button");
    if (!button) return;
    var places = neighbours(button); // read now: a redraw throws the old list away
    setTimeout(function () {
      var active = document.activeElement;
      if (active && active !== document.body && usable(active)) return;
      var target = [button, again(button)].filter(usable)[0] ||
        nearby(places) || document.getElementById("advance-round-button");
      if (usable(target)) target.focus();
    }, 0);
  }, true);
})();
