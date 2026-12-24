/* Last Line, part 4: the replay. A wave is already decided when the engine answers; this only plays back its frames (ten ticks a second at 1x),
   so pausing, skipping or a background tab cannot change what happened. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, el = A.el, setText = A.setText;
  var SVG = "http://www.w3.org/2000/svg";
  var speed = 1;

  function place(node, x, y, size) {
    node.style.left = ((x / 100 + 0.5) / size * 100) + "%";
    node.style.top = ((y / 100 + 0.5) / size * 100) + "%";
  }

  function motionOn() {
    var s = A.settings();
    return s.animate && !s.reducedMotion;
  }

  function clearLayers() {
    $("enemy-layer").textContent = "";
    $("shot-layer").textContent = "";
  }

  function enemyNode(rp, id) {
    var node = rp.nodes[id];
    if (node) return node;
    var kind = rp.data.kinds[id];
    var info = rp.kindInfo[kind] || { letter: "?", shape: "circle" };
    node = el("div", "enemy shape-" + info.shape + " kind-" + kind);
    node.appendChild(el("span", "enemy-letter", info.letter));
    var bar = el("span", "hp");
    bar.appendChild(el("span", "hp-fill"));
    node.appendChild(bar);
    node.appendChild(el("span", "hp-number"));
    node.style.width = node.style.height = (100 / rp.size) + "%";
    rp.nodes[id] = node;
    $("enemy-layer").appendChild(node);
    return node;
  }

  function mark(rp, x, y, cls, text) {
    var node = el("div", "pop " + cls, text);
    node.style.width = node.style.height = (100 / rp.size) + "%";
    place(node, x, y, rp.size);
    $("enemy-layer").appendChild(node);
    setTimeout(function () { node.remove(); }, 400);
  }

  function shots(rp, list) {
    var layer = $("shot-layer");
    layer.textContent = "";
    if (!A.settings().shots) return;
    list.forEach(function (s) {
      var line = document.createElementNS(SVG, "line");
      line.setAttribute("x1", (s[0] % rp.size) + 0.5);
      line.setAttribute("y1", Math.floor(s[0] / rp.size) + 0.5);
      line.setAttribute("x2", s[1] / 100 + 0.5);
      line.setAttribute("y2", s[2] / 100 + 0.5);
      line.setAttribute("class", "shot");
      layer.appendChild(line);
    });
  }

  function showFrame(rp, frame, duration) {
    var alive = {};
    $("enemy-layer").style.setProperty("--glide", motionOn() ? duration + "ms" : "0ms");
    frame.e.forEach(function (e) {
      var node = enemyNode(rp, e[0]);
      place(node, e[1], e[2], rp.size);
      node.querySelector(".hp-fill").style.width = e[3] + "%";
      setText(node.querySelector(".hp-number"), A.settings().numbers ? String(e[3]) : "");
      node.classList.toggle("slowed", e[4] === 1);
      alive[e[0]] = true;
    });
    Object.keys(rp.nodes).forEach(function (id) {
      if (!alive[id]) { rp.nodes[id].remove(); delete rp.nodes[id]; }
    });
    if (A.settings().shots) {
      frame.d.forEach(function (d) { mark(rp, d[1], d[2], "pop-down", "✱"); });
    }
    if (frame.l.length) mark(rp, (rp.size - 1) * 50, (rp.size - 1) * 50, "pop-leak", "!");
    shots(rp, frame.s);
    setText($("stat-lives"), frame.lv + "/" + A.view.run.max_lives);
    setText($("stat-gold"), String(rp.data.gold + frame.g));
  }

  function step() {
    var rp = A.replay;
    if (!rp || rp.paused) return;
    var frame = rp.data.frames[rp.index];
    if (!frame) { finish(); return; }
    var previous = rp.index ? rp.data.frames[rp.index - 1].t : 0;
    var wait = Math.max(30, (frame.t - previous) * 100 / speed);
    showFrame(rp, frame, wait);
    rp.index++;
    rp.timer = setTimeout(step, wait);
  }

  function finish() {
    var rp = A.replay;
    if (!rp) return;
    clearTimeout(rp.timer);
    A.replay = null;
    clearLayers();
    $("replay-bar").hidden = true;
    var focusInBar = $("replay-bar").contains(document.activeElement) || document.activeElement === document.body;
    A.render();
    setText($("board-message"), A.view.message);
    A.announce(A.view.message);
    if (focusInBar && !$("send-button").disabled) $("send-button").focus({ preventScroll: true });
    if (A.afterWave) A.afterWave(A.view);
  }

  A.startReplay = function (view) {
    var data = view.replay;
    var kindInfo = A.kindInfo || {};
    setSpeed(A.settings().speed);
    if (!A.settings().replay) {
      A.render();
      setText($("board-message"), view.message);
      A.announce(view.message);
      if (A.afterWave) A.afterWave(view);
      return;
    }
    A.replay = { data: data, size: view.board.size, index: 0, paused: false, nodes: {}, timer: null, kindInfo: kindInfo };
    clearLayers();
    $("replay-bar").hidden = false;
    $("pause-button").setAttribute("aria-pressed", "false");
    setText($("pause-button"), "Pause");
    setText($("board-message"), "Wave " + data.wave + " is walking in...");
    A.render();                                    // stats, panels and buttons know a replay is on
    A.drawBoard(data.cells, data.routes, true);    // the board shows the maze this wave walks
    step();
  };

  function setSpeed(value) {
    speed = value;
    Array.prototype.forEach.call(document.querySelectorAll(".speed-btn"), function (b) { b.setAttribute("aria-pressed", String(Number(b.dataset.speed) === speed)); });
    if (A.speedChanged) A.speedChanged(speed);
  }
  A.setSpeed = setSpeed;
  A.speed = function () { return speed; };

  A.wireReplay = function () {
    $("replay-bar").addEventListener("click", function (e) {
      var btn = e.target.closest("button");
      if (!btn || !A.replay) return;
      if (btn.dataset.speed) {
        setSpeed(Number(btn.dataset.speed));
      } else if (btn.id === "pause-button") {
        A.replay.paused = !A.replay.paused;
        btn.setAttribute("aria-pressed", String(A.replay.paused));
        setText(btn, A.replay.paused ? "Resume" : "Pause");
        clearTimeout(A.replay.timer);
        if (!A.replay.paused) step();
      } else if (btn.id === "skip-button") {
        finish();
      }
    });
  };
  A.endReplay = finish;

  A.renderers.push(function () {
    if (A.replay) A.drawBoard(A.replay.data.cells, A.replay.data.routes, true);
  });
})();
