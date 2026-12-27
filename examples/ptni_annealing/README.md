# Published Pt and PtNi nanowire replay

Can the planner score two held-out materials without repeating a measured design? This small retrospective check covers the discrete search and output units. The authors did not run Bayesian optimization. The split, candidate encoding and objective are choices for this example.

From the repository root, with the main requirements installed, run

```bash
python scripts/bo_pipeline.py --data examples/ptni_annealing/train.csv --config examples/ptni_annealing/config.yaml --batch 2 --seed 0
```

The [four training summaries](train.csv) cover 150 and 350 °C at 24 h. The [configuration](config.yaml) treats temperatures as categories so the pool contains exactly six published combinations. It therefore does not model temperature distance. Both remaining recommendations must be 250 °C, one Pt and one PtNi. Compare each `predicted_mean` with its withheld ECSA of **7.6 m²/g Pt** for Pt or **4.8 m²/g Pt** for PtNi. With one maximized metric at scale 1, utility is numerically ECSA in the same units. This split forces those two choices. Their inclusion cannot demonstrate predictive quality or experimental improvement. Review the sparse-data flag and any GP warnings.

## Source and conditions

Peter Mardle and Shangfeng Du, [Annealing Behaviour of Pt and PtNi Nanowires for Proton Exchange Membrane Fuel Cells](https://doi.org/10.3390/ma11081473), *Materials* 11 (2018), 1473. [Open article](https://pmc.ncbi.nlm.nih.gov/articles/PMC6120042/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We manually transcribed the six ECSA values stated in §3.2 alongside **Figure 4b** (p. 8), shortened the material names and separated the two 250 °C results above. The untreated and 72 h cases are excluded. No plot digitization or inferred replicates.

Sections 2.3–2.6 describe carbon-supported Pt and Ni-impregnated Pt nanowires on Vulcan XC-72R, nominal Pt:Ni atomic ratio 3:1 for PtNi. Thermal treatment was 24 h under 4% H₂/Ar at 50 mL/min with heating and cooling at 2 °C/min. The authors used 25 µg total catalyst on a 0.196 cm² glassy carbon disk with assumed Pt contents of 60 wt% for Pt and 56.6 wt% for PtNi. ECSA comes from hydrogen desorption in the final staircase CV in N₂-saturated 0.1 M HClO₄ at 25 °C, 0.05–1.2 V vs RHE and 20 mV/s after cleaning. The paper notes possible ECSA underestimation. These are reported summary values, separate from the synthetic PtCo campaign and IrOx benchmark.
