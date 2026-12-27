"""Offline interface tests. Source and CC BY 4.0 attribution in examples/ptni_annealing."""
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ptni_annealing"
sys.path.insert(0, str(EXAMPLE))
from replay import DOI, TARGET, replay, split_evidence


class EvidenceReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "evidence.csv"
        # Minimal fixture in reverse order. No optional TEM or XRD values needed.
        # Mardle & Du (2018), §3.2, Fig. 4b–c, doi:10.3390/ma11081473.
        self.frame = pd.DataFrame([
            dict(source_doi=DOI, condition_id=f"MD18-{m}-{t}-24",
                 evidence_type="reported_experiment", material=m, anneal_C=t,
                 hold_h=24, tem_diameter_nm="", xrd_lattice_A="",
                 ecsa_m2_g_Pt=area, orr_sa_uA_cm2_Pt=sa)
            for m, t, area, sa in [
                ("PtNi", 350, 4.2, 1606), ("PtNi", 250, 4.8, 855),
                ("PtNi", 150, 11.1, 1123), ("Pt", 350, 6.1, 968),
                ("Pt", 250, 7.6, 561), ("Pt", 150, 8.1, 808)]
        ])

    def test_replay_by_condition_without_post_treatment_features(self):
        self.frame.to_csv(self.path, index=False)
        train, _ = split_evidence(self.path)
        pd.testing.assert_frame_equal(train, pd.read_csv(EXAMPLE / "train.csv"))
        result = replay(self.path)
        self.assertEqual(result["n_train"], 4)
        self.assertEqual(result["gp_stability"], "review")
        for row in result["held_out"]:
            self.assertIsNone(row["reported_tem_diameter_nm"])
            self.assertIsNone(row["reported_xrd_lattice_A"])
        observed = {r["condition_id"]: (r["reported_ecsa_m2_g_Pt"], r["reported_orr_sa_uA_cm2_Pt"])
                    for r in result["held_out"]}
        self.assertEqual(observed, {"MD18-Pt-250-24": (7.6, 561), "MD18-PtNi-250-24": (4.8, 855)})

    def test_reject_mixed_sources_wrong_ids_units_and_invalid_values(self):
        for column, value in [("source_doi", "unrelated"), ("condition_id", "MD18-Pt-250-24"),
                              ("evidence_type", "synthetic"), ("hold_h", 72), ("anneal_C", 150),
                              ("tem_diameter_nm", "inf"), ("xrd_lattice_A", "-1"),
                              (TARGET, float("nan")), ("orr_sa_uA_cm2_Pt", 0)]:
            frame = self.frame.copy()
            frame.loc[1, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                frame.to_csv(self.path, index=False)
                split_evidence(self.path)
        changed = self.frame.copy()
        changed.loc[0, TARGET] *= 10
        for frame in [changed, self.frame.iloc[1:], self.frame.rename(columns={
                "orr_sa_uA_cm2_Pt": "orr_sa_mA_cm2_Pt"})]:
            frame.to_csv(self.path, index=False)
            with self.assertRaises(ValueError):
                split_evidence(self.path)
