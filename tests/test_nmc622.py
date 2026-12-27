"""Regression anchors from Warwick v1, see examples/nmc622_calendering/SOURCE_EVIDENCE.md."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.nmc622_calendering import compare as case
from examples.nmc622_calendering import verify_source


class WarwickTests(unittest.TestCase):
    def setUp(self):
        self.design = case.read_extract(case.HERE / "conditions.csv")
        self.cells = case.read_extract(case.HERE / "cells.csv")

    def test_group14_shifted_rows_and_pairing(self):
        report = case.compare()
        self.assertEqual((report["conditions"], report["cells"]), (9, 27))
        self.assertEqual(report["missing_assembly_V"], ["DD046"])
        g = report["groups"][4]
        self.assertEqual(g["electrode_id"], "NEX_CAT_240_H_120_M")
        disc = g["pairs"]["C"]
        self.assertEqual((disc["cell_id"], disc["coating_id"]), ("DD047", "H_120_M_5"))
        # C111, C107 and C32, distinct from Cathode!AB16
        self.assertAlmostEqual(disc["at_5C_mAh_g"], 63.66620216264)
        self.assertAlmostEqual(disc["C_over_5_mAh_g"], 161.98280593283)
        self.assertAlmostEqual(disc["porosity_pct"], 32.7317492655)
        self.assertAlmostEqual(g["final_disc_porosity_pct"], 34.79860719)
        self.assertAlmostEqual(g["at_5C_mAh_g"]["mean"], 68.24671779073)
        self.assertAlmostEqual(g["at_5C_mAh_g"]["sample_sd"], 6.249827739518 * (3/2)**0.5)
        self.assertAlmostEqual(g["rate_ratio_pct"]["mean"], 42.14307888718)
        self.assertAlmostEqual(report["groups"][7]["at_5C_with_voltage_record_mAh_g"], 69.27652068)

    def test_block_exclusion_and_decision(self):
        report = case.compare()
        for fold, delta in zip(report["rank_checks"], (29.69258207, 8.29683501, 22.31543346)):
            self.assertEqual(fold["selected"], "M")
            self.assertAlmostEqual(fold["margin_over_best_alternative_mAh_g"], delta)
            groups = deepcopy(report["groups"])
            for g in groups:
                if g["roll_C"] == fold["held_C"] and g["grade"] == "D":
                    g["at_5C_mAh_g"]["mean"] *= 5  # perturb only for leakage test
            changed = case.rank_check(groups, fold["held_C"])
            self.assertEqual(fold["other_blocks_mAh_g"], changed["other_blocks_mAh_g"])
            self.assertLess(changed["margin_over_best_alternative_mAh_g"], 0)

    def test_no_positional_join_and_exact_scope(self):
        self.assertEqual(case.summarize(self.design, self.cells[::-1])[0]["pairs"]["C"]["cell_id"],
                         "DD059")
        for designs, cells in [(self.design[:-1], self.cells), (self.design + self.design[:1], self.cells),
                               (self.design, self.cells[:-1]), (self.design, self.cells * 2)]:
            with self.assertRaises(ValueError):
                case.summarize(designs, cells)
        for field, value in [("source_doi", "other"), ("procedure", ""), ("group_no", "9"),
                             ("cell_id", self.cells[1]["cell_id"]), ("column", "D"),
                             ("coating_id", self.cells[1]["coating_id"]),
                             ("coating_id", self.cells[3]["coating_id"])]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                case.summarize(self.design, [dict(self.cells[0], **{field: value}), *self.cells[1:]])

    def test_mass_basis_and_nonfinite_measurements(self):
        for field, factor in [("active_g", 1000), ("thickness_um", 0.001),
                              ("coat_g_m2", 0.1), ("porosity_pct", 0.01),
                              ("discharge_5C_mAh", float("nan")), ("discharge_C_over_5_6_mAh", 0)]:
            row = self.cells[0].copy()
            row[field] = float(row[field]) * factor
            with self.subTest(field=field), self.assertRaises(ValueError):
                case.paired_rates(row)

    def test_extract_pins_units_and_within_group_ownership(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in case.EXTRACTS:
                text = (case.HERE / name).read_text()
                (root / name).write_bytes(text.replace("\n", "\r\n").encode())
            case.compare(root)
            text = (root / "cells.csv").read_text()
            swapped = text.replace("DD059", "swap").replace("DD027", "DD059").replace("swap", "DD027")
            for changed in (swapped, text.replace("5C_mAh", "5C_Ah")):
                (root / "cells.csv").write_text(changed)
                with self.assertRaisesRegex(ValueError, "verified"):
                    case.compare(root)
            (root / verify_source.PROCESS).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "unmodified"):
                verify_source.verify(root)
