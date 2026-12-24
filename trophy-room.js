/*
 * Trophy Room (trophy-room.html, QI-43): a model for each thing earned or finished across the site.
 *   * one small model per earned achievement, on that game's shelf (shape picked from the achievement's
 *     id, colour from the game's slug, so a trophy always looks the same);
 *   * a cup for every game whose achievements are all earned;
 *   * a pennant for every holiday badge.
 * Everything is flat-shaded SVG polygons drawn here: no images, no 3D library.
 */
(function () {
  "use strict";
  const SVG = "http://www.w3.org/2000/svg";
  const el = window.HubCollection.el;

  // Each model is a list of faces: [points, lightness %]. View box 44 wide, 48 high, standing on y=46.
  const SHAPES = {
    gem: [["22,8 10,20 22,22", 72], ["22,8 34,20 22,22", 62], ["10,20 22,22 22,46", 50], ["34,20 22,22 22,46", 38]],
    cube: [["22,18 36,25 22,32 8,25", 70], ["8,25 22,32 22,46 8,39", 52], ["36,25 22,32 22,46 36,39", 36]],
    pyramid: [["22,10 6,40 24,46", 62], ["22,10 24,46 38,38", 40]],
    crystal: [["14,14 8,22 14,46 19,22", 56], ["14,14 19,22 14,46", 42], ["27,4 19,16 24,46 28,18", 70], ["27,4 28,18 24,46 34,18", 48], ["36,22 31,29 33,46 40,30", 38]],
    orb: [["22,14 11,20 22,28", 74], ["22,14 33,20 22,28", 64], ["11,20 8,32 22,28", 60], ["33,20 36,32 22,28", 50], ["8,32 14,43 22,28", 46], ["36,32 30,43 22,28", 36], ["14,43 30,43 22,28", 40], ["14,43 30,43 22,46", 30]],
    obelisk: [["22,4 16,12 22,15", 74], ["22,4 28,12 22,15", 56], ["16,12 22,15 22,46 12,42", 54], ["28,12 22,15 22,46 32,42", 36]],
    star: [["22,8 27,24 22,28", 74], ["22,8 17,24 22,28", 60], ["42,23 27,24 22,28", 52], ["42,23 30,33 22,28", 40], ["35,46 30,33 22,28", 46], ["35,46 22,38 22,28", 34], ["9,46 22,38 22,28", 50], ["9,46 14,33 22,28", 42], ["2,23 14,33 22,28", 56], ["2,23 17,24 22,28", 68]],
  };
  const SHAPE_NAMES = Object.keys(SHAPES);
  const GOLD_CUP = [["10,8 22,8 22,30 14,24", 68], ["22,8 34,8 30,24 22,30", 50], ["10,8 4,11 7,20 13,19 12,16 9,15", 58], ["34,8 40,11 37,20 31,19 32,16 35,15", 40],
    ["19,28 22,30 22,38 19,38", 56], ["25,28 22,30 22,38 25,38", 40], ["15,38 22,36 22,46 11,46", 52], ["29,38 22,36 22,46 33,46", 34]];
  const PENNANT = [["8,4 12,4 12,46 8,46", 55], ["12,6 40,16 12,18", 68], ["12,18 40,16 12,30", 46], ["4,46 16,46 14,42 6,42", 38]];

  function hash(text) {
    let h = 2166136261;
    for (let i = 0; i < text.length; i += 1) h = Math.imul(h ^ text.charCodeAt(i), 16777619) >>> 0;
    return h;
  }
  function model(faces, hue, saturation) {
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 44 48");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    faces.forEach(([points, light]) => {
      const poly = document.createElementNS(SVG, "polygon");
      poly.setAttribute("points", points);
      poly.setAttribute("fill", "hsl(" + hue + " " + saturation + "% " + light + "%)");
      svg.appendChild(poly);
    });
    return svg;
  }

  // One shelf: a row of model buttons (one Tab stop, arrow keys move; the planks are CSS) and a caption.
  function shelf(items, label) {
    const block = el("div", "tr-shelf-block");
    const list = el("ul", "tr-shelf");
    list.setAttribute("aria-label", label);
    const caption = el("p", "tr-caption");
    caption.setAttribute("aria-live", "polite");
    const buttons = items.map((item, i) => {
      const li = el("li");
      const button = el("button", "tr-model");
      button.type = "button";
      button.tabIndex = i === 0 ? 0 : -1;
      button.dataset.shape = item.shape;
      button.setAttribute("aria-pressed", "false");
      button.title = item.name;
      button.appendChild(item.svg);
      button.appendChild(el("span", "tr-name", item.name));
      button.addEventListener("click", () => {
        document.querySelectorAll(".tr-model[aria-pressed='true']").forEach((b) => b.setAttribute("aria-pressed", "false"));
        document.querySelectorAll(".tr-caption").forEach((c) => { c.textContent = ""; });
        button.setAttribute("aria-pressed", "true");
        buttons.forEach((b) => { b.tabIndex = b === button ? 0 : -1; });
        caption.textContent = item.name + (item.detail ? ": " + item.detail : "");
      });
      button.addEventListener("keydown", (e) => {
        let next = null;
        if (e.key === "ArrowRight" || e.key === "ArrowDown") next = Math.min(buttons.length - 1, i + 1);
        else if (e.key === "ArrowLeft" || e.key === "ArrowUp") next = Math.max(0, i - 1);
        else if (e.key === "Home") next = 0;
        else if (e.key === "End") next = buttons.length - 1;
        if (next === null) return;
        e.preventDefault();
        buttons.forEach((b, j) => { b.tabIndex = j === next ? 0 : -1; });
        buttons[next].focus();
      });
      li.appendChild(button);
      list.appendChild(li);
      return button;
    });
    block.append(list, caption);
    return block;
  }

  // An empty shelf: faint outlines of what would stand there, and a sentence.
  function emptyShelf(faces, text) {
    const block = el("div", "tr-shelf-block");
    const ghosts = el("div", "tr-ghosts");
    ghosts.setAttribute("aria-hidden", "true");
    for (let i = 0; i < 3; i += 1) ghosts.appendChild(model(faces, 230, 8));
    block.append(ghosts, el("p", "tr-empty", text));
    return block;
  }

  function plural(n, word) { return n + " " + word + (n === 1 ? "" : "s"); }

  async function main() {
    const data = await window.HubCollection.load();
    const summary = document.getElementById("trophy-summary");
    const note = document.getElementById("trophy-note");
    const room = document.getElementById("trophy-room");
    if (!data.games.length) {
      summary.textContent = "The list of games could not be read right now. Try again in a moment.";
      return;
    }
    const withEarned = data.games.filter((g) => g.earned.length);
    const finished = withEarned.filter((g) => g.earned.length === g.achievements.length);
    const pieces = withEarned.reduce((s, g) => s + g.earned.length, 0);
    const total = pieces + finished.length + data.badges.length;

    summary.textContent = total
      ? plural(total, "thing") + " on display: " + plural(pieces, "achievement") + ", " + plural(finished.length, "finished game") + ", " + plural(data.badges.length, "holiday badge") + "."
      : "The shelves are empty so far.";
    if (data.saveError) note.textContent = "Your saves could not be read just now, so only badges kept in this browser are shown. Try again in a moment.";
    else if (!data.signedIn) {
      note.textContent = "Achievement trophies come from your saved games. ";
      const link = el("a", "", "Sign in on the hub");
      link.href = "index.html#account-section";
      note.append(link, " to fill the shelves. Holiday badges kept in this browser show either way.");
    } else note.textContent = "Trophies come from any of your saves, so starting a game again never removes one.";

    const cups = document.getElementById("tr-cups");
    cups.appendChild(finished.length
      ? shelf(finished.map((g) => ({
        name: g.name, shape: "cup", svg: model(GOLD_CUP, 44, 85),
        detail: "all " + g.achievements.length + " achievements earned.",
      })), "Cups for finished games")
      : emptyShelf(GOLD_CUP, "A cup stands here for every game where you have earned every achievement."));

    const badges = document.getElementById("tr-badges");
    badges.appendChild(data.badges.length
      ? shelf(data.badges.map((b) => ({
        name: b.label, shape: "pennant", svg: model(PENNANT, hash(b.id) % 360, 62),
        detail: b.when ? "collected " + b.when + "." : "holiday badge.",
      })), "Holiday badges")
      : emptyShelf(PENNANT, "A pennant hangs here for every holiday event you finish."));

    const shelves = document.getElementById("tr-shelves");
    withEarned.forEach((g) => {
      const hue = hash(g.slug) % 360;
      const items = g.earned.map((a) => {
        const shape = SHAPE_NAMES[hash(g.slug + ":" + a.id) % SHAPE_NAMES.length];
        return { name: a.label, detail: a.description, shape, svg: model(SHAPES[shape], hue, 58) };
      });
      const block = shelf(items, g.name + " trophies");
      block.id = "shelf-" + g.slug;
      const heading = el("h3", "", g.name + ": " + g.earned.length + " of " + g.achievements.length);
      block.insertBefore(heading, block.firstChild);
      shelves.appendChild(block);
    });
    if (!withEarned.length) {
      shelves.appendChild(emptyShelf(SHAPES.gem, data.signedIn
        ? "Earn an achievement in any game and it gets a place on these shelves."
        : "Your achievements would stand here."));
    }
    room.hidden = false;

    const controls = document.getElementById("trophy-controls");
    const toggle = document.getElementById("trophy-list-toggle");
    controls.hidden = total === 0;
    toggle.addEventListener("click", () => {
      const on = room.dataset.view !== "list";
      room.dataset.view = on ? "list" : "room";
      toggle.setAttribute("aria-pressed", String(on));
    });
  }

  main();
})();
