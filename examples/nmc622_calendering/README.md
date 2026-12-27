# Which NMC622 calendering target merits a repeat at high loading?

**Repeat the medium target first** if the objective is 5C discharge capacity per gram of NMC622 at a coating target of 182.73 g/m². At 120 °C, the medium setting produced 33.21% mean porosity in the tested discs and 68.25 mAh/g at 5C. The dense setting gave 29.27% and 59.95 mAh/g. Their sixth C/5 results were much closer, 161.94 and 162.80 mAh/g respectively.

This is a separate battery manufacturing case. It reads two small [Warwick v1](https://doi.org/10.17632/wwhm2frfmy.1) extracts offline with Python 3.10+ and the standard library. It does not write planner inputs or contribute catalyst observations.

```bash
python examples/nmc622_calendering/compare.py
python examples/nmc622_calendering/compare.py --json
python -m unittest discover -s tests -p 'test_nmc622.py' -v
```

[Source, licence, sheet and cell map, optional workbook verification](SOURCE_EVIDENCE.md) · [Process conditions](conditions.csv) · [Matched cells](cells.csv)

## Follow one electrode through the process

The study used pilot-line coating and a lab calender on roughly 28 × 11 cm electrodes. The calender ran at 0.8 m/min with a 4,000 psi hydraulic set point. The H stratum fixes nominal high loading. The actual workbook targets for porous, medium and dense are 2.70, 2.95 and 3.20 g/cm³, corresponding to calculated target porosities of 39.44%, 33.83% and 28.22%. These targets differ from the achieved values.

At 120 °C the three settings each used two passes. For the medium setting the recorded gap was 410 µm with shims. Electrode `NEX_CAT_240_H_120_M` has a final disc summary of 34.80% porosity. The disc `H_120_M_5` in half-cell `DD047` measured 61 µm thick with calculated porosity 32.73%. Its 5C discharge of 1.92244 mAh divided by 0.030195648 g active material gives **63.67 mAh/g**. That is 39.30% of this same cell's sixth C/5 discharge. The JSON output keeps the electrode summary and individual disc records separate.

## Compare like settings

There are nine high-loading calendering conditions, with three different discs and half-cells per condition. The two rate measurements are paired within a cell. Protocol `NEX_CAT_half_dec_21` uses NMC622 half-cells. Values below are mean ± sample SD across the three cells. Porosity refers to the discs used in those cells.

| 120 °C setting | Gap (µm) | Disc porosity (%) | C/5 #6 (mAh/g) | 5C (mAh/g) | Mean paired 5C:C/5 (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Porous | 420 | 39.69 ± 0.04 | 161.67 ± 0.56 | 45.61 ± 22.21 | 28.18 ± 13.66 |
| Medium | 410 | 33.21 ± 0.77 | 161.94 ± 0.04 | 68.25 ± 7.65 | 42.14 ± 4.73 |
| Dense | 400 | 29.27 ± 0.39 | 162.80 ± 0.29 | 59.95 ± 6.90 | 36.82 ± 4.24 |

For a retrospective check, leave out one entire temperature and date at a time. Rank the three target settings by their average 5C condition means across the other two temperatures. Compare that selection with the other settings in the omitted block. Each check keeps nine cells out of selection. Only the target setting is ranked. Achieved porosity and the held measurements never enter selection.

| Omitted roll temperature | Choice from other blocks | Measured choice (mAh/g) | Best alternative (mAh/g) | Difference (mAh/g) |
| --- | --- | ---: | ---: | ---: |
| 85 °C | Medium | 78.85 | Dense 49.16 | +29.69 |
| 120 °C | Medium | 68.25 | Dense 59.95 | +8.30 |
| 145 °C | Medium | 67.95 | Dense 45.64 | +22.32 |

## Limits on the decision

- The study supplies one condition per temperature and target in this stratum. The three cells estimate within-condition spread. There is no independent slurry or production batch key suitable for validation. Temperature coincides with date, pass counts vary, and the folds reuse conditions. These checks describe ranking stability only.
- All 27 pairs have both rates. DD046 lacks post-assembly voltage. Excluding that cell changes the 145 °C medium mean from 67.95 to 69.28 mAh/g (two cells) and leaves the order unchanged. The authors report cracks at all nine settings. The tables provide no per-cell acceptance decision. The observations are descriptive and carry no QC release.
- The small 120 °C margin relative to cell scatter warrants repetition. Repeat medium and dense on independent coating batches at fixed loading and temperature, record actual gaps, passes, disc properties and crack inspection, and assess performance by batch. These half-cell measurements establish neither a production optimum nor durability, full-cell performance or a catalyst effect.
