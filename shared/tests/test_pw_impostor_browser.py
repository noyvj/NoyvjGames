"""R4-PW-22: Impostor in the lab. One code makes one lab, and exactly one seat has the other rule."""

from pw_support import overflow


def open_lab(harness, query="?code=ABCD&n=5", size=(1280, 900)):
    h = harness(size=size)
    h.goto("/impostor.html" + query)
    h.page.wait_for_function("window.Impostor")
    return h


def test_every_seat_sees_the_shared_rule_but_one(harness):
    h = open_lab(harness, size=(360, 740))
    h.page.wait_for_selector("#lab:not([hidden])")
    rules = []
    for seat in range(1, 6):
        h.page.select_option("#seat", str(seat))
        assert h.page.inner_text("#my-rule") == ""               # changing seat hides the last rule
        h.page.click("#show")
        rules.append(h.page.inner_text("#my-rule"))
    assert sorted(rules.count(r) for r in set(rules)) == [1, 4]
    h.page.click("#reveal")
    assert h.page.inner_text("#answer") == ""
    h.page.click("#reveal")
    assert f"Player {rules.index(min(rules, key=rules.count)) + 1} was the impostor" in h.page.inner_text("#answer")
    assert h.page.locator("#tray li").count() == 12
    assert overflow(h.page) <= 0 and not h.errors and not h.api_calls


def test_the_same_code_makes_the_same_lab_and_rules_are_fair(harness):
    h = open_lab(harness, "")
    bad = h.page.evaluate("""() => {
      const out = [];
      for (let i = 0; i < 600; i++) {
        const code = 'T' + i, n = 3 + (i % 6), a = Impostor.make(code, n), b = Impostor.make(code, n);
        if (JSON.stringify(a) !== JSON.stringify(b)) out.push('differs ' + code);
        const differ = a.tray.filter(s => Impostor.keeps(a.shared, s) !== Impostor.keeps(a.odd, s)).length;
        if (differ < 3 || a.impostor < 1 || a.impostor > n || a.tray.length !== 12) out.push('unfair ' + code);
      }
      return out;
    }""")
    assert bad == [] and h.page.is_hidden("#lab")
    h.page.fill("#code", "zz")
    h.page.click("#make")
    assert h.page.is_hidden("#lab") and "3 to 8" in h.page.inner_text("#link-line")
