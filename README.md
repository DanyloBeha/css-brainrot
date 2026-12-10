# The Brainrot Paradox

*Doomscrolling correlates with worse wellbeing and attention, but not with linguistic decline.*

Computational Social Science (CSS), National University of Kyiv-Mohyla Academy, 2026.
Instructor: Andrew Kurochkin. Team FightClub.

| Member | Email |
| --- | --- |
| Danylo Beha | d.beha@ukma.edu.ua |
| Ivan Krutkevych | i.krutkevych@ukma.edu.ua |
| Daria Zasko | d.zasko@ukma.edu.ua |

**Final materials:** [presentation](final-report/docs/exam_1.pdf) · [analytical report](final-report/docs/4_1.pdf) · [datasets (Google Drive)](https://drive.google.com/drive/u/0/folders/1o38s8R9B0Hpvp8NfvcEPVcnokKiKVe0d)

## Research summary

We asked whether "brainrot" is real: does heavy, purposeless scrolling of short-form media change how people write,
how they feel, and how they react to crises? We combined 14 years of Reddit text with three surveys.

| Hypothesis | Verdict | Key evidence |
| --- | --- | --- |
| **H1.** Discourse is getting shorter and simpler, faster on short-form platforms | Not supported | The average Reddit comment fell from 33.8 to 14.0 words, but 61% of the fall comes from the growing share of short-form subreddits (Simpson's paradox). Inside each subreddit only 3 of 42 trends point down (95% Newey-West intervals). |
| **H2.** Wellbeing is getting worse among doomscrollers | Supported | Purposeless scrolling vs. depressed mood: ρ = 0.30 [0.21, 0.38] (SMMH survey, n = 481). Doomscrolling vs. anxiety: ρ = 0.33 [0.25, 0.41] (Doomscrolling Study 3, n = 501). TikTok (+0.58) and Instagram (+0.55) users report the most depressed mood; Reddit, YouTube and Twitter are not significant. |
| **H3.** Crises intensify doomscrolling and negativity | Weakly supported | Crisis words spike after COVID-19, the invasion of Ukraine, the Gaza war and the Kirk assassination, but tone barely moves and talk about doomscrolling in r/nosurf rises every year regardless of events (event study against 400 random dates). |

The paradox: people who scroll the most feel their focus and wellbeing decline, yet the language they write does not
get simpler.

<p align="center">
  <img src="final-report/figures/words_per_comment.png" width="32%" alt="Mean words per comment, all comments vs each subreddit">
  <img src="final-report/figures/h2_purposeless_mood.png" width="32%" alt="Purposeless use vs mood and self-perception">
  <img src="final-report/figures/h2_platforms_emotional_toll.png" width="32%" alt="Emotional toll across platforms">
</p>

## Data

All data is in the [Google Drive folder](https://drive.google.com/drive/u/0/folders/1o38s8R9B0Hpvp8NfvcEPVcnokKiKVe0d).
Raw and row-level data are not in git (size, and Reddit comment text); only small aggregate tables are tracked.

| Dataset | Records | Source | Used for |
| --- | --- | --- | --- |
| Reddit: r/memes, r/teenagers (short-form), r/books, r/explainlikeimfive (long-form), r/todayilearned (baseline), r/nosurf (qualitative) | 8.3M comments, 1.9M posts, 2012-2026 | [Arctic Shift API](https://arctic-shift.photon-reddit.com): random sample of 10,000 comments and 2,000 posts per subreddit per month; cleaned of bots, moderator messages and spam (9.2M → 8.3M comments) | H1, H3 |
| Social Media and Mental Health | 481 respondents | [Kaggle](https://www.kaggle.com/datasets/souvikahmed071/social-media-and-mental-health) | H2 |
| Doomscrolling Study 3 (Sharma, Lee & Johnson, 2022) | 502 respondents | [OSF](https://osf.io/u9f6h/) | H2 |
| Our questionnaire | 182 respondents | own survey | H2, H3 |

The notebook also explores four Kaggle sets that turned out to be synthetic, so no final finding relies on them:
[Sleep & Doomscrolling Habits](https://www.kaggle.com/datasets/harpartapsingh13/sleep-and-doomscrolling-habits-dataset),
[Student Social Media & Mental Health](https://www.kaggle.com/datasets/shivasingh4945/student-social-media-and-mental-health-impact),
[Social Media Addiction](https://www.kaggle.com/datasets/engieid/social-media-addiction-dataset),
[Reels/Shorts Consumption vs Attention Span](https://www.kaggle.com/datasets/jayjoshi37/reelsshorts-consumption-vs-attention-span).

Place the downloaded data like this:

```
exploratory-data-analysis/data/
├── reddit_arctic/        # raw Reddit dump from arctic_download.py (comments/, submissions/, _monthly_totals.csv)
├── processed/            # built by src/run_pipeline.py
├── derived/              # built by notebooks/eda.ipynb (H1 monthly text metrics)
├── aggregates/           # tracked in git, rebuilt by src/run_pipeline.py
└── *.csv                 # survey datasets (smmh_clean.csv, Doomscrolling_Study3_Dataset.csv, ...)
```

## Environment

Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -c "import nltk; nltk.download('vader_lexicon')"
```

The final report additionally needs a LaTeX distribution with `pdflatex`.

## How to run

1. **Collect the Reddit data** (HW #2), or download it from Google Drive instead:
   ```bash
   cd dataset-collection/src
   python arctic_download.py --out ../../exploratory-data-analysis/data/reddit_arctic --totals --comments --posts
   ```
   Run `python arctic_download.py --help` for all options (batches, full months, status).
2. **Clean the survey datasets** (HW #2), or take the cleaned CSVs from Google Drive instead:
   ```bash
   cd dataset-collection
   python src/clean_dataset.py         # data/raw/*.csv (Doomscrolling Study 2/3, Social Media Addiction, Reels) -> data/clean/
   ```
   Then run `dataset-collection/notebooks/clean_kaggle_part2.ipynb` with `smmh.csv`, `sleep_doomscrolling_habits.csv`
   and `Student Social Media And Mental Health Impact.csv` next to it; it writes `smmh_clean.csv`,
   `sleep_doomscrolling_habits_clean.csv` and `student_sm_clean.csv`. Copy all cleaned CSVs into
   `exploratory-data-analysis/data/`.
3. **Rebuild the cleaned Reddit data and aggregate tables** (about 10 min):
   ```bash
   cd exploratory-data-analysis
   python -m src.run_pipeline              # or single steps: python -m src.run_pipeline events csv
   ```
4. **Run the notebooks** in `exploratory-data-analysis/notebooks/`: `eda.ipynb` (H1, H2, H3, questionnaire) and
   `eda_wellbeing.ipynb` (H2 on the SMMH survey). Their paths are relative to `exploratory-data-analysis/`; the
   first code cell switches there when opened from `notebooks/`.
5. **Rebuild the final report**: see [final-report/README.md](final-report/README.md).
6. Optional: **export a notebook to PDF** without code cells:
   ```bash
   jupyter nbconvert --to pdf exploratory-data-analysis/notebooks/eda.ipynb --no-input --no-prompt --template-file exploratory-data-analysis/templates/clean.tex.j2
   ```

## Repository structure

```
css-brainrot/
├── dataset-collection/                # HW #2: collecting the data
│   ├── src/
│   │   ├── arctic_download.py         # samples Reddit comments and posts from the Arctic Shift API -> Parquet
│   │   ├── extract_subreddits.py      # extracts subreddits from full Pushshift dumps (plan A, before the drive crashed)
│   │   └── clean_dataset.py           # cleans the OSF / Kaggle survey CSVs (data/raw -> data/clean)
│   ├── notebooks/
│   │   ├── exploration_reddit.ipynb   # first look at the Reddit sample
│   │   ├── exploration_kaggle.ipynb   # first look at the survey datasets
│   │   └── clean_kaggle_part2.ipynb   # cleans the SMMH, sleep and student survey CSVs
│   ├── data/                          # local only: raw/ and clean/ survey CSVs
│   └── docs/H2_FightClub.pdf          # HW #2 report
│
├── exploratory-data-analysis/         # HW #3: exploratory analysis
│   ├── notebooks/
│   │   ├── eda.ipynb                  # main notebook: H1 discourse, H2 wellbeing, H3 crises, questionnaire
│   │   └── eda_wellbeing.ipynb        # H2 on the Social Media and Mental Health survey
│   ├── src/                           # Reddit pipeline: run_pipeline.py runs the steps in order: cleaning
│   │                                  # (io_reddit, validate), aggregates, text mining (textmining, lexicons),
│   │                                  # event study (events, sessions)
│   ├── data/aggregates/               # small tables the notebooks and report read (the rest of data/ stays local)
│   ├── fonts/                         # Jost font for the charts (OFL)
│   ├── templates/clean.tex.j2         # nbconvert template for the PDF export
│   └── docs/                          # two separate HW #3 submissions: 3_0_1.pdf (earlier EDA submission)
│                                      # and 3_1.pdf (final EDA report)
│
├── final-report/                      # HW #4 report and exam presentation
│   ├── src/                           # statistics, LaTeX tables, figure extraction
│   ├── figures/                       # report figures (copied from the notebooks)
│   ├── results/                       # all statistics as JSON
│   ├── report/                        # LaTeX source
│   └── docs/                          # 4_1.pdf (report), exam_1.pdf (presentation)
│
├── requirements.txt
└── LICENSE
```

## License

[MIT](LICENSE)
