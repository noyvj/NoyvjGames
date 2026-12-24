"""Practice Static: every one of 2,000 seeds gives a tape that a pattern in the subset clears, the same every time."""

import check
import gen
import tapes


def test_two_thousand_seeds_each_give_a_solvable_tape_and_no_two_draws_are_needed_often():
    families = set()
    for number in range(2000):
        code = gen.code_number(number)
        tape = gen.make(code)
        assert check.clears(tape["ref"], tape), code
        assert not any(check.clears(p, tape) for p in tape["lazy"]), code
        assert 8 <= len(check.lines_of(tape)) <= 16
        families.add(tape["ref"][:1] + str(bool(tape["labels"])))
    assert len(families) >= 4


def test_every_family_passes_its_own_gate_most_of_the_time():
    import seed
    for family in gen.FAMILIES:
        good = 0
        for i in range(200):
            tape = family(seed.Rng("gate/%s/%d" % (family.__name__, i)))
            tape.setdefault("labels", [])
            good += gen.solvable(tape)
        assert good >= 150, (family.__name__, good)


def test_the_same_code_gives_the_same_tape():
    code = gen.code_number(7)
    first = gen.make(code)
    gen._CACHE.clear()
    assert gen.make(code) == first
    assert code == gen.code_number(7) != gen.code_number(8)


def test_codes_can_be_typed_loosely_and_nonsense_is_refused():
    code = gen.code_number(3)
    short = code.split("-")[1]
    for typed in (code, code.lower(), short, short.lower(), " " + code.replace("-", " ") + " "):
        assert gen.normal_code(typed) == code
    for bad in ("", "ABC", "K7F2", "K7F2QQ", "O0O0O", None, 5, "x" * 99):
        assert gen.normal_code(bad) is None


def test_practice_ids_never_clash_with_tape_ids():
    assert not any(t.startswith("p:") for t in tapes.ORDER)
