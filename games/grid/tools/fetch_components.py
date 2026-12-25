#!/usr/bin/env python3
"""Freeze 23 real grid components into data/components.json for the parts catalogue (R4-PG-14; dev tool, never run by
the game). With the 17 plant cards of data/reference_plants.json that makes 40.

Sources:
  wind turbines: NREL's open turbine-models library (BSD-3-Clause), one YAML file per turbine;
  solar panels and inverters: the CEC module and inverter lists as shipped with NREL's System Advisor Model (SAM);
  distribution transformers: the minimum efficiencies in 10 CFR 431.196(b)(2), read from the eCFR.

Usage: python3 tools/fetch_components.py [--read YYYY-MM-DD]      (stdlib only; stops if a value is missing)
"""
import argparse
import csv
import datetime
import gzip
import io
import json
import re
import urllib.request
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
UA = "NoyvjGames-snapshot/1 (https://noyvj.github.io/NoyvjGames/)"
TURBINE_BASE = "https://raw.githubusercontent.com/NREL/turbine-models/main/turbine_models/specs/"
MODULES = "https://raw.githubusercontent.com/NREL/SAM/patch/deploy/libraries/CEC%20Modules.csv"
INVERTERS = "https://raw.githubusercontent.com/NREL/SAM/patch/deploy/libraries/CEC%20Inverters.csv"
ECFR = "https://www.ecfr.gov/api/versioner/v1/full/2025-01-01/title-10.xml?part=431&section=431.196"
ECFR_PAGE = "https://www.ecfr.gov/current/title-10/section-431.196"
TURBINES = [  # (id, file, name)
    ("v27", "Distributed/VestasV27_225kW_27", "Vestas V27"),
    ("bergey10", "Distributed/BergeyExcel10_8.9kW_7", "Bergey Excel 10"),
    ("nps100", "Distributed/NPS100C-24_95kW_24.4", "Northern Power NPS 100C-24"),
    ("v47", "Onshore/VestasV47_660kW_47", "Vestas V47"),
    ("ewt54", "Distributed/EWT_DW54_900kW_54", "EWT DW54"),
    ("ge15", "Onshore/DOE_GE_1.5MW_77", "GE 1.5 MW, 77 m (DOE model)"),
    ("v82", "Onshore/VestasV82_1.65MW_82", "Vestas V82"),
    ("iea34", "Onshore/IEA_Reference_3.4MW_130", "IEA 3.4 MW reference turbine"),
    ("nrel5", "Offshore/NREL_Reference_5MW_126", "NREL 5 MW offshore reference turbine"),
    ("iea15", "Offshore/IEA_Reference_15MW_240", "IEA 15 MW offshore reference turbine"),
]
TURBINE_FIELDS = [  # (yaml key, label, unit)
    ("rated_power", "Rated power", "kW"), ("rotor_diameter", "Rotor diameter", "m"),
    ("cut_in_wind_speed", "Starts generating at", "m/s"), ("rated_wind_speed", "Full power from", "m/s"),
    ("cut_out_wind_speed", "Stops at", "m/s"),
]
PANELS = [("fs6425", "First Solar Inc FS-6425-P-B-2"), ("max3", "SunPower SPR-MAX3-415-COM"),
          ("jkm365", "Jinko Solar Co Ltd JKM365M-66H"), ("hsl270", "Hanwha Qcells (Qidong) Co Ltd HSL60P6-PB-0-270TW"),
          ("flex320", "Miasole FLEX-03 320W"), ("sf155", "Solar Frontier KK SF155-S-1500")]
INVERTER_NAMES = [("iq8mc", "Enphase Energy Inc: IQ8MC-72-M-US {208V}"),
                  ("gen24", "Fronius International GmbH: Primo GEN24 50 208-240 Plus {240V}"),
                  ("sg2500", "Sungrow Power Supply Co Ltd: SG2500U {550V}")]
TRANSFORMERS = [75, 500, 1500, 2500]  # kVA, three-phase liquid-immersed


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=120) as reply:
        body = reply.read()
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    return body.decode("utf-8", "replace")


def plain(value):
    number = float(value)
    return f"{number:,.0f}" if number == int(number) else f"{number:,.2f}".rstrip("0").rstrip(".")


def turbine_cards():
    for index, (card, path, name) in enumerate(TURBINES):
        url = TURBINE_BASE + path + ".yaml"
        text = get(url)
        specs = []
        for key, label, unit in TURBINE_FIELDS:
            found = re.search(rf"^{key}:[ \t]*([0-9.]+)", text, re.M)
            if found:  # a few files leave a figure blank: the card then leaves it out
                specs.append([label, f"{plain(found.group(1))} {unit}"])
        if len(specs) < 4:
            raise SystemExit(f"{path}: too few figures")
        yield {"id": card, "family": "Wind turbine", "kind": "wind", "needs": index + 1, "name": name, "specs": specs,
               "source": "turbines", "url": url}


def rows(url):
    return {row["Name"]: row for row in csv.DictReader(io.StringIO(get(url)))}


def panel_cards():
    table = rows(MODULES)
    for index, (card, name) in enumerate(PANELS):
        row = table[name]
        watts, area = float(row["STC"]), float(row["A_c"])
        specs = [["Power at test conditions", f"{plain(watts)} W"], ["Cell technology", row["Technology"]],
                 ["Area", f"{area:.2f} m²"], ["Open-circuit voltage", f"{plain(row['V_oc_ref'])} V"],
                 ["Power change per degree C", f"{float(row['gamma_pmp']):.2f}%"]]
        yield {"id": card, "family": "Solar panel", "kind": "solar", "needs": index + 1, "name": name, "specs": specs,
               "source": "modules", "url": MODULES}


def inverter_cards():
    table = rows(INVERTERS)
    for index, (card, name) in enumerate(INVERTER_NAMES):
        row = table[name]
        specs = [["AC power", f"{plain(row['Paco'])} W"], ["DC power needed for it", f"{plain(row['Pdco'])} W"],
                 ["Grid voltage", f"{plain(row['Vac'])} V"], ["Highest DC voltage", f"{plain(row['Vdcmax'])} V"]]
        yield {"id": card, "family": "Inverter", "kind": "solar", "needs": len(PANELS) + index + 1,
               "name": name.split(" {")[0], "specs": specs, "source": "inverters", "url": INVERTERS}


def transformer_cards():
    text = get(ECFR)
    table = text[text.index("Table 5 to Paragraph"):]  # the first Table 5 caption: (b)(2)
    table = table[:table.index("</TABLE>")]
    values = {}
    for row in re.findall(r"<TR[^>]*>(.*?)</TR>", table, re.S):
        cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<TD[^>]*>(.*?)</TD>|<TD[^>]*/>", row, re.S)]
        if len(cells) == 4 and cells[2] and cells[3]:
            values[float(cells[2])] = cells[3]
    for index, kva in enumerate(TRANSFORMERS):
        specs = [["Rating", f"{plain(kva)} kVA, three-phase, liquid-immersed"],
                 ["Least efficiency allowed", f"{values[float(kva)]}% at half load"],
                 ["Applies to units made", "2016 to April 2029 (US standard)"]]
        yield {"id": f"xf{kva}", "family": "Transformer", "kind": None, "needs": index + 2,
               "name": f"{plain(kva)} kVA distribution transformer", "specs": specs, "source": "transformers",
               "url": ECFR_PAGE}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--read", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    cards = [*turbine_cards(), *panel_cards(), *inverter_cards(), *transformer_cards()]
    if len(cards) != 23:
        raise SystemExit(f"expected 23 cards, got {len(cards)}")
    out = {
        "topic": "components",
        "read": args.read,
        "live_note": "Each turbine file can also be read live from the panel; the other lists are too large or need a "
                     "compressed request, so this dated copy is the data.",
        "sources": {
            "turbines": {"name": "NREL turbine-models library", "url": "https://github.com/NREL/turbine-models",
                         "licence": "BSD-3-Clause"},
            "modules": {"name": "CEC module list, as shipped with NREL's System Advisor Model", "url": MODULES,
                        "licence": "SAM is BSD-3-Clause; the list is published by the California Energy Commission"},
            "inverters": {"name": "CEC inverter list, as shipped with NREL's System Advisor Model", "url": INVERTERS,
                          "licence": "SAM is BSD-3-Clause; the list is published by the California Energy Commission"},
            "transformers": {"name": "10 CFR 431.196(b)(2), Table 5 (eCFR)", "url": ECFR_PAGE,
                             "licence": "U.S. government regulation, public domain"},
        },
        "cards": cards,
    }
    (GAME / "data" / "components.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for card in cards:
        print(card["id"], card["needs"], card["specs"])


if __name__ == "__main__":
    main()
