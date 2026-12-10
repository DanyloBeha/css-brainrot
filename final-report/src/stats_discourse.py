"""RQ1: did Reddit discourse get shorter and simpler? Composition (Simpson) check + per-community trends."""
import numpy as np
import pandas as pd

from common import AGG, DERIVED, ORDER, RES, dump, ols_newey_west


def length_by_year():
    lh = pd.read_parquet(AGG / "length_hist.parquet")
    c = lh[lh.type == "comment"]

    def wmed(g):
        g = g.sort_values("value")
        cs = g.est_rows.cumsum()
        return float(g.value[cs >= cs.iloc[-1] / 2].iloc[0])

    def wmean(g):
        return float((g.value * g.est_rows).sum() / g.est_rows.sum())

    per_med = c.groupby(["subreddit", "year"]).apply(wmed).unstack(0)
    per_mean = c.groupby(["subreddit", "year"]).apply(wmean).unstack(0)
    vol = c.groupby(["year", "subreddit"]).est_rows.sum().unstack()
    pooled = c.groupby(["year", "value"]).est_rows.sum().reset_index()
    pooled_med = pooled.groupby("year").apply(wmed)
    pooled_mean = pooled.groupby("year").apply(wmean)
    share = vol.div(vol.sum(1), axis=0)
    return per_med, per_mean, pooled_med, pooled_mean, share


def shift_share(per_mean, share, y0, y1):
    w0, w1 = share.loc[y0].fillna(0), share.loc[y1].fillna(0)
    m0, m1 = per_mean.loc[y0].copy(), per_mean.loc[y1].copy()
    m0 = m0.fillna(m1)  # r/nosurf has no 2012 data; its weight is ~0 anyway
    comp = float(((w1 - w0) * m0).sum())
    within = float((w0 * (m1 - m0)).sum())
    inter = float(((w1 - w0) * (m1 - m0)).sum())
    total = float((w1 * m1).sum() - (w0 * m0).sum())
    return dict(y0=y0, y1=y1, pooled0=float((w0 * m0).sum()), pooled1=float((w1 * m1).sum()), total=total,
                composition=comp, within=within, interaction=inter)


METRICS = {  # key: (file, column, label, sign) ; sign=+1 means "a fall = shorter/simpler" (what H1 predicts)
    "wpc": ("text_length_monthly_b1", "words_per_comment_median", "Words per comment (median)", +1),
    "wps": ("text_length_monthly_b1", "words_per_sentence_median", "Words per sentence (median)", +1),
    "lemmas": ("vocab_lemmas_10000_b1_monthly", "mean", "Distinct lemmas per 10k words", +1),
    "mtld": ("text_metrics_monthly", "mtld", "Lexical diversity (MTLD)", +1),
    "flesch": ("text_metrics_monthly", "flesch_median", "Reading ease (Flesch, median)", -1),
    "lz": ("lz_monthly_32000_b1", "real", "LZ compressibility (%)", -1),
    "reply": ("reply_share_monthly_b1", "reply_pct", "Replies, % of comments", +1),
}


def load_metric(file, col):
    path = (AGG if file == "text_metrics_monthly" else DERIVED) / f"{file}.parquet"
    df = pd.read_parquet(path)
    if "shown" in df.columns:
        df = df[df["shown"]]
    df = df[["subreddit", "month", col]].dropna()
    df["month"] = pd.to_datetime(df["month"])
    return df.rename(columns={col: "y"})


def trends():
    rows = []
    for key, (file, col, label, sign) in METRICS.items():
        df = load_metric(file, col)
        for sub in ORDER:
            d = df[df.subreddit == sub].sort_values("month")
            if len(d) < 36:
                continue
            t = (d.month - pd.Timestamp("2012-01-01")).dt.days / 365.25
            b, se = ols_newey_west(t.values, d.y.values, lag=12)
            level = d.y.mean()
            # oriented so that negative = shorter / simpler / shallower (direction H1 predicts)
            rel = sign * b * 10 / level * 100
            rel_se = se * 10 / abs(level) * 100
            first = d.month.min().year
            rows.append(dict(metric=key, label=label, subreddit=sub, months=len(d), start=int(first),
                             level=level, slope_decade=b * 10, se_decade=se * 10,
                             rel_pct=rel, rel_lo=rel - 1.96 * rel_se, rel_hi=rel + 1.96 * rel_se,
                             first2=d[d.month.dt.year <= first + 1].y.mean(),
                             last2=d[d.month >= "2024-10-01"].y.mean()))
    return pd.DataFrame(rows)


def main():
    per_med, per_mean, pooled_med, pooled_mean, share = length_by_year()
    out = {
        "median_by_year": per_med.assign(pooled=pooled_med).round(1).reset_index().to_dict("records"),
        "mean_by_year": per_mean.assign(pooled=pooled_mean).round(1).reset_index().to_dict("records"),
        "share_by_year": (share * 100).round(1).reset_index().to_dict("records"),
        "short_form_share": ((share["memes"] + share["teenagers"]) * 100).round(1).to_dict(),
        "shift_share": [shift_share(per_mean, share, 2012, 2020), shift_share(per_mean, share, 2012, 2026)],
    }
    tr = trends()
    tr.to_csv(RES / "discourse_trends.csv", index=False)
    out["trends"] = tr.round(3).to_dict("records")
    out["trend_summary"] = {
        "tests": int(len(tr)),
        "sig_toward_h1": int(((tr.rel_hi < 0)).sum()),
        "sig_against_h1": int(((tr.rel_lo > 0)).sum()),
        "inside_pm5": int(((tr.rel_lo > -5) & (tr.rel_hi < 5)).sum()),
    }
    dump(out, "discourse")
    pd.set_option("display.width", 200)
    print(per_med.assign(pooled=pooled_med).to_string())
    print((share * 100).round(1).to_string())
    for s in out["shift_share"]:
        print({k: round(v, 2) if isinstance(v, float) else v for k, v in s.items()})
    print(tr[["metric", "subreddit", "start", "level", "slope_decade", "rel_pct", "rel_lo", "rel_hi", "first2", "last2"]]
          .round(2).to_string())
    print(out["trend_summary"])


if __name__ == "__main__":
    main()
