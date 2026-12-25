"""The career that survives Start New Chain: founder rank, name plates, secret goods, speed flags, ring themes."""

import json
import os

import skill_tree
from js import document

import loop_runstate as runstate
from loop_bridge import _window
from loop_model import ChainState
from loop_rules import (
    ALL_GOODS, CHAIN_SIZES, DEFAULT_CHAIN_SIZE, DEFAULT_GOODS_TIER, FRANCHISE_MAX_LEVEL, GOODS_CATEGORIES, LAB_TREE, LEAN_CLOSE_EXTRACTION, PATENT_CAP, PLATES, PUZZLES, PLATE_DOMINANT_SHARE, PLATE_FOR_SOURCE,
    RING_THEME_UNLOCKS, SPEED_CLOSE_CYCLE,
)


# GH-14/GH-15/GH-20 + H-9: the career, which like the two counters above survives
# "Start New Chain". Everything here is a pure record of what happened (never an input
# to the sums), and rides get_state()/load_state() as one "career" key.
career_closed_categories = set()  # picked categories that ran a fully closed cycle
career_plates = set()  # PLATES keys earned
career_speed = set()  # {"cycle12", "lean", "no_trade"}: speed-loop flags (GH-20)
career_best = {}  # picked category -> {"fastest_close", "lowest_extraction", "best_score", "best_streak"}
# H-12: lifetime counts from FINISHED chains (the chain in play is added live, so a rewind can never
# double count). Part of the career: survives Start New Chain, saved with it.
career_counts = {"cycles": 0, "chains_closed": 0}
career_franchise = {"level": 0}  # GH-10: franchise level earned (0..FRANCHISE_MAX_LEVEL); survives Start New Chain, saved in the career
career_lab = {"patents": 0, "owned": []}  # GH-4: Patents earned in all, and the Loop Lab nodes bought with them
career_puzzles = {}  # GH-6: puzzle id -> {"stars", "cycles"}
FOUNDER_POINTS_PER_CLOSED_CHAIN = 15
FOUNDER_POINTS_PER_CATEGORY = 30
FOUNDER_RANKS = (
    ("Apprentice", 0), ("Fitter", 15), ("Technician", 40), ("Engineer", 80), ("Lead Engineer", 140),
    ("Director", 220), ("Chief Circularity Officer", 330), ("Founder", 480),
)
CAREER_SPEED_FLAGS = ("cycle12", "lean", "no_trade")
CAREER_BEST_FIELDS = ("fastest_close", "lowest_extraction", "best_score", "best_streak", "best_circular")


def patents_for(chain):
    """GH-4: what a chain earns when it is finished. A closed loop: 2 (3 when a standard chain closed early); five or more
    cycles reaching half circular: 1; an assisted chain 1 at most; a custom or landfill chain none."""
    if chain.is_custom():
        return 0
    closed = chain.first_loop_closed_cycle
    if closed is not None:
        early = closed <= SPEED_CLOSE_CYCLE and chain.size == DEFAULT_CHAIN_SIZE and not franchised(chain) and not chain.lab_used()
        earned = 3 if early else 2
    else:
        log = chain.circular_fraction_log
        earned = 1 if len(log) >= 5 and max(log) >= 0.5 else 0
    return min(earned, 1) if chain.assist_used or chain.auto_tier else earned


def award_patents(chain):
    earned = patents_for(chain)
    career_lab["patents"] = min(PATENT_CAP, career_lab["patents"] + earned)
    return earned


def founder_stats():
    """H-12: (cycles run, chains closed, goods mastered) across the whole career, including the chain in play."""
    live = not runstate.chain.is_custom() and runstate.chain.puzzle is None  # H-2 / GH-6 / GH-26: these never count toward the career
    cycles = career_counts["cycles"] + (len(runstate.chain.circular_fraction_log) if live else 0)
    closed = career_counts["chains_closed"] + (1 if live and runstate.chain.first_loop_closed_cycle is not None else 0)
    mastered = len(career_closed_categories & set(ALL_GOODS))
    return cycles, closed, mastered


def founder_points():
    cycles, closed, mastered = founder_stats()
    return cycles + FOUNDER_POINTS_PER_CLOSED_CHAIN * closed + FOUNDER_POINTS_PER_CATEGORY * mastered


def founder_rank():
    """H-12: (index, name, points, next_name or None, next_threshold or None). Purely a badge:
    nothing in the game reads it."""
    points = founder_points()
    index = 0
    for i, (_name, needed) in enumerate(FOUNDER_RANKS):
        if points >= needed:
            index = i
    name = FOUNDER_RANKS[index][0]
    if index + 1 < len(FOUNDER_RANKS):
        return index, name, points, FOUNDER_RANKS[index + 1][0], FOUNDER_RANKS[index + 1][1]
    return index, name, points, None, None


def founder_text():
    _index, name, points, next_name, next_at = founder_rank()
    cycles, closed, mastered = founder_stats()
    line = (
        f"Founder rank: {name}. {cycles} cycle{'' if cycles == 1 else 's'} run, {closed} chain{'' if closed == 1 else 's'} "
        f"closed, {mastered} of {len(ALL_GOODS)} goods mastered: {points} points."
    )
    if next_name is None:
        return line + " That is the top rank."
    return line + f" Next rank: {next_name} at {next_at} points ({next_at - points} to go)."


def ring_theme_unlocked(theme):
    """GH-23: 'standard' is always open; the other three open through the career."""
    if theme == "standard":
        return True
    if theme == "neon":
        return bool(career_closed_categories)
    if theme == "blueprint":
        return secret_unlocked()
    if theme == "paper":
        return len(career_plates) >= 3
    return False


def ring_theme_count():
    return sum(1 for theme in RING_THEME_UNLOCKS if ring_theme_unlocked(theme))


def secret_unlocked():
    """GH-14: the secret category opens once every ordinary category has had a fully
    closed cycle."""
    return set(GOODS_CATEGORIES) <= career_closed_categories


def secret_progress():
    return len(career_closed_categories & set(GOODS_CATEGORIES)), len(GOODS_CATEGORIES)


def plate_for_mix(shares):
    """GH-15: which plate a supply mix earns, or None when nothing is supplied."""
    if not shares:
        return None
    source, share = max(shares.items(), key=lambda kv: kv[1])
    if share >= PLATE_DOMINANT_SHARE:
        return PLATE_FOR_SOURCE.get(source, "allrounder")
    return "allrounder"


def new_chain():
    """A fresh chain that starts at the career's franchise level (GH-10). Every place that starts a chain uses this."""
    chain = ChainState()
    chain.franchise = career_franchise["level"]
    chain.station = runstate.chain.station  # R4-PL-2: a new chain starts where the last one was
    return chain


def franchised(chain=None):
    """GH-10: a chain that started at a franchise level or in a harder goods tier keeps its own records."""
    chain = runstate.chain if chain is None else chain
    return chain.franchise > 0 or chain.tier != DEFAULT_GOODS_TIER


def best_key(category, size=None):
    """H-25 / GH-10: the career_best key of a goods category: the plain category for a Standard everyday chain (so old
    saves keep their records), 'category:size' for Short and Long, 'category:franchise' for a franchised chain
    (size is then ignored), so every record is labelled by what kind of chain set it. A chain using Loop Lab options
    (GH-4) is filed as 'category:lab'."""
    if size == "lab" or (size is None and runstate.chain.lab_used()):
        return f"{category}:lab"
    if size == "franchise" or (size is None and franchised()):
        return f"{category}:franchise"
    size = runstate.chain.size if size is None else size
    return category if size == DEFAULT_CHAIN_SIZE else f"{category}:{size}"


def split_best_key(key):
    """(category, size) of a career_best key (size may be 'franchise'), or None when it names neither."""
    category, _, size = key.partition(":")
    if category not in ALL_GOODS:
        return None
    if size == "":
        return category, DEFAULT_CHAIN_SIZE
    if size in ("franchise", "lab") or (size in CHAIN_SIZES and size != DEFAULT_CHAIN_SIZE):
        return category, size
    return None


def _update_career():
    """Idempotent: folds the current chain into the career records. Called after every
    action, so it must only ever add or improve."""
    if runstate.chain.is_custom() or runstate.chain.puzzle:
        return  # H-2 / GH-6 / GH-26: custom, landfill and puzzle chains are left out of every record, plate and speed flag
    category = runstate.chain.picked_category
    if runstate.chain.last_cycle_mix is not None:  # the last cycle ran fully closed
        career_closed_categories.add(category)
        plate = plate_for_mix(runstate.chain.last_cycle_mix)
        if plate:
            career_plates.add(plate)
    if runstate.chain.assist_used or runstate.chain.auto_tier:
        return  # H-8 / GH-9: an assisted chain adds to what you have tried, never to speed flags or mastery records
    standard = runstate.chain.size == DEFAULT_CHAIN_SIZE and not franchised() and not runstate.chain.lab_used()  # speed flags are tuned for the plain start
    if runstate.chain.first_loop_closed_cycle is not None and standard:
        if runstate.chain.first_loop_closed_cycle <= SPEED_CLOSE_CYCLE:
            career_speed.add("cycle12")
        if runstate.chain.first_close_extracted is not None and runstate.chain.first_close_extracted < LEAN_CLOSE_EXTRACTION:
            career_speed.add("lean")
        if runstate.chain.first_close_trade_free:
            career_speed.add("no_trade")
    if runstate.chain.total_produced > 0:
        best = career_best.setdefault(best_key(category), {})
        score = runstate.chain.score()
        if score > best.get("best_score", float("-inf")):
            best["best_score"] = score
        if runstate.chain.best_closed_loop_streak > best.get("best_streak", 0):
            best["best_streak"] = runstate.chain.best_closed_loop_streak
        if runstate.chain.circular_fraction_log:  # GH-22: the best single cycle, for the material cards
            pct = round(100 * max(runstate.chain.circular_fraction_log), 1)
            if pct > best.get("best_circular", 0.0):
                best["best_circular"] = pct
        if runstate.chain.first_loop_closed_cycle is not None:
            fastest = best.get("fastest_close")
            if fastest is None or runstate.chain.first_loop_closed_cycle < fastest:
                best["fastest_close"] = runstate.chain.first_loop_closed_cycle
            if runstate.chain.first_close_extracted is not None:
                lowest = best.get("lowest_extraction")
                if lowest is None or runstate.chain.first_close_extracted < lowest:
                    best["lowest_extraction"] = runstate.chain.first_close_extracted


def career_state():
    """JSON-safe copy of the career (empty dict when there is nothing to save)."""
    if not (career_closed_categories or career_plates or career_speed or career_best or any(career_counts.values())
            or career_franchise["level"] or career_lab["patents"] or career_lab["owned"] or career_puzzles):
        return {}
    state = {
        "closed": sorted(career_closed_categories),
        "plates": sorted(career_plates),
        "speed": sorted(career_speed),
        "best": {cat: dict(rec) for cat, rec in sorted(career_best.items())},
    }
    if any(career_counts.values()):
        state["counts"] = dict(career_counts)
    if career_franchise["level"]:
        state["franchise"] = career_franchise["level"]
    if career_lab["patents"] or career_lab["owned"]:
        state["lab"] = {"patents": career_lab["patents"], "owned": list(career_lab["owned"])}
    if career_puzzles:
        state["puzzles"] = {key: dict(value) for key, value in sorted(career_puzzles.items())}
    return state


def _finite_number(value, low=0.0, high=1e9):
    return (
        isinstance(value, (int, float)) and not isinstance(value, bool)
        and value == value and low <= value <= high
    )


def load_career(data):
    """Validates a saved career key by key; anything unknown or malformed is dropped."""
    career_closed_categories.clear()
    career_plates.clear()
    career_speed.clear()
    career_best.clear()
    career_counts.update({"cycles": 0, "chains_closed": 0})
    career_franchise["level"] = 0
    career_lab.update({"patents": 0, "owned": []})
    career_puzzles.clear()
    if not isinstance(data, dict):
        return
    puzzles = data.get("puzzles")
    if isinstance(puzzles, dict):
        known = {level["id"] for level in PUZZLES}
        for key, value in puzzles.items():
            if key not in known or not isinstance(value, dict):
                continue
            stars, cycles = value.get("stars"), value.get("cycles")
            if type(stars) is int and 1 <= stars <= 3 and type(cycles) is int and 1 <= cycles <= 100:
                career_puzzles[key] = {"stars": stars, "cycles": cycles}
    lab = data.get("lab")
    if isinstance(lab, dict):
        earned = lab.get("patents")
        if isinstance(earned, int) and not isinstance(earned, bool) and 0 <= earned <= PATENT_CAP:
            career_lab["patents"] = earned
            career_lab["owned"] = skill_tree.sanitize_owned(LAB_TREE, lab.get("owned"), earned)
    level = data.get("franchise")
    if isinstance(level, int) and not isinstance(level, bool) and 0 <= level <= FRANCHISE_MAX_LEVEL:
        career_franchise["level"] = level
    counts = data.get("counts")
    if isinstance(counts, dict):
        for field in career_counts:
            value = counts.get(field)
            if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 10_000_000:
                career_counts[field] = value
    valid_categories = set(ALL_GOODS)
    closed = data.get("closed")
    if isinstance(closed, list):
        career_closed_categories.update(c for c in closed if isinstance(c, str) and c in valid_categories)
    plates = data.get("plates")
    if isinstance(plates, list):
        career_plates.update(p for p in plates if isinstance(p, str) and p in PLATES)
    speed = data.get("speed")
    if isinstance(speed, list):
        career_speed.update(f for f in speed if isinstance(f, str) and f in CAREER_SPEED_FLAGS)
    best = data.get("best")
    if isinstance(best, dict):
        for category, record in best.items():
            if not (isinstance(category, str) and isinstance(record, dict) and split_best_key(category)):
                continue
            clean = {}
            for field in CAREER_BEST_FIELDS:
                value = record.get(field)
                if field in ("fastest_close", "best_streak"):
                    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 100000:
                        clean[field] = value
                elif _finite_number(value, -1e9, 1e9):
                    clean[field] = float(value)
            if clean:
                career_best[category] = clean


def career_reset():
    load_career(None)


RING_THEME_LABELS = {"standard": "Standard", "neon": "Neon", "blueprint": "Blueprint", "paper": "Paper cut-out"}


def render_ring_themes():
    """GH-23: unlock state of the three themes in Settings, and a fall back to Standard if the chosen one
    is not open on this save (settings.js owns the choice itself)."""
    for theme, label in RING_THEME_LABELS.items():
        option = document.getElementById(f"ring-theme-{theme}")
        open_now = ring_theme_unlocked(theme)
        option.disabled = not open_now
        option.innerText = label if open_now else f"{label} (locked: {RING_THEME_UNLOCKS[theme]})"
    document.getElementById("ring-theme-status").innerText = (
        f"{ring_theme_count()} of {len(RING_THEME_UNLOCKS)} themes unlocked. Cosmetic only: it changes how the ring looks."
    )
    window = _window()
    settings = getattr(window, "LoopSettings", None) if window is not None else None
    chosen = getattr(settings, "ringTheme", None)
    if chosen is not None:
        try:
            current = str(chosen())
            if current in RING_THEME_LABELS and not ring_theme_unlocked(current):
                settings.applyRingTheme("standard")
        except Exception:  # noqa: BLE001 -- a cosmetic bridge must never break rendering
            pass


# GH-22 / FY-36: material cards. Six per goods category, unlocked by the best circular share (in percent) any
# chain of that goods has reached in one cycle. The facts are Wikipedia's (data/materials.json, dated snapshot,
# read live when the panel opens).
CARD_THRESHOLDS = (10, 25, 40, 60, 80, 100)
CARD_RARITY = ("common", "common", "uncommon", "rare", "epic", "legendary")


def read_data_json(window_name, filename):
    """The JSON text the page put on `window` (boot.js), else the data file next to this module; None if neither parses."""
    try:
        import js as _js  # noqa: PLC0415 -- Pyodide / the pytest fake only
        raw = getattr(_js, window_name, None)
    except ImportError:
        raw = None
    try:
        if raw is None:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", filename), encoding="utf-8") as handle:
                raw = handle.read()
        return json.loads(str(raw))
    except (ValueError, OSError):
        return None


def load_materials():
    return read_data_json("MATERIALS_JSON", "materials.json")


def material_cards(data, category):
    """The six cards of one goods category, in file order."""
    items = [m for m in data.get("materials", []) if m.get("category") == category]
    return [
        {"material": m["material"], "fact": m["fact"], "url": m.get("url", ""), "api": m.get("api", ""),
         "threshold": CARD_THRESHOLDS[i], "rarity": CARD_RARITY[i]}
        for i, m in enumerate(items[:len(CARD_THRESHOLDS)])
    ]


def best_circular_percent(category):
    """The best one-cycle circular percent for the goods, counting the chain in play."""
    value = max(
        [rec.get("best_circular", 0.0) for key, rec in career_best.items() if (split_best_key(key) or ("",))[0] == category],
        default=0.0,
    )
    if runstate.chain.picked_category == category and runstate.chain.circular_fraction_log and not runstate.chain.puzzle:
        value = max(value, round(100 * max(runstate.chain.circular_fraction_log), 1))
    return value


def card_unlocked(category, card):
    return best_circular_percent(category) >= card["threshold"]


def card_progress(data):
    """(cards unlocked, cards in all) over every goods category."""
    found = total = 0
    for category in ALL_GOODS:
        for card in material_cards(data, category):
            total += 1
            found += 1 if card_unlocked(category, card) else 0
    return found, total
