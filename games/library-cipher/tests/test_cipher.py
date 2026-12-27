"""Margin Cipher's own rules: the four ciphers, trying keys, and that every note is read by one key only."""

import cipher
import levels
import rules


def test_each_method_turns_back_what_it_did():
    text = "Keep the Stove warm, and write."
    for method, key, shift in (("shift", "", 3), ("word", "lamp", 0), ("alphabet", "juniper", 0), ("lock", "heron", 4)):
        secret = cipher.encode(text, method, key, shift)
        assert secret != text and cipher.decode(secret, method, key, shift) == text
        assert [len(w) for w in secret.split()] == [len(w) for w in text.split()]
    assert cipher.encode("abc", "shift", shift=1) == "bcd" and cipher.encode("aaa", "word", "ab") == "aba"
    assert cipher.swapped("balloon") == "balon" + "cdefghijkmpqrstuvwxyz"


def test_every_note_is_read_by_exactly_one_key():
    vocabulary = {w for c in levels.CHAPTERS for lv in c["levels"] for w in cipher.page_words([lv["plain"]] + lv["page"])}
    vocabulary = {w.lower() for w in vocabulary}
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            total += 1
            words = cipher.page_words(level["page"])
            right = set()
            for word, shift in cipher.settings(level["method"], level["page"]):
                reading = cipher.read_with(level, word, shift)
                if reading == level["plain"]:
                    right.add((cipher.letters(words[word]) if word is not None else "", shift))
                else:
                    real = sum(w.lower() in vocabulary for w in cipher.page_words([reading]))
                    assert real < len(cipher.page_words([reading])) / 2, (level["id"], reading)
            assert right == {(level["key"], level["shift"])}, level["id"]
            assert level["cipher"] != level["plain"]
    assert total == 20


def test_trying_keys_counts_and_best_is_the_first_try():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    wrong, message = rules.move(level, work, {"do": "try", "shift": 3})
    assert wrong["tries"] == 1 and "number 3" in message and not rules.solved(level, wrong)
    assert rules.move(level, wrong, {"do": "try", "shift": 3})[0] is None
    right, _ = rules.move(level, wrong, {"do": "try", "shift": level["shift"]})
    assert rules.solved(level, right) and rules.score(level, right) == 2 > rules.par(level)
    for bad in ({"do": "try"}, {"do": "try", "shift": 26}, {"do": "try", "shift": 2, "word": 1}, {"do": "try", "shift": True}, {"do": "guess"}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"word": None, "shift": 3, "tries": 0}) is None
    word_level = rules.CHAPTERS[1]["levels"][0]
    assert rules.move(word_level, rules.start(word_level), {"do": "try"})[0] is None
    assert rules.solved(word_level, rules.answer(word_level, rules.start(word_level)))


def test_the_rules_do_not_promise_word_buttons_on_every_page():
    import rules
    text = " ".join(rules.ABOUT["how"])
    assert "Where the key is a word, every word on the page is a button." in text
