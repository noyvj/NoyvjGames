/* R4-PA: the "More to do" panel. A small goals strip sits at the top of the status column; the rest opens in one
   dialog with tabs. All rules are in aftermath_extras.py; this file only draws and calls them. */
(function () {
  "use strict";
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = "extras.css";
  document.head.appendChild(link);

  const V = window.AftermathViews;
  const status = document.getElementById("status");
  if (!V || !status) return;
  const el = V.el, button = V.button;

  let state = null;
  let current = null;
  let opener = null;
  const tabs = [];

  const strip = el("div", "af-goals");
  strip.id = "af-goals";
  status.insertBefore(strip, status.firstChild);

  const overlay = el("div", "af-more-overlay");
  overlay.hidden = true;
  const dialog = el("div", "af-more");
  dialog.id = "af-more";
  dialog.setAttribute("role", "dialog");
  dialog.setAttribute("aria-modal", "true");
  dialog.setAttribute("aria-label", "More to do");
  const head = el("div", "af-more-head");
  head.appendChild(el("h2", "", "More to do"));
  head.appendChild(button("secondary af-more-close", "Close", close));
  const tabBar = el("div", "af-more-tabs");
  tabBar.setAttribute("role", "tablist");
  const body = el("div", "af-more-body");
  body.setAttribute("role", "tabpanel");
  const say = el("p", "af-more-say");
  say.setAttribute("role", "status");
  say.setAttribute("aria-live", "polite");
  dialog.append(head, tabBar, say, body);
  overlay.appendChild(dialog);
  document.body.appendChild(overlay);

  const api = {
    // tab = {id, label, draw(body, state)}; label may change with the state (badge(state) returns extra text).
    addTab: function (tab) { tabs.push(tab); },
    open: open,
    say: function (text) { say.textContent = text || ""; },
    refresh: refresh,
    state: function () { return state; },
    // Run one Python action (it returns a JSON {ok, text}), show its words and redraw.
    act: function (name) {
      const raw = V.call.apply(V, arguments);
      if (!raw) return null;
      const result = JSON.parse(raw);
      api.say(result.text);
      refresh();
      return result;
    },
  };
  window.AftermathExtras = api;

  function open(tabId) {
    if (overlay.hidden) opener = document.activeElement;
    current = tabId || current || (tabs[0] && tabs[0].id);
    overlay.hidden = false;
    api.say("");
    draw();
    const selected = tabBar.querySelector('[aria-selected="true"]');
    if (selected) selected.focus();
  }

  function close() {
    overlay.hidden = true;
    if (opener && opener.focus) opener.focus();
  }

  overlay.addEventListener("click", function (event) { if (event.target === overlay) close(); });
  overlay.addEventListener("keydown", function (event) {
    event.stopPropagation(); // the game's own hotkeys wait while this panel is open
    if (event.key === "Escape") { close(); return; }
    if (event.key !== "Tab") return;
    const nodes = Array.prototype.filter.call(
      dialog.querySelectorAll("button, [href], input, select, summary, [tabindex]:not([tabindex='-1'])"),
      function (n) { return !n.disabled && n.getClientRects().length > 0; });
    if (!nodes.length) return;
    const first = nodes[0], last = nodes[nodes.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });

  function drawStrip() {
    strip.textContent = "";
    state.goals.forEach(function (goal) {
      const item = el("button", "af-goal" + (goal.done ? " af-goal--done" : ""));
      item.type = "button";
      item.title = goal.next;
      item.setAttribute("aria-label", goal.label + " goal: level " + goal.level + " of " + goal.of
        + ". Unlocks " + goal.reward + ". " + goal.next);
      item.appendChild(el("span", "af-goal-name", goal.label + " " + goal.level + "/" + goal.of));
      item.appendChild(el("span", "af-goal-reward", (goal.done ? "✓ " : "→ ") + goal.reward));
      const bar = el("span", "af-goal-bar");
      bar.style.setProperty("--fill", Math.round(100 * goal.level / goal.of) + "%");
      item.appendChild(bar);
      item.addEventListener("click", function () { open("goals"); });
      strip.appendChild(item);
    });
    const more = button("secondary af-more-open", "More to do", function () { open(); });
    strip.appendChild(more);
  }

  function draw() {
    if (overlay.hidden || !state) return;
    const focusKey = document.activeElement && dialog.contains(document.activeElement)
      ? document.activeElement.getAttribute("data-key") : null;
    tabBar.textContent = "";
    tabs.forEach(function (tab) {
      const node = button("secondary af-tab", tab.label + (tab.badge ? tab.badge(state) : ""), function () {
        current = tab.id;
        api.say("");
        draw();
        const again = tabBar.querySelector('[aria-selected="true"]');
        if (again) again.focus();
      });
      node.setAttribute("role", "tab");
      node.setAttribute("aria-selected", String(tab.id === current));
      tabBar.appendChild(node);
    });
    body.textContent = "";
    const active = tabs.find(function (t) { return t.id === current; });
    if (active) active.draw(body, state);
    if (focusKey) {
      const node = dialog.querySelector('[data-key="' + focusKey + '"]');
      if (node && !node.disabled) node.focus();
    }
  }

  function refresh() {
    const raw = V.call("extras_state");
    if (!raw) return;
    state = JSON.parse(raw);
    drawStrip();
    draw();
  }

  api.addTab({
    id: "goals",
    label: "Goals",
    draw: function (host, data) {
      host.appendChild(el("p", "", "Three goals, in any order. Each skill you own counts one level, and so does each rank it earns by being used."));
      const list = el("ul", "af-list");
      data.goals.forEach(function (goal) {
        const row = el("li", "");
        row.appendChild(el("strong", "", goal.label + ": level " + goal.level + " of " + goal.of + " (" + goal.reward + ")"));
        row.appendChild(el("span", "", goal.next));
        list.appendChild(row);
      });
      host.appendChild(list);
    },
  });

  V.onUpdate(function () { refresh(); });
  refresh();
})();
