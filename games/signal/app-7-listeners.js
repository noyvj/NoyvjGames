/* Signal, part 7 (loads before app.js): two listeners (R4-PU-5). One practice board, two players, half the pings each.
   Nothing is sent anywhere: the invite is a link carrying the practice code and the other seat, and players tell each other
   their readings however they like. */
(function () {
  "use strict";

  var A = window.SignalPage;
  var $ = A.$, act = A.act, startEngine = A.startEngine;

  // "?listen=<practice code>&seat=a|b": opened once, after the engine has resumed the saved puzzle.
  function inviteFromAddress() {
    var query = new URLSearchParams(window.location.search);
    var code = (query.get("listen") || "").toUpperCase();
    var seat = query.get("seat");
    return /^P-[EHWB][0-9A-Z]{5}$/.test(code) && (seat === "a" || seat === "b") ? { code: code, seat: seat } : null;
  }
  var pending = inviteFromAddress();

  function inviteLink(code, seat) {
    var page = window.location.href.split("?")[0].split("#")[0].replace(/pc\.html$/, "index.html");
    return page + "?listen=" + code + "&seat=" + seat + "#play";
  }

  function readingsText(view) {
    var heard = view.pings.map(function (p) { return p.label + " reads " + p.v; }).join(", ");
    return "Signal two listeners " + view.session.code + ", listener " + view.session.seat.toUpperCase() + ": " + (heard || "nothing heard yet") + ".";
  }

  function hand(text) {
    var box = $("listen-text");
    box.value = text;
    box.focus();
    box.select();
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).catch(function () {});
  }

  function renderListeners() {
    var view = A.view;
    var seat = view && view.session.seat;
    $("listen-live").hidden = !seat;
    if (!seat) return;
    var left = view.pings_left;
    $("listen-you").textContent = "You are listener " + seat.toUpperCase() + " on " + view.session.code + ": " + left + (left === 1 ? " ping" : " pings") + " left of your " + view.board.budget + ".";
  }

  function join(code, seat) {
    A.leaveHeldPractice(code.toUpperCase(), function () {
      $("practice-controls").hidden = false;
      act({ action: "practice", code: code, seat: seat }, { slow: true });
    });
  }

  function listenNote(resp, req) {
    renderListeners();
    if (pending && req && req.action === "boot" && resp.view) {
      var invite = pending;
      pending = null;
      // Classic shows the panel; on Desktop it would be a window over the board, so it stays shut there.
      if (document.documentElement.getAttribute("data-layout") !== "pc") {
        $("listen-panel").hidden = false;
        $("listen-toggle-button").setAttribute("aria-expanded", "true");
      }
      setTimeout(function () { join(invite.code, invite.seat); }, 0);
    }
  }

  $("listen-toggle-button").addEventListener("click", function () {
    var panel = $("listen-panel");
    panel.hidden = !panel.hidden;
    $("listen-toggle-button").setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden) { startEngine(); renderListeners(); }
  });
  $("listen-start-button").addEventListener("click", function () {
    var mode = $("listen-preset").value;
    A.leaveHeldPractice(null, function () {
      $("practice-controls").hidden = false;
      $("listen-text").value = "";
      act({ action: "practice", mode: mode, seat: "a" }, { slow: true });
    });
  });
  $("listen-join-button").addEventListener("click", function () {
    var code = $("listen-code").value.trim();
    if (!code) { $("listen-code").focus(); return; }
    join(code, $("listen-seat").value);
  });
  $("listen-invite-button").addEventListener("click", function () {
    var other = A.view.session.seat === "a" ? "b" : "a";
    hand("Listen with me on Signal. You are listener " + other.toUpperCase() + ": " + inviteLink(A.view.session.code, other));
  });
  $("listen-readings-button").addEventListener("click", function () { hand(readingsText(A.view)); });

  // what the other parts use (see the File map in CLAUDE.md)
  A.listenNote = listenNote;
})();
