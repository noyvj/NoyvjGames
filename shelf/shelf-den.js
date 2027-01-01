/*
 * Movie shelf, the 3D den: the room on screen, its controls, the case in the hand, and clearing it all away.
 * The pieces are in shelf-den-data.js (what stands where), -art.js (pictures), -props.js (the room),
 * -cases.js (the DVDs) and -walk.js (moving). shelf-den-open.js loads them when the den is opened.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const Den = Shelf.den;
  const { el, button } = Shelf;
  const { CASE, UNIT } = Den;

  const FX_KEY = "shelf-den-fx";
  const FX = [["glide", "Glide there after a tap (off: jump)"], ["cases", "Cases slide and turn"],
    ["flicker", "Lamp flicker"], ["dust", "Dust in the lamplight"]];
  let open = null;                     // the den that is on screen, or null

  function reducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches || Shelf.lsGet("hub_reduced_motion") === "true";
  }
  function effects() {
    const still = reducedMotion();
    let saved = {};
    try { saved = JSON.parse(Shelf.lsGet(FX_KEY)) || {}; } catch (e) { saved = {}; }
    return Object.fromEntries(FX.map(([key]) => [key, typeof saved[key] === "boolean" ? saved[key] : !still]));
  }

  const smooth = (t) => t * t * (3 - 2 * t);

  function createDen(host) {
    const THREE = window.THREE;
    const touch = window.matchMedia("(pointer: coarse)").matches;
    const signal = new AbortController();
    const listen = (target, type, fn, extra) => target.addEventListener(type, fn, Object.assign({ signal: signal.signal }, extra));

    const canvas = el("canvas", { class: "den-canvas", tabindex: 0,
      "aria-label": "The den. Drag to look, tap the floor to move, tap a case to take it out. The flat shelf has everything here too." });
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, touch ? 1.75 : 2));
    renderer.autoClear = false;

    const camera = new THREE.PerspectiveCamera(65, 1, 0.04, 40);
    const walk = Den.createWalk(camera);
    let fx = effects();
    let dead = false, frameId = 0, last = 0, needs = true, movedSince = true, checkedAt = 0, effectsAt = 0, paintedAt = 0;
    let data = null, layout = null, scene = null, room = null, cases = null, images = null, signature = "";
    let held = null, hinted = false;
    const details = new Map(), filmArt = new Map(), asked = new Set();
    let fetching = false;

    // ------------------------------------------------------------------ the page around the picture

    const note = el("p", { class: "den-note", role: "status" });
    const say = (text) => { note.textContent = text; note.hidden = !text; };
    const panel = el("div", { class: "den-panel", hidden: true });
    const gotoButton = button("Go to shelf", () => togglePanel("goto"), { class: "den-goto", "aria-expanded": "false" });
    const optionsButton = button("Options", () => togglePanel("options"), { class: "den-options", "aria-expanded": "false" });
    const knob = el("span", { class: "den-knob" });
    const stick = el("div", { class: "den-stick", "aria-hidden": "true" }, knob);
    const heldTitle = el("p", { class: "den-held-title" });
    const heldBar = el("div", { class: "den-held", hidden: true, role: "group", "aria-label": "The case in your hand" },
      heldTitle,
      el("div", { class: "den-held-row" },
        button("Turn over", () => turnOver()),
        button("Film card", () => filmCard(), { class: "primary den-card" }),
        button("Put back", () => putBack())));
    host.replaceChildren(canvas,
      el("div", { class: "den-bar" },
        button("‹ Shelf", () => Shelf.show("shelf"), { class: "den-back", "aria-label": "Back to the flat shelf" }),
        gotoButton, optionsButton),
      note, stick, heldBar, panel);

    function togglePanel(which) {
      const show = panel.dataset.which !== which || panel.hidden;
      panel.hidden = !show;
      panel.dataset.which = show ? which : "";
      gotoButton.setAttribute("aria-expanded", String(show && which === "goto"));
      optionsButton.setAttribute("aria-expanded", String(show && which === "options"));
      if (!show) return;
      walk.stop();
      if (which === "goto") drawGoto(); else drawOptions();
    }
    const closePanel = () => { if (!panel.hidden) togglePanel(panel.dataset.which); };

    // ------------------------------------------------------------------ what a case looks like

    function artOf(slot) {
      const film = slot.thing.film, own = filmArt.get(film.tmdb_id);
      const art = { mural: null, muralY: 50, blockIndex: 0, blockSize: 1, top: null, logo: null };
      if (slot.section.kind === "set") {
        const detail = details.get(slot.section.key);
        if (detail) {
          // The same runs of films, and the same picture for each, as on the set's own flat shelf.
          const size = detail.mural.block_size, number = Math.floor(slot.thing.index / size);
          const block = detail.mural.blocks[number];
          if (block) {
            art.mural = block.path;
            art.muralY = block.y;
            art.blockIndex = slot.thing.index - number * size;
            art.blockSize = Math.max(art.blockIndex + 1, Math.min(size, detail.total - number * size));
          }
        }
        if (own) art.logo = own.logo_path;
      }
      if (own && own.top_path) art.top = { path: own.top_path, x: own.top_x, y: own.top_y, zoom: own.top_zoom };
      else if (film.poster_path) art.top = { path: film.poster_path, x: 50, y: 25, zoom: 1.6 };
      return art;
    }

    /* The spine art of the collections nearby, one at a time. */
    async function fetchArt() {
      if (fetching || !cases) return;
      const key = cases.nearSets().find((k) => !asked.has(k));
      if (!key) return;
      fetching = true;
      asked.add(key);
      try {
        const path = "/sets/" + encodeURIComponent(key);
        let detail = await Shelf.api(path);
        take(key, detail);
        if (detail.art_pending && Shelf.keySet) {
          let got = 0;
          while (!dead) {
            const out = await Shelf.api(path + "/images", { method: "POST", json: { limit: 5 } });
            got += out.fetched;
            if (out.retry_after) { await Shelf.sleep(out.retry_after); continue; }
            if (!out.pending || !out.fetched) break;
          }
          if (got && !dead) take(key, await Shelf.api(path));
        }
      } catch (e) { /* plain spines until the next visit */ }
      fetching = false;
      movedSince = true;
    }

    function take(key, detail) {
      if (dead) return;
      details.set(key, detail);
      const ids = new Set();
      for (const shelf of detail.shelves) {
        for (const f of shelf.films) if (f.seen) { filmArt.set(f.tmdb_id, f.art); ids.add(f.tmdb_id); }
      }
      if (cases) cases.repaintWhere((slot) => slot.section.key === key || ids.has(slot.thing.film.tmdb_id));
    }

    // ------------------------------------------------------------------ building the room

    function free(object) {
      object.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        for (const m of [].concat(o.material || [])) {
          if (m.map) m.map.dispose();
          if (m.uniforms && m.uniforms.map) m.uniforms.map.value.dispose();
          m.dispose();
        }
      });
    }

    function framed(seen) {
      return seen.filter((m) => m.poster_path)
        .sort((a, b) => (b.stars || 0) - (a.stars || 0) || String(b.status_at || "").localeCompare(String(a.status_at || "")))
        .slice(0, 6);
    }

    function build(next) {
      if (scene) free(scene);
      if (images) images.dispose();
      data = next;
      signature = Den.signature(data);
      images = Den.createImages(() => { needs = true; }, 6, touch ? 220 : 320);
      layout = Den.layout(data);
      scene = new THREE.Scene();
      scene.background = new THREE.Color("#1a1214");
      room = Den.buildRoom(THREE, layout, data, images, framed(data.seen), () => { needs = true; });
      scene.add(room.group);
      cases = Den.createCases(THREE, layout, {
        renderer, camera, images, islands: layout.room.islands, pages: touch ? 2 : 3, artOf, changed: () => { needs = true; },
      });
      scene.add(cases.group);
      walk.setRoom(layout.room, room.obstacles);
      room.dust.visible = fx.dust;
      say(layout.slots.length || layout.decor.length ? "" : "Nothing on the shelves yet. Mark films seen and they will stand here.");
      movedSince = needs = true;
    }

    /* The den opens looking at its first shelf, not at a blank stretch of wall. */
    function faceFirst() {
      const first = data.sections.find((s) => s.things.length);
      if (!first) return;
      const { pos, n } = first.spot;
      const back = camera.aspect < 1 ? 1.75 : 2.3;
      walk.goTo(pos[0] + n[0] * back, pos[2] + n[1] * back, {
        yaw: Math.atan2(n[0], n[1]), pitch: Math.atan2(pos[1] - 0.25 - Den.EYE, back), instant: true,
      });
    }

    /* Series lists not fetched yet are fetched once in the background, then added to the room. */
    async function lookUp() {
      if (!data.pending || !Shelf.keySet || !Shelf.refreshSets) return;
      say("Looking up more collections…");
      const fetched = await Shelf.refreshSets();
      if (dead) return;
      say("");
      if (fetched) await api.refresh();
    }

    // ------------------------------------------------------------------ the case in the hand

    const handScene = new THREE.Scene();
    const flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const dim = new THREE.Mesh(new THREE.PlaneGeometry(2, 2),
      new THREE.MeshBasicMaterial({ color: 0x07040a, transparent: true, opacity: 0, depthTest: false }));
    const dimScene = new THREE.Scene();
    dimScene.add(dim);
    const raycaster = new THREE.Raycaster();

    function caseTexture(c) {
      const t = new THREE.CanvasTexture(c);
      t.anisotropy = 4;
      return t;
    }

    function makeHeld(slot) {
      const film = slot.thing.film;
      const spine = Den.canvas(Den.TILE.w, Den.TILE.h);
      const spineTexture = caseTexture(spine);
      const paintSpine = () => {
        Den.paintSpine(spine.getContext("2d"), slot, artOf(slot), images, true, paintSpine);
        spineTexture.needsUpdate = needs = true;
      };
      paintSpine();
      const plastic = new THREE.MeshBasicMaterial({ color: 0x2a2530 });
      const front = new THREE.MeshBasicMaterial({ map: caseTexture(Den.paintFront(film)) });
      const back = new THREE.MeshBasicMaterial({ map: caseTexture(Den.paintBack(slot)) });
      const side = new THREE.MeshBasicMaterial({ map: spineTexture });
      // A DVD case held face on: the cover in front, its spine on the left edge.
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(CASE.d + 0.02, CASE.h, CASE.w),
        [plastic, side, plastic, plastic, front, back]);
      const showPoster = () => {
        if (!held || held.mesh !== mesh) return;
        const img = images.want(film.poster_path, "w500", showPoster);
        if (!img) return;
        front.map.dispose();
        front.map = new THREE.Texture(img);
        front.map.needsUpdate = true;
        front.needsUpdate = needs = true;
      };
      return { mesh, showPoster };
    }

    function hold(index, instant) {
      if (held) drop();
      const slot = layout.slots[index];
      if (!slot) return;
      walk.stop();
      closePanel();
      const { mesh, showPoster } = makeHeld(slot);
      const from = new THREE.Vector3(...slot.pos);
      const turn = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(slot.n[0], slot.n[1]) + Math.PI / 2);
      mesh.position.copy(from);
      mesh.quaternion.copy(turn);
      handScene.add(mesh);
      held = { slot, mesh, from, turn, t: instant || !fx.cases ? 1 : 0, leaving: false, side: 0, spin: 0 };
      cases.hide(index);
      showPoster();
      heldTitle.textContent = slot.thing.film.title + " (" + Shelf.yearText(slot.thing.film) + ")" + (slot.thing.seen ? "" : ", not seen");
      heldBar.hidden = false;
      stick.hidden = true;
      needs = true;
    }

    function drop() {
      if (!held) return;
      handScene.remove(held.mesh);
      free(held.mesh);
      held = null;
      cases.hide(-1);
      heldBar.hidden = true;
      stick.hidden = false;
      dim.material.opacity = 0;
      movedSince = needs = true;
    }

    function putBack() {
      if (!held) return;
      if (!fx.cases) drop(); else { held.leaving = true; held.side = held.spin = 0; }
      heldBar.hidden = true;
      canvas.focus({ preventScroll: true });
    }

    function turnOver() {
      if (!held) return;
      held.side = (Math.round(held.side / Math.PI) + 1) * Math.PI;
      if (!fx.cases) held.spin = held.side;
      needs = true;
    }

    function filmCard() {
      if (!held) return;
      const film = held.slot.thing.film;
      Shelf.openMovie({ tmdb_id: film.tmdb_id, id: held.slot.thing.item ? held.slot.thing.item.id : undefined,
        title: film.title, year: film.year, poster_path: film.poster_path, genres: film.genres },
      held.slot.thing.item, true);
    }

    const goal = new THREE.Vector3(), goalTurn = new THREE.Quaternion(), spun = new THREE.Quaternion();
    const axis = new THREE.Vector3(0, 1, 0), forward = new THREE.Vector3();

    function moveHeld(dt) {
      if (!held) return false;
      let moving = false;
      const wanted = held.leaving ? 0 : 1;
      if (held.t !== wanted) {
        held.t = wanted > held.t ? Math.min(1, held.t + dt / 0.4) : Math.max(0, held.t - dt / 0.3);
        moving = true;
        if (held.leaving && held.t === 0) { drop(); return true; }
      }
      if (Math.abs(held.side - held.spin) > 0.002) {
        held.spin += (held.side - held.spin) * (fx.cases ? Math.min(1, dt * 11) : 1);
        moving = true;
      } else held.spin = held.side;
      // Far enough that the case fills most of the screen without touching its edges.
      const half = Math.tan((camera.fov * Math.PI) / 360);
      const away = Math.max(CASE.h / (2 * half * 0.6), (CASE.d + 0.02) / (2 * half * camera.aspect * 0.8));
      camera.getWorldDirection(forward);
      goal.copy(camera.position).addScaledVector(forward, away);
      goalTurn.copy(camera.quaternion).multiply(spun.setFromAxisAngle(axis, held.spin));
      const s = smooth(held.t);
      held.mesh.position.lerpVectors(held.from, goal, s);
      held.mesh.quaternion.copy(held.turn).slerp(goalTurn, s);
      dim.material.opacity = 0.62 * s;
      return moving;
    }

    // ------------------------------------------------------------------ pointing at things

    /* How far along the ray a box is entered, or Infinity. */
    function entry(origin, dir, x0, x1, y0, y1, z0, z1) {
      let near = 0, far = Infinity;
      for (const [o, d, low, high] of [[origin.x, dir.x, x0, x1], [origin.y, dir.y, y0, y1], [origin.z, dir.z, z0, z1]]) {
        if (Math.abs(d) < 1e-8) { if (o < low || o > high) return Infinity; continue; }
        let a = (low - o) / d, b = (high - o) / d;
        if (a > b) [a, b] = [b, a];
        near = Math.max(near, a);
        far = Math.min(far, b);
        if (near > far) return Infinity;
      }
      return near;
    }

    function pick(x, y) {
      const box = canvas.getBoundingClientRect();
      raycaster.setFromCamera({ x: ((x - box.left) / box.width) * 2 - 1, y: -((y - box.top) / box.height) * 2 + 1 }, camera);
      const { origin, direction } = raycaster.ray;
      let wall = Infinity;
      for (const b of room.occluders) wall = Math.min(wall, entry(origin, direction, b.x0, b.x1, b.y0, b.y1, b.z0, b.z1));
      let slot = null, at = Infinity;
      for (const s of layout.slots) {
        if ((origin.x - s.pos[0]) * s.n[0] + (origin.z - s.pos[2]) * s.n[1] <= 0) continue;
        const turned = Math.abs(s.n[0]) > 0.5;
        const hx = (turned ? CASE.d : CASE.w) / 2, hz = (turned ? CASE.w : CASE.d) / 2;
        const t = entry(origin, direction, s.pos[0] - hx, s.pos[0] + hx, s.pos[1] - CASE.h / 2, s.pos[1] + CASE.h / 2,
          s.pos[2] - hz, s.pos[2] + hz);
        if (t < at) { at = t; slot = s; }
      }
      if (slot && at < wall) return { slot, distance: at };
      const floor = direction.y < -0.02 ? -origin.y / direction.y : Infinity;
      const t = Math.min(floor, wall);
      if (t === Infinity) return null;
      return { x: origin.x + direction.x * t, z: origin.z + direction.z * t };
    }

    function tap(x, y) {
      if (held) {
        const box = canvas.getBoundingClientRect();
        raycaster.setFromCamera({ x: ((x - box.left) / box.width) * 2 - 1, y: -((y - box.top) / box.height) * 2 + 1 }, camera);
        held.mesh.updateMatrixWorld();
        if (raycaster.intersectObject(held.mesh).length) turnOver(); else putBack();
        return;
      }
      if (!panel.hidden) { closePanel(); return; }
      const found = pick(x, y);
      if (!found) return;
      hideHint();
      if (found.slot && found.distance < 5) hold(found.slot.i);
      else if (found.slot) visit(found.slot.pos, found.slot.n, 0.9);
      else { walk.goTo(found.x, found.z, { instant: !fx.glide }); movedSince = needs = true; }
    }

    /* Walk (or jump) to stand about `near` metres in front of a spot on a shelf and face it. */
    function visit(pos, n, near, done) {
      // Further back for a low shelf, so you are not left staring at your feet.
      const back = Math.max(near, Math.min(1.05, (Den.EYE - pos[1]) * 0.95));
      walk.goTo(pos[0] + n[0] * back, pos[2] + n[1] * back, {
        yaw: Math.atan2(n[0], n[1]), pitch: Math.atan2(pos[1] - Den.EYE, back), instant: !fx.glide, done,
      });
      movedSince = needs = true;
    }

    // ------------------------------------------------------------------ the panels

    const letters = (title) => Array.from(title.trim())[0].toLocaleUpperCase();

    /* The places to jump to: each section, and every bookcase of the long "everything else". */
    function places() {
      const out = [];
      for (const section of data.sections) {
        if (section.kind !== "rest") {
          out.push({ name: section.name, note: section.note || "", pos: section.spot.pos, n: section.spot.n });
          continue;
        }
        const cases = new Map();
        for (const slot of layout.slots) {
          if (slot.section !== section) continue;
          const unit = Math.floor(slot.thing.row / UNIT.boards.length);
          if (!cases.has(unit)) cases.set(unit, []);
          cases.get(unit).push(slot);
        }
        let number = 0;
        for (const group of cases.values()) {
          number += 1;
          const first = letters(group[0].thing.film.title), end = letters(group[group.length - 1].thing.film.title);
          const middle = group.find((s) => s.row === 1) || group[0];
          const row = group.filter((s) => s.thing.row === middle.thing.row);
          const centre = row[Math.floor(row.length / 2)];
          const byTitle = !Shelf.lsGet("shelf-sort") || Shelf.lsGet("shelf-sort") === "title";
          out.push({ name: section.name, note: byTitle ? first + (end === first ? "" : " to " + end) : "bookcase " + number,
            pos: centre.pos, n: centre.n });
        }
      }
      return out;
    }

    function drawGoto() {
      const results = el("ul", { class: "den-list", "aria-label": "Films found" });
      const find = el("input", { type: "search", id: "den-find", autocomplete: "off" });
      find.addEventListener("input", () => {
        const words = find.value.trim().toLocaleLowerCase();
        const found = [], seen = new Set();
        for (const slot of words ? layout.slots : []) {
          const film = slot.thing.film;
          if (seen.has(film.tmdb_id || film.title) || !film.title.toLocaleLowerCase().includes(words)) continue;
          seen.add(film.tmdb_id || film.title);
          found.push(slot);
          if (found.length === 12) break;
        }
        results.replaceChildren(...found.map((slot) => el("li", {}, button(
          slot.thing.film.title + " (" + Shelf.yearText(slot.thing.film) + ")",
          () => { closePanel(); drop(); visit(slot.pos, slot.n, 0.75, () => hold(slot.i)); }))));
        if (words && !found.length) results.replaceChildren(el("li", { class: "muted" }, "Not in the den."));
      });
      const spots = places();
      panel.replaceChildren(
        el("div", { class: "den-panel-head" }, el("h3", {}, "Go to shelf"), button("Close", closePanel)),
        el("label", { for: "den-find" }, "Find a film"), find, results,
        spots.length ? el("ul", { class: "den-list", "aria-label": "Shelves" }, spots.map((p) => el("li", {},
          button(p.note ? p.name + " · " + p.note : p.name, () => { closePanel(); drop(); visit(p.pos, p.n, 0.95); }))))
          : el("p", { class: "muted" }, "No shelves to go to yet."));
    }

    function drawOptions() {
      panel.replaceChildren(
        el("div", { class: "den-panel-head" }, el("h3", {}, "Options"), button("Close", closePanel)),
        ...FX.map(([key, label]) => {
          const box = el("input", { type: "checkbox", "data-fx": key });
          box.checked = fx[key];
          box.addEventListener("change", () => {
            fx[key] = box.checked;
            Shelf.lsSet(FX_KEY, JSON.stringify(fx));
            if (room) { room.dust.visible = fx.dust; room.lamp.intensity = 0.75; }
            needs = true;
          });
          return el("label", { class: "den-check" }, box, label);
        }),
        el("p", { class: "muted" }, "Drag to look. Tap the floor to move, tap a case to take it out. Keys: W A S D or the arrows to walk and turn, Enter takes the case in the middle, Escape puts it back."),
        el("p", { class: "muted" }, "Film facts and pictures from TMDB; where to watch from JustWatch. Not endorsed by TMDB."));
    }

    function hideHint() {
      if (!hinted) return;
      hinted = false;
      say("");
    }

    // ------------------------------------------------------------------ hands and keys

    let pointer = null;
    listen(canvas, "pointerdown", (e) => {
      if (pointer || (e.pointerType === "mouse" && e.button !== 0)) return;
      pointer = { id: e.pointerId, x: e.clientX, y: e.clientY, startX: e.clientX, startY: e.clientY, moved: false };
      try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic pointer */ }
      canvas.focus({ preventScroll: true });
    });
    listen(canvas, "pointermove", (e) => {
      if (!pointer || e.pointerId !== pointer.id) return;
      const dx = e.clientX - pointer.x, dy = e.clientY - pointer.y;
      pointer.x = e.clientX;
      pointer.y = e.clientY;
      if (!pointer.moved && Math.hypot(e.clientX - pointer.startX, e.clientY - pointer.startY) < 9) return;
      pointer.moved = true;
      if (held) { held.side = held.spin = held.spin + dx * 0.012; needs = true; return; }
      hideHint();
      const turn = (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, canvas.clientHeight);
      walk.look(dx * turn * 1.25, dy * turn);
      movedSince = needs = true;
    });
    const release = (e, cancelled) => {
      if (!pointer || e.pointerId !== pointer.id) return;
      const was = pointer;
      pointer = null;
      if (held && was.moved) { held.side = Math.round(held.spin / Math.PI) * Math.PI; needs = true; return; }
      if (!cancelled && !was.moved) tap(e.clientX, e.clientY);
    };
    listen(canvas, "pointerup", (e) => release(e, false));
    listen(canvas, "pointercancel", (e) => release(e, true));
    listen(canvas, "contextmenu", (e) => e.preventDefault());

    let thumb = null;
    function steer(e) {
      const box = stick.getBoundingClientRect();
      let dx = e.clientX - (box.left + box.width / 2), dy = e.clientY - (box.top + box.height / 2);
      const reach = box.width / 2 - 14, size = Math.hypot(dx, dy);
      if (size > reach) { dx *= reach / size; dy *= reach / size; }
      knob.style.transform = "translate(" + dx + "px, " + dy + "px)";
      walk.push.side = dx / reach;
      walk.push.forward = -dy / reach;
    }
    listen(stick, "pointerdown", (e) => {
      e.preventDefault();
      thumb = e.pointerId;
      try { stick.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic pointer */ }
      hideHint();
      closePanel();
      steer(e);
    });
    listen(stick, "pointermove", (e) => { if (e.pointerId === thumb) steer(e); });
    const letGo = (e) => {
      if (e.pointerId !== thumb) return;
      thumb = null;
      knob.style.transform = "";
      walk.push.side = walk.push.forward = 0;
    };
    listen(stick, "pointerup", letGo);
    listen(stick, "pointercancel", letGo);

    const KEYS = {
      KeyW: ["forward", 1], ArrowUp: ["forward", 1], KeyS: ["forward", -1], ArrowDown: ["forward", -1],
      KeyA: ["side", -1], KeyD: ["side", 1], ArrowLeft: ["turn", 1], KeyQ: ["turn", 1], ArrowRight: ["turn", -1], KeyE: ["turn", -1],
    };
    const pressed = new Set();
    function fromKeys() {
      for (const axisName of ["forward", "side", "turn"]) {
        let v = 0;
        for (const code of pressed) if (KEYS[code][0] === axisName) v += KEYS[code][1];
        walk.push[axisName] = Math.max(-1, Math.min(1, v));
      }
    }
    listen(window, "keydown", (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || document.querySelector("dialog[open]")) return;
      if (e.key === "Escape") {
        if (!panel.hidden) { closePanel(); canvas.focus(); } else if (held) putBack();
        return;
      }
      const on = e.target instanceof Element ? e.target : document.body;
      if (on.closest("input, select, textarea")) return;
      const onButton = Boolean(on.closest("button, a"));
      if (held) {
        if (!onButton && ["ArrowLeft", "ArrowRight", "Enter", "Space"].includes(e.code)) { e.preventDefault(); turnOver(); }
        return;
      }
      if (KEYS[e.code]) {
        e.preventDefault();
        hideHint();
        pressed.add(e.code);
        fromKeys();
      } else if (e.code === "Enter" && !onButton && panel.hidden) {
        const box = canvas.getBoundingClientRect();
        const found = pick(box.left + box.width / 2, box.top + box.height / 2);
        if (found && found.slot) hold(found.slot.i);
      }
    });
    listen(window, "keyup", (e) => { if (pressed.delete(e.code)) fromKeys(); });
    listen(window, "blur", () => { pressed.clear(); walk.stop(); });

    // ------------------------------------------------------------------ the loop

    function resize() {
      const w = host.clientWidth, h = host.clientHeight;
      if (!w || !h) return;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.fov = w < h ? 72 : 58;
      camera.updateProjectionMatrix();
      movedSince = needs = true;
    }
    listen(window, "resize", resize);
    const watcher = "ResizeObserver" in window ? new ResizeObserver(resize) : null;
    if (watcher) watcher.observe(host);

    function render() {
      renderer.clear();
      renderer.render(scene, camera);
      if (held) {
        renderer.render(dimScene, flat);
        renderer.clearDepth();
        renderer.render(handScene, camera);
      }
    }

    let draws = 0;
    function frame(now) {
      frameId = requestAnimationFrame(frame);
      const dt = Math.min(0.05, Math.max(0, (now - last) / 1000));
      last = now;
      if (!scene) return;
      if (!held && walk.update(dt)) movedSince = needs = true;
      if (moveHeld(dt)) needs = true;
      if (movedSince && now - checkedAt > 140) {
        checkedAt = now;
        movedSince = false;
        cases.refresh();
        needs = true;
        fetchArt();
      }
      // Spines are drawn in small bursts, so the graphics card remakes its smaller copies less often.
      if (now - paintedAt > 60 && cases.paint(touch ? 12 : 24)) { paintedAt = now; needs = true; }
      if ((fx.flicker || fx.dust) && now - effectsAt > 33 && !held) {
        effectsAt = now;
        const t = now / 1000;
        if (fx.flicker) room.lamp.intensity = 0.75 + 0.045 * Math.sin(t * 7.3) * Math.sin(t * 2.1) + 0.02 * Math.sin(t * 17);
        if (fx.dust) { room.dust.position.y = 0.06 * Math.sin(t * 0.4); room.dust.position.x = 0.05 * Math.sin(t * 0.23); }
        needs = true;
      }
      if (needs && !document.querySelector("dialog#movie[open]")) {
        needs = false;
        draws += 1;
        render();
      }
    }

    function start() {
      if (frameId || dead || document.hidden) return;
      last = performance.now();
      needs = movedSince = true;
      frameId = requestAnimationFrame(frame);
    }
    function pause() {
      cancelAnimationFrame(frameId);
      frameId = 0;
      pressed.clear();
      walk.stop();
    }
    listen(document, "visibilitychange", () => (document.hidden ? pause() : start()));
    listen(document.getElementById("movie"), "close", () => { needs = true; });
    listen(canvas, "webglcontextlost", (e) => {
      e.preventDefault();
      pause();
      say("The 3D picture was taken away (often low memory). Go back to the shelf and open the den again.");
    });

    const api = {
      async load() {
        say("Setting out the shelves…");
        const next = await Den.load();
        if (dead) return;
        resize();
        build(next);
        faceFirst();
        start();
        canvas.focus({ preventScroll: true });
        if (!note.textContent) {
          hinted = true;
          say(touch ? "Drag to look · tap the floor to move · tap a case" : "Drag to look · W A S D to walk · click a case");
          setTimeout(() => { if (!dead) hideHint(); }, 7000);
        }
        lookUp().catch(() => { /* the next visit tries again */ });
      },
      /* Something changed on the lists (from a film's card). */
      async refresh() {
        if (!data || dead) return;
        const next = await Den.load();
        if (dead || Den.signature(next) === signature) return;
        const in_hand = held && held.slot.thing.film;
        const section = held && held.slot.section.key;
        drop();
        build(next);
        if (in_hand) {
          const same = (s) => (in_hand.tmdb_id ? s.thing.film.tmdb_id === in_hand.tmdb_id : s.thing.film.title === in_hand.title);
          const slot = layout.slots.find((s) => same(s) && s.section.key === section) || layout.slots.find(same);
          if (slot) hold(slot.i, true);
        }
      },
      close() {
        dead = true;
        pause();
        signal.abort();
        if (watcher) watcher.disconnect();
        if (held) { handScene.remove(held.mesh); free(held.mesh); held = null; }
        if (scene) free(scene);
        dim.geometry.dispose();
        dim.material.dispose();
        if (images) images.dispose();
        renderer.dispose();
        renderer.forceContextLoss();
        host.replaceChildren();
      },
      say,
      /* For the tests and for looking into problems. */
      debug() {
        if (!layout) return { ready: false };
        const onScreen = (slot) => {
          const p = new THREE.Vector3(slot.pos[0] + slot.n[0] * CASE.d / 2, slot.pos[1], slot.pos[2] + slot.n[1] * CASE.d / 2).project(camera);
          const box = canvas.getBoundingClientRect();
          return { x: box.left + ((p.x + 1) / 2) * box.width, y: box.top + ((1 - p.y) / 2) * box.height, visible: p.z < 1 };
        };
        return {
          ready: !dead && !cases.waiting(),
          slots: layout.slots.length,
          films: layout.slots.map((s) => ({ title: s.thing.film.title, section: s.section.name, seen: s.thing.seen })),
          decor: layout.decor.map((d) => d.key),
          sections: data.sections.map((s) => s.name),
          units: layout.units.length,
          room: layout.room,
          at: Object.assign({}, walk.at),
          busy: walk.busy(),
          held: held ? held.slot.thing.film.title : null,
          side: held ? held.side : 0,
          art: [...details.keys()],
          artOf: (title, section) => {
            const slot = layout.slots.find((s) => s.thing.film.title === title && (!section || s.section.name === section));
            return slot ? artOf(slot) : null;
          },
          cases: cases.stats(),
          images: images.size(),
          draws,
          calls: renderer.info.render.calls,
          memory: Object.assign({}, renderer.info.memory),
          screenOf: (title) => {
            const slot = layout.slots.find((s) => s.thing.film.title === title);
            return slot ? onScreen(slot) : null;
          },
          stand: (x, z, yaw, pitch) => { walk.goTo(x, z, { yaw, pitch, instant: true }); movedSince = needs = true; },
          visit: (title) => {
            const slot = layout.slots.find((s) => s.thing.film.title === title);
            if (slot) visit(slot.pos, slot.n, 0.8);
          },
        };
      },
    };
    return api;
  }

  /* One den at a time. */
  Den.open = async function (host) {
    if (open) return open;
    const mine = (open = createDen(host));
    try { await mine.load(); }
    catch (e) {
      if (open === mine) { mine.say(""); Shelf.problem(e, () => Shelf.show("den")); Den.close(); Shelf.show("shelf"); }
    }
    return mine;
  };
  Den.close = function () {
    if (!open) return;
    const was = open;
    open = null;
    was.close();
  };
  Den.refresh = () => { if (open) open.refresh().catch((e) => Shelf.toast(e.message)); };
  Den.debug = () => (open ? open.debug() : null);
})();
