/*
 * Shared replay format, browser side (planning/TODO.md Z-14). The Python twin is shared/replay.py: the SAME format,
 * validation and code, pinned together by shared/tests/test_replay_browser.py. Read the docstring of replay.py for the
 * record layout, the schema a game passes in, the share code and the bug-reproduction use.
 *
 *   <script src="../../shared/replay.js"></script>      (stands alone; the game's own script gives the schema)
 *
 * A replay is the SEED plus the player's INPUTS (never state): {v, game, seed, mode, inputs: [{action, ...ints}], result}.
 * Running it needs the game's engine, which turns the inputs back into frames (for Signal: games/signal/signal_replay.py).
 *
 * window.NoyvjReplay:
 *   validate(record, schema)  -> {ok, reason, message, record}      never throws; drops unknown keys, rejects bad values
 *   encode(record, schema)    -> "REPLAY-SIGNAL-....-CCCC"          throws a RangeError with .reason
 *   decode(text, schema)      -> {ok, error, message, code, record, verified: false}
 *   recorder({schema, storageKey}) -> begin(start) / add(request) / finish(result) / current() / saved() / clearSaved()
 *        appends only requests the schema allows (the page calls add() for requests the engine ACCEPTED); keeps the run in
 *        memory; finish() writes the per-device "last finished run" slot (localStorage, validated again on read, capped).
 *        Never touches a game save.
 *   player({onFrame, onState, baseDelay, reducedMotion}) -> play / pause / toggle / step / seek / setSpeed / setLength /
 *        destroy and the readable fields index, length, speed, playing. A plain setTimeout chain that is cleared on
 *        pause, at the end and on destroy: nothing in a replay is timed against the player, speed is a viewer control.
 *   currentCode()            the code for the run in play (or, with no moves yet, the last finished run) from the newest
 *        recorder on the page, or "" — used by shared/report-problem.js (FY-D5), which attaches it only if ticked
 * Text is only ever written with textContent by callers. Nothing here calls the network.
 */
(function () {
  "use strict";
  if (window.NoyvjReplay) return;

  const FORMAT_VERSION = 1;
  const HEADER = "REPLAY";
  const B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";
  const CHECK_LEN = 4;
  const GROUP = 5;
  const MAX_INPUTS = 200;
  const MAX_ARG = 65535;
  const MAX_VALUE = 2147483647;
  const MAX_SEED = 32;
  const MAX_MODE = 8;
  const MAX_STATS = 2;
  const MAX_INPUT_LEN = 3000;
  const MAX_STORED_LEN = 30000;
  const MASK = (1n << 64n) - 1n;
  const SEED_OK = /^[A-Za-z0-9:_.-]{1,32}$/;
  const MODE_OK = /^[a-z0-9]{0,8}$/;
  const GAME_OK = /^[a-z0-9-]{2,24}$/;
  const NAME_OK = /^[a-z_]{1,16}$/;
  const DASHES = /[‐‑‒–—−_]/g;
  const SPACE = /[ \t\r\n\f\v  -​  　﻿]+/g;
  const ALIASES = { O: "0", I: "1", L: "1" };
  const SPEEDS = [1, 2, 4, 8];
  const MESSAGES = {
    type: "That is not a replay.",
    version: "That replay was made by a newer version of the game. Update and try again.",
    game: "That replay is for another game.",
    seed: "That replay has no valid puzzle seed.",
    mode: "That replay has an invalid mode.",
    inputs: "That replay has too many or malformed moves.",
    input: "That replay contains a move this game does not know.",
    result: "That replay has an invalid result.",
    empty: "Paste a replay code first.",
    "too-long": "That is too long to be a replay code.",
    format: "That does not look like a replay code. Replay codes start with REPLAY and use letters and digits.",
    checksum: "That replay code has a typing mistake: check each character and try again.",
    "wrong-game": "That replay code is for {other}, not this game.",
  };

  const isInt = (x) => typeof x === "number" && Number.isSafeInteger(x);
  const isObj = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

  function schemaOk(schema) {
    return isObj(schema) && Array.isArray(schema.actions) && isObj(schema.args) && typeof schema.game === "string" &&
      GAME_OK.test(schema.game) && schema.actions.length <= 120 &&
      schema.actions.every((a) => typeof a === "string" && NAME_OK.test(a));
  }

  function limits(schema) {
    const mi = isInt(schema.max_inputs) ? Math.min(MAX_INPUTS, schema.max_inputs) : MAX_INPUTS;
    const ma = isInt(schema.max_arg) ? Math.min(MAX_ARG, schema.max_arg) : MAX_ARG;
    return [mi, ma];
  }

  function bad(reason) { return { ok: false, reason, message: MESSAGES[reason], record: null }; }

  function cleanInput(item, schema) {
    if (!isObj(item)) return null;
    const action = item.action;
    if (typeof action !== "string" || !schema.actions.includes(action)) return null;
    const maxArg = limits(schema)[1];
    const out = { action };
    const names = has(schema.args, action) ? schema.args[action] : [];
    for (const name of names) {
      const v = has(item, name) ? item[name] : undefined;
      if (!isInt(v) || v < 0 || v > maxArg) return null;
      out[name] = v;
    }
    return out;
  }

  function validate(record, schema) {
    if (!schemaOk(schema)) return bad("game");
    if (!isObj(record)) return bad("type");
    if (!isInt(record.v) || record.v !== FORMAT_VERSION) return bad(isInt(record.v) && record.v > FORMAT_VERSION ? "version" : "type");
    if (record.game !== schema.game) return bad("game");
    const seed = record.seed;
    if (typeof seed !== "string" || !SEED_OK.test(seed)) return bad("seed");
    const mode = record.mode === undefined ? "" : record.mode;
    if (typeof mode !== "string" || !MODE_OK.test(mode)) return bad("mode");
    const inputs = record.inputs;
    if (!Array.isArray(inputs) || inputs.length > limits(schema)[0]) return bad("inputs");
    const cleaned = [];
    for (const item of inputs) {
      const one = cleanInput(item, schema);
      if (one === null) return bad("input");
      cleaned.push(one);
    }
    let result = record.result === undefined ? null : record.result;
    if (result !== null) {
      if (!isObj(result) || typeof result.won !== "boolean") return bad("result");
      const stats = result.stats === undefined ? [] : result.stats;
      if (!isInt(result.score) || result.score < 0 || result.score > MAX_VALUE) return bad("result");
      if (!Array.isArray(stats) || stats.length > MAX_STATS || !stats.every((s) => isInt(s) && s >= 0 && s <= MAX_VALUE)) return bad("result");
      result = { won: result.won, score: result.score, stats: stats.slice() };
    }
    return { ok: true, reason: "", message: "", record: { v: FORMAT_VERSION, game: schema.game, seed, mode, inputs: cleaned, result } };
  }

  // ---- bytes <-> text (mirrors replay.py) ------------------------------------------------------
  function varint(n) {
    const out = [];
    for (;;) {
      const low = n % 128;
      n = Math.floor(n / 128);
      out.push(n ? low | 128 : low);
      if (!n) return out;
    }
  }

  function readVarint(data, pos) {
    let value = 0, scale = 1;
    for (let i = 0; i < 5; i++) {
      if (pos + i >= data.length) return null;
      const byte = data[pos + i];
      value += (byte % 128) * scale;
      scale *= 128;
      if (byte < 128) {
        if (i > 0 && byte === 0) return null;
        return [value, pos + i + 1];
      }
    }
    return null;
  }

  function toB32(data) {
    let bits = data.map((b) => b.toString(2).padStart(8, "0")).join("");
    bits += "0".repeat((5 - (bits.length % 5)) % 5);
    let out = "";
    for (let i = 0; i < bits.length; i += 5) out += B32[parseInt(bits.slice(i, i + 5), 2)];
    return out;
  }

  function fromB32(text) {
    let bits = "";
    for (const c of text) bits += B32.indexOf(c).toString(2).padStart(5, "0");
    const whole = Math.floor(bits.length / 8) * 8;
    if (bits.slice(whole).includes("1")) return null;
    const out = [];
    for (let i = 0; i < whole; i += 8) out.push(parseInt(bits.slice(i, i + 8), 2));
    return out;
  }

  function fnv1a64(text) {
    let h = 0xcbf29ce484222325n;
    const bytes = new TextEncoder().encode(text);
    for (let i = 0; i < bytes.length; i++) {
      h ^= BigInt(bytes[i]);
      h = (h * 0x100000001b3n) & MASK;
    }
    return h;
  }

  function checksum(prefix, body) {
    const h = fnv1a64("replay-v" + FORMAT_VERSION + "|" + prefix + "|" + body);
    const v = Number((h ^ (h >> 32n)) & 0xfffffn);
    return B32[v >> 15] + B32[(v >> 10) & 31] + B32[(v >> 5) & 31] + B32[v & 31];
  }

  const prefixFor = (game) => game.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 12);

  function group(body) {
    const parts = [];
    for (let i = 0; i < body.length; i += GROUP) parts.push(body.slice(i, i + GROUP));
    return parts.join("-");
  }

  function encode(record, schema) {
    const checked = validate(record, schema);
    if (!checked.ok) {
      const e = new RangeError(checked.message);
      e.name = "ReplayError";
      e.reason = checked.reason;
      throw e;
    }
    const rec = checked.record;
    const result = rec.result;
    let flags = FORMAT_VERSION << 5;
    if (result !== null) flags |= 0x10 | (result.won ? 0x08 : 0) | (result.stats.length << 1);
    const out = [flags, rec.seed.length];
    for (let i = 0; i < rec.seed.length; i++) out.push(rec.seed.charCodeAt(i));
    out.push(rec.mode.length);
    for (let i = 0; i < rec.mode.length; i++) out.push(rec.mode.charCodeAt(i));
    out.push(...varint(rec.inputs.length));
    for (const item of rec.inputs) {
      out.push(schema.actions.indexOf(item.action));
      for (const name of has(schema.args, item.action) ? schema.args[item.action] : []) out.push(...varint(item[name]));
    }
    if (result !== null) {
      out.push(...varint(result.score));
      for (const s of result.stats) out.push(...varint(s));
    }
    const body = toB32(out);
    const prefix = prefixFor(schema.game);
    return HEADER + "-" + prefix + "-" + group(body) + "-" + checksum(prefix, body);
  }

  function fail(error, other) {
    return { ok: false, error, message: MESSAGES[error].replace("{other}", other || ""), code: "", record: null, verified: false };
  }

  function decode(text, schema) {
    if (!schemaOk(schema)) return fail("game");
    if (typeof text !== "string") return fail("empty");
    if (text.length > MAX_INPUT_LEN) return fail("too-long");
    const s = text.replace(DASHES, "-").replace(SPACE, "").toUpperCase();
    if (!s) return fail("empty");
    const prefix = prefixFor(schema.game);
    const flat = s.replace(/-/g, "");
    const lead = HEADER + prefix;
    let rest;
    if (flat.startsWith(lead)) {
      rest = flat.slice(lead.length);
    } else {
      const parts = s.split("-");
      if (parts[0] !== HEADER || parts.length < 3 || !/^[A-Z0-9]{2,12}$/.test(parts[1])) return fail("format");
      return fail("wrong-game", parts[1]);
    }
    let mapped = "";
    for (const c of rest) mapped += ALIASES[c] || c;
    rest = mapped;
    if (rest.length <= CHECK_LEN) return fail("format");
    for (const c of rest) if (!B32.includes(c)) return fail("format");
    const body = rest.slice(0, -CHECK_LEN);
    const check = rest.slice(-CHECK_LEN);
    if (check !== checksum(prefix, body)) return fail("checksum");
    const data = fromB32(body);
    if (!data || !data.length) return fail("format");
    const flags = data[0];
    if (flags >> 5 !== FORMAT_VERSION) return fail("version");
    const hasResult = !!(flags & 0x10), won = !!(flags & 0x08), nStats = (flags >> 1) & 3, reserved = flags & 1;
    if (reserved || nStats > MAX_STATS || (!hasResult && (won || nStats))) return fail("format");
    let pos = 1;
    const texts = [];
    for (const [limit, pattern] of [[MAX_SEED, SEED_OK], [MAX_MODE, MODE_OK]]) {
      if (pos >= data.length) return fail("format");
      const n = data[pos];
      pos += 1;
      if (n > limit || pos + n > data.length) return fail("format");
      let value = "";
      for (let i = 0; i < n; i++) value += String.fromCharCode(data[pos + i]);
      pos += n;
      if (!pattern.test(value)) return fail("format");
      texts.push(value);
    }
    let r = readVarint(data, pos);
    if (r === null || r[0] > limits(schema)[0]) return fail("format");
    const count = r[0];
    pos = r[1];
    const inputs = [];
    for (let i = 0; i < count; i++) {
      if (pos >= data.length || data[pos] >= schema.actions.length) return fail("format");
      const action = schema.actions[data[pos]];
      pos += 1;
      const item = { action };
      for (const name of has(schema.args, action) ? schema.args[action] : []) {
        r = readVarint(data, pos);
        if (r === null) return fail("format");
        item[name] = r[0];
        pos = r[1];
      }
      inputs.push(item);
    }
    let result = null;
    if (hasResult) {
      r = readVarint(data, pos);
      if (r === null) return fail("format");
      const score = r[0];
      pos = r[1];
      const stats = [];
      for (let i = 0; i < nStats; i++) {
        r = readVarint(data, pos);
        if (r === null) return fail("format");
        stats.push(r[0]);
        pos = r[1];
      }
      result = { won, score, stats };
    }
    if (pos !== data.length) return fail("format");
    const checked = validate({ v: FORMAT_VERSION, game: schema.game, seed: texts[0], mode: texts[1], inputs, result }, schema);
    if (!checked.ok) return fail("format");
    return { ok: true, error: "", message: "", code: HEADER + "-" + prefix + "-" + group(body) + "-" + check, record: checked.record, verified: false };
  }

  // ---- the recorder (keeps the run in memory; the finished run goes to one per-device slot) ----------------
  const recorders = [];   // newest last: [recorder, schema], so currentCode() can name the run in play

  function currentCode() {
    for (let i = recorders.length - 1; i >= 0; i--) {
      try {
        const [made, schema] = recorders[i];
        const now = made.current();
        const run = now && now.inputs.length ? now : made.saved();
        if (run && run.inputs.length) return encode(run, schema);
      } catch (e) { /* a record that will not encode is simply not offered */ }
    }
    return "";
  }

  function recorder(opts) {
    const schema = opts.schema;
    const storageKey = opts.storageKey;
    let current = null;
    const api = {
      begin(start) {
        const s = start || {};
        const checked = validate({ v: FORMAT_VERSION, game: schema.game, seed: s.seed, mode: s.mode || "", inputs: s.inputs || [], result: s.result || null }, schema);
        current = checked.ok ? checked.record : null;
        return !!current;
      },
      add(request) {
        if (!current || current.result !== null) return false;
        const one = cleanInput(request, schema);
        if (one === null || current.inputs.length >= limits(schema)[0]) return false;
        current.inputs.push(one);
        return true;
      },
      finish(result) {
        if (!current) return null;
        const checked = validate(Object.assign({}, current, { result }), schema);
        if (!checked.ok) return null;
        current = checked.record;
        try {
          const text = JSON.stringify(current);
          if (storageKey && text.length <= MAX_STORED_LEN) window.localStorage.setItem(storageKey, text);
        } catch (e) { /* a full or blocked storage only loses the convenience slot */ }
        return current;
      },
      current() { return current ? JSON.parse(JSON.stringify(current)) : null; },
      saved() {
        try {
          const text = storageKey ? window.localStorage.getItem(storageKey) : null;
          if (!text || text.length > MAX_STORED_LEN) return null;
          const checked = validate(JSON.parse(text), schema);
          return checked.ok ? checked.record : null;
        } catch (e) { return null; }
      },
      clearSaved() { try { window.localStorage.removeItem(storageKey); } catch (e) { /* nothing to clear */ } },
    };
    recorders.push([api, schema]);
    if (recorders.length > 4) recorders.shift();
    return api;
  }

  // ---- the player (play, pause, step, speed) --------------------------------------------------------
  function player(opts) {
    const o = opts || {};
    const baseDelay = isInt(o.baseDelay) && o.baseDelay > 0 ? o.baseDelay : 900;
    const state = { index: 0, length: 0, speed: 1, playing: false };
    let timer = null;
    const emit = () => { if (o.onFrame) o.onFrame(state.index, state.length); if (o.onState) o.onState(Object.assign({}, state)); };
    function stopTimer() { if (timer !== null) { clearTimeout(timer); timer = null; } }
    function tick() {
      timer = null;
      if (!state.playing) return;
      if (state.index >= state.length - 1) { state.playing = false; emit(); return; }
      state.index += 1;
      if (state.index >= state.length - 1) state.playing = false;
      emit();
      if (state.playing) timer = setTimeout(tick, baseDelay / state.speed);
    }
    const api = {
      get index() { return state.index; },
      get length() { return state.length; },
      get speed() { return state.speed; },
      get playing() { return state.playing; },
      setLength(n) { stopTimer(); state.playing = false; state.length = isInt(n) && n > 0 ? n : 0; state.index = 0; emit(); },
      play() {
        if (state.length < 2) return;
        if (state.index >= state.length - 1) state.index = 0;
        stopTimer();
        state.playing = true;
        emit();
        timer = setTimeout(tick, baseDelay / state.speed);
      },
      pause() { stopTimer(); if (state.playing) { state.playing = false; emit(); } },
      toggle() { if (state.playing) api.pause(); else api.play(); },
      step(delta) {
        stopTimer();
        state.playing = false;
        state.index = Math.max(0, Math.min(Math.max(0, state.length - 1), state.index + (isInt(delta) ? delta : 0)));
        emit();
      },
      seek(i) { stopTimer(); state.playing = false; state.index = Math.max(0, Math.min(Math.max(0, state.length - 1), isInt(i) ? i : 0)); emit(); },
      setSpeed(x) {
        if (!SPEEDS.includes(x)) return;
        state.speed = x;
        if (state.playing) { stopTimer(); timer = setTimeout(tick, baseDelay / x); }
        emit();
      },
      destroy() { stopTimer(); state.playing = false; },
    };
    return api;
  }

  window.NoyvjReplay = { FORMAT_VERSION, MAX_INPUTS, SPEEDS, validate, encode, decode, recorder, player, currentCode };
})();
