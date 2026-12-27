# Porous Carbon Engineering — AI4M/S

**Physics-aware porosimetry, scientific data quality and CO₂ activation optimization**

A materials-informatics project for porous carbon research. The goal is to connect reproducible gas adsorption analysis with synthesis and activation conditions, then explore process–structure relationships and uncertainty-aware experimental planning.

**Status: initial BET prototype snapshot.** The maintained [Porous Carbon Engineering repository](https://github.com/ANDYPENG09/ai4ms-porous-carbon-engineering) contains standalone BET and PSD prototypes and [runnable synthetic CSV examples](https://github.com/ANDYPENG09/ai4ms-porous-carbon-engineering#run-the-synthetic-example). PSD feature extraction from standardized exports is available there; raw instrument-file import, verified experimental linkage, process modeling and automatic BO integration are not demonstrated. The experimental dataset is not included.

## Research workflow

```mermaid
flowchart LR
    A[Instrument exports] --> B[Measurement identity and provenance]
    B --> C[BET fitting and physical QC]
    B --> D[PSD feature extraction - companion prototype]
    C --> E[Sample-level features]
    D --> E
    F[CO2 activation conditions - pending data] --> G[Process-structure dataset]
    E --> G
    G --> H[Surrogate model - planned]
    H --> I[Multi-objective planning - planned]
```

## Implemented in this prototype

- Standardized adsorption/desorption CSV ingestion, separated by measurement ID.
- Ordinary least-squares BET fit using actual adsorption points in P/P₀ = 0.05–0.30; no interpolation.
- Slope, intercept, monolayer uptake, area, C constant and R².
- Screening for nonphysical parameters, C and R² thresholds, monotonic V(1−P/P₀), and calculated monolayer pressure within the selected interval. These checks are preliminary, not a complete automated Rouquerol selection algorithm.
- Exact measured P/P₀ = 0.95 liquid volume and 4V/S equivalent diameter; missing exact points stay null.
- Synthetic analytic and failure-mode unit tests included in the repository CI workflow.

## Run

Python 3.10+; no external dependencies.

```bash
cd research_tools/bet
python bet_analysis.py path/to/isotherm.csv
python -m unittest -v test_bet_analysis.py
```

Input columns: `measurement_id,branch,p_rel,v_cm3_g_stp`. Branch values: `adsorption` or `desorption`. Relative pressure is dimensionless; uptake is cm³(STP)/g. Use normalized, verified exports only. Constants are specific to the declared nitrogen/STP convention. A fit with a nonphysical intercept or C is invalid even if the numerical area is reported for diagnosis.

## Data model and future development

| Entity | Key fields |
|---|---|
| Material | sample_id, batch_id, precursor, carbonization history |
| Activation run | run_id, parent_sample_id, temperature, duration, CO₂ flow and concentration, ramp, initial/final mass, burn-off |
| Measurement | measurement_id, sample_id, instrument, degas conditions, mass, source_file, file hash, method, units |
| Isotherm | measurement_id, branch, step, actual p_rel, uptake |
| PSD | measurement_id, model, branch, pore geometry, width or diameter, cumulative/incremental volume and area, distribution basis |
| QC | measurement_id, rule, status, reason, source |
| Features | sample_id, measurement_id, fit method, BET area, C, R², pore volume, 4V/S equivalent diameter, model-specific pore fractions |

Do not conflate DFT pore width with BJH pore diameter; preserve kernel and distribution basis. NLDFT/QSDFT adsorption kernels are distinct from electronic-structure DFT. Do not reconstruct PSD from BET area alone. Do not treat repeated measurements as independent materials. A fitted scaling factor is not proof of a mass-entry error.

## Roadmap

- [x] Standardized BET computation and initial physical screening
- [x] Synthetic test cases authored
- [x] Execute automated tests and integrate CI
- [ ] Instrument-specific import, source identity and cross-file reconciliation
- [x] [Standalone PSD feature extraction and integration checks](https://github.com/ANDYPENG09/ai4ms-porous-carbon-engineering/blob/main/psd_analysis.py) for standardized exports; not integrated into this snapshot
- [ ] Matched-step anomaly detection and residual analysis
- [ ] CO₂ activation experimental dataset and burn-off descriptors
- [ ] Process–structure modeling with group-aware validation
- [ ] Multi-objective optimization under yield and pore-structure constraints

## Data policy

No proprietary raw files, actual sample identifiers, confidential process parameters or experimental results are distributed with this prototype. Only synthetic or expressly authorized public data may be committed. Real experimental datasets remain external. This is research software, not an instrument-certified analysis package.
