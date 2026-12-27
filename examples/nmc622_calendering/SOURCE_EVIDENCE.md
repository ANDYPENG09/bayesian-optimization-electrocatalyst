# Evidence for the NMC622 high-loading comparison

## Deposit and reuse

Mona Faraji Niri, Marc Hidalgo, Geanina Apachitei, Daniela Dogaru, Mike Lain, Mark Copley and James Marco, University of Warwick, 24 July 2023. *Data of Physical and Electrochemical Characteristics of Calendered NMC622 Electrodes and Lithium-ion Cells at Pilot-Plant Scale Battery Manufacturing*. Mendeley Data, version 1, [DOI 10.17632/wwhm2frfmy.1](https://doi.org/10.17632/wwhm2frfmy.1).

The [version page](https://data.mendeley.com/datasets/wwhm2frfmy/1), [Mendeley metadata](https://data.mendeley.com/public-api/datasets/wwhm2frfmy) and [DataCite rights entry](https://api.datacite.org/dois/10.17632/wwhm2frfmy.1) identify the deposit as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Verified 2026-12-27. The numerical extracts retain that source dedication. Code is covered by the [repository MIT licence](../../LICENSE). The [Warwick catalogue](https://cellatlas.warwick.ac.uk/dataset/cathode_calendering_nmc622/) lists CC BY 4.0 separately. All values here come directly from the checksum-matched Mendeley deposit.

Faraji Niri et al., *Data in Brief* 52, 109798, [DOI 10.1016/j.dib.2023.109798](https://doi.org/10.1016/j.dib.2023.109798), [study description](https://pmc.ncbi.nlm.nih.gov/articles/PMC10708988/), §§2–3, provides design, labelling, scale and method context only. This extract uses no article tables, figures or supplementary material.

## Verify the files

The [v1 file inventory](https://data.mendeley.com/public-api/datasets/wwhm2frfmy/files?folder_id=root&version=1) lists one primary file, ID `b88e31b9-068f-40a4-bb22-3e81b5f7b198`. The [versioned download](https://data.mendeley.com/public-api/zip/wwhm2frfmy/download/1) wraps that file in a transport ZIP. Check the **inner** ZIP against Mendeley's SHA-256. The two workbook digests below were computed locally. Keep original workbooks outside the repository and avoid re-saving them.

| File | SHA-256 |
| --- | --- |
| Characteristics of Electrodes and Lithium-ion Cells at Pilot-Plant Manufacturing Scale.zip | `bf93b0196d861838a7eeee8267d66a38cfda23306db76e7af6a10e79f077e9b3` |
| Intermediate measurements during calendering.xlsx | `79d5f6c912231d5691cb9209deee8f539c683e80916fe4f44768b04260ca244d` |
| Half-cell (Cathode) Electrochemical Performance.xlsx | `8fa232e57aa0ee602073eda71ca2c1c95d1f351d6360cfccb98b5b12b6598a2c` |

Both workbooks are under `Characteristics of Electrodes and Lithium-ion Cells at Pilot-Plant Manufacturing Scale/1- Tables/`. From the repository root, point the optional offline verifier at the directory containing these two files.

```bash
python examples/nmc622_calendering/verify_source.py "/path/to/1- Tables"
```

The verifier reads only the two pinned OOXML layouts, including cached formula values. It reconstructs both CSVs in memory and compares every field. No Excel, network, package installation or spreadsheet recalculation is needed. The comparison script pins the two extracts with LF-normalized digests to catch accidental unit, value and identity changes, including swaps within a group.

## Row and column map

The full design has 18 condition IDs and three cell columns each. The question fixes high loading, so include **all** H rows and their 27 cells. All row numbers below are one-based. CSV row 1 contains headers. The DOI in both files is from the deposit.

| Source | Exact locator | Use |
| --- | --- | --- |
| Intermediate measurements, `Cathode` | Rows 12–20, A, B, C, D, E, F, G | Group number, electrode ID, coating target in g/m², roll °C, target density in g/cm³, calculated target porosity in %, calender date. Convert the Excel serial to ISO date with epoch 1899-12-30. |
| Same sheet | Same rows, V, W, AB, AJ | Reported roll gap in µm with shims, pass count, final disc porosity mean in % and observed particle cracks Y/N. Keep the recorded gap without subtracting a shim thickness. |
| Same sheet | Rows 33–41, B and AB | Verify the same electrode ID and retain the supplied disc porosity SD in percentage points. Disc count and SD convention for this summary are unassigned here. |
| Half-cell workbook, `Table` | Rows 12–20, A–E | Require equality with `Cathode` A, B, D, E, F. Group number n selects sheet `Group<n>`, also checked against each coating prefix and temperature. |

For group n, the source design row is n + 2, its SD row is n + 23, and the `conditions.csv` row is n − 8. The `cells.csv` records carry n and their original C, D or E column. The source IDs are preserved literally. For example, `Table!B16` gives `NEX_CAT_240_H_120_M`, `Group14!C16` gives `H_120_M_5` and `Group14!C1` gives `DD047`. The suffix identifies a disc within that condition. Cell serials and columns need not increase together.

In the half-cell workbook use the **same column** C, D or E throughout. Read labels from B and discharge sections from A. Group14 contains extra rows before the coating ID. Its first cell-ID row is unchanged.

| Field or independent arithmetic check | Group10–13, Group15–18 rows | Group14 rows |
| --- | --- | --- |
| Cell ID, coating ID, material, dry active fraction (%) | 1, 8, 9, 10 | 1, 16, 17, 18 |
| Area (cm²), zero-pore density (g/cm³) | 16, 17 | 24, 25 |
| Coating thickness (µm), weight (g/m²), disc porosity (%), active mass (g) | 21, 22, 24, 25 | 29, 30, 32, 33 |
| Procedure, post-assembly voltage (V) | 27, 30 | 35, 38 |
| Discharge section, sixth C/5 discharge and 5C discharge (mAh) | 45, 51, 55 | 53, 59, 63 |
| Normalization mass (g), gravimetric discharge section, corresponding C/5 and 5C (mAh/g active) | 80, 93, 99, 103 | 88, 101, 107, 111 |
| Repeated cell ID, roll temperature (°C) | 137, 146 | 145, 154 |

The row labelled Group in the lower input block is blank. The join uses the explicit Table number, sheet, coating stem, repeated cell ID and roll temperature. No batch ID, equipment run ID or link to an external material series is inferred.

## Transformations and checks

- Preserve source precision via decimal text round-trippable as Python floats. Empty voltage at `Group17!E30` stays empty for DD046. Both discharge endpoints are present for all selected columns. Formula errors at Group12 F148:G148 and F153:G153 are outside the selected endpoints.
- NMC622 active mass in g equals coating weight × 1.719464 cm² × 0.96 / 10,000. Disc porosity in % equals 100 × (1 − coating weight / thickness / 4.458) in the units above. These verify the source mass and porosity. The separate `Cathode` aggregate is never assigned to individual cells.
- Divide the two measured discharges by the same cell's active mass. Check both against the supplied mAh/g rows. Calculate 100 × 5C / sixth C/5 within each cell, then average. Do not pool capacities before division.
- Verify F and G against the mean and population SD of C–E for cell porosity and both gravimetric endpoints. The replay reports **sample** SD with denominator 2 for each three-cell group. It uses the original rates, without imputing, smoothing or inferring a QC pass.
