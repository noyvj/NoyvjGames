/* Continuum, phone layout -- the bottom sheet for one building (R4-COMO-1, also used by the flat map, R4-COMO-6):
 * what it does, the next upgrade, and buttons to build, assign or remove a worker, study its research and look back.
 * The handle button changes its height (half or full); Escape or the close button puts it away.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  let sheet = null, body = null, grip = null, titleEl = null;
  let shown = null; // station id, or "list"
  let research = false;
  let opener = null;

  function build() {
    if (sheet) return;
    sheet = UI.el("div", "cx-sheet");
    sheet.id = "cx-sheet";
    sheet.setAttribute("role", "dialog");
    sheet.setAttribute("aria-labelledby", "cx-sheet-title");
    sheet.hidden = true;
    grip = UI.button("", () => {
      const full = sheet.classList.toggle("cx-sheet--full");
      grip.setAttribute("aria-expanded", full ? "true" : "false");
    }, "cx-sheet-grip");
    grip.setAttribute("aria-label", "Make the sheet taller or shorter");
    grip.setAttribute("aria-expanded", "false");
    const head = UI.el("div", "cx-sheet-head");
    titleEl = UI.el("h2");
    titleEl.id = "cx-sheet-title";
    const close = UI.button("\u2715", hide, "cx-close");
    close.id = "cx-sheet-close";
    close.setAttribute("aria-label", "Close");
    head.append(titleEl, close);
    body = UI.el("div", "cx-sheet-body");
    sheet.append(grip, head, body);
    sheet.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") hide(); });
    document.body.appendChild(sheet);
  }

  function hide() {
    if (!sheet || sheet.hidden) return;
    sheet.hidden = true;
    shown = null;
    if (opener && document.contains(opener) && UI.visible(opener)) opener.focus({ preventScroll: true });
  }

  function reveal() {
    if (sheet.hidden) {
      opener = document.activeElement;
      sheet.classList.remove("cx-sheet--full");
      grip.setAttribute("aria-expanded", "false");
      sheet.hidden = false;
      sheet.querySelector("#cx-sheet-close").focus({ preventScroll: true });
    }
  }

  function act(action) {
    UI.toast(UI.call("inspect_action", shown, action));
    draw();
  }

  function draw() {
    if (!sheet || !shown) return;
    body.textContent = "";
    if (shown === "list") return drawList();
    const data = UI.json("inspect_building", shown);
    if (!data) return hide();
    titleEl.textContent = data.emoji + " " + data.name;
    body.appendChild(UI.el("p", null, data.facts.join(" \u00b7 ")));
    const lines = (heading, items) => {
      body.appendChild(UI.el("h3", null, heading));
      const ul = UI.el("ul", "cx-lines");
      items.forEach((i) => ul.appendChild(UI.el("li", null, i)));
      body.appendChild(ul);
    };
    if (data.kind !== "town") lines("Output now", data.output.length ? data.output : ["Nothing yet: build it or staff it."]);
    if (data.next_title) lines("Next upgrade", [data.next_title, ...data.next]);
    const actions = UI.el("div", "cx-sheet-actions");
    const add = (label, onPick, off) => {
      const b = UI.button(label, onPick);
      b.disabled = !!off;
      actions.appendChild(b);
    };
    if (data.has_building) add("Build (" + data.cost + ")", () => act("build"), !data.can_build);
    if (data.has_role) {
      add("Assign worker", () => act("assign"), !data.can_assign);
      add("Remove worker", () => act("unassign"), !data.can_unassign);
    }
    add(research ? "Hide research" : "Show its research", () => { research = !research; draw(); });
    add("Look back", () => {
      const id = "revisit-" + data.era + "-button";
      if (!document.getElementById(id)) { UI.toast("Look back opens once you have left the " + data.era_label + " era."); return; }
      hide();
      window.ContinuumPhone.select("lookback");
      const button = document.getElementById(id);
      if (button) button.focus();
    });
    body.appendChild(actions);
    if (research) drawResearch();
  }

  function drawResearch() {
    const rows = UI.json("inspect_research", shown) || [];
    if (!rows.length) body.appendChild(UI.el("p", "cx-dim", "No research improves this building yet."));
    rows.forEach((row) => {
      const line = UI.el("div", "cx-row");
      const text = UI.el("div");
      text.appendChild(UI.el("strong", null, row.name));
      text.appendChild(UI.el("div", "cx-dim", row.effect + ". " +
        (row.status === "known" ? "Already known" : row.status === "locked" ? row.reason : row.cost + " knowledge")));
      line.appendChild(text);
      if (row.status === "available") {
        const study = UI.button("Study", () => { UI.toast(UI.call("inspect_study", row.id)); draw(); });
        study.disabled = !row.affordable;
        line.appendChild(study);
      }
      body.appendChild(line);
    });
  }

  function drawList() {
    titleEl.textContent = "Buildings";
    (UI.json("inspect_station_list") || []).forEach((station) => {
      const b = UI.button(station.emoji + " " + station.name + " \u00b7 " + station.text, () => show(station.id), "secondary cx-sheet-item");
      body.appendChild(b);
    });
  }

  function show(id) {
    build();
    if (shown !== id) research = false;
    shown = id;
    reveal();
    draw();
    body.scrollTop = 0;
  }

  UI.ready(() => UI.onRender(() => { if (sheet && !sheet.hidden) draw(); }));
  window.ContinuumSheet = { show, showList: () => show("list"), hide, isOpen: () => !!sheet && !sheet.hidden };
})();
