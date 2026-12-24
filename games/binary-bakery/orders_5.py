"""Binary Bakery -- chapter 5, Broken Trays: stuck switches and spare trays of odd sizes. Each has exactly one right setting (the tests prove it)."""

from slips import broken

TITLE = "Broken Trays"
BLURB = "A switch is stuck here and there. Spare trays of odd sizes help you work round it. There is always exactly one way."

SLIPS = [
    broken(4, (), {8: 1}, 13, "granny", "13, dear. I hear your big switch has stuck on.", "Clever. My knees would not have managed that."),
    broken(4, (), {2: 0}, 9, "courier", "9, please. Never mind the broken 2 tray.", "Fast work. I did not even have to lock the bicycle."),
    broken(4, (3,), {4: 0}, 6, "printer", "6 buns. The 4 is stuck, but I spot a spare tray of 3.", "Page one: baker outwits broken switch."),
    broken(5, (5,), {8: 0}, 12, "piper", "12 buns for the band, with that 8 tray jammed.", "No pipes tonight, as promised. Just humming."),
    broken(4, (5,), {4: 1}, 18, "swimmer", "18 buns. The 4 is stuck on, so make the best of it.", "Warm enough for two lengths."),
    broken(6, (9, 5), {32: 1, 4: 0}, 61, "usher", "61 for the late showing. Two switches are having a night of it.", "The credits can wait. These cannot."),
    broken(6, (11, 6), {8: 0, 1: 0}, 69, "beekeeper", "69 honey buns. Your 8 and your 1 are both stuck off, I see.", "The bees will hear all about this."),
]
