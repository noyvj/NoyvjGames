/*
 * Movie shelf, the 3D den's pictures: a small queue for TMDB images (only what is asked for is fetched),
 * and the drawing of spines, case covers and shelf labels on canvases. Titles are only ever drawn as text.
 */
(function () {
  "use strict";
  const Shelf = window.Shelf;
  const Den = Shelf.den;

  const TILE = (Den.TILE = { w: 64, h: 384 });
  const FONT = "system-ui, -apple-system, sans-serif";

  // ------------------------------------------------------------------------------------ images

  /* At most `parallel` loads at a time and `keep` pictures held. `changed` runs when one arrives. */
  Den.createImages = function (changed, parallel, keep) {
    const cache = new Map();
    const queue = [];
    let active = 0, clock = 0, dead = false;

    function pump() {
      while (!dead && active < parallel && queue.length) {
        const entry = queue.pop();                  // the newest wish is the nearest
        active += 1;
        load(entry, false);
      }
    }
    function load(entry, again) {
      const img = new Image();
      entry.img = img;
      img.crossOrigin = "anonymous";                // WebGL may only use pictures read with permission
      img.decoding = "async";
      const done = (ok) => {
        if (dead) return;
        // A copy cached for the flat page may carry no permission header: ask once more, past the cache.
        if (!ok && !again) { load(entry, true); return; }
        active -= 1;
        entry.state = ok ? "ok" : "bad";
        const waiting = entry.waiting;
        entry.waiting = [];
        for (const listener of waiting) listener();
        changed();
        pump();
      };
      img.onload = () => done(true);
      img.onerror = () => done(false);
      img.src = again ? entry.url + "?den" : entry.url;
    }
    function trim() {
      if (cache.size <= keep) return;
      const done = [...cache.values()].filter((e) => e.state !== "wait").sort((a, b) => a.used - b.used);
      for (const entry of done.slice(0, cache.size - keep)) cache.delete(entry.url);
    }

    return {
      /* The picture if it is here, else null (and `later` is called once when it has arrived or failed). */
      want(path, size, later) {
        const url = Shelf.posterUrl(path, size);
        if (!url) return null;
        let entry = cache.get(url);
        if (!entry) {
          entry = { url, state: "wait", waiting: [], used: 0, img: null };
          cache.set(url, entry);
          queue.push(entry);
          trim();
        }
        entry.used = ++clock;
        if (entry.state === "ok") return entry.img;
        if (entry.state === "wait" && later) entry.waiting.push(later);
        pump();
        return null;
      },
      size: () => cache.size,
      dispose() {
        dead = true;
        for (const entry of cache.values()) if (entry.img) { entry.img.onload = entry.img.onerror = null; entry.img.src = ""; }
        cache.clear();
        queue.length = 0;
      },
    };
  };

  // ------------------------------------------------------------------------------------ colours and text

  /* The flat shelf's colour for a film: the poster's, once worked out, else one made from the title. */
  Den.colourOf = function (film) {
    if (/^#[0-9a-f]{6}$/i.test(film.spine_colour || "")) return film.spine_colour;
    let h = 0;
    for (const c of film.title) h = (h * 31 + c.codePointAt(0)) % 360;
    return "hsl(" + h + ", 35%, 30%)";
  };
  function inkOn(colour) {
    if (colour[0] !== "#") return "#ffffff";
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16) / 255)
      .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.179 ? "#000000" : "#ffffff";
  }

  function fit(ctx, text, width) {
    if (ctx.measureText(text).width <= width) return text;
    let chars = Array.from(text);
    while (chars.length > 1 && ctx.measureText(chars.join("") + "…").width > width) chars = chars.slice(0, -1);
    return chars.join("").trimEnd() + "…";
  }

  /* A title read from top to bottom, as on a real spine: shrunk to fit, then cut short. */
  function vertical(ctx, text, x, top, length, ink, largest) {
    ctx.save();
    ctx.translate(x, top);
    ctx.rotate(Math.PI / 2);
    let size = largest;
    for (; size > 21; size -= 1) {
      ctx.font = "700 " + size + "px " + FONT;
      if (ctx.measureText(text).width <= length) break;
    }
    ctx.font = "700 " + size + "px " + FONT;
    ctx.fillStyle = ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(fit(ctx, text, length), 0, 1);
    ctx.restore();
  }

  /* The same crop as the flat shelf's `object-fit: cover` with its position and zoom. */
  function cropped(ctx, img, x, y, w, h, across, down, zoom) {
    const scale = Math.max(w / img.naturalWidth, h / img.naturalHeight);
    const dw = img.naturalWidth * scale, dh = img.naturalHeight * scale;
    const ox = x + (w * across) / 100, oy = y + (h * down) / 100;
    const left = x + ((w - dw) * across) / 100, top = y + ((h - dh) * down) / 100;
    ctx.save();
    ctx.beginPath();
    ctx.rect(x, y, w, h);
    ctx.clip();
    ctx.drawImage(img, ox + (left - ox) * zoom, oy + (top - oy) * zoom, dw * zoom, dh * zoom);
    ctx.restore();
  }

  /* One slice of the picture that runs across a block of a set's spines. */
  function slice(ctx, img, index, count, down) {
    const step = TILE.w + 2;
    const width = count * step - 2;
    const scale = Math.max(width / img.naturalWidth, TILE.h / img.naturalHeight);
    const dw = img.naturalWidth * scale, dh = img.naturalHeight * scale;
    ctx.drawImage(img, (width - dw) / 2 - index * step, -((dh - TILE.h) * down) / 100, dw, dh);
  }

  // ------------------------------------------------------------------------------------ a spine

  /* `art` is what the den knows about this case: {mural, muralY, blockIndex, blockSize, top, logo}. Pictures are only asked for
     when `near`; `later` is called when one of them arrives. */
  Den.paintSpine = function (ctx, slot, art, images, near, later) {
    const { w, h } = TILE;
    const thing = slot.thing, film = thing.film, ghost = !thing.seen;
    const get = (path, size) => (near && path ? images.want(path, size, later) : null);
    ctx.clearRect(0, 0, w, h);

    const mural = art.mural ? get(art.mural, "w780") : null;
    const colour = Den.colourOf(film);
    if (ghost) {
      ctx.fillStyle = "rgba(38, 30, 42, 0.5)";
      ctx.fillRect(0, 0, w, h);
      if (mural) { ctx.globalAlpha = 0.22; slice(ctx, mural, art.blockIndex, art.blockSize, art.muralY); ctx.globalAlpha = 1; }
      ctx.strokeStyle = "rgba(210, 200, 225, 0.75)";
      ctx.lineWidth = 3;
      ctx.setLineDash([14, 10]);
      ctx.strokeRect(2, 2, w - 4, h - 4);
      ctx.setLineDash([]);
      vertical(ctx, film.title, w / 2, 16, h - 32, "rgba(225, 218, 240, 0.85)", 28);
      return;
    }

    ctx.fillStyle = colour;
    ctx.fillRect(0, 0, w, h);
    if (mural) slice(ctx, mural, art.blockIndex, art.blockSize, art.muralY);

    const top = art.top ? get(art.top.path, "w185") : null;
    const topHeight = 84;
    if (top) {
      cropped(ctx, top, 0, 0, w, topHeight, art.top.x, art.top.y, art.top.zoom);
      ctx.fillStyle = "rgba(255, 255, 255, 0.75)";
      ctx.fillRect(0, topHeight, w, 3);
    }

    const ink = mural ? "#ffffff" : inkOn(colour);
    const logo = art.logo ? get(art.logo, /\.svg$/.test(art.logo) ? "original" : "w300") : null;
    const from = top ? topHeight + 12 : 16;
    const foot = slot.section.kind === "set" || !film.year ? h - 12 : h - 34;
    if (mural) {
      ctx.fillStyle = "rgba(0, 0, 0, 0.66)";
      if (logo) ctx.fillRect(0, h - 190, w, 190);
      else ctx.fillRect(10, from - 6, w - 20, h - from + 6);
    }
    if (logo && logo.naturalWidth) {
      // The logo lies along the spine, as large as fits.
      const along = Math.min(170, foot - from), across = w - 10;
      const scale = Math.min(along / logo.naturalWidth, across / logo.naturalHeight);
      ctx.save();
      ctx.translate(w / 2, foot - along / 2);
      ctx.rotate(Math.PI / 2);
      ctx.drawImage(logo, -(logo.naturalWidth * scale) / 2, -(logo.naturalHeight * scale) / 2,
        logo.naturalWidth * scale, logo.naturalHeight * scale);
      ctx.restore();
      if (!mural && foot - along - from > 60) vertical(ctx, film.title, w / 2, from, foot - along - from - 10, ink, 28);
    } else {
      vertical(ctx, film.title, w / 2, from, foot - from, ink, 31);
    }
    if (foot === h - 34) {
      ctx.font = "600 19px " + FONT;
      ctx.fillStyle = ink;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(String(film.year), w / 2, h - 17);
    }
    ctx.fillStyle = "rgba(255, 255, 255, 0.28)";        // the shine down the edge of a plastic case
    ctx.fillRect(3, 0, 2, h);
    ctx.fillStyle = "rgba(0, 0, 0, 0.35)";
    ctx.fillRect(w - 3, 0, 3, h);
  };

  // ------------------------------------------------------------------------------------ a case in the hand

  function canvas(w, h) {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    return c;
  }
  Den.canvas = canvas;

  function wrap(ctx, text, x, y, width, lineHeight, lines) {
    const words = String(text).split(/\s+/);
    let line = "", row = 0;
    for (let i = 0; i < words.length; i++) {
      const next = line ? line + " " + words[i] : words[i];
      if (line && ctx.measureText(next).width > width) {
        if (row === lines - 1) { ctx.fillText(fit(ctx, next, width), x, y + row * lineHeight); return row + 1; }
        ctx.fillText(line, x, y + row * lineHeight);
        line = words[i];
        row += 1;
      } else line = next;
    }
    ctx.fillText(fit(ctx, line, width), x, y + row * lineHeight);
    return row + 1;
  }

  /* The front of a case without its poster. */
  Den.paintFront = function (film) {
    const c = canvas(380, 564), ctx = c.getContext("2d");
    ctx.fillStyle = Den.colourOf(film);
    ctx.fillRect(0, 0, 380, 564);
    ctx.fillStyle = inkOn(Den.colourOf(film));
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "700 40px " + FONT;
    wrap(ctx, film.title, 190, 220, 330, 48, 5);
    return c;
  };

  /* The back of a case: the facts the den already has. */
  Den.paintBack = function (slot) {
    const film = slot.thing.film;
    const c = canvas(380, 564), ctx = c.getContext("2d");
    ctx.fillStyle = "#1d1826";
    ctx.fillRect(0, 0, 380, 564);
    ctx.fillStyle = Den.colourOf(film);
    ctx.fillRect(0, 0, 380, 14);
    ctx.fillRect(0, 550, 380, 14);
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = "#f4efe6";
    ctx.font = "700 34px " + FONT;
    let y = 66 + wrap(ctx, film.title, 24, 66, 332, 40, 4) * 40;
    ctx.fillStyle = "#c9bfd6";
    ctx.font = "24px " + FONT;
    ctx.fillText(film.year ? String(film.year) : "year unknown", 24, y + 4);
    y += 46;
    if (film.genres && film.genres.length) y += wrap(ctx, film.genres.join(", "), 24, y, 332, 30, 3) * 30 + 18;
    ctx.fillStyle = "#ffd36a";
    if (film.stars) { ctx.fillText("★".repeat(Math.floor(film.stars)) + (film.stars % 1 ? "½" : "") + "  " + film.stars + " of 5", 24, y); y += 42; }
    ctx.fillStyle = "#c9bfd6";
    ctx.fillText(Shelf.STATUS_WORDS[film.status] || "Not seen", 24, y);
    y += 46;
    if (slot.section.kind !== "rest") wrap(ctx, "In: " + slot.section.name, 24, y, 332, 30, 3);
    ctx.fillStyle = "#8f86a0";
    ctx.font = "20px " + FONT;
    wrap(ctx, "Film card: where to watch, cast and stars.", 24, 506, 332, 26, 2);
    return c;
  };

  // ------------------------------------------------------------------------------------ shelf labels

  /* A small brass plate for the edge of a shelf, `width` by `height` metres. */
  Den.paintLabel = function (section, width, height) {
    const h = 64, w = Math.min(1024, Math.max(96, Math.round((h * width) / height)));
    const c = canvas(w, h), ctx = c.getContext("2d");
    ctx.fillStyle = "#c9a45c";
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = "#2a1c0e";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.font = "700 40px " + FONT;
    const note = section.note ? "  " + section.note : "";
    const room = w - 24;
    const noteWidth = note ? ctx.measureText(note).width : 0;
    const name = fit(ctx, section.name, Math.max(60, room - noteWidth));
    ctx.fillText(name, 12, h / 2 + 2);
    if (note && ctx.measureText(name).width + noteWidth <= room) ctx.fillText(note, 12 + ctx.measureText(name).width, h / 2 + 2);
    return c;
  };
})();
