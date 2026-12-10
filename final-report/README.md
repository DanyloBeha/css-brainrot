# Final report: "The Brainrot Paradox"

*Doomscrolling Correlates with Worse Wellbeing and Attention but Not with Linguistic Decline*

Deliverables:
- [`docs/4_1.pdf`](docs/4_1.pdf): the analytical report (HW #4), built from `report/main.tex`
- [`docs/exam_1.pdf`](docs/exam_1.pdf): the exam presentation built on this report

All figures in the report are the original charts from our exploratory notebooks, copied byte for byte from their
saved outputs:
- `exploratory-data-analysis/notebooks/eda.ipynb`: H1 (discourse), H3 (crises) and the questionnaire
- `exploratory-data-analysis/notebooks/eda_wellbeing.ipynb`: H2 (wellbeing) on the Social Media and Mental Health survey

No figure or result uses the synthetic Kaggle datasets. The additional statistics (confidence intervals, random-date
baselines, composition decomposition) appear in the evidence tables.

## Layout

```
final-report/
├── src/
│   ├── extract_eda_figures.py  # copies the report figures out of both notebooks -> figures/*.png
│   ├── common.py               # paths and statistics helpers
│   ├── stats_discourse.py      # H1: composition (Simpson) decomposition + 42 Newey-West trend estimates
│   ├── stats_crises.py         # H3: event study vs 400 random dates, Benjamini-Hochberg, r/nosurf series
│   ├── stats_smmh.py           # H2: SMMH correlations with bootstrap CIs, platform differences
│   ├── stats_wellbeing.py      # Doomscrolling Study 3 check, questionnaire Wilson intervals
│   ├── tables.py               # generated LaTeX tables -> report/generated/
│   ├── validation_sample.py    # blind samples for the label check -> validation/
│   └── validation_score.py     # scores the labelled samples -> report/generated/validation*.tex
├── figures/                # report figures
├── results/                # JSON with all statistics
├── report/main.tex         # report source (+ generated/ tables)
└── docs/                   # final PDFs: report and exam presentation
```

`validation/` (labelled samples) is not tracked because it contains raw Reddit comment text.

## Rebuild

Run from the repository root, with the environment from the [main README](../README.md#environment) and the data
in `exploratory-data-analysis/data/`.

```bash
cd final-report/src
python extract_eda_figures.py
python stats_discourse.py && python stats_crises.py && python stats_smmh.py && python stats_wellbeing.py
python tables.py
python validation_score.py
cd ../report
pdflatex main.tex && pdflatex main.tex
cp main.pdf ../docs/4_1.pdf
```

Inputs come from `exploratory-data-analysis/data`: Reddit aggregates (`aggregates/`, tracked), per-comment derived
files (`derived/`, `processed/`, local only) and survey CSVs (local only, see the dataset link in the main README).
