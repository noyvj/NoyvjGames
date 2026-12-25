#!/usr/bin/env python3
"""Freeze the EIA figures behind the winter and summer split (R4-GR-4) into data/seasonal_factors.json (dev tool, never
run by the game).

Sources (U.S. Energy Information Administration):
  Electric Power Monthly, Table 6.07.B, monthly capacity factors in 2025 (solar PV, wind, hydroelectric).
  Electric Power Annual, Table 4.3, existing capacity by energy source in 2025: net summer and net winter capacity
  (coal, natural gas, nuclear).
Summer is June, July and August; winter is January, February and December of the same calendar year.

Usage: python3 tools/fetch_seasonal_factors.py [--read YYYY-MM-DD]      (stdlib only; stops if a row does not parse)
"""
import argparse
import datetime
import html
import json
import re
import urllib.request
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
MONTHLY = "https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_6_07_b"
CAPACITY = "https://www.eia.gov/electricity/annual/html/epa_04_03.html"
DEMAND = "https://www.eia.gov/todayinenergy/detail.php?id=42915"
UA = "NoyvjGames-snapshot/1 (https://noyvj.github.io/NoyvjGames/)"
YEAR = "2025"
# column of each series in a month row of Table 6.07.B (month, then capacity and capacity factor pairs)
MONTHLY_COLUMNS = {"hydro": 4, "solar": 12, "wind": 16}
CAPACITY_ROWS = {"coal": "Coal", "gas": "Natural Gas", "nuclear": "Nuclear"}
SUMMER = ("June", "July", "August")
WINTER = ("January", "February", "December")


def rows(url):
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=120) as reply:
        text = reply.read().decode("utf-8", "replace")
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        if any(cells):
            yield [c.replace("\xa0", " ") for c in cells]


def number(text):
    return float(text.replace(",", "").rstrip("%"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--read", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    months, year = {}, None
    for cells in rows(MONTHLY):
        if cells[0].startswith("Year "):
            year = cells[0].split()[1]
        elif year == YEAR and cells[0] in SUMMER + WINTER:
            months[cells[0]] = cells
    if len(months) != 6:
        raise SystemExit("could not read the 2025 months of Table 6.07.B")
    types = {}
    for kind, column in MONTHLY_COLUMNS.items():
        summer = sum(number(months[m][column]) for m in SUMMER) / 3
        winter = sum(number(months[m][column]) for m in WINTER) / 3
        mean = (summer + winter) / 2
        types[kind] = {"basis": "capacity factor, percent", "summer": round(summer, 2), "winter": round(winter, 2),
                       "summer_factor": round(summer / mean, 2), "winter_factor": round(winter / mean, 2)}
    table = {cells[0]: cells for cells in rows(CAPACITY) if len(cells) >= 6}
    for kind, label in CAPACITY_ROWS.items():
        summer, winter = number(table[label][4]), number(table[label][5])
        best = max(summer, winter)
        types[kind] = {"basis": "net capacity, MW", "summer": summer, "winter": winter,
                       "summer_factor": round(summer / best, 2), "winter_factor": round(winter / best, 2)}
    out = {
        "topic": "seasonal_factors",
        "read": args.read,
        "live": False,
        "live_note": "EIA's table pages send no CORS header, so a browser cannot read them: the snapshot is the data.",
        "source": {
            "publisher": "U.S. Energy Information Administration (EIA)",
            "name": "Electric Power Monthly Table 6.07.B and Electric Power Annual Table 4.3",
            "year": int(YEAR),
            "monthly_url": MONTHLY,
            "capacity_url": CAPACITY,
            "demand_url": DEMAND,
            "licence": "U.S. government data, public domain; EIA asks that it is cited as the source",
        },
        "months": {"summer": list(SUMMER), "winter": list(WINTER)},
        "types": {k: types[k] for k in ("coal", "gas", "nuclear", "solar", "wind", "hydro")},
    }
    (GAME / "data" / "seasonal_factors.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for kind, row in out["types"].items():
        print(kind, row["summer_factor"], row["winter_factor"])


if __name__ == "__main__":
    main()
