/*
 * Movie shelf, the 3D den: the DVD cases. Every case is one instance of a single box, so thousands cost a
 * couple of draw calls. Only the cases near and in view get a drawn spine (a tile on a shared texture) and
 * only the closest ask for pictures. Shelf-edge labels come and go the same way.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const Den = Shelf.den;
  const { CASE } = Den;

  const PAGE = 2048, NEAR = 3.4, FAR = 6.5;
  const COLS = Math.floor(PAGE / Den.TILE.w), PER_PAGE = COLS * Math.floor(PAGE / Den.TILE.h);

  /* A case: the spine faces +z. The other faces are darker and plain. */
  function caseGeometry(THREE) {
    const g = new THREE.BoxGeometry(CASE.w, CASE.h, CASE.d);
    const shade = [0.5, 0.5, 0.72, 0.4, 1, 0.5];            // +x -x +y -y +z -z, four corners each
    const colours = new Float32Array(24 * 3);
    const uv = g.getAttribute("uv");
    for (let v = 0; v < 24; v++) {
      colours.fill(shade[Math.floor(v / 4)], v * 3, v * 3 + 3);
      if (Math.floor(v / 4) !== 4) uv.setXY(v, 0.5, 0.5);
    }
    g.setAttribute("color", new THREE.BufferAttribute(colours, 3));
    g.clearGroups();
    return g;
  }

  /* What a far-off spine looks like: a band at the head and the foot, darker at the edges. */
  function farTexture(THREE) {
    const c = Den.canvas(16, 128), ctx = c.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, 16, 128);
    ctx.fillStyle = "rgba(0,0,0,0.28)";
    ctx.fillRect(0, 0, 16, 26);
    ctx.fillRect(0, 106, 16, 8);
    ctx.fillRect(0, 0, 1, 128);
    ctx.fillRect(15, 0, 1, 128);
    ctx.fillStyle = "rgba(0,0,0,0.22)";
    ctx.fillRect(6, 38, 4, 54);
    return new THREE.CanvasTexture(c);
  }

  const VERTEX = "attribute vec2 aUv; uniform vec2 uScale; varying vec2 vUv;" +
    "void main() { vUv = uv * uScale + aUv; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }";
  const FRAGMENT = "uniform sampler2D map; varying vec2 vUv;" +
    "void main() { vec4 c = texture2D(map, vUv); if (c.a < 0.04) discard; gl_FragColor = c; }";

  /* `tools`: renderer, camera, images, islands (their z), pages (texture pages), changed(). */
  Den.createCases = function (THREE, layout, tools) {
    const { renderer, camera, images, changed } = tools;
    const group = new THREE.Group();
    const slots = layout.slots;
    const zero = new THREE.Matrix4().makeScale(0, 0, 0);
    const matrix = new THREE.Matrix4(), quat = new THREE.Quaternion(), colour = new THREE.Color();
    const up = new THREE.Vector3(0, 1, 0), one = new THREE.Vector3(1, 1, 1), point = new THREE.Vector3();

    const quatOf = (n) => quat.setFromAxisAngle(up, Math.atan2(n[0], n[1]));
    const matrixOf = (slot, forward) => matrix.compose(
      point.set(slot.pos[0] + slot.n[0] * forward, slot.pos[1], slot.pos[2] + slot.n[1] * forward), quatOf(slot.n), one);

    // ------------------------------------------------------------------ the boxes

    const geometry = caseGeometry(THREE);
    const map = farTexture(THREE);
    const solid = new THREE.MeshBasicMaterial({ map, vertexColors: true });
    const ghost = new THREE.MeshBasicMaterial({ map, vertexColors: true, transparent: true, opacity: 0.14, depthWrite: false });
    const where = [];                     // slot index -> [mesh, instance]
    for (const [seen, material] of [[true, solid], [false, ghost]]) {
      const mine = slots.filter((s) => s.thing.seen === seen);
      if (!mine.length) continue;
      const mesh = new THREE.InstancedMesh(geometry, material, mine.length);
      mine.forEach((slot, k) => {
        mesh.setMatrixAt(k, matrixOf(slot, 0));
        mesh.setColorAt(k, colour.setStyle(seen ? Den.colourOf(slot.thing.film) : "#cfc4e0").multiplyScalar(1 - slot.row * 0.045));
        where[slot.i] = [mesh, k];
      });
      mesh.frustumCulled = false;
      mesh.renderOrder = seen ? 0 : 1;
      group.add(mesh);
    }

    // ------------------------------------------------------------------ the drawn spines

    const pages = [];
    const tile = Den.canvas(Den.TILE.w, Den.TILE.h);
    const ctx = tile.getContext("2d");
    const source = new THREE.CanvasTexture(tile);
    const scale = new THREE.Vector2((Den.TILE.w - 1) / PAGE, Den.TILE.h / PAGE);
    const count = Math.min(tools.pages, Math.ceil(slots.length / PER_PAGE));
    for (let p = 0; p < count; p++) {
      const canvas = Den.canvas(PAGE, PAGE);
      const texture = new THREE.CanvasTexture(canvas);
      texture.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy());
      renderer.initTexture(texture);
      canvas.width = canvas.height = 1;             // it lives on the graphics card from here on
      const plane = new THREE.PlaneGeometry(CASE.w, CASE.h);
      const uvs = new Float32Array(PER_PAGE * 2);
      for (let k = 0; k < PER_PAGE; k++) {
        const px = (k % COLS) * Den.TILE.w, py = Math.floor(k / COLS) * Den.TILE.h;
        uvs.set([(px + 0.5) / PAGE, 1 - (py + Den.TILE.h) / PAGE], k * 2);
      }
      plane.setAttribute("aUv", new THREE.InstancedBufferAttribute(uvs, 2));
      const material = new THREE.ShaderMaterial({
        uniforms: { map: { value: texture }, uScale: { value: scale } },
        vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false,
      });
      const mesh = new THREE.InstancedMesh(plane, material, PER_PAGE);
      for (let k = 0; k < PER_PAGE; k++) mesh.setMatrixAt(k, zero);
      mesh.frustumCulled = false;
      mesh.renderOrder = 2;
      group.add(mesh);
      pages.push({ texture, mesh });
    }

    const total = count * PER_PAGE;
    const holder = new Array(total).fill(-1);        // tile -> slot index
    const tileOf = new Map();                        // slot index -> tile
    const drawnNear = new Set();                     // slots painted with their pictures asked for
    const dirty = new Set();                         // slot indexes waiting to be painted
    let hidden = -1;

    function place(k) {
      const page = pages[Math.floor(k / PER_PAGE)];
      const index = holder[k];
      page.mesh.setMatrixAt(k % PER_PAGE, index < 0 || index === hidden ? zero : matrixOf(slots[index], CASE.d / 2 + 0.0008));
      page.mesh.instanceMatrix.needsUpdate = true;
    }

    // ------------------------------------------------------------------ what is near

    const blocked = (from, to) => tools.islands.some((z) => {
      if ((from.z - z) * (to[2] - z) >= 0) return false;
      const t = (z - from.z) / (to[2] - from.z);
      return Math.abs(from.x + (to[0] - from.x) * t) < 2.25 && from.y + (to[1] - from.y) * t < 2;
    });

    const near = new Set();                          // slots that should show their pictures
    let nearSets = [];

    /* Hand the tiles to the closest cases that can be seen. */
    function refresh() {
      const eye = camera.position;
      const wanted = [];
      for (const slot of slots) {
        const dx = eye.x - slot.pos[0], dz = eye.z - slot.pos[2];
        if (dx * slot.n[0] + dz * slot.n[1] <= 0.05) continue;          // seen from behind
        const d = Math.hypot(dx, dz, eye.y - slot.pos[1]);
        if (d > FAR) continue;
        point.set(slot.pos[0], slot.pos[1], slot.pos[2]).project(camera);
        const inView = point.z < 1 && Math.abs(point.x) < 1.25 && Math.abs(point.y) < 1.35 && !blocked(eye, slot.pos);
        wanted.push({ slot, d, inView, score: d + (inView ? 0 : 4) });
      }
      wanted.sort((a, b) => a.score - b.score);
      wanted.length = Math.min(wanted.length, total);

      const keep = new Set(wanted.map((w) => w.slot.i));
      near.clear();
      const sets = new Map();
      for (const w of wanted) {
        if (w.inView && w.d < NEAR) {
          near.add(w.slot.i);
          if (w.slot.section.kind === "set" && !sets.has(w.slot.section.key)) sets.set(w.slot.section.key, w.d);
        }
      }
      nearSets = [...sets.keys()];

      let scan = 0;
      for (const w of wanted) {
        const index = w.slot.i;
        if (tileOf.has(index)) {
          if (near.has(index) && !drawnNear.has(index)) dirty.add(index);
          continue;
        }
        while (scan < total && holder[scan] >= 0 && keep.has(holder[scan])) scan += 1;
        if (scan >= total) break;
        const old = holder[scan];
        if (old >= 0) { tileOf.delete(old); drawnNear.delete(old); dirty.delete(old); }
        holder[scan] = index;
        tileOf.set(index, scan);
        dirty.add(index);
        pages[Math.floor(scan / PER_PAGE)].mesh.setMatrixAt(scan % PER_PAGE, zero);      // shown once drawn
        pages[Math.floor(scan / PER_PAGE)].mesh.instanceMatrix.needsUpdate = true;
        scan += 1;
      }
    }

    // ------------------------------------------------------------------ drawing

    const position = new THREE.Vector2();
    function repaint(index) {
      if (tileOf.has(index)) dirty.add(index);
      drawnNear.delete(index);
      changed();
    }

    /* Draw up to `limit` waiting spines onto their tiles. True if anything was drawn. */
    function paint(limit) {
      if (!dirty.size) return false;
      const batch = [];
      for (const index of dirty) {
        batch.push(index);
        if (batch.length >= limit) break;
      }
      // Each page's smaller copies are remade once, with its last tile of the batch.
      const last = new Map(batch.map((index) => [Math.floor(tileOf.get(index) / PER_PAGE), index]));
      batch.forEach((index) => {
        dirty.delete(index);
        const k = tileOf.get(index);
        const slot = slots[index];
        const close = near.has(index);
        Den.paintSpine(ctx, slot, tools.artOf(slot), images, close, () => repaint(index));
        if (close) drawnNear.add(index);
        const number = Math.floor(k / PER_PAGE);
        const cell = k % PER_PAGE;
        position.set((cell % COLS) * Den.TILE.w, PAGE - (Math.floor(cell / COLS) + 1) * Den.TILE.h);
        pages[number].texture.generateMipmaps = last.get(number) === index;
        renderer.copyTextureToTexture(position, source, pages[number].texture);
        place(k);
      });
      return true;
    }

    // ------------------------------------------------------------------ shelf labels

    const labels = new Map();            // label index -> mesh
    const MOST_LABELS = 40;
    function drop(i) {
      const mesh = labels.get(i);
      group.remove(mesh);
      mesh.geometry.dispose();
      mesh.material.map.dispose();
      mesh.material.dispose();
      labels.delete(i);
    }
    /* The nearest labels in view, each with its own small canvas. */
    function refreshLabels() {
      const eye = camera.position;
      const close = [];
      layout.labels.forEach((label, i) => {
        const dx = eye.x - label.pos[0], dz = eye.z - label.pos[2];
        const d = Math.hypot(dx, dz);
        if (d > 4.5 || dx * label.n[0] + dz * label.n[1] <= 0) return;
        point.set(label.pos[0], label.pos[1], label.pos[2]).project(camera);
        if (point.z < 1 && Math.abs(point.x) < 1.6 && Math.abs(point.y) < 1.4 && !blocked(eye, label.pos)) close.push({ i, d });
      });
      close.sort((a, b) => a.d - b.d);
      close.length = Math.min(close.length, MOST_LABELS);
      const keep = new Set(close.map((c) => c.i));
      for (const i of [...labels.keys()]) if (!keep.has(i)) drop(i);
      for (const { i } of close) {
        if (labels.has(i)) continue;
        const label = layout.labels[i];
        const texture = new THREE.CanvasTexture(Den.paintLabel(label.section, label.width, 0.036));
        texture.anisotropy = 4;
        const mesh = new THREE.Mesh(new THREE.PlaneGeometry(label.width, 0.036), new THREE.MeshBasicMaterial({ map: texture }));
        mesh.position.set(...label.pos);
        mesh.quaternion.copy(quatOf(label.n));
        group.add(mesh);
        labels.set(i, mesh);
      }
    }

    return {
      group,
      refresh() { refresh(); refreshLabels(); },
      paint,
      waiting: () => dirty.size,
      nearSets: () => nearSets,
      /* Redraw every case of a section (its pictures have just become known). */
      repaintWhere(test) { for (const slot of slots) if (test(slot)) repaint(slot.i); },
      /* Take one case off the shelf (it is in the hand), or put it back with -1. */
      hide(index) {
        const before = hidden;
        hidden = index;
        for (const i of [before, index]) {
          if (i < 0 || !where[i]) continue;
          const [mesh, k] = where[i];
          mesh.setMatrixAt(k, i === index ? zero : matrixOf(slots[i], 0));
          mesh.instanceMatrix.needsUpdate = true;
          if (tileOf.has(i)) place(tileOf.get(i));
        }
        changed();
      },
      stats: () => ({ tiles: tileOf.size, capacity: total, near: near.size, labels: labels.size }),
    };
  };
})();
