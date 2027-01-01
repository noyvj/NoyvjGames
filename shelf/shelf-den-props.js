/*
 * Movie shelf, the 3D den's room: walls, bookcases, furniture, framed posters of the owner's films and the
 * decorations as small objects. Everything is made here from simple shapes; nothing is downloaded but the
 * posters in the frames.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const Den = Shelf.den;

  /* Small helpers over Three.js, with one material per colour. */
  function kit(THREE) {
    const cache = new Map();
    const mat = (colour, basic) => {
      const key = colour + (basic ? "!" : "");
      if (!cache.has(key)) {
        cache.set(key, basic ? new THREE.MeshBasicMaterial({ color: colour }) : new THREE.MeshLambertMaterial({ color: colour }));
      }
      return cache.get(key);
    };
    const put = (group, geometry, material, x, y, z) => {
      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(x, y, z);
      group.add(mesh);
      return mesh;
    };
    return {
      mat, put,
      box: (g, w, h, d, colour, x, y, z) => put(g, new THREE.BoxGeometry(w, h, d), mat(colour), x, y, z),
      cyl: (g, top, bottom, h, colour, x, y, z, sides) =>
        put(g, new THREE.CylinderGeometry(top, bottom, h, sides || 14), mat(colour), x, y, z),
      ball: (g, r, colour, x, y, z) => put(g, new THREE.SphereGeometry(r, 12, 9), mat(colour), x, y, z),
      torus: (g, r, tube, colour, x, y, z, arc) =>
        put(g, new THREE.TorusGeometry(r, tube, 6, 22, arc === undefined ? Math.PI * 2 : arc), mat(colour), x, y, z),
    };
  }

  // ------------------------------------------------------------------------------------ decorations

  /* Each stands on y = 0, faces +z, is at most 0.27 high and about Den.decorWidth wide. */
  const DECOR = {
    "bookend-left"(K, g) {
      K.box(g, 0.012, 0.19, 0.13, "#7d8ca8", 0.03, 0.095, 0);
      K.box(g, 0.07, 0.012, 0.13, "#63718c", 0.001, 0.006, 0);
      const wedge = K.box(g, 0.075, 0.012, 0.1, "#63718c", 0, 0.045, 0);
      wedge.rotation.z = 0.9;
      K.ball(g, 0.011, "#dfe6f5", 0.03, 0.2, 0);
    },
    "bookend-right"(K, g) {
      DECOR["bookend-left"](K, g);
      g.scale.x = -1;
    },
    plant(K, g) {
      K.cyl(g, 0.042, 0.03, 0.07, "#c0673f", 0, 0.035, 0);
      K.cyl(g, 0.046, 0.046, 0.014, "#d97d52", 0, 0.073, 0);
      [[0, 0.16, 0, 0], [-0.03, 0.135, 0.01, 0.6], [0.03, 0.135, -0.01, -0.6], [-0.035, 0.11, 0.02, 1.2], [0.035, 0.11, 0.02, -1.2]]
        .forEach(([x, y, z, tilt], i) => {
          const leaf = K.ball(g, 0.022, ["#3f9d5a", "#57b36c", "#2f8a4c"][i % 3], x, y, z);
          leaf.scale.set(0.75, 2.2, 0.4);
          leaf.rotation.z = tilt;
        });
    },
    lamp(K, g) {
      const THREE = g.userData.THREE;
      K.cyl(g, 0.038, 0.042, 0.012, "#6d7187", 0, 0.006, 0);
      K.cyl(g, 0.006, 0.006, 0.15, "#8b8fa3", 0, 0.085, 0);
      K.cyl(g, 0.03, 0.058, 0.07, "#e8b443", 0, 0.19, 0);
      K.put(g, new THREE.CylinderGeometry(0.05, 0.05, 0.004, 14), K.mat("#fff0b8", true), 0, 0.154, 0);
    },
    popcorn(K, g) {
      const tub = K.cyl(g, 0.058, 0.044, 0.13, "#f4f1ea", 0, 0.065, 0, 4);
      tub.rotation.y = Math.PI / 4;
      for (const x of [-0.022, 0, 0.022]) K.box(g, 0.01, 0.125, 0.082, "#d2443f", x, 0.065, 0);
      K.box(g, 0.086, 0.012, 0.086, "#d2443f", 0, 0.128, 0);
      [[-0.028, 0.148, 0.01], [0.005, 0.162, 0], [0.03, 0.145, 0.015], [-0.008, 0.143, 0.03], [0.018, 0.15, -0.02], [-0.022, 0.145, -0.022]]
        .forEach(([x, y, z], i) => K.ball(g, 0.019, i % 2 ? "#ffe9a8" : "#fff3cf", x, y, z));
    },
    clapperboard(K, g) {
      K.box(g, 0.11, 0.085, 0.014, "#2b2d38", 0, 0.043, 0);
      K.box(g, 0.11, 0.022, 0.018, "#f4f1ea", 0, 0.096, 0);
      const arm = K.box(g, 0.112, 0.022, 0.018, "#f4f1ea", -0.004, 0.128, 0);
      arm.rotation.z = 0.24;
      for (let i = 0; i < 4; i++) {
        K.box(g, 0.012, 0.022, 0.02, "#2b2d38", -0.042 + i * 0.028, 0.096, 0).rotation.z = -0.5;
        const stripe = K.box(g, 0.012, 0.022, 0.02, "#2b2d38", -0.045 + i * 0.027, 0.118 + i * 0.0065, 0);
        stripe.rotation.z = -0.26;
      }
      K.box(g, 0.085, 0.004, 0.016, "#8b8fa3", 0, 0.055, 0.001);
      K.box(g, 0.085, 0.004, 0.016, "#8b8fa3", 0, 0.03, 0.001);
    },
    ticket(K, g) {
      K.box(g, 0.07, 0.012, 0.05, "#46344f", 0, 0.006, 0);
      K.box(g, 0.085, 0.17, 0.006, "#e8a33d", 0, 0.097, 0);
      K.cyl(g, 0.022, 0.022, 0.008, "#fff0c4", 0, 0.14, 0, 5).rotation.x = Math.PI / 2;
      for (const y of [0.04, 0.058, 0.076]) K.box(g, 0.055, 0.006, 0.008, "#5a3a12", 0, y, 0);
    },
    reel(K, g) {
      const face = (r, colour, x, y, z) => { K.cyl(g, r, r, 0.012, colour, x, y, z, 24).rotation.x = Math.PI / 2; };
      face(0.062, "#9aa3b8", 0, 0.064, 0);
      face(0.052, "#5d667c", 0, 0.064, 0.004);
      for (let i = 0; i < 6; i++) face(0.013, "#cfd5e3", Math.cos(i * 1.047) * 0.033, 0.064 + Math.sin(i * 1.047) * 0.033, 0.008);
      face(0.009, "#241a2e", 0, 0.064, 0.01);
    },
    globe(K, g) {
      K.cyl(g, 0.036, 0.042, 0.012, "#a8782a", 0, 0.006, 0);
      K.cyl(g, 0.006, 0.006, 0.04, "#c9973c", 0, 0.03, 0);
      K.ball(g, 0.056, "#3f7fd0", 0, 0.11, 0);
      [[-0.025, 0.135, 0.044, 0.022], [0.03, 0.1, 0.043, 0.026], [-0.015, 0.075, 0.042, 0.016], [0.015, 0.15, 0.03, 0.015]]
        .forEach(([x, y, z, r]) => { K.ball(g, r, "#57b36c", x, y, z).scale.z = 0.45; });
      K.torus(g, 0.066, 0.005, "#c9973c", 0, 0.11, 0, Math.PI).rotation.z = -Math.PI / 2;
    },
    pumpkin(K, g) {
      for (const [x, colour, s] of [[-0.028, "#e07a24", 0.9], [0.028, "#e07a24", 0.9], [0, "#f2902f", 1]]) {
        K.ball(g, 0.046, colour, x, 0.047 * s, 0).scale.set(0.75, s, 1);
      }
      K.cyl(g, 0.008, 0.011, 0.028, "#4f7d3a", 0, 0.103, 0, 7).rotation.z = 0.2;
    },
    rocket(K, g) {
      K.cyl(g, 0.026, 0.033, 0.13, "#e6e9f2", 0, 0.1, 0);
      K.cyl(g, 0.001, 0.026, 0.06, "#d2443f", 0, 0.195, 0);
      for (let i = 0; i < 3; i++) {
        const a = (i * Math.PI * 2) / 3;
        const fin = K.box(g, 0.007, 0.075, 0.035, "#d2443f", Math.sin(a) * 0.04, 0.04, Math.cos(a) * 0.04);
        fin.rotation.y = a;
      }
      K.cyl(g, 0.013, 0.013, 0.008, "#4aa3d8", 0, 0.12, 0.028).rotation.x = Math.PI / 2;
      K.cyl(g, 0.018, 0.024, 0.02, "#6d7187", 0, 0.027, 0);
    },
    trophy(K, g) {
      K.box(g, 0.075, 0.03, 0.06, "#6b4428", 0, 0.015, 0);
      K.box(g, 0.035, 0.012, 0.004, "#f0bf35", 0, 0.016, 0.031);
      K.cyl(g, 0.025, 0.032, 0.012, "#f0bf35", 0, 0.036, 0);
      K.cyl(g, 0.007, 0.007, 0.05, "#d9a520", 0, 0.067, 0);
      K.cyl(g, 0.048, 0.02, 0.085, "#f0bf35", 0, 0.134, 0);
      for (const side of [-1, 1]) K.torus(g, 0.022, 0.005, "#d9a520", side * 0.047, 0.14, 0);
    },
    star(K, g) {
      const THREE = g.userData.THREE;
      const shape = new THREE.Shape();
      for (let i = 0; i <= 10; i++) {
        const a = Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 ? 0.026 : 0.062;
        shape[i ? "lineTo" : "moveTo"](Math.cos(a) * r, Math.sin(a) * r);
      }
      K.box(g, 0.065, 0.03, 0.04, "#46344f", 0, 0.015, 0);
      K.cyl(g, 0.006, 0.006, 0.05, "#a8782a", 0, 0.055, 0);
      K.put(g, new THREE.ExtrudeGeometry(shape, { depth: 0.014, bevelEnabled: false }), K.mat("#ffce3d"), 0, 0.13, -0.007);
    },
    camera(K, g) {
      for (const [x, z] of [[-0.035, 0.03], [0.035, 0.03], [0, -0.035]]) {
        const leg = K.cyl(g, 0.004, 0.004, 0.085, "#8b8fa3", x / 2, 0.04, z / 2, 6);
        leg.rotation.set(-z * 11, 0, x * 11);
      }
      K.box(g, 0.085, 0.065, 0.05, "#5b6076", -0.005, 0.11, 0);
      K.cyl(g, 0.02, 0.026, 0.035, "#2b2d38", 0.052, 0.11, 0).rotation.z = -Math.PI / 2;
      for (const [x, r] of [[-0.028, 0.028], [0.022, 0.022]]) K.cyl(g, r, r, 0.016, "#434759", x, 0.145 + r, 0).rotation.x = Math.PI / 2;
      K.ball(g, 0.005, "#d2443f", 0.022, 0.13, 0.027);
    },
    projector(K, g) {
      for (const x of [-0.035, 0.03]) K.box(g, 0.012, 0.035, 0.05, "#4b4f61", x, 0.018, 0);
      K.box(g, 0.095, 0.07, 0.06, "#7a4550", -0.005, 0.07, 0);
      K.cyl(g, 0.017, 0.017, 0.03, "#2b2d38", 0.055, 0.075, 0).rotation.z = Math.PI / 2;
      K.cyl(g, 0.01, 0.01, 0.004, "#fff0b8", 0.072, 0.075, 0).rotation.z = Math.PI / 2;
      for (const [x, r] of [[-0.035, 0.034], [0.028, 0.027]]) K.cyl(g, r, r, 0.012, "#9aa3b8", x, 0.105 + r, 0, 20).rotation.x = Math.PI / 2;
    },
    crystal(K, g) {
      const THREE = g.userData.THREE;
      K.box(g, 0.09, 0.022, 0.06, "#554a63", 0, 0.011, 0);
      for (const [x, h, r, colour, tilt] of [[0, 0.17, 0.028, "#8d7bf0", 0], [-0.034, 0.1, 0.018, "#6fb8e8", 0.35], [0.034, 0.08, 0.017, "#b06fd8", -0.35]]) {
        const gem = K.put(g, new THREE.OctahedronGeometry(r), K.mat(colour), x, 0.018 + h / 2, 0);
        gem.scale.y = h / (2 * r);
        gem.rotation.z = tilt;
      }
    },
    neon(K, g) {
      const THREE = g.userData.THREE;
      K.box(g, 0.14, 0.12, 0.012, "#1d1630", 0, 0.115, 0);
      for (const x of [-0.045, 0.045]) K.cyl(g, 0.005, 0.005, 0.055, "#6d7187", x, 0.03, 0, 6);
      K.box(g, 0.12, 0.008, 0.04, "#6d7187", 0, 0.004, 0);
      const points = [[0, -0.032], [-0.04, 0.004], [-0.032, 0.032], [-0.012, 0.032], [0, 0.015], [0.012, 0.032],
        [0.032, 0.032], [0.04, 0.004]].map(([x, y]) => new THREE.Vector3(x, y, 0));
      const heart = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points, true), 48, 0.0045, 6, true);
      K.put(g, heart, K.mat("#ff5fa8", true), 0, 0.118, 0.012);
      K.put(g, new THREE.BoxGeometry(0.025, 0.007, 0.007), K.mat("#5fe1ff", true), 0, 0.068, 0.01);
    },
  };

  function decorObject(THREE, K, key) {
    const g = new THREE.Group();
    g.userData.THREE = THREE;
    if (Object.prototype.hasOwnProperty.call(DECOR, key)) DECOR[key](K, g);
    else K.box(g, 0.07, 0.07, 0.07, "#8d7bf0", 0, 0.035, 0);
    return g;
  }
  Den.decorKeys = Object.keys(DECOR);

  // ------------------------------------------------------------------------------------ textures made here

  function drawn(THREE, w, h, paint, repeat) {
    const c = Den.canvas(w, h);
    paint(c.getContext("2d"), w, h);
    const t = new THREE.CanvasTexture(c);
    if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
    t.anisotropy = 4;
    return t;
  }

  /* A steady pseudo-random, so the room looks the same every visit. */
  function dice(seed) {
    let s = seed;
    return () => (s = (s * 16807) % 2147483647) / 2147483647;
  }

  function planks(ctx, w, h) {
    const roll = dice(7);
    for (let i = 0; i < 8; i++) {
      const x = (i * w) / 8;
      let y = -roll() * h;
      while (y < h) {
        const len = h * (0.35 + roll() * 0.5);
        ctx.fillStyle = "hsl(26, " + (36 + roll() * 10) + "%, " + (19 + roll() * 8) + "%)";
        ctx.fillRect(x, y, w / 8, len);
        ctx.fillStyle = "rgba(0,0,0,0.35)";
        ctx.fillRect(x, y + len - 2, w / 8, 2);
        y += len;
      }
      ctx.fillStyle = "rgba(0,0,0,0.4)";
      ctx.fillRect(x, 0, 2, h);
    }
  }

  function rug(ctx, w, h) {
    ctx.fillStyle = "#6e2f33";
    ctx.fillRect(0, 0, w, h);
    for (const [inset, colour] of [[14, "#d9b26a"], [24, "#24413f"], [44, "#d9b26a"], [50, "#7c363a"]]) {
      ctx.fillStyle = colour;
      ctx.fillRect(inset, inset, w - 2 * inset, h - 2 * inset);
    }
    for (let x = 90; x < w - 60; x += 74) {
      for (let y = 90; y < h - 60; y += 74) {
        ctx.fillStyle = ((x + y) / 74) % 2 < 1 ? "#d9b26a" : "#24413f";
        ctx.beginPath();
        ctx.moveTo(x, y - 22); ctx.lineTo(x + 22, y); ctx.lineTo(x, y + 22); ctx.lineTo(x - 22, y);
        ctx.fill();
      }
    }
  }

  function night(ctx, w, h) {
    const sky = ctx.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, "#0c1230");
    sky.addColorStop(1, "#33406e");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);
    const roll = dice(31);
    ctx.fillStyle = "#e8ecff";
    for (let i = 0; i < 60; i++) ctx.fillRect(roll() * w, roll() * h * 0.7, 2, 2);
    ctx.beginPath();
    ctx.arc(w * 0.72, h * 0.22, 20, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#0a0d1c";
    ctx.beginPath();
    ctx.moveTo(0, h);
    for (let x = 0; x <= w; x += 32) ctx.lineTo(x, h - 40 - roll() * 55);
    ctx.lineTo(w, h);
    ctx.fill();
  }

  // ------------------------------------------------------------------------------------ the room

  /* Every plank and panel of every bookcase, as one instanced box. */
  function bookcases(THREE, layout) {
    const pieces = [];
    const { UNIT } = Den;
    for (const unit of layout.units) {
      const turned = Math.abs(unit.n[0]) > 0.5;
      const add = (along, y, back, wide, high, deep, colour) => {
        const p = layout.at(unit, along, y, back);
        pieces.push({ p, size: turned ? [deep, high, wide] : [wide, high, deep], colour });
      };
      add(UNIT.w / 2, UNIT.h / 2, UNIT.depth - 0.008, UNIT.w, UNIT.h, 0.012, "#3a2416");
      for (const along of [0.01, UNIT.w - 0.01]) add(along, UNIT.h / 2, UNIT.depth / 2, 0.02, UNIT.h, UNIT.depth, "#6b4427");
      for (const board of UNIT.boards) add(UNIT.w / 2, board - 0.019, UNIT.depth / 2, UNIT.w - 0.04, 0.038, UNIT.depth - 0.004, "#7a5230");
      add(UNIT.w / 2, UNIT.h + 0.012, UNIT.depth / 2, UNIT.w + 0.01, 0.028, UNIT.depth + 0.012, "#7a5230");
      add(UNIT.w / 2, 0.028, UNIT.depth / 2 + 0.012, UNIT.w - 0.04, 0.056, UNIT.depth - 0.03, "#2c1b10");
    }
    const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshLambertMaterial(), pieces.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), colour = new THREE.Color();
    pieces.forEach((piece, i) => {
      m.compose(new THREE.Vector3(...piece.p), q, new THREE.Vector3(...piece.size));
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, colour.set(piece.colour));
    });
    mesh.frustumCulled = false;
    return mesh;
  }

  /* The box on the floor a unit takes up (and, with `backOnly`, just its back panel). */
  function unitBox(layout, unit, backOnly) {
    const a = layout.at(unit, 0, 0, backOnly ? Den.UNIT.depth - 0.02 : 0);
    const b = layout.at(unit, Den.UNIT.w, 0, Den.UNIT.depth);
    return {
      x0: Math.min(a[0], b[0]), x1: Math.max(a[0], b[0]), z0: Math.min(a[2], b[2]), z1: Math.max(a[2], b[2]),
      y0: 0, y1: Den.UNIT.h,
    };
  }

  /* `frames` are up to six films with posters; `images` fetches them. */
  Den.buildRoom = function (THREE, layout, data, images, frames, redraw) {
    const K = kit(THREE);
    const group = new THREE.Group();
    const { w, d, front, h } = layout.room;
    const length = front + d, mid = (front - d) / 2;

    const plane = (width, height, material, x, y, z, rx, ry) => {
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, height, Math.ceil(width * 3), Math.ceil(height * 3)), material);
      mesh.position.set(x, y, z);
      mesh.rotation.set(rx || 0, ry || 0, 0);
      group.add(mesh);
      return mesh;
    };
    plane(w, length, new THREE.MeshLambertMaterial({ map: drawn(THREE, 512, 512, planks, [w / 2.2, length / 2.2]) }), 0, 0, mid, -Math.PI / 2);
    plane(w, length, K.mat("#2e211f"), 0, h, mid, Math.PI / 2);
    const wall = K.mat("#5c3a34");
    plane(w, h, wall, 0, h / 2, -d, 0, 0);
    plane(w, h, wall, 0, h / 2, front, 0, Math.PI);
    plane(length, h, wall, -w / 2, h / 2, mid, 0, Math.PI / 2);
    plane(length, h, wall, w / 2, h / 2, mid, 0, -Math.PI / 2);
    for (const [sx, sz, x, z] of [[w, 0.02, 0, -d + 0.01], [w, 0.02, 0, front - 0.01], [0.02, length, -w / 2 + 0.01, mid], [0.02, length, w / 2 - 0.01, mid]]) {
      K.box(group, sx, 0.09, sz, "#2c1b10", x, 0.045, z);
      K.box(group, sx, 0.05, sz, "#2c1b10", x, h - 0.025, z);
    }

    group.add(bookcases(THREE, layout));
    const obstacles = layout.units.map((u) => unitBox(layout, u, false));
    const occluders = layout.units.map((u) => unitBox(layout, u, true));
    const solid = (x, z, wide, deep, high) => {
      const box = { x0: x - wide / 2, x1: x + wide / 2, z0: z - deep / 2, z1: z + deep / 2, y0: 0, y1: high };
      obstacles.push(box);
      occluders.push(box);
    };

    // rug, sofa, coffee table
    plane(3.0, 2.1, new THREE.MeshLambertMaterial({ map: drawn(THREE, 640, 448, rug) }), 0, 0.006, 1.85, -Math.PI / 2);
    const sofa = "#3f6152", sofaDark = "#33503f";
    K.box(group, 2.0, 0.24, 0.82, sofaDark, 0, 0.19, 3.08);
    for (const x of [-0.46, 0.46]) K.box(group, 0.9, 0.14, 0.66, sofa, x, 0.37, 3.0);
    K.box(group, 2.0, 0.56, 0.2, sofa, 0, 0.58, 3.42);
    for (const x of [-1.03, 1.03]) {
      K.box(group, 0.14, 0.4, 0.82, sofaDark, x, 0.35, 3.08);
      K.cyl(group, 0.085, 0.085, 0.82, sofa, x, 0.57, 3.08).rotation.x = Math.PI / 2;
    }
    const cushion = (x, colour, turn) => { const c = K.box(group, 0.36, 0.34, 0.12, colour, x, 0.6, 3.22); c.rotation.set(-0.2, 0, turn); };
    cushion(-0.66, "#d98b4a", 0.12);
    cushion(0.68, "#b9505a", -0.15);
    solid(0, 3.14, 2.24, 0.95, 0.9);

    K.box(group, 0.95, 0.05, 0.5, "#6b4427", 0, 0.38, 2.15);
    for (const x of [-0.42, 0.42]) for (const z of [1.96, 2.34]) K.box(group, 0.05, 0.36, 0.05, "#3a2416", x, 0.18, z);
    K.cyl(group, 0.04, 0.035, 0.09, "#e6e1d6", 0.25, 0.45, 2.2);
    K.torus(group, 0.025, 0.007, "#e6e1d6", 0.295, 0.45, 2.2);
    const bowl = decorObject(THREE, K, "popcorn");
    bowl.position.set(-0.2, 0.405, 2.12);
    group.add(bowl);
    solid(0, 2.15, 0.95, 0.5, 0.42);

    // a floor lamp, the warm light of the room
    K.cyl(group, 0.16, 0.18, 0.04, "#2b2630", -1.65, 0.02, 3.2);
    K.cyl(group, 0.014, 0.014, 1.38, "#8b8fa3", -1.65, 0.72, 3.2);
    const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.25, 0.28, 20, 1, true),
      new THREE.MeshBasicMaterial({ color: "#ffcf82", side: THREE.DoubleSide }));
    shade.position.set(-1.65, 1.5, 3.2);
    group.add(shade);
    solid(-1.65, 3.2, 0.36, 0.36, 1.65);

    // a side table with a plant, and a low cabinet with an old television
    K.cyl(group, 0.24, 0.24, 0.04, "#6b4427", 1.6, 0.5, 3.2);
    K.cyl(group, 0.04, 0.12, 0.48, "#3a2416", 1.6, 0.25, 3.2);
    const plant = decorObject(THREE, K, "plant");
    plant.scale.setScalar(2.2);
    plant.position.set(1.6, 0.52, 3.2);
    group.add(plant);
    solid(1.6, 3.2, 0.48, 0.48, 0.9);

    const tvX = w / 2 - 0.26;
    K.box(group, 0.46, 0.5, 1.0, "#5a3a22", tvX, 0.25, 2.35);
    for (const z of [2.1, 2.6]) K.box(group, 0.02, 0.04, 0.14, "#c9a45c", tvX - 0.24, 0.3, z);
    K.box(group, 0.4, 0.46, 0.62, "#26222c", tvX + 0.01, 0.73, 2.35);
    K.box(group, 0.012, 0.34, 0.44, "#16141c", tvX - 0.196, 0.75, 2.31);
    const glow = plane(0.4, 0.3, K.mat("#3d5a80", true), tvX - 0.204, 0.75, 2.31, 0, -Math.PI / 2);
    glow.geometry.computeBoundingSphere();
    solid(tvX, 2.35, 0.48, 1.02, 0.98);

    // a window with the night outside
    const wx = -w / 2 + 0.012, wz = 2.35;
    plane(1.0, 1.1, new THREE.MeshBasicMaterial({ map: drawn(THREE, 320, 352, night) }), wx, 1.5, wz, 0, Math.PI / 2);
    for (const [y, z, high, wide] of [[2.08, wz, 0.08, 1.14], [0.92, wz, 0.08, 1.14], [1.5, wz - 0.54, 1.12, 0.08], [1.5, wz + 0.54, 1.12, 0.08],
      [1.5, wz, 1.1, 0.04], [1.5, wz, 0.04, 1.02]]) K.box(group, 0.04, high, wide, "#d8c3a0", wx + 0.015, y, z);
    for (const z of [wz - 0.72, wz + 0.72]) K.box(group, 0.07, 1.5, 0.24, "#a4473f", wx + 0.03, 1.55, z);

    // framed posters of their own films: on the front wall, beside the window side, and above the shelves
    const places = [
      [0, 1.72, front - 0.03, Math.PI], [-0.9, 1.72, front - 0.03, Math.PI], [0.9, 1.72, front - 0.03, Math.PI],
      [w / 2 - 0.03, 1.72, 2.35, -Math.PI / 2],
      [-w / 2 + 0.03, 2.43, 0.4, Math.PI / 2], [w / 2 - 0.03, 2.43, 0.4, -Math.PI / 2],
    ];
    frames.slice(0, places.length).forEach((film, i) => {
      const [x, y, z, turn] = places[i];
      const frame = new THREE.Group();
      frame.position.set(x, y, z);
      frame.rotation.y = turn;
      K.box(frame, 0.48, 0.68, 0.025, "#c9a45c", 0, 0, 0);
      K.box(frame, 0.44, 0.64, 0.004, "#1c140e", 0, 0, 0.014);
      const material = new THREE.MeshBasicMaterial({ color: Den.colourOf(film) });
      const picture = K.put(frame, new THREE.PlaneGeometry(0.4, 0.6), material, 0, 0, 0.018);
      picture.userData.film = film.title;
      group.add(frame);
      const show = () => {
        const img = images.want(film.poster_path, "w342", show);
        if (!img || material.map) return;
        material.map = new THREE.Texture(img);
        material.map.needsUpdate = true;
        material.color.set("#ffffff");
        material.needsUpdate = true;
        redraw();
      };
      show();
    });

    // decorations earned from their films, standing on top of the bookcases
    data.earned.forEach((key, i) => {
      const unit = layout.units[(i * 3 + 1) % layout.units.length];
      const piece = decorObject(THREE, K, key);
      piece.scale.x *= 1.4; piece.scale.y = 1.4; piece.scale.z = 1.4;
      piece.position.set(...layout.at(unit, 0.25 + ((i * 7) % 11) * 0.095, Den.UNIT.h + 0.026, 0.11));
      piece.rotation.y = Math.atan2(unit.n[0], unit.n[1]);
      group.add(piece);
    });

    // the decorations standing on their hand-arranged shelves
    for (const item of layout.decor) {
      const piece = decorObject(THREE, K, item.key);
      piece.position.set(...item.pos);
      piece.rotation.y = Math.atan2(item.n[0], item.n[1]);
      piece.userData.decor = item.key;
      group.add(piece);
    }

    // lights
    group.add(new THREE.HemisphereLight(0xffe9cc, 0x3a241a, 0.78));
    const lamp = new THREE.PointLight(0xffb566, 0.75, 8, 1.6);
    lamp.position.set(-1.55, 1.55, 3.0);
    group.add(lamp);
    const ceiling = new THREE.PointLight(0xffdcae, 0.45, Math.max(9, d + 4), 1.4);
    ceiling.position.set(0, h - 0.25, Math.min(0.2, -d / 2 + 1.5));
    group.add(ceiling);
    K.cyl(group, 0.14, 0.2, 0.08, "#c9a45c", 0, h - 0.04, ceiling.position.z);
    K.put(group, new THREE.SphereGeometry(0.09, 14, 10), K.mat("#ffe6b8", true), 0, h - 0.11, ceiling.position.z);

    // dust in the lamplight
    const roll = dice(97), motes = new Float32Array(90 * 3);
    for (let i = 0; i < 90; i++) motes.set([-1.65 + (roll() - 0.5) * 1.3, 0.5 + roll() * 1.5, 3.0 + (roll() - 0.8) * 1.2], i * 3);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(motes, 3));
    const dust = new THREE.Points(geometry, new THREE.PointsMaterial({ color: 0xffdfa8, size: 0.008, transparent: true, opacity: 0.6, depthWrite: false }));
    group.add(dust);

    return { group, obstacles, occluders, lamp, dust };
  };
})();
