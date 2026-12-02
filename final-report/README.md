# Final report: "The Brainrot Paradox"

*Doomscrolling Correlates with Worse Wellbeing and Attention but Not with Linguistic Decline*

Deliverable: `4_1.pdf` (built from `report/main.tex`).

All figures in the report are the original charts from our exploratory notebooks, copied byte for byte from their
saved outputs:
- `exploratory-data-analysis/eda.ipynb`: H1 (discourse), H3 (crises) and the questionnaire
- `exploratory-data-analysis/eda_h3.ipynb` on branch `eda/h3`: H2 (wellbeing) on the Social Media and Mental Health survey

No figure or result uses the synthetic Kaggle datasets. The additional statistics (confidence intervals, random-date
baselines, composition decomposition) appear in the evidence tables.

## Layout

```
final-report/
├── analysis/
│   ├── extract_eda_figures.py  # copies the report figures out of both notebooks -> figures/eda/*.png
│   ├── common.py               # paths and statistics helpers
│   ├── stats_discourse.py      # H1: composition (Simpson) decomposition + 42 Newey-West trend estimates
│   ├── stats_crises.py         # H3: event study vs 400 random dates, Benjamini-Hochberg, r/nosurf series
│   ├── stats_smmh.py           # H2: SMMH correlations with bootstrap CIs, platform differences
│   ├── stats_wellbeing.py      # Doomscrolling Study 3 check, questionnaire Wilson intervals
│   ├── tables.py               # generated LaTeX tables -> report/generated/
│   ├── validation_sample.py    # blind samples for the label check -> validation/
│   └── validation_score.py     # scores the labelled samples -> report/generated/validation*.tex
├── figures/eda/            # report figures
├── results/                # JSON with all statistics
├── report/main.tex         # report source
└── docs/                   # assignment description
```

`validation/` (labelled samples) is not tracked because it contains raw Reddit comment text.

## Rebuild

```bash
git fetch origin                     # extract_eda_figures.py reads eda_h3.ipynb from origin/eda/h3
cd final-report/analysis
python extract_eda_figures.py
python stats_discourse.py && python stats_crises.py && python stats_smmh.py && python stats_wellbeing.py
python tables.py
python validation_score.py
cd ../report
pdflatex main.tex && pdflatex main.tex
cp main.pdf ../4_1.pdf
```

Inputs come from `exploratory-data-analysis/data` (Reddit aggregates and processed files, survey CSVs).
Python packages: numpy, pandas, scipy, pyarrow, duckdb, vaderSentiment.
