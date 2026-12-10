"""Rebuild the Reddit tables the notebooks read, from the raw Arctic Shift dump.

Usage (from exploratory-data-analysis/):
    python run_pipeline.py                 # all steps, about 10 min
    python run_pipeline.py events csv      # only some steps

Steps, in order:
    clean       data/reddit_arctic/ -> data/processed/*.parquet (cleaned rows, common schema) + schema checks
    aggregates  data/aggregates/*.parquet (counts, lengths, scores, activity by hour)
    text        lexicon hits, term and emoji counts, MTLD / Flesch / VADER, word and bigram tables
    features    data/processed/derived/features_*.parquet (per-comment VADER and crisis words), ~4 min
    events      daily event-study series and effects vs random dates (H3)
    validate    VADER label sample for the manual check
    csv         outputs/ summary CSV
"""
import sys
import warnings

warnings.filterwarnings("ignore")


def main(steps):
    from src import aggregates as ag, events as ev, export, io_reddit, textmining as tm, validate
    if "clean" in steps:
        io_reddit.build_all()
        r = validate.reconcile()
        assert r.ok.all(), r
        validate.SCHEMA.validate(validate.sample(), lazy=True)
    if "aggregates" in steps:
        ag.build_phase2()
        ag.raw_quality_monthly()
    if "text" in steps:
        tm.build_matches()
        tm.lexicon_monthly()
        tm.term_counts()
        tm.emoji_monthly()
        tm.text_metrics_monthly()
        tm.words_period()
    if "features" in steps:  # ~4 min
        tm.build_features()
    if "events" in steps:
        ev.build_daily()
        ev.effects_table()
    if "validate" in steps:
        validate.vader_label_sample()
    if "csv" in steps:
        export.build_csv()


if __name__ == "__main__":  # main guard: multiprocessing
    ALL = ["clean", "aggregates", "text", "features", "events", "validate", "csv"]
    main(sys.argv[1:] or ALL)
