/*
 * Movie shelf, the shelves arranged by hand: the list of them, one shelf with its films and decorations,
 * adding to it, moving things along it, and "put on a shelf" from a film's card or from search.
 * Names and titles are only ever written with textContent.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const { el, $, button } = Shelf;
  const PREVIEW = 30, FOUND = 40;

  let shelves = [], decorations = [];
  let shelfId = 0, loadRun = 0, arranging = false, pickedEntry = 0, panel = "", library = null, sorter = null;

  const current = () => shelves.find((s) => s.id === shelfId) || null;
  const decorName = (key) => (decorations.find((d) => d.key === key) || { name: "Decoration" }).name;
  const nameOf = (entry) => (entry.item ? entry.item.title : decorName(entry.decoration));
  const things = (s) => {
    const films = s.entries.filter((e) => e.item).length, rest = s.entries.length - films;
    return films + (films === 1 ? " film" : " films") + (rest ? ", " + rest + (rest === 1 ? " decoration" : " decorations") : "");
  };

  /* Changes are sent one after another, so two quick ones cannot arrive the wrong way round. */
  let chain = Promise.resolve();
  function send(path, opts) {
    const next = chain.then(() => Shelf.api(path, opts));
    chain = next.catch(() => {});
    return next;
  }

  Shelf.shelfSend = send;

  async function read() {
    await chain;
    const data = await Shelf.api("/custom");
    shelves = data.shelves;
    decorations = data.decorations;
    const fresh = decorations.filter((d) => d.new).map((d) => d.name);
    if (fresh.length) Shelf.toast("New decoration" + (fresh.length > 1 ? "s" : "") + " unlocked: " + fresh.join(", "));
  }

  // ------------------------------------------------------------------------------------ the list of shelves

  function preview(entry) {
    if (entry.decoration) return el("span", { class: "slot slot-decor" }, Shelf.decor(entry.decoration));
    const film = entry.item;
    const art = Shelf.posterUrl(film.poster_path, "w92");
    return el("span", { class: "slot" + (film.status === "seen" ? "" : " unseen") },
      art ? el("img", { src: art, alt: "", loading: "lazy", draggable: "false" }) : el("span", { class: "slot-title" }, film.title));
  }

  function row(s, index) {
    const move = (step) => async () => {
      const at = shelves.indexOf(s), to = at + step;
      if (to < 0 || to >= shelves.length) return;
      shelves.splice(at, 1);
      shelves.splice(to, 0, s);
      drawList();
      const again = document.querySelector('#mine-list [data-shelf="' + s.id + '"] [data-step="' + step + '"]');
      if (again && !again.disabled) again.focus();
      try { await send("/custom/order", { method: "PUT", json: { ids: shelves.map((x) => x.id) } }); }
      catch (e) { Shelf.toast(e.message); loadList(); }
    };
    return el("li", { class: "set", "data-shelf": s.id },
      el("div", { class: "mine-head" },
        el("a", { class: "set-head", href: "#custom/" + s.id, "aria-label": "Open the shelf " + s.name },
          el("h3", {}, s.name), el("span", { class: "muted set-count" }, things(s))),
        button("↑", move(-1), { "aria-label": "Move " + s.name + " up", "data-step": -1, disabled: index === 0 }),
        button("↓", move(1), { "aria-label": "Move " + s.name + " down", "data-step": 1, disabled: index === shelves.length - 1 })),
      el("a", { class: "lane lane-link", href: "#custom/" + s.id, tabindex: "-1", "aria-hidden": "true" },
        s.entries.slice(0, PREVIEW).map(preview)));
  }

  function drawList() {
    $("mine-count").textContent = shelves.length || "";
    $("mine-note").textContent = shelves.length ? "" : "No shelves of your own yet. Name one above, for example a series and its decorations.";
    $("mine-list").replaceChildren(...shelves.map(row));
  }

  async function loadList() {
    const run = ++loadRun;
    if (!$("mine-list").firstChild) $("mine-note").textContent = "Loading…";
    try {
      await read();
      if (run === loadRun) drawList();
    } catch (e) { if (run === loadRun) { $("mine-note").textContent = ""; Shelf.problem(e, loadList); } }
  }

  async function makeShelf(name) {
    const made = await send("/custom", { method: "POST", json: { name } });
    return { id: made.id, name: made.name, entries: [], films: 0, entry_id: null };
  }

  // ------------------------------------------------------------------------------------ one shelf

  function piece(entry) {
    let node;
    if (entry.item) {
      node = Shelf.spine(entry.item);
      if (entry.item.status !== "seen") {
        node.classList.add("unseen");
        node.style.backgroundColor = node.style.color = "";
        node.setAttribute("aria-label", node.getAttribute("aria-label") + ", not seen");
      }
    } else {
      node = el("button", { type: "button", class: "decor", "aria-label": decorName(entry.decoration), title: decorName(entry.decoration) },
        Shelf.decor(entry.decoration));
    }
    node.classList.add("piece");
    node.dataset.entry = entry.id;
    return node;
  }

  /* A tap opens a film, or while arranging picks it out. Listening on the shelf, before the spine does. */
  function tapped(e) {
    const node = e.target.closest(".piece");
    if (!node) return;
    const entry = current().entries.find((x) => x.id === Number(node.dataset.entry));
    if (!entry || (!arranging && entry.item)) return;
    e.stopPropagation();
    e.preventDefault();
    if (!arranging) setArranging(true);
    pickedEntry = entry.id;
    markPicked();
  }

  function markPicked() {
    const s = current();
    const entry = s && s.entries.find((x) => x.id === pickedEntry);
    for (const node of $("case").querySelectorAll(".piece")) {
      const on = arranging && Number(node.dataset.entry) === pickedEntry;
      node.classList.toggle("picked", on);
      if (arranging) node.setAttribute("aria-pressed", String(on)); else node.removeAttribute("aria-pressed");
    }
    // The buttons show once something is picked out, so they do not cover the shelf while dragging.
    $("arrange-bar").hidden = !arranging || !entry || Shelf.current !== "custom";
    $("arrange-text").textContent = entry ? nameOf(entry) : "";
    const at = entry ? s.entries.indexOf(entry) : -1;
    for (const b of $("arrange-bar").querySelectorAll("[data-move]")) {
      b.disabled = !entry || (["start", "left"].includes(b.dataset.move) ? at === 0 : ["end", "right"].includes(b.dataset.move) && at === s.entries.length - 1);
    }
  }

  function setArranging(on) {
    arranging = on;
    if (!on) pickedEntry = 0;
    if (sorter) sorter.cancel();
    $("case").classList.toggle("arranging", on);
    $("view-custom").classList.toggle("arranging", on);
    $("arrange-toggle").setAttribute("aria-pressed", String(on));
    $("arrange-toggle").textContent = on ? "Done arranging" : "Arrange";
    $("arrange-help").hidden = !on;
    markPicked();
  }

  function drawCase() {
    const s = current();
    if (!s) return;
    const box = $("case");
    const focused = box.contains(document.activeElement) && document.activeElement.dataset.entry;
    $("h-custom").textContent = s.name;
    $("custom-count").textContent = things(s);
    $("case-empty").hidden = s.entries.length > 0;
    if (sorter) sorter.cancel();
    box.replaceChildren(...s.entries.map(piece));
    Shelf.watchSpines(box);
    markPicked();
    if (focused) { const node = box.querySelector('[data-entry="' + focused + '"]'); if (node) node.focus({ preventScroll: true }); }
  }

  /* The order on screen has changed: keep it, and send it. */
  async function saveOrder() {
    const s = current();
    const ids = [...$("case").querySelectorAll(".piece")].map((n) => Number(n.dataset.entry));
    s.entries = ids.map((id) => s.entries.find((e) => e.id === id)).filter(Boolean);
    markPicked();
    $("custom-note").textContent = "";
    try { await send("/custom/" + s.id + "/order", { method: "PUT", json: { ids }, keepalive: true }); }
    catch (e) { $("custom-note").textContent = "The new order was not saved. " + e.message; }
  }

  function move(how) {
    const s = current();
    const at = s ? s.entries.findIndex((e) => e.id === pickedEntry) : -1;
    if (at < 0) return;
    const to = how === "start" ? 0 : how === "end" ? s.entries.length - 1 : at + (how === "left" ? -1 : 1);
    if (to < 0 || to >= s.entries.length || to === at) return;
    const box = $("case"), nodes = [...box.querySelectorAll(".piece")];
    const node = nodes[at], hadFocus = document.activeElement === node;
    box.insertBefore(node, to > at ? nodes[to].nextSibling : nodes[to]);
    if (hadFocus) node.focus({ preventScroll: true });
    node.scrollIntoView({ block: "nearest" });
    $("arrange-said").textContent = nameOf(s.entries[at]) + " is now " + (to + 1) + " of " + s.entries.length + ".";
    saveOrder();
  }

  async function takeOff(entryId) {
    const s = current();
    const at = s.entries.findIndex((e) => e.id === entryId);
    if (at < 0) return;
    const [gone] = s.entries.splice(at, 1);
    pickedEntry = s.entries.length ? s.entries[Math.min(at, s.entries.length - 1)].id : 0;
    drawCase();
    drawPanel();
    try {
      await send("/custom/" + s.id + "/entries/" + gone.id, { method: "DELETE" });
      Shelf.toast("Taken off: " + nameOf(gone));
    } catch (e) { Shelf.toast(e.message); loadShelf(shelfId); }
  }

  async function addDecoration(key) {
    const s = current();
    try {
      const out = await send("/custom/" + s.id + "/decorations", { method: "POST", json: { decoration: key } });
      s.entries.push({ id: out.entry_id, decoration: out.decoration });
      drawCase();
      Shelf.toast("Added to the end: " + decorName(key));
    } catch (e) { Shelf.toast(e.message); }
  }

  // ------------------------------------------------------------------------------------ the two panels

  function showPanel(name) {
    panel = panel === name ? "" : name;
    drawPanel();
    if (panel === "films") loadLibrary();
    if (panel === "bulk") Shelf.bulkPanel($("bulk-panel"), shelfId, () => { panel = ""; drawPanel(); });
  }

  async function loadLibrary() {
    const run = loadRun;
    try {
      const lists = await Promise.all(["seen", "want"].map((list) => Shelf.api("/items", { params: { list } })));
      if (run !== loadRun) return;
      library = lists.flatMap((l) => l.items);
      drawFound();
    } catch (e) { $("add-note").textContent = e.message; }
  }

  function drawFound() {
    const s = current();
    if (!s || !library) return;
    const words = $("add-find").value.trim().toLocaleLowerCase();
    const on = new Map(s.entries.filter((e) => e.item).map((e) => [e.item.id, e.id]));
    const found = library.filter((m) => !words || m.title.toLocaleLowerCase().includes(words));
    $("add-note").textContent = !library.length ? "Nothing on your lists yet. Search finds any film."
      : !found.length ? "No film on your lists has that in its title. Search finds any film."
        : found.length > FOUND ? "Showing " + FOUND + " of " + found.length + ". Type part of a title to narrow it." : "";
    $("add-list").replaceChildren(...found.slice(0, FOUND).map((m) => el("li", {},
      el("span", {}, m.title + " (" + Shelf.yearText(m) + ")" + (m.status === "want" ? " · to watch" : "")),
      button(on.has(m.id) ? "✓ On it" : "Add", () => toggleFilm(m), {
        "aria-pressed": String(on.has(m.id)), "data-item": m.id,
        "aria-label": (on.has(m.id) ? "Take off " : "Add ") + m.title, class: "chip",
      }))));
  }

  const busy = new Set();
  async function toggleFilm(film) {
    const s = current();
    if (busy.has(film.id)) return;
    const there = s.entries.find((e) => e.item && e.item.id === film.id);
    busy.add(film.id);
    try {
      if (there) await takeOff(there.id);
      else {
        const out = await send("/custom/" + s.id + "/items", { method: "POST", json: { item_id: film.id } });
        s.entries.push({ id: out.entry_id, item: out.item });
        drawCase();
        drawFound();
      }
      const again = document.querySelector('#add-list [data-item="' + film.id + '"]');
      if (again) again.focus({ preventScroll: true });
    } catch (e) { Shelf.toast(e.message); }
    busy.delete(film.id);
  }

  function decoration(d) {
    return el("li", { class: "decor-choice" + (d.unlocked ? "" : " locked") },
      el("button", {
        type: "button", "data-decor": d.key, disabled: !d.unlocked, onclick: () => addDecoration(d.key),
        "aria-label": d.unlocked ? "Add " + d.name : d.name + ", locked. " + d.how + ". " + d.progress + " of " + d.goal,
      }, Shelf.decor(d.key)),
      el("span", {}, d.name),
      d.unlocked ? null : el("span", { class: "muted" }, d.how + " (" + d.progress + " of " + d.goal + ")"));
  }

  function drawPanel() {
    $("add-films").setAttribute("aria-expanded", String(panel === "films"));
    $("add-decor").setAttribute("aria-expanded", String(panel === "decor"));
    $("add-bulk").setAttribute("aria-expanded", String(panel === "bulk"));
    $("bulk-panel").hidden = panel !== "bulk";
    $("add-panel").hidden = panel !== "films";
    $("decor-panel").hidden = panel !== "decor";
    if (panel === "films") drawFound();
    if (panel === "decor") {
      $("decor-list").replaceChildren(...[...decorations].sort((a, b) => b.unlocked - a.unlocked).map(decoration));
    }
  }

  // ------------------------------------------------------------------------------------ rename and delete

  function showRename(on) {
    $("rename-form").hidden = !on;
    $("rename-toggle").setAttribute("aria-expanded", String(on));
    if (on) { $("rename-name").value = current().name; $("rename-name").focus(); }
  }

  let deleteTimer = 0;
  function disarmDelete() {
    clearTimeout(deleteTimer);
    $("delete-shelf").textContent = "Delete shelf";
    delete $("delete-shelf").dataset.sure;
  }

  async function deleteShelf() {
    const b = $("delete-shelf");
    if (!b.dataset.sure) {
      b.dataset.sure = "1";
      b.textContent = "Tap again to delete";
      deleteTimer = setTimeout(disarmDelete, 4000);
      return;
    }
    disarmDelete();
    const s = current();
    try {
      await send("/custom/" + s.id, { method: "DELETE" });
      Shelf.toast("Deleted the shelf " + s.name + ". Your films are still on your lists.");
      Shelf.show("mine");
    } catch (e) { Shelf.toast(e.message); }
  }

  async function loadShelf(arg) {
    const run = ++loadRun;
    const id = Number(arg) || shelfId;
    if (id !== shelfId) {
      shelfId = id;
      panel = "";
      library = null;
      $("add-find").value = "";
      $("h-custom").textContent = "Shelf";
      $("custom-count").textContent = "";
      $("case").replaceChildren();
      showRename(false);
      disarmDelete();
      setArranging(false);
      drawPanel();
    }
    Shelf.drawBulkDone(shelfId);
    $("custom-note").textContent = current() ? "" : "Loading…";
    try {
      await read();
      if (run !== loadRun) return;
      const found = Boolean(current());
      $("custom-body").hidden = !found;
      $("custom-note").textContent = found ? "" : "That shelf is gone.";
      if (!found) return;
      if (sorter.busy()) return;          // never redraw under a finger
      drawCase();
      drawPanel();
      if (panel === "films") loadLibrary();
    } catch (e) { if (run === loadRun) { $("custom-note").textContent = ""; Shelf.problem(e, () => loadShelf(id)); } }
  }

  // ------------------------------------------------------------------------------------ "put on a shelf"

  let pickRun = 0;

  /* movie: anything with a title and an item id (id) or a tmdb_id. */
  Shelf.pickShelf = async function (movie) {
    const dialog = $("pick"), run = ++pickRun;
    let film = movie.id ? { item_id: movie.id } : { tmdb_id: movie.tmdb_id };
    const note = el("p", { class: "muted", role: "status" }, "Loading your shelves…");
    const list = el("ul", { class: "rows pick-list" });
    const input = el("input", { type: "text", maxlength: 60, autocomplete: "off", id: "pick-name" });
    let changed = false;

    async function put(s) {
      if (s.entry_id) {
        await send("/custom/" + s.id + "/entries/" + s.entry_id, { method: "DELETE" });
        s.entry_id = null; s.films -= 1;
      } else {
        const out = await send("/custom/" + s.id + "/items", { method: "POST", json: film });
        s.entry_id = out.entry_id; s.films += 1;
        film = { item_id: out.item.id };
      }
      changed = true;
    }
    function choice(s) {
      const b = el("button", { type: "button", class: "chip pick" });
      const paint = () => {
        b.setAttribute("aria-pressed", String(Boolean(s.entry_id)));
        b.textContent = (s.entry_id ? "✓ " : "") + s.name;
      };
      b.addEventListener("click", async () => {
        if (b.disabled) return;
        b.disabled = true;
        note.textContent = "";
        try { await put(s); } catch (e) { note.textContent = e.message; }
        b.disabled = false;
        paint();
      });
      paint();
      return el("li", {}, b);
    }

    const form = el("form", { class: "row" },
      el("label", { class: "grow", for: "pick-name" }, "New shelf", input),
      el("button", { type: "submit" }, "Make and add"));
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = input.value.trim();
      if (!name) { input.focus(); return; }
      note.textContent = "";
      try {
        const made = await makeShelf(name);
        changed = true;
        await put(made);
        list.append(choice(made));
        input.value = "";
      } catch (err) { note.textContent = err.message; }
    });

    dialog.replaceChildren(el("h3", {}, "Put on a shelf: " + movie.title), note, list, form,
      // focus lands here, not in the name box, so a phone does not open its keyboard unasked
      el("div", { class: "row" }, button("Done", () => dialog.close(), { class: "primary", autofocus: true })));
    dialog.onclose = () => { if (changed && (Shelf.current === "mine" || Shelf.current === "custom")) Shelf.changed(); };
    if (!dialog.open) dialog.showModal();
    try {
      const { shelves: found } = await Shelf.api("/custom/for", { params: film });
      if (run !== pickRun) return;
      note.textContent = found.length ? "" : "No shelves of your own yet. Name the first one below.";
      list.replaceChildren(...found.map(choice));
    } catch (e) { if (run === pickRun) note.textContent = e.message; }
  };

  // ------------------------------------------------------------------------------------ wiring

  const MOVE_KEYS = { ArrowLeft: "left", ArrowRight: "right", Home: "start", End: "end" };

  function wire() {
    sorter = Shelf.sortable($("case"), { enabled: () => arranging, dropped: saveOrder });
    $("case").addEventListener("click", tapped, true);
    $("case").addEventListener("keydown", (e) => {
      const node = e.target.closest(".piece");
      if (!arranging || !node || e.ctrlKey || e.metaKey || e.altKey) return;
      pickedEntry = Number(node.dataset.entry);
      if (MOVE_KEYS[e.key]) { e.preventDefault(); markPicked(); move(MOVE_KEYS[e.key]); }
      else if (e.key === "Delete" || e.key === "Backspace") {
        e.preventDefault();
        takeOff(pickedEntry).then(() => { const next = $("case").querySelector(".picked"); if (next) next.focus(); });
      }
    });
    $("arrange-toggle").addEventListener("click", () => setArranging(!arranging));
    $("arrange-done").addEventListener("click", () => setArranging(false));
    $("arrange-remove").addEventListener("click", () => takeOff(pickedEntry));
    for (const b of document.querySelectorAll("#arrange-bar [data-move]")) b.addEventListener("click", () => move(b.dataset.move));
    $("add-films").addEventListener("click", () => showPanel("films"));
    $("add-decor").addEventListener("click", () => showPanel("decor"));
    $("add-bulk").addEventListener("click", () => showPanel("bulk"));
    $("add-find").addEventListener("input", drawFound);
    $("add-search").addEventListener("click", () => Shelf.show("search"));
    $("rename-toggle").addEventListener("click", () => showRename($("rename-form").hidden));
    $("rename-cancel").addEventListener("click", () => showRename(false));
    $("rename-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const s = current(), name = $("rename-name").value.trim();
      if (!name) { $("rename-name").focus(); return; }
      try {
        const out = await send("/custom/" + s.id, { method: "PATCH", json: { name } });
        s.name = out.name;
        showRename(false);
        $("h-custom").textContent = s.name;
      } catch (err) { Shelf.toast(err.message); }
    });
    $("delete-shelf").addEventListener("click", deleteShelf);
    $("new-shelf").addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = $("new-shelf-name").value.trim();
      if (!name) { $("new-shelf-name").focus(); return; }
      try {
        const made = await makeShelf(name);
        $("new-shelf-name").value = "";
        Shelf.show("custom/" + made.id);
      } catch (err) { Shelf.toast(err.message); }
    });
    $("pick").addEventListener("click", (e) => { if (e.target === $("pick")) $("pick").close(); });
  }

  /* Leaving a shelf ends arranging. */
  Shelf.listenViews.push((name) => { if (name !== "custom" && arranging) setArranging(false); });
  Shelf.views.mine = { show: loadList, refresh: loadList };
  Shelf.views.custom = { show: loadShelf, refresh: () => loadShelf(shelfId) };
  document.addEventListener("DOMContentLoaded", wire);
})();
