"""shared/replay.js in headless Chromium (planning/TODO.md Z-14). The decisive test: the JavaScript validator, encoder
and decoder agree with shared/replay.py exactly, on valid, mangled and hostile inputs. Then the recorder (accepts only
schema requests, caps, a validated per-device slot) and the player (play, pause, step, speed, timers cleared)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import replay as rp  # noqa: E402
from conftest import page_html  # noqa: E402
from test_replay import RECORD, SCHEMA, craft, hostile_records  # noqa: E402

PAGE = page_html("", '<h1>Game</h1><script src="/shared/replay.js"></script>')


def open_page(harness, **kw):
    h = harness(**kw)
    h.pages["/t.html"] = PAGE
    h.goto()
    return h


def corpus_records():
    ok = []
    for n in (0, 1, 7, 120):
        ok.append(dict(RECORD, inputs=[{"action": "ping", "r": i % 64, "c": (i * 7) % 64} for i in range(n)]))
    ok += [dict(RECORD, result=None), dict(RECORD, mode=""), dict(RECORD, seed="P-E4K7Q2", mode="easy"),
           dict(RECORD, result={"won": True, "score": 2 ** 31 - 1, "stats": [0, 2 ** 31 - 1]}),
           dict(RECORD, inputs=[{"action": "mark", "r": 63, "c": 0}, {"action": "give_up"}], result={"won": True, "score": 0, "stats": []})]
    extra = dict(RECORD)
    extra["junk"] = {"a": 1}
    extra["inputs"] = [dict(i, name="x") for i in RECORD["inputs"]]
    return ok + [extra] + hostile_records()


def test_python_and_javascript_validate_and_encode_identically(harness):
    h = open_page(harness)
    records = corpus_records()
    js = h.page.evaluate("""([records, schema]) => records.map((r) => {
        const v = NoyvjReplay.validate(r, schema);
        let code = null, reason = null;
        try { code = NoyvjReplay.encode(r, schema); } catch (e) { reason = e.reason; }
        return {v, code, reason}; })""", [records, SCHEMA])
    accepted = 0
    for rec, got in zip(records, js):
        want = rp.validate(rec, SCHEMA)
        assert got["v"] == want, rec
        if want["ok"]:
            accepted += 1
            assert got["code"] == rp.encode(rec, SCHEMA) and got["reason"] is None
        else:
            assert got["code"] is None and got["reason"] == want["reason"], rec
    assert accepted >= 10 and len(records) > 40
    assert not h.errors


def decode_corpus():
    code = rp.encode(RECORD, SCHEMA)
    texts = [code, code.lower(), " " + code.replace("-", " ") + " ", code.replace("-", ""), code.replace("-", "–"),
             code.replace("0", "O"), code[:-1], code[:-4], code + "A", "x" + code, "", "  ", "REPLAY", "REPLAY-SIGNAL-",
             "REPLAY-TIDE-ABCDE-FGHJ", "hello", "x" * 3001, " " + code, None, 5, True, [], {}]
    for i in range(0, len(code), 3):                     # one-character slips
        if code[i] != "-":
            texts.append(code[:i] + ("Z" if code[i] != "Z" else "Y") + code[i + 1:])
    seed = [10] + list(b"2026-10-05")
    for data in ([0x20] + seed + [0, 1, 3], [0x40] + seed + [0, 1], [0x21] + seed + [0, 1], [0x22] + seed + [0, 1],
                 [0x20] + seed + [0, 1, 9], [0x20] + seed + [0, 1, 0, 4], [0x20] + seed + [0, 1, 3, 0], [], [0x20, 33] + [65] * 33,
                 [0x20] + seed + [0] + rp._varint(121) + [3] * 121, [0x20] + seed + [0, 0x81, 0x00]):
        texts.append(craft(data))
    return texts


def test_python_and_javascript_decode_identically(harness):
    h = open_page(harness)
    texts = decode_corpus()
    js = h.page.evaluate("([texts, schema]) => texts.map((t) => NoyvjReplay.decode(t, schema))", [texts, SCHEMA])
    ok = 0
    for text, got in zip(texts, js):
        want = rp.decode(text, SCHEMA)
        assert got == want, text
        ok += want["ok"]
    assert ok >= 6 and len(texts) > 50
    assert not h.errors


def test_javascript_pins_the_python_code(harness):
    h = open_page(harness)
    code = h.page.evaluate("([r, s]) => NoyvjReplay.encode(r, s)", [RECORD, SCHEMA])
    assert code == rp.encode(RECORD, SCHEMA)
    assert h.page.evaluate("([c, s]) => NoyvjReplay.decode(c, s).verified", [code, SCHEMA]) is False


def test_recorder_accepts_only_schema_requests_and_keeps_one_validated_slot(harness):
    h = open_page(harness)
    out = h.page.evaluate("""(schema) => {
        const rec = NoyvjReplay.recorder({schema, storageKey: 'test:last-run'});
        const log = {};
        log.noBegin = rec.add({action: 'ping', r: 1, c: 1});
        log.begin = rec.begin({seed: '2026-10-05', mode: 'easy'});
        log.badSeed = rec.begin({seed: 'a b', mode: 'easy'}) === false && rec.current() === null;
        rec.begin({seed: '2026-10-05', mode: 'easy'});
        log.adds = [rec.add({action: 'ping', r: 4, c: 4}), rec.add({action: 'boot'}), rec.add({action: 'ping', r: 99, c: 1}),
                    rec.add({action: 'mark', r: 2, c: 6, name: 'Alex'}), rec.add({action: 'commit'})];
        const saved = rec.finish({won: true, score: 1, stats: [5]});
        log.afterFinish = rec.add({action: 'give_up'});
        log.current = rec.current();
        log.savedMatches = JSON.stringify(rec.saved()) === JSON.stringify(saved);
        window.localStorage.setItem('test:last-run', '{"v":1,"game":"signal","seed":"x y","inputs":[]}');
        log.hostileSlot = rec.saved();
        window.localStorage.setItem('test:last-run', 'not json');
        log.junkSlot = rec.saved();
        rec.begin({seed: '2026-10-05', mode: 'easy'});
        for (let i = 0; i < 130; i++) rec.add({action: 'clear_marks'});
        log.capped = rec.current().inputs.length;
        return log;
    }""", SCHEMA)
    assert out["noBegin"] is False and out["begin"] is True and out["badSeed"] is True
    assert out["adds"] == [True, False, False, True, True]
    assert out["afterFinish"] is False and out["savedMatches"] is True
    assert out["current"]["inputs"] == [{"action": "ping", "r": 4, "c": 4}, {"action": "mark", "r": 2, "c": 6}, {"action": "commit"}]
    assert out["current"]["result"] == {"won": True, "score": 1, "stats": [5]}
    assert out["hostileSlot"] is None and out["junkSlot"] is None and out["capped"] == 120
    assert not h.errors


def test_player_plays_pauses_steps_and_clears_its_timer(harness):
    h = open_page(harness)
    out = h.page.evaluate("""async () => {
        const seen = [];
        const p = NoyvjReplay.player({baseDelay: 20, onFrame: (i, n) => seen.push(i)});
        const log = {};
        p.play(); log.emptyPlay = p.playing;
        p.setLength(5);
        p.step(1); p.step(1); log.afterSteps = p.index;
        p.step(-9); log.clampedLow = p.index;
        p.step(99); log.clampedHigh = p.index;
        p.setSpeed(3); log.badSpeed = p.speed;
        p.setSpeed(8); log.speed = p.speed;
        p.seek(1);
        p.play();
        await new Promise((r) => setTimeout(r, 400));
        log.endedAt = p.index; log.stoppedAtEnd = !p.playing;
        p.play(); log.restarted = p.index <= 1 || p.playing;
        p.pause(); const at = p.index;
        await new Promise((r) => setTimeout(r, 120));
        log.pausedHolds = p.index === at && !p.playing;
        p.seek(0); p.setSpeed(1); p.play();
        p.destroy();
        const before = seen.length;
        await new Promise((r) => setTimeout(r, 120));
        log.destroyedSilent = seen.length === before;
        return log;
    }""")
    assert out == {"emptyPlay": False, "afterSteps": 2, "clampedLow": 0, "clampedHigh": 4, "badSpeed": 1, "speed": 8,
                   "endedAt": 4, "stoppedAtEnd": True, "restarted": True, "pausedHolds": True, "destroyedSilent": True}
    assert not h.errors
