"""Copy the report figures out of the exploratory notebooks, byte for byte (no re-drawing).

Sources:
  eda           - exploratory-data-analysis/notebooks/eda.ipynb (figures of the 3_1 report: H1, H3, questionnaire)
  eda_wellbeing - exploratory-data-analysis/notebooks/eda_wellbeing.ipynb (H2 on the real SMMH survey)

Output: final-report/figures/*.png (the folder report/main.tex reads from).
"""
import base64
import json

from common import EDA, FIG

# (source, cell index, image index within the cell) -> file name used in report/main.tex
FIGURES = {
    # ---- research storytelling (12) ----
    ("eda", 6, 0): "share_of_all_comments",
    ("eda", 18, 0): "words_per_comment",
    ("eda", 134, 8): "survey_is_it_the_short_videos",
    ("eda_wellbeing", 29, 0): "h2_purposeless_frequency",
    ("eda_wellbeing", 13, 0): "h2_purposeless_mood",
    ("eda_wellbeing", 24, 0): "h2_platforms_emotional_toll",
    ("eda_wellbeing", 33, 0): "h2_lost_control_by_time",
    ("eda_wellbeing", 36, 0): "h2_cognitive_drain",
    ("eda", 121, 0): "event_words",
    ("eda", 123, 0): "tone_around_events",
    ("eda", 125, 0): "doomscroll_talk",
    ("eda", 134, 6): "survey_scrolling_in_a_crisis",
    # ---- appendix ----
    ("eda", 11, 0): "distinct_lemmas",
    ("eda", 18, 1): "words_per_sentence",
    ("eda", 21, 0): "lz_real_text",
    ("eda", 23, 0): "share_of_replies",
    ("eda_wellbeing", 7, 0): "h2_sleep_disruption",
    ("eda_wellbeing", 19, 0): "h2_comparison_reaction",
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
    return {name: json.loads((EDA / "notebooks" / f"{name}.ipynb").read_text(encoding="utf-8")) for name in ("eda", "eda_wellbeing")}


def images(nb, cell):
    return [o["data"]["image/png"] for o in nb["cells"][cell].get("outputs", []) if "image/png" in o.get("data", {})]


def main():
    nbs = load_notebooks()
    for old in FIG.glob("*.png"):
        old.unlink()
    for (src, cell, k), name in FIGURES.items():
        (FIG / f"{name}.png").write_bytes(base64.b64decode(images(nbs[src], cell)[k]))
    print(f"copied {len(FIGURES)} figures to {FIG}")


if __name__ == "__main__":
    main()
