// R4-THMO-3: the scientist's log as a phone inbox. Swipe a card sideways to mark it read (its tick button does the
// same for a tap or the keyboard); the unread count shows on the log's heading and on the bottom bar's log tab. The
// game (thaw_sciencelog.py) owns which entries are read: this file only presses the card's own button.
(function () {
  "use strict";
  var list = document.getElementById("science-log-list");
  var details = document.getElementById("science-log-details");
  var unread = document.getElementById("science-log-unread");
  var badge = document.getElementById("log-tab-badge");
  var tab = document.getElementById("focus-dot-log");
  var showButton = document.getElementById("log-show-read");
  var allButton = document.getElementById("log-mark-all-read");
  var status = document.getElementById("log-status");
  if (!list || !details || !unread || !badge || !tab || !showButton || !allButton) return;
  var root = document.documentElement;
  var phone = window.matchMedia("(max-width: 600px)");

  function isPhone() {
    return phone.matches && root.getAttribute("data-layout") !== "pc";
  }

  function count() {
    var n = parseInt(unread.textContent, 10);
    return n > 0 ? n : 0;
  }

  function paintBadge() {
    var n = count();
    badge.hidden = !n;
    badge.textContent = n ? String(n) : "";
    tab.setAttribute("aria-label", "Open the scientist's log" + (n ? ", " + n + " unread" : ", nothing unread"));
  }
  new MutationObserver(paintBadge).observe(unread, { childList: true, characterData: true, subtree: true });
  paintBadge();

  tab.addEventListener("click", function () {
    // The log lives in Region A's status panel, so a region tab that hides it gives way to "All".
    if (window.ThawFocus && ["b", "c", "d"].indexOf(window.ThawFocus.get()) >= 0) window.ThawFocus.set("all");
    details.open = true;
    details.scrollIntoView({ block: "start" });
    details.querySelector("summary").focus({ preventScroll: true });
  });

  showButton.addEventListener("click", function () {
    var on = !details.hasAttribute("data-show-read");
    if (on) details.setAttribute("data-show-read", ""); else details.removeAttribute("data-show-read");
    showButton.setAttribute("aria-pressed", on ? "true" : "false");
    showButton.textContent = on ? "Hide read entries" : "Show read entries";
  });

  function say(prefix) {
    if (status) status.textContent = prefix + " " + (count() ? count() + " unread." : "All caught up.");
  }

  allButton.addEventListener("click", function () {
    // Each press redraws the list, so look the next unread card up again every time.
    var guard = 100;
    var next;
    while (guard-- > 0 && (next = list.querySelector(".log-read-button[aria-pressed='false']"))) next.click();
    say("Marked read.");
  });

  var card = null, startX = 0, startY = 0, dx = 0;

  function settle() {
    if (card) {
      card.style.transform = "";
      card.style.opacity = "";
    }
    card = null;
    dx = 0;
  }

  list.addEventListener("touchstart", function (event) {
    settle();
    if (!isPhone() || event.touches.length !== 1 || event.target.closest("button")) return;
    var target = event.target.closest(".log-entry");
    if (!target || target.classList.contains("log-entry--read")) return;
    card = target;
    startX = event.touches[0].clientX;
    startY = event.touches[0].clientY;
  }, { passive: true });

  list.addEventListener("touchmove", function (event) {
    if (!card || event.touches.length !== 1) return;
    var moveX = event.touches[0].clientX - startX;
    var moveY = event.touches[0].clientY - startY;
    if (Math.abs(moveY) > Math.abs(moveX) && Math.abs(moveY) > 12) {
      settle(); // a scroll, not a swipe
      return;
    }
    dx = moveX;
    card.style.transform = "translateX(" + dx + "px)";
    card.style.opacity = String(Math.max(0.3, 1 - Math.abs(dx) / 260));
  }, { passive: true });

  list.addEventListener("touchend", function () {
    var button = card && Math.abs(dx) >= 80 ? card.querySelector(".log-read-button") : null;
    settle();
    if (button) {
      button.click();
      say("Marked read.");
    }
  }, { passive: true });
  list.addEventListener("touchcancel", settle, { passive: true });
})();
