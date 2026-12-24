/* Continuum, phone layout -- R4-COMO-3: a bottom tab bar (City, Research, Look back, Log), so the big game fits
 * four tabs. Active only on a narrow screen and never on the Desktop page. While the tutorial is showing, every
 * panel stays visible (its steps point at panels from all four tabs). Arrow keys move along the tabs.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  const media = window.matchMedia("(max-width: 640px)");
  const TABS = [["city", "City", "\ud83c\udfd9"], ["research", "Research", "\ud83d\udd2c"],
    ["lookback", "Look back", "\u23f3"], ["log", "Log", "\ud83d\udcdc"]];
  const listeners = [];
  let tab = "city";
  let bar = null;

  function tutorialOpen() {
    const overlay = document.getElementById("tutorial-overlay");
    return !!overlay && !overlay.hidden;
  }

  function apply() {
    const phone = media.matches;
    document.body.classList.toggle("cx-phone", phone);
    if (phone && !tutorialOpen()) document.body.dataset.cxTab = tab;
    else delete document.body.dataset.cxTab;
    if (bar) {
      bar.hidden = !phone;
      bar.querySelectorAll("[role=tab]").forEach((b) => {
        const on = b.dataset.tab === tab;
        b.setAttribute("aria-selected", on ? "true" : "false");
        b.tabIndex = on ? 0 : -1;
      });
    }
    listeners.forEach((fn) => fn());
  }

  function select(name) {
    tab = name;
    apply();
    window.scrollTo(0, 0);
  }

  function build() {
    bar = UI.el("nav", "cx-tabbar");
    bar.id = "cx-tabbar";
    bar.setAttribute("role", "tablist");
    bar.setAttribute("aria-label", "Game sections");
    TABS.forEach(([id, label, icon]) => {
      const b = UI.button("", () => select(id), "cx-tab");
      b.dataset.tab = id;
      b.id = "cx-tab-" + id;
      b.setAttribute("role", "tab");
      const mark = UI.el("span", "cx-tab-icon", icon);
      mark.setAttribute("aria-hidden", "true");
      b.append(mark, UI.el("span", null, label));
      bar.appendChild(b);
    });
    bar.addEventListener("keydown", (e) => {
      const at = TABS.findIndex((t) => t[0] === tab);
      const step = { ArrowRight: 1, ArrowLeft: -1, Home: -at, End: TABS.length - 1 - at }[e.key];
      if (step === undefined) return;
      e.preventDefault();
      select(TABS[(at + step + TABS.length) % TABS.length][0]);
      bar.querySelector("[aria-selected=true]").focus();
    });
    document.body.appendChild(bar);
  }

  // The tutorial appends its overlay to <body> and later hides it: watch both.
  let watched = null;
  const overlayWatch = new MutationObserver(apply);
  new MutationObserver(() => {
    const overlay = document.getElementById("tutorial-overlay");
    if (overlay === watched) return;
    watched = overlay;
    overlayWatch.disconnect();
    if (overlay) overlayWatch.observe(overlay, { attributes: true, attributeFilter: ["hidden"] });
    apply();
  }).observe(document.body, { childList: true });

  build();
  apply();
  media.addEventListener("change", apply);

  window.ContinuumPhone = {
    active: () => media.matches,
    tab: () => tab,
    tutorialOpen,
    select,
    onChange: (fn) => listeners.push(fn),
    refresh: apply,
  };
})();
