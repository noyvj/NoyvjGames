/* Overclock, part 6: the tutorial steps and the keyboard keys. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$;

  var TUTORIAL_STEPS = [
    { title: "Overclock", text: "Your ship fires whatever sits at the top of its Reactor Ring. No luck, nothing timed, nothing lost." },
    { selector: "#ring", title: "The ring", text: "Slot 1 fires, then everything turns one step. So you can see every future shot." },
    { selector: "#chart-panel", title: "Pick a sector", text: "Three fights each. Every sector is open from the start." },
    { title: "Refit first", text: "Before each fight, arrange your modules. An Amp boosts the module after it. Coolant makes its neighbours cheaper to overclock." },
    { title: "Read the enemy", text: "The enemy shows its next moves. Line up Shield for the big hits and weapons for the quiet turns." },
    { title: "Swap and overclock", text: "Each turn: swap neighbours (tap one, then the other), then maybe Overclock to fire twice. The line above Fire shows the result first." },
    { title: "Watch the heat", text: "Above 10 the reactor melts down. It hurts, but it is never the end." },
    { selector: "#shelf-panel", title: "Your modules", text: "Pick a slot, then a module to put there. Two of each at most." },
    { selector: "#tree-toggle-button", title: "Unlocks", text: "Every new medal gives a core. Spend cores on new modules and ships." },
    { selector: "#goals", title: "Three goals", text: "Always in view, in any order." },
    { title: "Ready", text: "Stuck? Ask for a suggestion. It never appears unless you press it." }
  ];
  A.TUTORIAL_STEPS = TUTORIAL_STEPS;
  A.initTutorial = function () {
    if (window.GameTutorial) window.GameTutorial.init(window.OVERCLOCK_PC_TUTORIAL_STEPS || TUTORIAL_STEPS, { gameId: "overclock" });
  };

  // A key does nothing while the game is not ready or something is in front of it, and never steals keys from a text field or a browser shortcut.
  function blocked(event) {
    if (!A.engine || !A.view || event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return true;
    var t = event.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return true;
    return Array.prototype.some.call(document.querySelectorAll('#tutorial-overlay, #opening-screen, [aria-modal="true"], .pc-window-frame'), function (node) {
      return node.getClientRects().length > 0;
    });
  }

  function focusedSlot() {
    var a = document.activeElement;
    return a && a.hasAttribute("data-slot") && $("ring").contains(a) ? Number(a.getAttribute("data-slot")) : null;
  }

  function onKey(event) {
    if (blocked(event)) return;
    var key = event.key.toLowerCase();
    if (A.view.phase === "cleared") return;
    var at = focusedSlot();
    if (at !== null && (key === "arrowright" || key === "arrowdown" || key === "arrowleft" || key === "arrowup")) {
      var n = A.ringSize();
      A.focusSlot((at + (key === "arrowright" || key === "arrowdown" ? 1 : n - 1)) % n);
      event.preventDefault();
      return;
    }
    if (key >= "1" && key <= "8" && Number(key) <= A.ringSize()) {
      A.pickSlot(Number(key) - 1);
      A.focusSlot(Number(key) - 1);
    } else if (key === "s") A.swapSelected();
    else if (key === "o") A.toggleOverclock();
    else if (key === "f") A.fire();
    else if (key === "u" && A.view.phase === "fight") A.send({ action: "reset_turn" });
    else if (key === "h") A.askHint();
    else if (key === "e" && A.view.phase === "refit") $("engage-button").click();
    else return;
    event.preventDefault();
  }

  A.wireHelp = function () {
    A.wirePanelToggle("info-page-toggle-button", "info-page-panel");
    document.addEventListener("keydown", onKey);
  };
})();
