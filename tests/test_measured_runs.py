"""Invented schema fixtures for rejection tests only. No experimental observations."""
import csv
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from import_measured_runs import join_measured


def fixture(sample, batch, disc, run, signal):
    link = dict(sample_id=sample, batch_id=batch, electrode_id=disc, run_id=run,
                data_origin="measured", stage="ORR", method_id="test-method", qc_status="Good")
    codes = ["n2_background", "plateau", "cv_stability", "transport_0_9V",
             "plateau_sensitivity", "ehalf", "tafel"]
    metadata = {k: v for k, v in link.items() if k not in ("qc_status", "sample_id")}
    metadata["design_sample_id"] = sample

    def points(field):
        return [{"sample_id": run, "point_index": i, "potential_V_RHE": i / 10,
                 field: signal + i} for i in range(3)]

    result = dict(sample_id=run, metadata=metadata, settings={"loading_mg_cm2": 0.02},
                  qc={"status": "Good", "checks": [{"code": c, "status": "Good"} for c in codes]},
                  metrics=dict(ecsa_m2_g=50, ehalf_V=0.87, jlim_mA_cm2=-6, ma_0_9V_A_mg=0.4,
                               sa_0_9V_mA_cm2_Pt=0.8, tafel_mV_dec=64),
                  processed_cv=points("j_mA_cm2"), processed_orr=points("j_raw_mA_cm2"))
    return link, result


class MeasuredRunTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        a, first = fixture("001", "0002", "E-1", "R-10", -5)
        b, second = fixture("1", "2", "E-2", "R-11", -4)
        self.links = [a, b]
        self.design = "sample_id,batch_id,data_origin,T_C\n1,2,measured,300\n001,0002,measured,250\n"
        self.report = {"schema_version": "1.0.0", "samples": [first, second],
                       "units": {"potential": "V vs RHE", "current_density": "mA/cm2", "loading": "mgPt/cm2"}}
        self.out = self.root / "review.csv"

    def run_join(self, report=None, links=None, design=None):
        a, b, c = [self.root / name for name in ("design.csv", "links.csv", "analysis.json")]
        a.write_text(self.design if design is None else design)
        with b.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.links[0])
            writer.writeheader()
            writer.writerows(self.links if links is None else links)
        report = self.report if report is None else report
        c.write_text(report if isinstance(report, str) else json.dumps(report))
        return join_measured(a, b, c, self.out)

    def reject(self, **kwargs):
        with self.assertRaises(ValueError):
            self.run_join(**kwargs)
        self.assertFalse(self.out.exists())

    def test_identity_order_units_and_source_digest(self):
        joined = self.run_join(links=self.links[::-1])
        self.assertEqual(joined.sample_id.tolist(), ["1", "001"])
        self.assertEqual(joined.batch_id.tolist(), ["2", "0002"])
        self.assertEqual(joined.run_id.tolist(), ["R-11", "R-10"])
        self.assertEqual(joined.electrode_id.tolist(), ["E-2", "E-1"])
        self.assertEqual(joined.sa_0_9V_mA_cm2_Pt.tolist(), [0.8, 0.8])
        self.assertEqual(joined.analysis_sha256[0], sha256((self.root / "analysis.json").read_bytes()).hexdigest())
        with self.assertRaises(FileExistsError):
            self.run_join()

    def test_crosswalk_ownership_at_every_stage(self):
        self.reject(links=self.links[:1])
        for key in ("sample_id", "batch_id", "electrode_id", "run_id"):
            for bad in ("", " 1", "new", self.links[1][key]):
                with self.subTest(key=key, bad=bad):
                    self.reject(links=[dict(self.links[0], **{key: bad}), self.links[1]])
            swapped = deepcopy(self.links)
            swapped[0][key], swapped[1][key] = swapped[1][key], swapped[0][key]
            self.reject(links=swapped)
        for old, new in [("001,0002", "001,2"), ("001,0002", "001,0003"),
                         ("T_C", "T_F"), ("T_C", "qc_status"), ("250", "nan"),
                         ("measured", "synthetic"), ("T_C", "batch_id")]:
            self.reject(design=self.design.replace(old, new))

    def test_origin_qc_stage_and_method(self):
        for key, bad in [("method_id", ""), ("method_id", "other"), ("stage", "CV"),
                         ("data_origin", "synthetic"), ("qc_status", "Invalid"),
                         ("qc_status", ""), ("qc_status", "Unknown")]:
            self.reject(links=[dict(self.links[0], **{key: bad}), self.links[1]])
        for key in ("method_id", "stage", "batch_id", "electrode_id", "run_id",
                    "design_sample_id", "data_origin", "synthetic"):
            report = deepcopy(self.report)
            report["samples"][0]["metadata"][key] = True if key == "synthetic" else "other"
            self.reject(report=report)
        for bad in ("Check recommended", "Invalid", "", "unknown", None):
            for nested in (True, False):
                report = deepcopy(self.report)
                qc = report["samples"][1]["qc"]
                (qc["checks"][0] if nested else qc)["status"] = bad
                self.reject(report=report)
        self.report["samples"][1]["qc"]["checks"].pop()
        self.reject()

    def test_schema_and_physical_normalization(self):
        for key, bad in [("potential", "V vs Ag/AgCl"), ("loading", "g/cm2"),
                         ("current_density", "A/cm2")]:
            report = deepcopy(self.report)
            report["units"][key] = bad
            self.reject(report=report)
        for key, bad in [("ecsa_m2_g", 0), ("ma_0_9V_A_mg", 400), ("sa_0_9V_mA_cm2_Pt", 8),
                         ("ehalf_V", float("nan")), ("tafel_mV_dec", None),
                         ("jlim_mA_cm2", 6), ("ehalf_V", True)]:
            report = deepcopy(self.report)
            report["samples"][0]["metrics"][key] = bad
            self.reject(report=report)
        self.reject(report=dict(self.report, schema_version="2"))
        text = json.dumps(self.report)
        self.reject(report=text.replace("ecsa_m2_g", "ecsa_cm2_g"))
        self.reject(report=text.replace('"stage":', '"stage":"CV","stage":'))
        self.reject(report=text.replace("loading_mg_cm2", "loading_g_cm2"))

    def test_duplicate_or_mixed_scans(self):
        a, b = self.report["samples"]
        for samples in ([a], [a, b, b], [a, a], [dict(a, sample_id="R-12"), b]):
            self.reject(report=dict(self.report, samples=samples))
        for name in ("processed_orr", "processed_cv"):
            for change in ({"sample_id": "R-10"}, {"point_index": 1}):
                report = deepcopy(self.report)
                report["samples"][1][name][0].update(change)
                self.reject(report=report)
            copied = [dict(p, sample_id="R-11") for p in a[name]]
            self.reject(report=dict(self.report, samples=[a, dict(b, **{name: copied})]))
