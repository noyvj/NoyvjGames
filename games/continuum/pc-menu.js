/* Continuum, Desktop page only -- R4-COPC-3: a right-click menu on every building: Upgrade, Assign workers, Show its
 * research and Look back. It opens on a right-click on a chip or on the 3D model (a right-drag still pans), and on
 * the keyboard with the Menu key or Shift+F10 on a focused building. Arrows move, Enter chooses, Escape closes.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  let menu = null;
  let target = null; // {id, returnTo}

  function ensureMenu() {
    if (menu) return menu;
    menu = UI.el("div", "cx-menu");
    menu.id = "cx-building-menu";
    menu.setAttribute("role", "menu");
    menu.hidden = true;
    menu.addEventListener("contextmenu", (e) => e.preventDefault());
    menu.addEventListener("keydown", (e) => {
      e.stopPropagation();
      const items = [...menu.querySelectorAll("[role=menuitem]")];
      const at = items.indexOf(document.activeElement);
      const go = (i) => { e.preventDefault(); items[(i + items.length) % items.length].focus(); };
      if (e.key === "ArrowDown") go(at + 1);
      else if (e.key === "ArrowUp") go(at - 1);
      else if (e.key === "Home") go(0);
      else if (e.key === "End") go(items.length - 1);
      else if (e.key === "Tab") { e.preventDefault(); close(true); }
    });
    document.body.appendChild(menu);
    return menu;
  }

  function close(restore) {
    if (!menu || menu.hidden) return;
    menu.hidden = true;
    const back = target && target.returnTo;
    target = null;
    if (restore && back && document.contains(back)) back.focus({ preventScroll: true });
  }

  function item(label, onPick, disabled, why) {
    const b = UI.button(label, () => {
      if (b.getAttribute("aria-disabled") === "true") { UI.toast(why); return; }
      onPick();
    }, "cx-menu-item");
    b.setAttribute("role", "menuitem");
    b.tabIndex = -1;
    if (disabled) { b.setAttribute("aria-disabled", "true"); b.title = why || ""; }
    return b;
  }

  function act(id, action) {
    close(true);
    UI.toast(UI.call("inspect_action", id, action));
  }

  function research(source, id, heading) {
    const win = UI.dialog({ id: "cx-research-window", title: "Research" });
    win.title.textContent = heading;
    draw();
    win.open();
    function draw() {
      const rows = UI.json(source, id) || [];
      win.body.textContent = "";
      if (!rows.length) win.body.appendChild(UI.el("p", "cx-dim", "No research improves this building yet."));
      rows.forEach((row) => {
        const line = UI.el("div", "cx-row");
        const text = UI.el("div");
        text.appendChild(UI.el("strong", null, row.name + " · " + row.era));
        const state = row.status === "known" ? "Already known" : row.status === "locked" ? row.reason : row.cost + " knowledge";
        text.appendChild(UI.el("div", "cx-dim", row.effect + ". " + state));
        line.appendChild(text);
        if (row.status === "available") {
          const study = UI.button("Study (" + row.cost + ")", () => { UI.toast(UI.call("inspect_study", row.id)); draw(); });
          study.disabled = !row.affordable;
          if (!row.affordable) study.title = "Not enough knowledge yet";
          line.appendChild(study);
        }
        win.body.appendChild(line);
      });
    }
  }

  function lookBack(data) {
    close(false);
    openRevisit(data.era, data.era_label);
  }

  function openRevisit(era, label) {
    const id = "revisit-" + era + "-button";
    if (!document.getElementById(id)) {
      UI.toast("Look back opens once you have left the " + label + " era.");
      return;
    }
    const opener = document.getElementById("pc-open-pc-log-panel"); // the Log window holds Look Back
    if (opener) opener.click();
    const button = document.getElementById(id);
    if (button) button.focus();
  }

  function open(id, x, y, returnTo) {
    const data = UI.json("inspect_building", id);
    if (!data) return;
    if (window.ContinuumCards) window.ContinuumCards.hide();
    ensureMenu();
    menu.textContent = "";
    target = { id, returnTo };
    menu.setAttribute("aria-label", data.name + " actions");
    menu.appendChild(UI.el("p", "cx-menu-title", data.emoji + " " + data.name));
    if (data.has_building) {
      menu.appendChild(item("Upgrade: build one more (" + data.cost + ")", () => act(id, "build"), !data.can_build, "Not enough materials."));
    }
    if (data.has_role) {
      menu.appendChild(item("Assign a worker", () => act(id, "assign"), !data.can_assign, "Nobody is idle."));
      menu.appendChild(item("Remove a worker", () => act(id, "unassign"), !data.can_unassign, "Nobody is working there."));
    }
    menu.appendChild(item("Show its research", () => { close(false); research("inspect_research", id, "Research for " + data.name); }));
    menu.appendChild(item("Look back", () => lookBack(data)));
    menu.hidden = false;
    const w = menu.offsetWidth, h = menu.offsetHeight;
    menu.style.left = Math.max(8, Math.min(x, window.innerWidth - w - 8)) + "px";
    menu.style.top = Math.max(8, Math.min(y, window.innerHeight - h - 8)) + "px";
    const first = menu.querySelector("[role=menuitem]");
    if (first) first.focus();
  }

  function chipOf(node) { return node && node.closest ? node.closest("#hamlet-chips .hamlet-chip") : null; }

  function openForChip(chip, x, y, returnTo) {
    open(chip.getAttribute("data-station"), x, y, returnTo || chip.querySelector(".hamlet-main"));
  }

  document.addEventListener("contextmenu", (e) => {
    const chip = chipOf(e.target);
    if (!chip) return;
    e.preventDefault();
    let x = e.clientX, y = e.clientY;
    if (!x && !y) { const box = chip.getBoundingClientRect(); x = box.left; y = box.bottom; }
    openForChip(chip, x, y, e.target.closest("button"));
  });

  document.addEventListener("keydown", (e) => {
    if (menu && !menu.hidden && e.key === "Escape") {
      e.__pcMenuOpened = true;
      e.preventDefault();
      e.stopImmediatePropagation();
      close(true);
      return;
    }
    if (e.key === "ContextMenu" || (e.shiftKey && e.key === "F10")) {
      const chip = chipOf(document.activeElement);
      if (!chip) return;
      e.preventDefault();
      const box = chip.getBoundingClientRect();
      openForChip(chip, box.left, box.bottom, document.activeElement);
    }
  }, true);

  document.addEventListener("pointerdown", (e) => {
    if (menu && !menu.hidden && !menu.contains(e.target)) close(false);
  }, true);
  window.addEventListener("blur", () => close(false));
  window.addEventListener("resize", () => close(false));

  // A right-click on the 3D model: only when the pointer did not move (a right-drag pans the camera).
  let down = null;
  UI.ready(() => {
    const container = document.getElementById("visual3d-container");
    if (!container) return;
    container.addEventListener("pointerdown", (e) => { down = e.button === 2 ? { x: e.clientX, y: e.clientY } : null; });
    window.addEventListener("pointerup", (e) => {
      const start = down;
      down = null;
      if (!start || e.button !== 2 || Math.hypot(e.clientX - start.x, e.clientY - start.y) > 5) return;
      const id = pickStation(e.clientX, e.clientY);
      if (id) open(id, e.clientX, e.clientY, document.getElementById("hamlet-" + id + "-main"));
    });
  });

  function pickStation(x, y) {
    const scene = window.ContinuumScene;
    const hamlet = window.ContinuumHamlet;
    const hit = scene && hamlet && hamlet.buildings && scene.pick(x, y, hamlet.buildings());
    return hit && hit.userData ? hit.userData.stationId || null : null;
  }

  window.ContinuumMenu = {
    open,
    close: () => close(false),
    pickStation,
    study: (nodeId, name) => research("inspect_node", nodeId, name),
    openRevisit,
  };
})();
