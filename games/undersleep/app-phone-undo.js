/* Undersleep, phone layout: an undo bar at the bottom for the last block placed or moved. Glue only. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, setText = A.setText;
  var bar = $("undo-bar");
  var hidden = "";                 // the words of a bar the player has put away
  document.body.appendChild(bar);  // so that nothing around it can shift a fixed bar

  A.renderers.push(function () {
    var words = A.view.undo;
    if (words !== hidden) hidden = "";
    bar.hidden = !(A.isPhone() && words && words !== hidden);
    document.body.classList.toggle("has-undo", !bar.hidden);
    if (bar.hidden) return;
    setText($("undo-words"), words);
    var row = $("run-row");
    if (row.parentNode === document.body) bar.style.bottom = (window.innerHeight - row.getBoundingClientRect().top) + "px";
  });
  $("undo-button").addEventListener("click", function () {
    A.selected = null;
    var result = A.send({ action: "undo" });
    if (result) A.showToast(result.message);
  });
  $("undo-close").addEventListener("click", function () {
    hidden = A.view.undo;
    A.render();
  });
})();
