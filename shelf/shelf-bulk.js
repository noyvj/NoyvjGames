/*
 * Movie shelf, adding many films to a hand-arranged shelf at once: a whole set (a series or universe, in
 * release order) or a whole genre of the films already listed. The server counts first (a dry run), adds
 * everything in one request, and says what to take off again for the one Undo.
 * Names and titles are only ever written with textContent.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const { el, $, button } = Shelf;
  const NAME_MAX = 60;

  const films = (n) => n + (n === 1 ? " film" : " films");
  const are = (n) => (n === 1 ? " is" : " are");

  /* What a dry run found, in words. */
  function sentence(out, body) {
    const said = [];
    if (out.adding) {
      said.push("This adds " + films(out.adding) + " to the end of the shelf, in release order.");
      if (out.unseen) {
        said.push(out.unseen + " of them you have not seen, so " + (out.unseen === 1 ? "it shows as an outline." : "they show as outlines."));
      }
      if (out.already) said.push(out.already + are(out.already) + " already on it and will not move.");
      if (out.left_out) said.push(films(out.left_out) + " will be left out: a shelf holds " + out.limit + ".");
    } else if (!out.matching) {
      said.push(body.set_key && body.seen_only ? "Nothing to add: you have not seen any of these yet." : "No films to add.");
    } else if (out.already === out.matching) {
      said.push(out.matching === 1 ? "That film is already on this shelf." : "All " + out.matching + " are already on this shelf.");
    } else said.push("That shelf is full: it holds " + out.limit + ".");
    if (out.upcoming) said.push(out.upcoming + " not out yet" + are(out.upcoming) + " left out.");
    if (out.no_genre) said.push(films(out.no_genre) + (out.no_genre === 1 ? " has" : " have") + " no genre stored yet, so could not be checked.");
    return said.join(" ");
  }

  /* The line that says how many, and the Add button. request(): what to send, or null before a choice. */
  function counter(request, add) {
    const line = el("p", { class: "muted bulk-line", role: "status" });
    const go = el("button", { type: "button", class: "primary bulk-go", disabled: true }, "Add");
    let run = 0, adding = false;
    async function count() {
      if (adding) return;
      const mine = ++run, body = request();
      go.disabled = true;
      go.textContent = "Add";
      line.textContent = body ? "Counting…" : "";
      if (!body) return;
      try {
        const out = await Shelf.shelfSend("/custom/bulk", { method: "POST", json: { ...body, dry_run: true } });
        if (mine !== run) return;
        line.textContent = sentence(out, body);
        go.textContent = out.adding ? "Add " + films(out.adding) : "Add";
        go.disabled = !out.adding;
      } catch (e) { if (mine === run) line.textContent = e.message; }
    }
    go.addEventListener("click", async () => {
      const body = request();
      if (adding || !body) return;
      adding = true;
      go.disabled = true;
      run += 1;
      line.textContent = "Adding…";
      try { await add(body); }
      catch (e) { line.textContent = e.message; go.disabled = false; }
      adding = false;
    });
    return { line, go, count };
  }

  /* All of a set's released films, or only the seen ones. */
  let groups = 0;
  function whichFilms(onChange) {
    const name = "bulk-which-" + (groups += 1);
    const all = el("input", { type: "radio", name, value: "all" });
    const seen = el("input", { type: "radio", name, value: "seen" });
    all.checked = true;
    const box = el("fieldset", { class: "bulk-which" }, el("legend", {}, "Which films"),
      el("label", { class: "check" }, all, "All released films (unseen ones show as outlines)"),
      el("label", { class: "check" }, seen, "Only the ones I have seen"));
    box.addEventListener("change", onChange);
    return { box, seenOnly: () => seen.checked };
  }

  // ------------------------------------------------------------------------------------ done, and Undo

  let done = null;      // the last bulk add: kept until another, or until it is dismissed

  Shelf.drawBulkDone = function (shelfId) {
    const mine = Boolean(done) && done.shelfId === shelfId;
    $("bulk-done").hidden = !mine;
    if (!mine) return;
    $("bulk-done-text").textContent = done.text;
    $("bulk-done-undo").hidden = !done.ids.length;
  };

  /* Send one bulk add and remember how to take it back. from: where Undo goes if it removes a new shelf. */
  async function send(body, from) {
    const out = await Shelf.shelfSend("/custom/bulk", { method: "POST", json: body });
    if (!out.entry_ids.length) { Shelf.toast("Nothing was added."); return null; }
    const text = ["Added " + films(out.adding) + " to the end of this shelf."];
    if (out.already) text.push(out.already + (out.already === 1 ? " was" : " were") + " already there.");
    if (out.left_out) text.push(films(out.left_out) + " did not fit: a shelf holds " + out.limit + ".");
    done = { shelfId: out.shelf.id, ids: out.entry_ids, created: out.created, from, text: text.join(" ") };
    return out;
  }

  async function undo() {
    const what = done;
    if (!what || !what.ids.length) return;
    $("bulk-done-undo").disabled = true;
    try {
      const out = await Shelf.shelfSend("/custom/" + what.shelfId + "/bulk-undo",
        { method: "POST", json: { entry_ids: what.ids, delete_shelf: what.created } });
      const said = "Undone: " + films(out.removed) + " taken off.";
      if (out.deleted_shelf) {
        done = null;
        Shelf.toast(said + " The new shelf is gone too.");
        Shelf.show(what.from);
      } else {
        what.ids = [];
        what.text = said;
        Shelf.views.custom.refresh();
      }
    } catch (e) { Shelf.toast(e.message); }
    $("bulk-done-undo").disabled = false;
  }

  // ------------------------------------------------------------------------------------ on a shelf's page

  function setOptions(select, sets) {
    const kept = select.value;
    const group = (label, kind) => {
      const mine = sets.filter((s) => s.kind === kind);
      return mine.length ? el("optgroup", { label }, mine.map((s) =>
        el("option", { value: s.key }, s.name + " (" + s.seen + " of " + s.total + " seen)"))) : null;
    };
    select.replaceChildren(el("option", { value: "" }, sets.length ? "Choose a set…" : "No sets yet"),
      ...[group("Universes", "universe"), group("Film series", "collection")].filter(Boolean));
    select.value = sets.some((s) => s.key === kept) ? kept : "";
  }

  function genreOptions(select, genres, withWant) {
    const kept = select.value;
    const found = genres.map((g) => ({ ...g, count: g.seen + (withWant ? g.want : 0) })).filter((g) => g.count);
    select.replaceChildren(el("option", { value: "" }, found.length ? "Choose a genre…" : "No genres yet"),
      ...found.map((g) => el("option", { value: g.id }, g.name + " (" + films(g.count) + ")")));
    select.value = found.some((g) => String(g.id) === kept) ? kept : "";
  }

  /* Build the "add a set or genre" panel of one shelf into box. close(): shut the panel after adding. */
  Shelf.bulkPanel = async function (box, shelfId, close) {
    let mode = "set", options = null;
    const note = el("p", { class: "muted bulk-note", role: "status" }, "Loading…");
    const setSelect = el("select", { id: "bulk-set" });
    const genreSelect = el("select", { id: "bulk-genre" });
    const want = el("input", { type: "checkbox", id: "bulk-want" });
    const which = whichFilms(() => tally.count());
    const setPart = el("div", {}, el("label", { class: "bulk-select" }, "Set", setSelect), which.box);
    const genrePart = el("div", { hidden: true }, el("label", { class: "bulk-select" }, "Genre", genreSelect),
      el("p", { class: "muted" }, "Only films you have seen."),
      el("label", { class: "check" }, want, "Also films on my to-watch list"));

    const tally = counter(() => {
      if (mode === "set") return setSelect.value ? { shelf_id: shelfId, set_key: setSelect.value, seen_only: which.seenOnly() } : null;
      return genreSelect.value ? { shelf_id: shelfId, genre: Number(genreSelect.value), include_want: want.checked } : null;
    }, async (body) => {
      if (!(await send(body, "mine"))) return;
      close();
      Shelf.views.custom.refresh();
      Shelf.drawBulkDone(shelfId);
      $("bulk-done").scrollIntoView({ block: "nearest" });
    });

    const modes = [["set", "A whole set"], ["genre", "A genre"]].map(([name, label]) =>
      button(label, () => { mode = name; draw(); tally.count(); }, { class: "chip", "data-mode": name }));
    function draw() {
      for (const b of modes) b.setAttribute("aria-pressed", String(b.dataset.mode === mode));
      setPart.hidden = mode !== "set";
      genrePart.hidden = mode !== "genre";
      // "Only films you have seen" is not true once the to-watch ones are in.
      genrePart.querySelector("p").hidden = want.checked;
    }
    setSelect.addEventListener("change", tally.count);
    genreSelect.addEventListener("change", tally.count);
    want.addEventListener("change", () => { genreOptions(genreSelect, options.genres, want.checked); draw(); tally.count(); });

    box.replaceChildren(el("div", { class: "row", role: "group", "aria-label": "What to add" }, modes), note,
      setPart, genrePart, tally.line, el("div", { class: "row" }, tally.go));
    draw();

    async function read() {
      options = await Shelf.api("/custom/bulk");
      setOptions(setSelect, options.sets);
      genreOptions(genreSelect, options.genres, want.checked);
      note.textContent = options.pending && Shelf.keySet ? "Looking up more sets…" : "";
    }
    try {
      await read();
      // Sets Collections has not looked up yet are fetched now, as opening Collections would.
      if (options.pending && Shelf.keySet) {
        await Shelf.refreshSets();
        if (box.contains(setSelect)) { await read(); note.textContent = ""; }
      }
    } catch (e) { note.textContent = e.message; }
  };

  // ------------------------------------------------------------------------------------ from a set's page

  /* set: {key, name}. Asks which films and which shelf, says how many, then opens that shelf. */
  Shelf.bulkFromSet = async function (set) {
    const dialog = $("pick");
    const fresh = set.name.slice(0, NAME_MAX);
    const select = el("select", { id: "bulk-shelf" }, el("option", { value: "" }, "A new shelf"));
    const input = el("input", { type: "text", id: "bulk-name", maxlength: NAME_MAX, autocomplete: "off" });
    input.value = fresh;
    const named = el("label", { class: "bulk-select" }, "Name of the new shelf", input);
    const which = whichFilms(() => tally.count());
    const tally = counter(() => {
      const body = { set_key: set.key, seen_only: which.seenOnly() };
      if (select.value) body.shelf_id = Number(select.value); else body.name = input.value.trim() || fresh;
      return body;
    }, async (body) => {
      const out = await send(body, "set/" + set.key);
      if (!out) return;
      dialog.close();
      Shelf.show("custom/" + out.shelf.id);
    });
    select.addEventListener("change", () => { named.hidden = Boolean(select.value); tally.count(); });

    dialog.replaceChildren(el("h3", {}, "Add to a shelf: " + set.name), which.box,
      el("label", { class: "bulk-select" }, "Shelf", select), named, tally.line,
      // focus lands on Cancel, so a phone does not open its keyboard unasked
      el("div", { class: "row" }, tally.go, button("Cancel", () => dialog.close(), { autofocus: true })));
    dialog.onclose = null;
    dialog.showModal();
    try {
      const { shelves } = await Shelf.api("/custom/for");
      if (!dialog.contains(select)) return;
      select.append(...shelves.map((s) => el("option", { value: s.id }, s.name + " (" + films(s.films) + ")")));
      // A shelf already named after the set is most likely the one wanted.
      const same = shelves.find((s) => s.name.toLocaleLowerCase() === fresh.toLocaleLowerCase());
      if (same) { select.value = String(same.id); named.hidden = true; }
    } catch (e) { Shelf.toast(e.message); }
    tally.count();
  };

  function wire() {
    $("bulk-done-undo").addEventListener("click", undo);
    $("bulk-done-close").addEventListener("click", () => { done = null; $("bulk-done").hidden = true; });
  }
  document.addEventListener("DOMContentLoaded", wire);
})();
