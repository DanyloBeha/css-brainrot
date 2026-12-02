"""Draw blind labelling samples for the manual check of VADER tone and of the keyword lexicons.

Writes (in final-report/validation/):
  sentiment_sheet.csv  - 240 random comments (40 per subreddit, 2017-2026), columns label_1 / label_2 to fill
                         with: positive / neutral / negative. VADER scores are NOT in this file (blind labelling).
  sentiment_key.csv    - VADER compound and class for the same ids (used only by validation_score.py)
  keyword_sheet.csv    - up to 30 random matches per lexicon; fill relevant_1 / relevant_2 with yes / no
                         ("is the word used in the sense we count?", e.g. Kirk = Charlie Kirk, not Captain Kirk)
"""
import duckdb
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from common import ORDER, PROCESSED, VAL

SEED = 20261130
LEXICONS = {  # as documented in the HW3 report (sections 3.3-3.7)
    "crisis words": r"\b(war|pandemic|covid|lockdown|invasion|ukraine|gaza|hamas|israel|palestine|genocide|terror\w*|"
                    r"shooting|assassination|crisis|recession|famine|refugees?|earthquake|hurricane)\b",
    "event: COVID-19": r"\b(covid\w*|pandemic|lockdowns?)\b",
    "event: Ukraine": r"\b(ukrain\w*|russia\w*|putin|invasion)\b",
    "event: Gaza": r"\b(gaza|hamas|israel\w*|palestin\w*)\b",
    "event: Kirk": r"\b(kirk|turning point|assassinat\w*)\b",
    "doomscroll": r"\b(doom ?scroll\w*|doom ?surf\w*)\b",
    "brainrot slang": r"\b(rizz\w*|skibidi|gyatt|brain ?rot\w*|tung tung|mewing)\b",
}


def comments_sql(where, limit, order="random()"):
    files = ", ".join(f"'{(PROCESSED / f'comment_{s}.parquet').as_posix()}'" for s in ORDER)
    return f"""select id, subreddit, strftime(ts, '%Y-%m') as month, text from read_parquet([{files}])
               where {where} order by {order} limit {limit}"""


def main():
    con = duckdb.connect()
    con.execute(f"select setseed({SEED % 1000 / 1000})")
    vader = SentimentIntensityAnalyzer()

    parts = []
    for s in ORDER:
        q = comments_sql(f"subreddit = '{s}' and ts >= '2017-01-01' and n_tokens between 5 and 120", 40)
        parts.append(con.execute(q).df())
    sent = pd.concat(parts).sample(frac=1, random_state=SEED).reset_index(drop=True)
    sent["compound"] = sent.text.map(lambda t: vader.polarity_scores(t)["compound"])
    sent["vader_class"] = pd.cut(sent.compound, [-1.01, -0.05, 0.05, 1.01], labels=["negative", "neutral", "positive"])
    sent[["id", "compound", "vader_class"]].to_csv(VAL / "sentiment_key.csv", index=False)
    sheet = sent[["id", "subreddit", "month", "text"]].assign(label_1="", label_2="")
    sheet.to_csv(VAL / "sentiment_sheet.csv", index=False, encoding="utf-8-sig")

    kw = []
    for name, rx in LEXICONS.items():
        where = f"regexp_matches(lower(text), '{rx}') and n_tokens <= 150"
        if name.startswith("event: Kirk"):
            where += " and ts >= '2025-08-01'"
        d = con.execute(comments_sql(where, 30)).df()
        d["lexicon"] = name
        d["matched"] = d.text.str.lower().str.extract("(" + rx + ")", expand=True)[0]
        kw.append(d)
    kw = pd.concat(kw)[["lexicon", "matched", "id", "subreddit", "month", "text"]].assign(relevant_1="", relevant_2="")
    kw.to_csv(VAL / "keyword_sheet.csv", index=False, encoding="utf-8-sig")
    print(sent.vader_class.value_counts().to_dict(), len(sheet))
    print(kw.groupby("lexicon").size().to_dict())


if __name__ == "__main__":
    main()
