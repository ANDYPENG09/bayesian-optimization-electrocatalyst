"""Join one independently identified ORR run per batch to its synthesis design."""
import argparse
from hashlib import sha256
from io import StringIO
import json
from math import isclose, isfinite
from pathlib import Path

import pandas as pd

if __package__:
    from .data_io import from_csv
else:
    from data_io import from_csv

DESIGN = {"sample_id", "batch_id", "data_origin"}
LINK = DESIGN | {"electrode_id", "run_id", "method_id", "stage", "qc_status"}
UNITS = {"potential": "V vs RHE", "current_density": "mA/cm2", "loading": "mgPt/cm2"}
METRICS = ("ecsa_m2_g", "ehalf_V", "jlim_mA_cm2", "ma_0_9V_A_mg",
           "sa_0_9V_mA_cm2_Pt", "tafel_mV_dec")
CHECKS = {"n2_background", "plateau", "cv_stability", "transport_0_9V",
          "plateau_sensitivity", "ehalf", "tafel"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def identifier(value):
    return isinstance(value, str) and bool(value) and value == value.strip() and value.isprintable()


def table(path, fields, keys, optional=()):
    text = Path(path).read_text(encoding="utf-8-sig")
    require("\0" not in text, "NUL in CSV")
    frame = from_csv(StringIO(text), text_columns=fields)
    require(not frame.empty and fields <= set(frame) <= fields.union(optional),
            f"Unexpected columns or empty table in {path}")
    for key in keys:
        require(frame[key].map(identifier).all() and frame[key].is_unique,
                f"Missing, padded or duplicate {key}")
    require(frame.data_origin.eq("measured").all(), "Only measured data_origin is accepted")
    for field in set(frame) - fields:
        require(frame[field].map(finite).all(), f"Invalid design variable {field}")
    return frame


def finite(value):
    try:
        return type(value) in (int, float) and isfinite(value)
    except OverflowError:
        return False


def trace(sample, name, current):
    """Ignore labels when detecting the same underlying scan under another ID."""
    points = sample.get(name)
    require(isinstance(points, list) and len(points) >= 2, f"Missing {name}")
    values = []
    for index, point in enumerate(points):
        require(isinstance(point, dict) and point.get("sample_id") == sample["sample_id"]
                and type(point.get("point_index")) is int and point["point_index"] == index,
                f"Mixed run or duplicate point in {name}")
        pair = point.get("potential_V_RHE"), point.get(current)
        require(all(map(finite, pair)), f"Invalid point in {name}")
        values.append(pair)
    return tuple(values)


def validate_run(sample, link):
    run = link["run_id"]
    require(set(sample) <= {"sample_id", "metrics", "metadata", "settings", "qc", "plateau",
                            "cv", "tafel", "processed_orr", "processed_cv"},
            f"Unexpected analyzer fields for {run}")
    meta = {k: link[k] for k in ("batch_id", "electrode_id", "run_id", "method_id", "stage", "data_origin")}
    meta["design_sample_id"] = link["sample_id"]
    require(sample.get("metadata") == meta, f"Origin, method or lineage mismatch for {run}")
    qc = sample.get("qc")
    require(isinstance(qc, dict) and qc.get("status") == "Good", f"Unaccepted QC for {run}")
    checks = qc.get("checks")
    require(isinstance(checks, list) and len(checks) == len(CHECKS)
            and all(isinstance(c, dict) and c.get("status") == "Good"
                    and isinstance(c.get("code"), str) for c in checks)
            and {c["code"] for c in checks} == CHECKS, f"Missing or failed QC checks for {run}")
    metrics = sample.get("metrics")
    require(isinstance(metrics, dict) and set(metrics) == set(METRICS),
            f"Wrong metric names or units for {run}")
    for key, value in metrics.items():
        require(finite(value) and (value < 0 if key == "jlim_mA_cm2" else value > 0),
                f"Invalid {key} for {run}")
    settings = sample.get("settings")
    loading = settings.get("loading_mg_cm2") if isinstance(settings, dict) else None
    require(finite(loading) and loading > 0, f"Missing Pt loading for {run}")
    # (A/mgPt) / (m²/gPt) × 100 = mA/cm²Pt.
    expected_sa = 100 * metrics["ma_0_9V_A_mg"] / metrics["ecsa_m2_g"]
    require(isclose(metrics["sa_0_9V_mA_cm2_Pt"], expected_sa, rel_tol=1e-8),
            f"Inconsistent Pt normalization for {run}")
    return {"loading_mgPt_cm2": loading, **{k: metrics[k] for k in METRICS}}


def join_measured(design_path, crosswalk_path, analysis_path, output_path):
    design = table(design_path, DESIGN, ("sample_id", "batch_id"), ("T_C", "t_h", "pH"))
    links = table(crosswalk_path, LINK, ("sample_id", "batch_id", "electrode_id", "run_id"))
    require(links.stage.eq("ORR").all() and links.qc_status.eq("Good").all(),
            "Expected ORR stage and Good crosswalk QC")
    require(links.method_id.map(identifier).all() and links.method_id.nunique() == 1,
            "Missing or mixed method_id")
    require(set(design.sample_id) == set(links.sample_id), "Design and crosswalk IDs differ")
    by_sample = links.set_index("sample_id", drop=False).to_dict("index")

    raw = Path(analysis_path).read_bytes()
    report = json.loads(raw, object_pairs_hook=unique_object)
    require(isinstance(report, dict) and set(report) == {"schema_version", "units", "samples"}
            and report["schema_version"] == "1.0.0" and report["units"] == UNITS,
            "Expected analyzer 1.0.0 with V vs RHE, mA/cm2 and mgPt/cm2")
    require(isinstance(report["samples"], list), "Expected analyzer samples")
    by_run = {}
    for sample in report["samples"]:
        require(isinstance(sample, dict) and identifier(sample.get("sample_id"))
                and sample["sample_id"] not in by_run, "Missing or duplicate analyzer run")
        by_run[sample["sample_id"]] = sample
    require(set(by_run) == set(links.run_id), "Analyzer and crosswalk run IDs differ")

    digest = sha256(raw).hexdigest()
    seen = {"processed_orr": set(), "processed_cv": set()}
    rows = []
    for recipe in design.to_dict("records"):
        link = by_sample[recipe["sample_id"]]
        require(link["batch_id"] == recipe["batch_id"], "Design and crosswalk batch_id differ")
        sample = by_run[link["run_id"]]
        measurements = validate_run(sample, link)
        for name, current in (("processed_orr", "j_raw_mA_cm2"), ("processed_cv", "j_mA_cm2")):
            scan = trace(sample, name, current)
            require(scan not in seen[name], f"Duplicate {name} scan across runs")
            seen[name].add(scan)
        rows.append({**recipe, **link, **measurements, "analysis_sha256": digest})
    result = pd.DataFrame(rows)
    result.to_csv(output_path, index=False, mode="x")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("design", "crosswalk", "analysis", "out"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    try:
        joined = join_measured(args.design, args.crosswalk, args.analysis, args.out)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"Joined {len(joined)} distinct batches with reviewed ORR runs")
