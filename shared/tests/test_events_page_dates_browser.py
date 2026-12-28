"""events.html across a year boundary (the "Missed this year" state)."""

import pytest


def card(harness, date, name):
    h = harness()
    page = h.goto("/events.html?event-date=" + date)
    page.wait_for_selector("#ev-gallery li")
    text = page.locator("#ev-gallery li", has=page.get_by_role("heading", name=name, exact=True)).inner_text()
    assert h.errors == []
    return text


def test_a_window_that_ran_into_january_is_not_missed_this_year(harness):
    text = card(harness, "2028-01-02", "Hanukkah")
    assert "Missed" not in text and "12 Dec 2028" in text


@pytest.mark.parametrize("date,name", [("2027-01-05", "New Year"), ("2027-12-28", "Christmas")])
def test_an_event_of_this_year_that_has_closed_is_missed(harness, date, name):
    assert "Missed this year. Returns next year." in card(harness, date, name)
