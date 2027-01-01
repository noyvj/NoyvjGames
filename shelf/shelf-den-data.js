/*
 * Movie shelf, the 3D den: what stands in it and where. No drawing here. Loaded only when the den is opened
 * (shelf-den-open.js). The order in the room: the hand-arranged shelves with their decorations (in their
 * order), then every other film seen, then each started or finished collection as its own section, with the
 * films not seen as gaps. Lengths are metres.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const Den = (Shelf.den = Shelf.den || {});

  const CASE = (Den.CASE = { w: 0.047, h: 0.282, d: 0.17, gap: 0.0015 });
  const UNIT = (Den.UNIT = { w: 1.5, side: 0.02, depth: 0.22, h: 2.0, boards: [1.62, 1.24, 0.86, 0.48, 0.1] });
  const INNER = UNIT.w - 2 * UNIT.side;
  const ROWS = UNIT.boards.length;
  const ROOM = (Den.ROOM = { w: 7.4, front: 3.6, h: 2.8, sideStart: 1.3 });
  const SECTION_GAP = 0.06, SECTION_MIN = 0.3, MURAL_BLOCK = 10;

  const DECOR_WIDTH = { "bookend-left": 0.085, "bookend-right": 0.085, neon: 0.16 };
  Den.decorWidth = (key) => DECOR_WIDTH[key] || 0.13;

  /* How a set's films are cut into blocks that share one picture: even blocks of at most ten. */
  Den.blockSizes = function (count) {
    const blocks = Math.max(1, Math.ceil(count / MURAL_BLOCK));
    return Array.from({ length: blocks }, (_, i) => Math.floor(count / blocks) + (i < count % blocks ? 1 : 0));
  };

  const byTitle = (a, b) => a.title.localeCompare(b.title, undefined, { sensitivity: "base", numeric: true }) || a.id - b.id;
  const SORTS = {
    title: byTitle,
    year: (a, b) => (b.year || 0) - (a.year || 0) || byTitle(a, b),
    added: (a, b) => String(b.status_at || "").localeCompare(String(a.status_at || "")) || byTitle(a, b),
    stars: (a, b) => (b.stars || 0) - (a.stars || 0) || byTitle(a, b),
  };

  /* One DVD. `item` is the shelf's own row when the film is on a list. */
  function book(film, item) {
    const full = Object.assign({}, film, item || {});
    full.genres = full.genres || [];
    return { film: full, item: item || null, seen: full.status === "seen" };
  }

  /* Everything the den shows, from the same three reads the flat pages use. */
  Den.load = async function () {
    const [custom, list, sets] = await Promise.all([
      Shelf.api("/custom"), Shelf.api("/items", { params: { list: "seen" } }), Shelf.api("/sets"),
    ]);
    const names = new Map(custom.decorations.map((d) => [d.key, d.name]));
    const fresh = custom.decorations.filter((d) => d.new).map((d) => d.name);
    if (fresh.length) Shelf.toast("New decoration" + (fresh.length > 1 ? "s" : "") + " unlocked: " + fresh.join(", "));

    const seen = list.items;
    const mine = new Map(seen.filter((m) => m.tmdb_id).map((m) => [m.tmdb_id, m]));
    const placed = new Set();       // item ids already standing somewhere
    const inSets = new Set();       // tmdb ids that a collection section will show
    const started = [...sets.sets, ...sets.complete].filter((s) => s.seen > 0);
    for (const s of started) for (const f of s.films) inSets.add(f.tmdb_id);

    const sections = custom.shelves.map((s) => ({
      key: "custom-" + s.id, kind: "custom", name: s.name,
      things: s.entries.map((e) => {
        if (e.decoration) return { decor: e.decoration, name: names.get(e.decoration) || "Decoration" };
        placed.add(e.item.id);
        return book(e.item, e.item);
      }),
    }));

    const sort = SORTS[Shelf.lsGet("shelf-sort")] || SORTS.title;
    const rest = seen.filter((m) => !placed.has(m.id) && !inSets.has(m.tmdb_id)).sort(sort);
    if (rest.length) {
      sections.push({
        key: "rest", kind: "rest", name: sections.length || started.length ? "Everything else" : "Films seen",
        things: rest.map((m) => book(m, m)),
      });
    }

    for (const s of started) {
      sections.push({
        key: s.key, kind: "set", name: s.name, note: s.seen + " of " + s.total,
        things: s.films.map((f) => book(f, mine.get(f.tmdb_id))),
      });
    }

    return {
      sections,
      seen,
      pending: sets.pending || 0,
      earned: custom.decorations.filter((d) => d.unlocked && d.goal > 0).map((d) => d.key),
    };
  };

  /* Changes when anything that would move or repaint a case changes. */
  Den.signature = (data) => JSON.stringify([data.earned, data.sections.map((s) => [s.key, s.name, s.note,
    s.things.map((t) => (t.decor ? t.decor : [t.film.tmdb_id, t.film.id, t.seen, t.film.stars, t.film.title]))])]);

  // ------------------------------------------------------------------------------------ where things stand

  const widthOf = (t) => (t.decor ? Den.decorWidth(t.decor) : CASE.w + CASE.gap);
  const sum = (things) => things.reduce((n, t) => n + widthOf(t), 0);

  /* Fill the rows, one bookcase row after another. Returns the number of rows used. */
  function pack(sections) {
    let row = 0, x = 0;
    const next = () => { row += 1; x = 0; };
    for (const section of sections) {
      let chunks;
      if (section.kind === "set") {
        let at = 0;
        const sizes = Den.blockSizes(section.things.length);
        chunks = sizes.map((size, block) => {
          const things = section.things.slice(at, (at += size));
          things.forEach((t, i) => { t.block = block; t.blockIndex = i; t.blockSize = size; });
          return things;
        });
      } else chunks = section.things.map((t) => [t]);

      if (x > 0) {
        x += SECTION_GAP;
        const whole = sum(section.things);
        const first = chunks.length ? sum(chunks[0]) : 0;
        if (INNER - x < Math.max(SECTION_MIN, first) || (whole <= INNER && whole > INNER - x)) next();
      }
      section.start = { row, x };
      for (const chunk of chunks) {
        if (x + sum(chunk) > INNER + 1e-6) next();
        for (const thing of chunk) {
          thing.row = row;
          thing.x = x;
          thing.width = widthOf(thing);
          x += thing.width;
        }
      }
      // The first row's extent, for the label on the shelf's edge.
      const onFirst = section.things.filter((t) => t.row === section.start.row);
      const end = onFirst.length ? Math.max(...onFirst.map((t) => t.x + t.width)) : section.start.x;
      section.labelWidth = Math.min(INNER - section.start.x, Math.max(SECTION_MIN, end - section.start.x));
      if (row === section.start.row) x = Math.max(x, section.start.x + section.labelWidth);
    }
    return sections.length ? row + 1 : 0;
  }

  /* The room grows with the collection: first the back and side walls, then free-standing double cases. */
  function plan(units) {
    for (let k = 0; ; k++) {
      const d = k ? 2.0 + 1.75 * k : 3.0;
      const sideUnits = Math.floor((ROOM.sideStart + d - UNIT.depth - 0.1) / UNIT.w);
      if (4 + 6 * k + 2 * sideUnits >= units || k >= 40) return { k, d, sideUnits };
    }
  }

  /* A face is a run of bookcases looking one way: `origin` is its left end (floor, front plane) as someone
     facing it sees it, `t` runs rightwards and `n` points out into the room. */
  function facesOf(size) {
    const { k, d, sideUnits } = size;
    const s = UNIT.depth, half = ROOM.w / 2;
    const islands = Array.from({ length: k }, (_, i) => -1.0 - 1.75 * i);
    const face = (x, z, tx, tz, nx, nz, count) => ({ origin: [x, z], t: [tx, tz], n: [nx, nz], count });
    const faces = [
      ...islands.map((z) => face(-2.25, z + s, 1, 0, 0, 1, 3)),
      face(-3.0, -d + s, 1, 0, 0, 1, 4),
      face(-half + s, ROOM.sideStart, 0, -1, 1, 0, sideUnits),
      face(half - s, ROOM.sideStart - sideUnits * UNIT.w, 0, 1, -1, 0, sideUnits),
      ...islands.map((z) => face(2.25, z - s, -1, 0, 0, -1, 3)),
    ];
    return { faces, islands };
  }

  /* World positions for everything. */
  Den.layout = function (data) {
    const rows = pack(data.sections);
    const size = plan(Math.max(1, Math.ceil(rows / ROWS)));
    const { faces, islands } = facesOf(size);
    const units = [];
    for (const face of faces) {
      for (let j = 0; j < face.count; j++) {
        units.push({
          n: face.n, t: face.t,
          left: [face.origin[0] + face.t[0] * j * UNIT.w, face.origin[1] + face.t[1] * j * UNIT.w],
        });
      }
    }
    /* The point `along` metres from a unit's left edge and `back` metres behind its front plane. */
    const at = (unit, along, y, back) => [
      unit.left[0] + unit.t[0] * along - unit.n[0] * back, y, unit.left[1] + unit.t[1] * along - unit.n[1] * back];

    const slots = [], decor = [], labels = [];
    for (const section of data.sections) {
      const unit = units[Math.floor(section.start.row / ROWS)];
      const board = UNIT.boards[section.start.row % ROWS];
      section.spot = {
        pos: at(unit, UNIT.side + section.start.x + section.labelWidth / 2, board + CASE.h / 2, 0),
        n: unit.n,
      };
      labels.push({
        section, n: unit.n, width: section.labelWidth - 0.006,
        pos: at(unit, UNIT.side + section.start.x + section.labelWidth / 2, board - 0.019, -0.002),
      });
      for (const thing of section.things) {
        const u = units[Math.floor(thing.row / ROWS)];
        const y = UNIT.boards[thing.row % ROWS];
        const along = UNIT.side + thing.x + thing.width / 2;
        if (thing.decor) {
          decor.push({ key: thing.decor, name: thing.name, section, n: u.n, pos: at(u, along, y, 0.075) });
        } else {
          slots.push({
            i: slots.length, section, thing, n: u.n, row: thing.row % ROWS,
            pos: at(u, along, y + CASE.h / 2, 0.012 + CASE.d / 2),
          });
        }
      }
    }
    return { room: { w: ROOM.w, d: size.d, front: ROOM.front, h: ROOM.h, islands }, units, slots, decor, labels, at };
  };
})();
