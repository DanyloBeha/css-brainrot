"""LaTeX tables generated from results/ (the report uses only EDA figures; numbers live in tables)."""
import json

import pandas as pd

from common import ORDER, REPORT, RES, SUB_LABEL

GEN = REPORT / "report" / "generated"
GEN.mkdir(parents=True, exist_ok=True)


def m(v, fmt="{:+.2f}"):
    """Number with a proper minus sign for LaTeX text mode."""
    return fmt.format(v).replace("-", "$-$")


def load(name):
    return json.loads((RES / f"{name}.json").read_text(encoding="utf-8"))


def pooled_table():
    d = load("discourse")
    med = pd.DataFrame(d["median_by_year"]).set_index("year")
    share = d["short_form_share"]
    years = [2012, 2014, 2016, 2018, 2020, 2022, 2024, 2026]
    cols = ["memes", "teenagers", "books", "explainlikeimfive", "todayilearned", "nosurf"]
    head = " & ".join(["Year", r"\shortstack{Short-form\\share}", r"\shortstack{\textbf{All six}\\\textbf{combined}}"]
                      + [r"\shortstack{" + SUB_LABEL[c].replace("r/explainlikeimfive", r"r/explain-\\likeimfive") + "}"
                         for c in cols])
    lines = [r"\begin{tabular}{@{}lrr|rrrrrr@{}}\toprule", head + r"\\\midrule"]
    for y in years:
        r = med.loc[y]
        vals = [f"{r[c]:.0f}" if not (c == "nosurf" and y < 2016) else "--" for c in cols]
        lines.append(f"{y} & {share[str(y)]:.0f}\\% & \\textbf{{{r.pooled:.0f}}} & " + " & ".join(vals) + r"\\")
    lines.append(r"\bottomrule\end{tabular}")
    (GEN / "pooled_table.tex").write_text("\n".join(lines), encoding="utf-8")


def trend_summary():
    tr = pd.read_csv(RES / "discourse_trends.csv")
    order = list(dict.fromkeys(tr.metric))
    lines = [r"\begin{tabular}{@{}lccc@{}}\toprule",
             r"Indicator & \shortstack{Shorter or simpler\\(what H1 predicts)} & \shortstack{No significant\\change} & "
             r"\shortstack{Longer or richer\\(against H1)}\\\midrule"]
    tot = [0, 0, 0]
    for key in order:
        g = tr[tr.metric == key]
        a, c = int((g.rel_hi < 0).sum()), int((g.rel_lo > 0).sum())
        b = len(g) - a - c
        tot = [tot[0] + a, tot[1] + b, tot[2] + c]
        lines.append(f"{g.label.iloc[0].replace('%', chr(92) + '%')} & {a} & {b} & {c}\\\\")
    lines.append(r"\midrule" + f"\\textbf{{All 42 trends}} & \\textbf{{{tot[0]}}} & \\textbf{{{tot[1]}}} & "
                 f"\\textbf{{{tot[2]}}}\\\\\\bottomrule\\end{{tabular}}")
    (GEN / "trend_summary.tex").write_text("\n".join(lines), encoding="utf-8")


def trends_table():
    tr = pd.read_csv(RES / "discourse_trends.csv")
    lines = [r"\begin{longtable}{@{}>{\raggedright\arraybackslash}p{2.9cm}lrrrrl@{}}",
             r"\caption{All 42 within-community trends behind the H1 result. Level: average of the "
             r"monthly series. Early/late: mean of the first two years with data and of October 2024--September 2026. "
             r"Change: slope per decade as \% of the level, signed so that negative means shorter, simpler or fewer "
             r"replies; 95\% Newey--West interval. Bold: the interval excludes zero.}\label{tab:trends}\\",
             r"\toprule Metric & Community & From & Level & Early & Late & Change per decade [95\% CI]\\\midrule\endfirsthead",
             r"\toprule Metric & Community & From & Level & Early & Late & Change per decade [95\% CI]\\\midrule\endhead",
             r"\bottomrule\endfoot"]
    prev = None
    for _, r in tr.iterrows():
        label = r.label.replace("%", r"\%") if r.label != prev else ""
        if prev is not None and r.label != prev:
            lines.append(r"\addlinespace")
        prev = r.label
        ch = f"{r.rel_pct:+.1f}\\% [{r.rel_lo:+.1f}, {r.rel_hi:+.1f}]".replace("-", "$-$")
        if r.rel_hi < 0 or r.rel_lo > 0:
            ch = r"\textbf{" + ch + "}"
        fmt = (lambda v: f"{v:,.0f}") if r.level > 200 else (lambda v: f"{v:.1f}")
        lines.append(f"{label} & {SUB_LABEL[r.subreddit]} & {r.start} & {fmt(r.level)} & {fmt(r.first2)} & "
                     f"{fmt(r.last2)} & {ch}\\\\")
    lines.append(r"\end{longtable}")
    (GEN / "trends_table.tex").write_text("\n".join(lines), encoding="utf-8")


def study3_tables():
    w = load("wellbeing")
    s3 = {r["key"]: r for r in w["study3"]["corr"]}
    groups = [("Compulsive use", ["BSMAS", "GPIUS2", "FOMO", "Hours", "BSCS"]),
              ("Mood and wellbeing", ["SPANE_N", "GAD7", "SPANE_P", "WHO5"])]
    lines = [r"\begin{tabular}{@{}lrll@{}}\toprule",
             r"Doomscrolling score vs. & $\rho$ & 95\% CI & \\\midrule"]
    for head, keys in groups:
        lines.append(rf"\multicolumn{{4}}{{@{{}}l}}{{\emph{{{head}}}}}\\")
        for k in keys:
            r = s3[k]
            sig = r["lo"] > 0 or r["hi"] < 0
            rho = m(r["rho"])
            lines.append(rf"\quad {r['label']} & {r'\textbf{' + rho + '}' if sig else rho} & "
                         rf"[{m(r['lo'])}, {m(r['hi'])}] & {'' if sig else 'no reliable link'}\\")
    lines.append(r"\bottomrule\end{tabular}")
    (GEN / "study3_corr.tex").write_text("\n".join(lines), encoding="utf-8")

    q = pd.DataFrame(w["study3"]["quartiles"])
    pct = lambda p, lo, hi: f"{p:.0%} [{lo:.0%}, {hi:.0%}]".replace("%", r"\%")
    lines = [r"\begin{tabular}{@{}lccrcrr@{}}\toprule",
             r"Quartile & \shortstack{Doomscrolling\\score} & $n$ & \shortstack{Mean\\GAD-7} & "
             r"\shortstack{Clinical anxiety\\(GAD-7 $\geq$ 10)} & \shortstack{Mean\\WHO-5} & "
             r"\shortstack{Low wellbeing\\(WHO-5 $\leq$ 50)}\\\midrule"]
    names = {"Q1": "Q1 (lightest)", "Q4": "Q4 (heaviest)"}
    for _, r in q.iterrows():
        lines.append(f"{names.get(r.q, r.q)} & {r.ds_lo:.1f}--{r.ds_hi:.1f} & {r.n} & {r.gad_mean:.1f} & "
                     f"{pct(r.gad_ge10, r.gad_lo, r.gad_hi)} & {r.who5:.0f} & {pct(r.who_le50, r.who_lo, r.who_hi)}\\\\")
    lines.append(r"\bottomrule\end{tabular}")
    (GEN / "study3_quartiles.tex").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    pooled_table()
    trend_summary()
    trends_table()
    study3_tables()
    print("ok")
