"""Verify the two CC0 v1 extracts against local, unchanged Warwick workbooks.

Read cached OOXML values only. This deliberately handles just these two files.
"""
import argparse
import csv
from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO
from math import isclose
from pathlib import Path
from statistics import mean, pstdev
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
DOI = "10.17632/wwhm2frfmy.1"
PROCESS = "Intermediate measurements during calendering.xlsx"
PERFORMANCE = "Half-cell (Cathode) Electrochemical Performance.xlsx"
HASHES = {
    PROCESS: "79d5f6c912231d5691cb9209deee8f539c683e80916fe4f44768b04260ca244d",
    PERFORMANCE: "8fa232e57aa0ee602073eda71ca2c1c95d1f351d6360cfccb98b5b12b6598a2c",
}


def sheets(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != HASHES[path.name]:
        raise ValueError(f"Expected unmodified v1 file: {path.name}")
    with ZipFile(BytesIO(raw)) as archive:
        def xml(name):
            return ET.fromstring(archive.read(f"xl/{name}.xml"))

        strings = ["".join(t.text or "" for t in s.findall(".//{*}t"))
                   for s in xml("sharedStrings")]
        for i, sheet in enumerate(xml("workbook").find("{*}sheets"), 1):
            cells = {}
            for cell in xml(f"worksheets/sheet{i}").findall(".//{*}c"):
                value = cell.findtext("{*}v")
                if value is not None:
                    cells[cell.get("r")] = strings[int(value)] if cell.get("t") == "s" else value
            yield sheet.get("name"), cells


def check(actual, expected, where):
    if actual != expected:
        raise ValueError(f"{where}: {actual!r} differs from {expected!r}")


def close(actual, expected, where):
    if not isclose(float(actual), expected, rel_tol=1e-10, abs_tol=1e-10):
        raise ValueError(f"{where}: inconsistent derived value")


def extract(directory):
    cathode = dict(sheets(directory / PROCESS))["Cathode"]
    groups = dict(sheets(directory / PERFORMANCE))
    table = groups["Table"]
    conditions = [["source_doi", "group_no", "electrode_id", "date", "roll_C",
                   "target_coat_g_m2", "target_density_g_cm3", "target_porosity_pct",
                   "gap_um", "passes", "final_disc_porosity_pct", "final_disc_sd_pp",
                   "cracks_observed"]]
    cells = [["source_doi", "group_no", "column", "coating_id", "cell_id", "procedure",
              "assembly_V", "thickness_um", "coat_g_m2", "porosity_pct", "active_g",
              "discharge_C_over_5_6_mAh", "discharge_5C_mAh"]]
    for number in range(10, 19):
        r = number + 2
        group = f"Group{number}"
        sheet = groups[group]
        offset = 8 if number == 14 else 0
        check([table[f"{k}{r}"] for k in "ABCDE"],
              [cathode[f"{k}{r}"] for k in "ABDEF"], f"Table row {r}")
        check(table[f"A{r}"], str(number), group)
        electrode = table[f"B{r}"]
        check(cathode[f"B{r+21}"], electrode, "Cathode SD ID")
        day = date(1899, 12, 30) + timedelta(days=int(cathode[f"G{r}"]))
        conditions.append([DOI, str(number), electrode, day.isoformat(),
                           *(str(float(cathode[f"{k}{r}"])) for k in ("D", "C", "E", "F")),
                           cathode[f"V{r}"], cathode[f"W{r}"], str(float(cathode[f"AB{r}"])),
                           str(float(cathode[f"AB{r+21}"])), cathode[f"AJ{r}"]])

        def at(col, row):
            return sheet[f"{col}{row + offset}"]

        for row, label in [(8, "Cathode coating ID"), (24, "Porosity (%)"),
                           (25, "Active material mass (g)"), (51, "At C/5- 6"), (55, "At 5C")]:
            check(at("B", row), label, group)
        check(at("A", 45), "Capacity Discharge (mAh)", group)
        check(at("A", 93), "Gravimetric Discharge Capacity (mAh/g)", group)
        for col in "CDE":
            cell = sheet[col + "1"]  # unchanged even on Group14
            check(at(col, 137), cell, group)
            check(at(col, 146), table[f"C{r}"], cell)
            check(at(col, 9), "NMC622 (BASF)", cell)
            check(at(col, 10), "96", cell)
            for row, reference in [(16, 1.719464), (17, 4.458), (80, float(at(col, 25)))]:
                close(at(col, row), reference, cell)
            for row in (51, 55):
                close(at(col, row + 48), float(at(col, row)) / float(at(col, 25)), cell)
            voltage = sheet.get(f"{col}{30+offset}")
            cells.append([DOI, str(number), col, at(col, 8), cell, at(col, 27),
                          "" if voltage is None else str(float(voltage)),
                          *(str(float(at(col, j))) for j in (21, 22, 24, 25, 51, 55))])
        for row in (24, 99, 103):
            values = [float(at(c, row)) for c in "CDE"]
            close(at("F", row), mean(values), group)
            close(at("G", row), pstdev(values), group)
    return {"conditions.csv": conditions, "cells.csv": cells}


def verify(directory):
    for name, rows in extract(directory).items():
        with (HERE / name).open(encoding="utf-8", newline="") as stream:
            bundled = list(csv.reader(stream, strict=True))
        check(len(bundled), len(rows), name)
        for i, (actual, expected) in enumerate(zip(bundled, rows), 1):
            check(actual, expected, f"{name} line {i}")
        print(f"{name} matches v1 ({len(rows)-1} rows)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path, help="Local 1- Tables directory")
    try:
        verify(parser.parse_args().tables)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
