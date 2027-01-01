/*
 * Movie shelf, the 3D den: where you are and how you get about. Walking slides along walls and furniture;
 * a glide (a tap on the floor, or "Go to shelf") finds its way round them on a grid.
 */
(function () {
  "use strict";
  const Den = window.Shelf.den;

  const RADIUS = 0.22, CELL = 0.2, WALK = 1.7, GLIDE = 2.8, TURN = 1.9;
  const EYE = (Den.EYE = 1.45);
  const clamp = (v, low, high) => Math.min(high, Math.max(low, v));
  const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a));

  Den.createWalk = function (camera) {
    const at = { x: 0, z: 1.25, yaw: 0, pitch: 0 };
    const push = { forward: 0, side: 0, turn: 0 };
    let bounds = null, boxes = [], grid = null, cols = 0, rows = 0, glide = null;

    function canStand(x, z) {
      if (!bounds || x < bounds.x0 || x > bounds.x1 || z < bounds.z0 || z > bounds.z1) return false;
      return !boxes.some((b) => x > b.x0 - RADIUS && x < b.x1 + RADIUS && z > b.z0 - RADIUS && z < b.z1 + RADIUS);
    }

    function place() {
      camera.position.set(at.x, EYE, at.z);
      camera.rotation.set(at.pitch, at.yaw, 0, "YXZ");
      camera.updateMatrixWorld();
    }

    // -------------------------------------------------------------------------------- the grid

    const cellX = (i) => bounds.x0 + i * CELL, cellZ = (j) => bounds.z0 + j * CELL;

    function setRoom(room, obstacles) {
      bounds = { x0: -room.w / 2 + RADIUS, x1: room.w / 2 - RADIUS, z0: -room.d + RADIUS, z1: room.front - RADIUS };
      boxes = obstacles;
      cols = Math.floor((bounds.x1 - bounds.x0) / CELL) + 1;
      rows = Math.floor((bounds.z1 - bounds.z0) / CELL) + 1;
      grid = new Uint8Array(cols * rows);
      for (let j = 0; j < rows; j++) {
        for (let i = 0; i < cols; i++) grid[j * cols + i] = canStand(cellX(i), cellZ(j)) ? 1 : 0;
      }
      if (!canStand(at.x, at.z)) {
        const near = nearest(at.x, at.z);
        if (near >= 0) { at.x = cellX(near % cols); at.z = cellZ(Math.floor(near / cols)); }
      }
      place();
    }

    function nearest(x, z) {
      let best = -1, far = Infinity;
      for (let n = 0; n < grid.length; n++) {
        if (!grid[n]) continue;
        const d = (cellX(n % cols) - x) ** 2 + (cellZ(Math.floor(n / cols)) - z) ** 2;
        if (d < far) { far = d; best = n; }
      }
      return best;
    }

    const clear = (ax, az, bx, bz) => {
      const steps = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.05);
      for (let s = 1; s <= steps; s++) {
        if (!canStand(ax + ((bx - ax) * s) / steps, az + ((bz - az) * s) / steps)) return false;
      }
      return true;
    };

    /* Points to walk through to reach (x, z), or the nearest spot to it. */
    function route(x, z) {
      const start = nearest(at.x, at.z), goal = nearest(x, z);
      if (start < 0 || goal < 0) return [];
      const end = canStand(x, z) ? [x, z] : [cellX(goal % cols), cellZ(Math.floor(goal / cols))];
      if (clear(at.x, at.z, end[0], end[1])) return [end];
      const from = new Int32Array(grid.length).fill(-1);
      from[start] = start;
      const queue = [start];
      for (let head = 0; head < queue.length && from[goal] < 0; head++) {
        const n = queue[head], i = n % cols, j = Math.floor(n / cols);
        for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
          const a = i + di, b = j + dj;
          if (a < 0 || b < 0 || a >= cols || b >= rows) continue;
          const m = b * cols + a;
          if (from[m] >= 0 || !grid[m] || (di && dj && !(grid[j * cols + a] && grid[b * cols + i]))) continue;
          from[m] = n;
          queue.push(m);
        }
      }
      if (from[goal] < 0) return [];
      const cells = [];
      for (let n = goal; n !== start; n = from[n]) cells.push([cellX(n % cols), cellZ(Math.floor(n / cols))]);
      cells.reverse();
      cells.push(end);
      // Cut the corners: head for the furthest point that can be seen.
      const out = [];
      let px = at.x, pz = at.z;
      for (let k = 0; k < cells.length; ) {
        let far = k;
        for (let m = cells.length - 1; m > k; m--) if (clear(px, pz, cells[m][0], cells[m][1])) { far = m; break; }
        [px, pz] = cells[far];
        out.push(cells[far]);
        k = far + 1;
      }
      return out;
    }

    // -------------------------------------------------------------------------------- moving

    function step(dx, dz) {
      let moved = false;
      if (dx && canStand(at.x + dx, at.z)) { at.x += dx; moved = true; }
      if (dz && canStand(at.x, at.z + dz)) { at.z += dz; moved = true; }
      return moved;
    }

    /* Move for `dt` seconds. True when anything changed. */
    function update(dt) {
      let changed = false;
      if (push.turn) { at.yaw += push.turn * TURN * dt; changed = true; }
      const size = Math.hypot(push.forward, push.side);
      if (size > 0.05) {
        glide = null;
        const scale = (WALK * dt) / Math.max(1, size);
        const sin = Math.sin(at.yaw), cos = Math.cos(at.yaw);
        step((-sin * push.forward + cos * push.side) * scale, (-cos * push.forward - sin * push.side) * scale);
        changed = true;
      }
      if (glide) {
        let left = GLIDE * dt;
        while (left > 0 && glide.points.length) {
          const [x, z] = glide.points[0];
          const d = Math.hypot(x - at.x, z - at.z);
          if (d <= left) { at.x = x; at.z = z; left -= d; glide.points.shift(); }
          else { at.x += ((x - at.x) / d) * left; at.z += ((z - at.z) / d) * left; left = 0; }
        }
        const ease = Math.min(1, dt * 6);
        if (glide.yaw !== null) {
          at.yaw += angle(glide.yaw - at.yaw) * ease;
          at.pitch += (glide.pitch - at.pitch) * ease;
        }
        const turned = glide.yaw === null || (Math.abs(angle(glide.yaw - at.yaw)) < 0.01 && Math.abs(glide.pitch - at.pitch) < 0.01);
        if (!glide.points.length && turned) {
          if (glide.yaw !== null) { at.yaw = glide.yaw; at.pitch = glide.pitch; }
          const done = glide.done;
          glide = null;
          if (done) done();
        }
        changed = true;
      }
      if (changed) place();
      return changed;
    }

    return {
      at, push, setRoom, update, canStand, place,
      look(dx, dy) {
        if (glide) glide.yaw = null;            // a look of your own wins over the one a glide ends with
        at.yaw = angle(at.yaw + dx);
        at.pitch = clamp(at.pitch + dy, -1.1, 1.1);
        place();
      },
      /* options: yaw and pitch to end on, instant (no glide), done. */
      goTo(x, z, options) {
        const o = options || {};
        const points = route(x, z);
        const yaw = o.yaw === undefined ? null : o.yaw, pitch = o.pitch || 0;
        if (o.instant) {
          const last = points[points.length - 1];
          if (last) [at.x, at.z] = last;
          if (yaw !== null) { at.yaw = yaw; at.pitch = pitch; }
          glide = null;
          place();
          if (o.done) o.done();
        } else glide = { points, yaw, pitch, done: o.done };
      },
      stop() { glide = null; push.forward = push.side = push.turn = 0; },
      busy: () => Boolean(glide || push.forward || push.side || push.turn),
    };
  };
})();
