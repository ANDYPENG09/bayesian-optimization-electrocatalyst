"""Warwick NMC622 high-loading rate comparison. Offline, descriptive only."""
import argparse
import csv
from hashlib import sha256
import io
import json
from math import isclose, isfinite
from pathlib import Path
import re
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
DOI = "10.17632/wwhm2frfmy.1"
# Pin the exact version, unit headers and within-condition disc ↔ cell assignment.
EXTRACTS = {
    "conditions.csv": "527a4a596c333550e3a744609845bee95d5661ddfaaa81e9c9db7e2bdff21683",
    "cells.csv": "1dea682e00827ae7c1f81cd9e06651dbf0af8c1741f0284327f69570e0608b16",
}
TEMPERATURES = (85, 120, 145)
TARGETS = {"P": (2.70, 39.44), "M": (2.95, 33.83), "D": (3.20, 28.22)}


def read_extract(path):
    text = path.read_text(encoding="utf-8")  # universal newlines for Windows checkouts
    if sha256(text.encode()).hexdigest() != EXTRACTS[path.name]:
        raise ValueError(f"{path.name} differs from the verified v1 extract")
    return list(csv.DictReader(io.StringIO(text), strict=True))


def positive(row, field):
    value = float(row[field])
    if not isfinite(value) or value <= 0:
        raise ValueError(f"Invalid {field}")
    return value


def paired_rates(row):
    """Check disc geometry and the active-mass basis, then pair within one cell."""
    weight = positive(row, "coat_g_m2")
    thickness = positive(row, "thickness_um")
    mass = positive(row, "active_g")
    # A g/m² spread over 1 µm has density 1 g/cm³. Area is in cm².
    if not isclose(mass, weight * 1.719464 / 10000 * 0.96, rel_tol=1e-9):
        raise ValueError("Inconsistent active_g, coating weight or area")
    porosity = positive(row, "porosity_pct")
    if not isclose(porosity, 100 * (1 - weight / thickness / 4.458), abs_tol=1e-8):
        raise ValueError("Inconsistent disc porosity_pct, density or thickness")
    slow = positive(row, "discharge_C_over_5_6_mAh") / mass
    fast = positive(row, "discharge_5C_mAh") / mass
    return {"porosity_pct": porosity, "C_over_5_mAh_g": slow,
            "at_5C_mAh_g": fast, "rate_ratio_pct": 100 * fast / slow}


def summarize(conditions, cells):
    groups = {}
    for row in conditions:
        number = int(row["group_no"])
        if number in groups or not 10 <= number <= 18:
            raise ValueError("Duplicate or out-of-scope group")
        temp, grade = TEMPERATURES[(number - 10) // 3], "PMD"[(number - 10) % 3]
        if (row["source_doi"] != DOI
                or row["electrode_id"] != f"NEX_CAT_240_H_{temp}_{grade}"
                or float(row["target_coat_g_m2"]) != 182.73 or float(row["roll_C"]) != temp
                or (float(row["target_density_g_cm3"]), float(row["target_porosity_pct"])) != TARGETS[grade]):
            raise ValueError("Duplicate or inconsistent high-loading condition")
        groups[number] = {"electrode_id": row["electrode_id"], "roll_C": temp,
                          "date": row["date"], "grade": grade, "pairs": {},
                          "target_density_g_cm3": float(row["target_density_g_cm3"]),
                          "target_porosity_pct": float(row["target_porosity_pct"]),
                          "gap_um": int(row["gap_um"]), "passes": int(row["passes"]),
                          "final_disc_porosity_pct": float(row["final_disc_porosity_pct"]),
                          "final_disc_sd_pp": float(row["final_disc_sd_pp"]),
                          "cracks_observed": row["cracks_observed"]}
    if set(groups) != set(range(10, 19)):
        raise ValueError("Incomplete design")

    seen_cells, seen_discs = set(), set()
    for row in cells:
        group = groups.get(int(row["group_no"]))
        col, cell, disc = row["column"], row["cell_id"], row["coating_id"]
        if not group or col not in ("C", "D", "E") or col in group["pairs"]:
            raise ValueError("Unknown or duplicate sheet column")
        prefix = group["electrode_id"].removeprefix("NEX_CAT_240_")
        if (cell in seen_cells or disc in seen_discs or not re.fullmatch(r"DD[0-9]{3}", cell)
                or not re.fullmatch(prefix + r"_[1-9][0-9]*", disc)):
            raise ValueError(f"Duplicate or mismatched disc/cell: {disc}, {cell}")
        if row["source_doi"] != DOI or row["procedure"] != "NEX_CAT_half_dec_21":
            raise ValueError(f"Mixed source or test procedure: {cell}")
        seen_cells.add(cell)
        seen_discs.add(disc)
        group["pairs"][col] = {"cell_id": cell, "coating_id": disc,
                               "assembly_V": positive(row, "assembly_V") if row["assembly_V"] else None,
                               **paired_rates(row)}

    for group in groups.values():
        pairs = list(group["pairs"].values())
        if len(pairs) != 3:
            raise ValueError("Expected three distinct cells per condition")
        for metric in ("porosity_pct", "C_over_5_mAh_g", "at_5C_mAh_g", "rate_ratio_pct"):
            values = [p[metric] for p in pairs]
            group[metric] = {"mean": mean(values), "sample_sd": stdev(values)}
        group["at_5C_with_voltage_record_mAh_g"] = mean(
            p["at_5C_mAh_g"] for p in pairs if p["assembly_V"] is not None)
    return list(groups.values())


def rank_check(groups, held_C):
    """Give each of the two other condition means equal weight, keeping cells together."""
    scores = {grade: mean(g["at_5C_mAh_g"]["mean"] for g in groups
                          if g["grade"] == grade and g["roll_C"] != held_C)
              for grade in TARGETS}
    chosen = max(scores, key=scores.get)
    held = {g["grade"]: g["at_5C_mAh_g"]["mean"] for g in groups if g["roll_C"] == held_C}
    return {"held_C": held_C, "other_blocks_mAh_g": scores, "selected": chosen,
            "held_mAh_g": held, "margin_over_best_alternative_mAh_g":
                held[chosen] - max(v for k, v in held.items() if k != chosen)}


def compare(directory=HERE):
    groups = summarize(read_extract(directory / "conditions.csv"), read_extract(directory / "cells.csv"))
    pairs = [p for g in groups for p in g["pairs"].values()]
    return {"source_doi": DOI, "scope": "descriptive only, no independent batch validation",
            "source_qc": "per-cell acceptance not reported",
            "conditions": len(groups), "cells": len(pairs),
            "missing_assembly_V": [p["cell_id"] for p in pairs if p["assembly_V"] is None],
            "rank_checks": [rank_check(groups, t) for t in TEMPERATURES], "groups": groups}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Include individual measured pairs")
    args = parser.parse_args()
    try:
        report = compare()
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        print(report["source_doi"], "•", report["scope"], "•", report["source_qc"])
        print("9 conditions × 3 cells, mean ± sample SD. Missing assembly V:", *report["missing_assembly_V"])
        print("Post-calender cracks reported in all 9 conditions. Coating target 182.73 g/m².")
        print("Electrode                Disc pores %      C/5 #6 mAh/g     5C mAh/g        5C:C/5 %")
        for g in report["groups"]:
            print(f"{g['electrode_id']:23}", *(f"{g[m]['mean']:6.2f} ± {g[m]['sample_sd']:5.2f}"
                  for m in ("porosity_pct", "C_over_5_mAh_g", "at_5C_mAh_g", "rate_ratio_pct")))
        for fold in report["rank_checks"]:
            print(f"Held {fold['held_C']:3} °C, selected {fold['selected']}, 5C margin "
                  f"{fold['margin_over_best_alternative_mAh_g']:+.2f} mAh/g over best alternative")
