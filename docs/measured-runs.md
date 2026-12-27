# Check ORR run ownership before joining measurements

Use [import_measured_runs.py](../scripts/import_measured_runs.py) for a reviewed campaign with one preselected ORR run per independent synthesis batch. The synthesis sample key and the analyzer run key have different roles. The crosswalk ties them to the same batch and electrode. Keep all repeat runs in the source record. Choose the primary run by a documented rule before inspecting performance.

The [analyzer](https://github.com/ANDYPENG09/PEMFC-Electrocatalyst-Activity-Analyzer/blob/9e60cb9530b6840b4fbfeb02bdebb8aa45bedbf7/electrochem_analysis.py) preserves per-sample metadata in `analyze_batch` and `export_analysis`. Record the identifiers at acquisition. A bare results CSV lacks the native curves, units and origin needed here. A browser demo, an unlabelled capture and a literature summary cannot establish this lineage.

## Inputs

| File | Contract |
| --- | --- |
| `design.csv` | Required columns `sample_id,batch_id,data_origin`. Optional finite recipe variables `T_C` (°C), `t_h` (h), `pH`. Both IDs must be unique. |
| `crosswalk.csv` | Exactly `sample_id,batch_id,electrode_id,run_id,method_id,stage,data_origin,qc_status`. Each of the four physical or record keys must be unique. One common method ID, stage `ORR`, reviewed QC `Good`. |
| `analysis.json` | Analyzer schema 1.0.0. Each native sample's `sample_id` is the crosswalk **run_id**. Every processed CV and ORR point carries this run ID and a consecutive zero-based index. |

Set `data_origin` to `measured` only for actual experiments with documented provenance. IDs are literal strings. Padded IDs, missing IDs, repeated keys, unmatched sets and batch swaps fail. Keep the method record with the experiment, including reference conversion, background, iR correction, loading basis, scan protocol and QC thresholds. The script checks the declared method ID. It cannot authenticate the records or verify how the instrument was operated.

Supply exactly the following keys in each analyzer input's `metadata` object. This Python fragment maps independently recorded acquisition fields on a **single** run. Preserve the original acquisition record and separately reviewed crosswalk.

```python
sample["sample_id"] = acquisition["run_id"]
sample["metadata"] = {field: acquisition[field] for field in (
    "design_sample_id", "batch_id", "electrode_id", "run_id",
    "method_id", "stage", "data_origin",
)}
```

The acquisition's `design_sample_id` must match the design's `sample_id`. Each other metadata value must match the corresponding crosswalk field. Do not reconstruct missing metadata from row order, relabel simulations, or delete conflicting origin fields. If the existing schema has other metadata, review the mapping before using this narrow importer.

## Run from the planner root

```bash
python scripts/import_measured_runs.py --design design.csv --crosswalk crosswalk.csv --analysis analysis.json --out reviewed.csv
python -m unittest discover -s tests -p 'test_measured_runs.py' -v
```

The output path must be new. The importer checks the entire set before writing. It retains the design order, identifiers, method, origin, QC, Pt loading and SHA-256 of the analyzer JSON. It accepts only `Good` overall and on every required analyzer check. Exact repeats of either CV or raw ORR potential–current sequences under new run IDs fail. This check does not detect edited curves.

The required units are V vs RHE, mA/cm² and mgPt/cm². The six native metric names fix the activity and Tafel units. For unrounded exports, specific activity in mA/cm²Pt must equal 100 × mass activity in A/mgPt divided by ECSA in m²/gPt within relative tolerance 10⁻⁸. A failed or unknown QC state, changed normalization, mismatched stage or extra metric stops the join. No conversion or training occurs. The [tests](../tests/test_measured_runs.py) use mock schema records only. This interface has no associated public measured catalyst campaign.
