"""Copy the report figures out of the exploratory notebooks, byte for byte (no re-drawing).

Sources:
  eda     - exploratory-data-analysis/eda.ipynb (working tree; figures of the 3_1 report: H1, H3, questionnaire)
  eda_h3  - exploratory-data-analysis/eda_h3.ipynb on branch origin/eda/h3 (H2 on the real SMMH survey)
"""
import base64
import json
import subprocess

from common import EDA, FIG, ROOT

# (source, cell index, image index within the cell) -> file name used in report/main.tex
FIGURES = {
    # ---- research storytelling (12) ----
    ("eda", 6, 0): "share_of_all_comments",
    ("eda", 18, 0): "words_per_comment",
    ("eda", 134, 8): "survey_is_it_the_short_videos",
    ("eda_h3", 29, 0): "h2_purposeless_frequency",
    ("eda_h3", 13, 0): "h2_purposeless_mood",
    ("eda_h3", 24, 0): "h2_platforms_emotional_toll",
    ("eda_h3", 33, 0): "h2_lost_control_by_time",
    ("eda_h3", 36, 0): "h2_cognitive_drain",
    ("eda", 121, 0): "event_words",
    ("eda", 123, 0): "tone_around_events",
    ("eda", 125, 0): "doomscroll_talk",
    ("eda", 134, 6): "survey_scrolling_in_a_crisis",
    # ---- appendix ----
    ("eda", 11, 0): "distinct_lemmas",
    ("eda", 18, 1): "words_per_sentence",
    ("eda", 21, 0): "lz_real_text",
    ("eda", 23, 0): "share_of_replies",
    ("eda_h3", 7, 0): "h2_sleep_disruption",
    ("eda_h3", 19, 0): "h2_comparison_reaction",
    ("eda", 134, 5): "survey_why_people_open_the_feed",
    ("eda", 134, 4): "survey_emotions_after_scrolling",
    ("eda", 134, 9): "survey_wish_to_scroll_less",
    ("eda", 134, 3): "survey_brain_fog",
    ("eda", 119, 0): "crisis_words",
    ("eda", 131, 0): "same_authors_before_after",
    ("eda", 127, 0): "brainrot_words",
    ("eda", 129, 0): "posting_sessions",
}


def load_notebooks():
    eda = json.loads((EDA / "eda.ipynb").read_text(encoding="utf-8"))
    raw = subprocess.run(["git", "show", "origin/eda/h3:exploratory-data-analysis/eda_h3.ipynb"], cwd=ROOT,
                         capture_output=True, check=True).stdout
    return {"eda": eda, "eda_h3": json.loads(raw.decode("utf-8"))}


def images(nb, cell):
    return [o["data"]["image/png"] for o in nb["cells"][cell].get("outputs", []) if "image/png" in o.get("data", {})]


def main():
    nbs = load_notebooks()
    out = FIG / "eda"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    for (src, cell, k), name in FIGURES.items():
        (out / f"{name}.png").write_bytes(base64.b64decode(images(nbs[src], cell)[k]))
    print(f"copied {len(FIGURES)} figures to {out}")


if __name__ == "__main__":
    main()
