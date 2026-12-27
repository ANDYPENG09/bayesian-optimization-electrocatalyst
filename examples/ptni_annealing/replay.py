"""Replay Mardle & Du's six conditions from catalyst-search-skill, offline."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from bo_pipeline import run
from data_io import from_csv

DOI = "10.3390/ma11081473"
TARGET = "ecsa_m2_g_Pt"
DESIGN = ["source_doi", "material", "anneal_C", "hold_h"]
KEYS = ["material", "anneal_C"]
CONTEXT = ["tem_diameter_nm", "xrd_lattice_A", "orr_sa_uA_cm2_Pt"]


def split_evidence(path):
    """Check the paper, condition set and units before projecting the training CSV."""
    data = from_csv(path)
    fields = DESIGN + [TARGET, "condition_id", "evidence_type"] + CONTEXT
    if set(data.columns) != set(fields):
        raise ValueError("Expected the PtNi evidence CSV headers including units")
    if not (data.source_doi.eq(DOI) & data.evidence_type.eq("reported_experiment")
            & data.hold_h.eq(24)).all():
        raise ValueError("Expected reported 24 h conditions from " + DOI)
    expected = {(m, t) for m in ("Pt", "PtNi") for t in (150, 250, 350)}
    if len(data) != len(expected) or set(zip(data.material, data.anneal_C)) != expected:
        raise ValueError("Expected each of six material/temperature pairs exactly once")
    for row in data.itertuples():
        if row.condition_id != f"MD18-{row.material}-{int(row.anneal_C)}-24":
            raise ValueError("condition_id does not match the material and treatment")
    for field in [TARGET, *CONTEXT]:
        values = data[field]
        if field in ("tem_diameter_nm", "xrd_lattice_A"):
            values = values[values != ""]
        numbers = pd.to_numeric(values, errors="coerce")
        if not (np.isfinite(numbers) & (numbers > 0)).all():
            raise ValueError(f"Invalid {field} for this study")

    data = data.sort_values(KEYS)
    train = data.loc[data.anneal_C != 250, DESIGN + [TARGET]].reset_index(drop=True)
    reference = from_csv(HERE / "train.csv").sort_values(KEYS).reset_index(drop=True)
    if not train.equals(reference):
        raise ValueError("Four training rows disagree with the published train.csv split")
    return train, data.loc[data.anneal_C == 250].set_index("material")


def replay(path):
    train, held = split_evidence(path)
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "train.csv"
        train.to_csv(csv_path, index=False)
        result = run(csv_path, HERE / "config.yaml", batch=2, seed=0,
                     out_json=Path(tmp) / "prediction.json", emit_trace=False)

    if result["objective_definition"] != {"metrics": {TARGET: {"direction": "max", "scale": 1}}}:
        raise ValueError("Only unscaled ECSA predictions can be compared with these measurements")
    params = [item["parameters"] for item in result["recommendations"]]
    if {(p["material"], p["anneal_C"]) for p in params} != {(m, 250) for m in held.index}:
        raise ValueError("Unexpected recommendations for the fixed six-condition grid")
    comparisons = []
    for item in result["recommendations"]:
        row = held.loc[item["parameters"]["material"]]
        measured = float(row[TARGET])
        predicted = item["predicted_mean"]
        comparisons.append({
            "condition_id": row.condition_id,
            "reported_ecsa_m2_g_Pt": measured,
            "predicted_ecsa_m2_g_Pt": predicted,
            "prediction_minus_reported_m2_g_Pt": predicted - measured,
            "reported_orr_sa_uA_cm2_Pt": float(row.orr_sa_uA_cm2_Pt),
            "reported_tem_diameter_nm": float(row.tem_diameter_nm) if row.tem_diameter_nm != "" else None,
            "reported_xrd_lattice_A": float(row.xrd_lattice_A) if row.xrd_lattice_A != "" else None,
        })
    return {"source_doi": DOI, "source_license": "CC BY 4.0", "n_train": result["n_observations"],
            "gp_stability": result["gp_stability"], "model_warnings": result["model_warnings"],
            "held_out": comparisons}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_csv", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(replay(args.evidence_csv), indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
