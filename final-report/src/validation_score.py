"""Score the manual validation sheets and write report/generated/validation.tex.

Run after filling label_1 (and optionally label_2) in validation/sentiment_sheet.csv and
relevant_1 (and optionally relevant_2) in validation/keyword_sheet.csv.
"""
import numpy as np
import pandas as pd

from common import REPORT, VAL, dump

GEN = REPORT / "report" / "generated"
GEN.mkdir(parents=True, exist_ok=True)
CLASSES = ["negative", "neutral", "positive"]
NORM = {"neg": "negative", "negative": "negative", "-": "negative", "-1": "negative", "n": "negative",
        "neu": "neutral", "neutral": "neutral", "0": "neutral", "0.0": "neutral",
        "pos": "positive", "positive": "positive", "+": "positive", "1": "positive", "p": "positive", "1.0": "positive",
        "yes": "yes", "y": "yes", "no": "no"}


def norm(s):
    return s.astype(str).str.strip().str.lower().map(NORM)


def kappa(a, b, labels):
    m = a.notna() & b.notna()
    a, b = a[m], b[m]
    if len(a) == 0:
        return np.nan, 0
    po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in labels)
    return (po - pe) / (1 - pe) if pe < 1 else np.nan, int(len(a))


def f1_scores(y, yhat):
    out = {}
    for c in CLASSES:
        tp = ((yhat == c) & (y == c)).sum()
        prec = tp / max((yhat == c).sum(), 1)
        rec = tp / max((y == c).sum(), 1)
        out[c] = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return out


def boot_ci(y, yhat, fn, n=2000, seed=5):
    rng = np.random.default_rng(seed)
    y, yhat = np.asarray(y), np.asarray(yhat)
    vals = [fn(y[i], yhat[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(vals, [2.5, 97.5])


def main():
    sheet = pd.read_csv(VAL / "sentiment_sheet.csv", dtype=str, keep_default_na=False)
    key = pd.read_csv(VAL / "sentiment_key.csv", dtype={"id": str})
    s = sheet.merge(key, on="id")
    s["l1"], s["l2"] = norm(s.label_1), norm(s.label_2)
    s["gold"] = s.l1.where(s.l2.isna() | (s.l1 == s.l2))  # consensus; disagreements are dropped
    kw = pd.read_csv(VAL / "keyword_sheet.csv", dtype=str, keep_default_na=False)
    kw["r1"], kw["r2"] = norm(kw.relevant_1), norm(kw.relevant_2)
    kw["gold"] = kw.r1.where(kw.r2.isna() | (kw.r1 == kw.r2))

    lab = s.dropna(subset=["gold"])
    if len(lab) < 30:
        print(f"Only {len(lab)} labelled comments - fill validation/sentiment_sheet.csv first.")
        return
    y, yhat = lab.gold.values, lab.vader_class.values
    acc = (y == yhat).mean()
    macro = np.mean(list(f1_scores(y, yhat).values()))
    acc_ci = boot_ci(y, yhat, lambda a, b: (a == b).mean())
    macro_ci = boot_ci(y, yhat, lambda a, b: np.mean(list(f1_scores(a, b).values())))
    cm = pd.crosstab(pd.Categorical(y, CLASSES), pd.Categorical(yhat, CLASSES), dropna=False)
    k12, nk = kappa(s.l1, s.l2, CLASSES)
    # tone direction check: does the mean VADER score order the human classes correctly?
    mean_by_gold = lab.groupby("gold").compound.mean().reindex(CLASSES)

    kw_lab = kw.dropna(subset=["gold"])
    prec = kw_lab.groupby("lexicon").gold.apply(lambda g: (g == "yes").mean())
    kn = kw_lab.groupby("lexicon").size()
    kk, nkk = kappa(kw.r1, kw.r2, ["yes", "no"])
    errors = kw_lab[kw_lab.gold == "no"].groupby("lexicon").matched.apply(lambda m: ", ".join(sorted(set(m))[:4]))

    res = dict(n=int(len(lab)), accuracy=acc, acc_ci=list(acc_ci), macro_f1=macro, macro_ci=list(macro_ci),
               f1=f1_scores(y, yhat), kappa=k12, kappa_n=nk, confusion=cm.values.tolist(),
               mean_compound_by_gold=mean_by_gold.round(3).to_dict(),
               keyword_precision=prec.round(3).to_dict(), keyword_n=kn.to_dict(), keyword_kappa=kk,
               keyword_errors=errors.to_dict())
    dump(res, "validation")

    f = lambda v: f"{v:.2f}"
    lines = [r"\begin{table}[H]\centering\small",
             r"\caption{Check of automatic labels on a blind random sample labelled by an AI model (Claude). Left: "
             rf"VADER tone class against the reference label ($n={len(lab)}$ comments; accuracy {f(acc)} "
             rf"[{f(acc_ci[0])}, {f(acc_ci[1])}], macro-F1 {f(macro)}). Right: share of keyword "
             r"matches used in the counted sense.}",
             r"\label{tab:validation}",
             r"\begin{tabular}{@{}lrrr@{\hspace{2.2em}}lr@{}}\toprule",
             r"\multicolumn{4}{@{}l}{\textbf{VADER class}} & \multicolumn{2}{l@{}}{\textbf{Keyword precision}}\\",
             r"Reference & neg. & neu. & pos. & Lexicon & Precision (n)\\\midrule"]
    lex_rows = [f"{name} & {p:.0%} ({kn[name]})".replace("%", r"\%") for name, p in prec.items()]
    cm_rows = [f"{c} & " + " & ".join(str(int(v)) for v in cm.loc[c].values) for c in CLASSES]
    extra = []
    if not np.isnan(k12):
        extra.append(rf"Cohen's $\kappa$ & \multicolumn{{3}}{{l}}{{{f(k12)} (two labellers)}}")
    left = cm_rows + extra
    for i in range(max(len(left), len(lex_rows))):
        l = left[i] if i < len(left) else " & & &"
        r = lex_rows[i] if i < len(lex_rows) else " &"
        lines.append(f"{l} & {r}\\\\")
    lines += [r"\bottomrule\end{tabular}\end{table}"]
    (GEN / "validation.tex").write_text("\n".join(lines), encoding="utf-8")

    mc = mean_by_gold
    worst, best = prec.idxmin(), prec.idxmax()
    worst3 = prec.sort_values().index[:3]
    errs = "; ".join(f"{k}: {errors[k]}" for k in worst3 if k in errors)
    ordered = mc["negative"] < mc["neutral"] < mc["positive"]
    order_txt = ("ranks the reference classes in the right order" if ordered else
                 r"does \emph{not} rank the reference classes in the right order")
    fmt = lambda v: f"{v:+.2f}".replace("-", "$-$")
    text = (rf"VADER's class matched the reference label for {acc:.0%} of the {len(lab)} comments "
            rf"(95\% CI {acc_ci[0]:.0%}--{acc_ci[1]:.0%}; macro-F1 {macro:.2f}). "
            rf"Its mean score {order_txt} (negative {fmt(mc['negative'])}, "
            rf"neutral {fmt(mc['neutral'])}, positive {fmt(mc['positive'])}); an analysis of "
            rf"\emph{{changes in average tone}} relies on this ordering. Keyword precision ranged from "
            rf"{prec[worst]:.0%} ({worst}) to {prec[best]:.0%} ({best}). False matches in the least precise "
            rf"lists: {errs or 'none found'}. Low precision does not break the event study, because it compares "
            rf"the same list before and after each event, so steady false matches cancel out; it does mean the "
            rf"absolute rates of the least precise lists should not be read literally.")
    if not np.isnan(k12):
        text += rf" The two labellers agreed with Cohen's $\kappa = {k12:.2f}$ on tone."
    (GEN / "validation_text.tex").write_text(text.replace("%", r"\%").replace(r"\\%", r"\%"), encoding="utf-8")
    print(res)


if __name__ == "__main__":
    main()
