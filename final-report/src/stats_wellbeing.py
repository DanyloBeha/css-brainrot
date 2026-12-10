"""RQ3: is doomscrolling linked to worse wellbeing? Real survey data only (Study 3, SMMH, our questionnaire)."""
import numpy as np
import pandas as pd
from scipy import stats

from common import DATA, RES, dump, spearman_boot, wilson


def items(df, prefix, idx):
    return df[[f"{prefix}_{i}" for i in idx]]


def load_study3():
    d = pd.read_csv(DATA / "Doomscrolling_Study3_Dataset.csv")
    s = pd.DataFrame(index=d.index)
    s["DS"] = items(d, "DS", range(1, 16)).mean(axis=1, skipna=False)          # Doomscrolling Scale, 1-7
    s["GAD7"] = items(d, "GAD7", range(1, 8)).sum(axis=1)                      # anxiety, 0-21
    s["SPANE_P"] = items(d, "SPANE", [1, 3, 5, 7, 10, 12]).sum(axis=1)         # positive feelings, 6-30
    s["SPANE_N"] = items(d, "SPANE", [2, 4, 6, 8, 9, 11]).sum(axis=1)          # negative feelings, 6-30
    s["SPANE_B"] = s.SPANE_P - s.SPANE_N
    s["WHO5"] = items(d, "WHO5", range(1, 6)).sum(axis=1) * 4                  # wellbeing, 0-100
    s["BSMAS"] = items(d, "BSMAS", range(1, 19)).sum(axis=1, skipna=False)     # social media addiction, 18-90
    s["FOMO"] = items(d, "FOMO", range(1, 11)).mean(axis=1)                    # fear of missing out, 1-5
    s["GPIUS2"] = items(d, "GPIUS2", range(1, 16)).mean(axis=1)                # problematic internet use
    bscs = items(d, "BSCS", range(1, 14)).copy()
    rev = [2, 3, 4, 5, 7, 9, 10, 12, 13]                                          # Tangney et al. (2004) reverse items
    for i in rev:
        bscs[f"BSCS_{i}"] = 6 - bscs[f"BSCS_{i}"]
    s["BSCS"] = bscs.mean(axis=1)                                              # self-control, 1-5
    s["Hours"] = d.Hours.where(d.Hours <= 24)                                  # daily social media hours
    s["Age"], s["Gender"] = d.Age, d.Gender
    return s


OUTCOMES = [  # key, label, group
    ("BSMAS", "Social media addiction (18-item scale)", "Compulsive use"),
    ("GPIUS2", "Problematic internet use (GPIUS-2)", "Compulsive use"),
    ("FOMO", "Fear of missing out", "Compulsive use"),
    ("Hours", "Daily social media hours", "Compulsive use"),
    ("BSCS", "General self-control (BSCS)", "Compulsive use"),
    ("SPANE_N", "Negative feelings (SPANE-N)", "Mood"),
    ("GAD7", "Anxiety (GAD-7)", "Mood"),
    ("SPANE_P", "Positive feelings (SPANE-P)", "Mood"),
    ("WHO5", "Overall wellbeing (WHO-5)", "Mood"),
]


def partial_spearman(df, x, y, covars):
    r = df[[x, y] + covars].dropna().rank()
    X = np.column_stack([np.ones(len(r))] + [r[c].values for c in covars])
    res = lambda v: v - X @ np.linalg.lstsq(X, v, rcond=None)[0]
    return stats.pearsonr(res(r[x].values), res(r[y].values))[0], len(r)


def partial_boot(df, x, y, covars, n_boot=2000, seed=11):
    rng = np.random.default_rng(seed)
    base, n = partial_spearman(df, x, y, covars)
    d = df[[x, y] + covars].dropna().reset_index(drop=True)
    boots = [partial_spearman(d.iloc[rng.integers(0, len(d), len(d))], x, y, covars)[0] for _ in range(n_boot)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return dict(rho=base, lo=lo, hi=hi, n=n)


def study3():
    s = load_study3()
    corr = []
    for key, label, grp in OUTCOMES:
        r = spearman_boot(s.DS, s[key])
        corr.append(dict(key=key, label=label, group=grp, **r))
    s = s.dropna(subset=["DS"])
    s["Q"] = pd.qcut(s.DS, 4, labels=["Q1", "Q2", "Q3", "Q4"])
    quart = []
    for q, g in s.groupby("Q", observed=True):
        k = int((g.GAD7 >= 10).sum())
        p, lo, hi = wilson(k, len(g))
        kw = int((g.WHO5 <= 50).sum())
        pw, lw, hw = wilson(kw, len(g))
        quart.append(dict(q=str(q), n=len(g), ds_lo=float(g.DS.min()), ds_hi=float(g.DS.max()),
                          gad_mean=float(g.GAD7.mean()), gad_ge10=p, gad_lo=lo, gad_hi=hi,
                          spane_n=float(g.SPANE_N.mean()), who5=float(g.WHO5.mean()),
                          who_le50=pw, who_lo=lw, who_hi=hw, bsmas=float(g.BSMAS.mean())))
    kw_gad = stats.kruskal(*[g.GAD7.values for _, g in s.groupby("Q", observed=True)])
    q1, q4 = s[s.Q == "Q1"], s[s.Q == "Q4"]
    # risk ratio Q4 vs Q1 for GAD-7 >= 10, bootstrap CI
    rng = np.random.default_rng(3)
    a, b = (q4.GAD7 >= 10).values, (q1.GAD7 >= 10).values
    rr = a.mean() / b.mean()
    rr_b = [rng.choice(a, len(a)).mean() / max(rng.choice(b, len(b)).mean(), 1e-9) for _ in range(4000)]
    # Simpson / confounding checks for the anxiety link
    partial = partial_boot(s, "DS", "GAD7", ["Age", "Gender", "Hours"])
    strata = []
    s["age_grp"] = pd.cut(s.Age, [17, 22, 29, 120], labels=["18-22", "23-29", "30+"])
    s["hours_grp"] = pd.qcut(s.Hours, 3, labels=["light users", "medium users", "heavy users"])
    for col in ["age_grp", "hours_grp"]:
        for lvl, g in s.groupby(col, observed=True):
            r = spearman_boot(g.DS, g.GAD7, n_boot=2000)
            strata.append(dict(split=col, level=str(lvl), **r))
    hours_gad = spearman_boot(s.Hours, s.GAD7)
    return dict(n=int(len(s)), corr=corr, quartiles=quart, kruskal_H=float(kw_gad.statistic), kruskal_p=float(kw_gad.pvalue),
                rr_q4_q1=float(rr), rr_ci=[float(np.percentile(rr_b, 2.5)), float(np.percentile(rr_b, 97.5))],
                partial_ds_gad=partial, strata=strata, hours_gad=hours_gad,
                age_median=float(s.Age.median()), who5_le50_all=float((s.WHO5 <= 50).mean()),
                gad_ge10_all=float((s.GAD7 >= 10).mean()))


def smmh():
    d = pd.read_csv(DATA / "smmh_clean.csv")
    out = []
    for col, label in [("feel_depressed", "Feels depressed or down"), ("bothered_by_worries", "Bothered by worries"),
                       ("difficulty_concentrating", "Difficulty concentrating"), ("sleep_issues", "Sleep problems"),
                       ("use_without_purpose", "Uses social media without a purpose")]:
        out.append(dict(key=col, label=label, **spearman_boot(d.avg_daily_hours_sm, d[col])))
    return dict(n=int(len(d)), corr=out, students=float(d.occupation_status.str.contains("Student").mean()),
                age_median=float(d.age.median()))


# Our questionnaire (Google Forms summary, n = 173-182 per question). Counts from the HW3 notebook.
SURVEY = [  # key, label, k, n
    ("reduce", "Want to cut down or stop scrolling short videos", 157, 180),
    ("avoid", "Open the feed to escape a difficult task", 144, 179),
    ("habit", "Habit or automatic reflex keeps them scrolling", 121, 173),
    ("guilt", "Feel guilt about wasted time right after scrolling", 112, 179),
    ("fog", "Feel brain fog often or every time after scrolling", 89, 182),
    ("crisis", "Feel they watch more during crises (4-5 of 5)", 80, 181),
    ("worse_comm", "Feel their communication skills got worse", 85, 180),
    ("blame_sv", "...and blame short videos for it", 26, 180),
    ("news", "Open the feed to catch up on news", 46, 179),
]


def questionnaire():
    out = []
    for key, label, k, n in SURVEY:
        p, lo, hi = wilson(k, n)
        out.append(dict(key=key, label=label, k=k, n=n, p=p, lo=lo, hi=hi))
    return out


def main():
    res = dict(study3=study3(), smmh=smmh(), survey=questionnaire())
    dump(res, "wellbeing")
    pd.set_option("display.width", 200)
    s3 = res["study3"]
    print(pd.DataFrame(s3["corr"])[["key", "rho", "lo", "hi", "p", "n"]].round(3).to_string())
    print(pd.DataFrame(s3["quartiles"]).round(3).to_string())
    print("KW", s3["kruskal_H"], s3["kruskal_p"], "RR", s3["rr_q4_q1"], s3["rr_ci"])
    print("partial", s3["partial_ds_gad"], "hours-gad", s3["hours_gad"])
    print(pd.DataFrame(s3["strata"])[["split", "level", "rho", "lo", "hi", "n"]].round(3).to_string())
    print(s3["age_median"], s3["who5_le50_all"], s3["gad_ge10_all"])
    print(pd.DataFrame(res["smmh"]["corr"])[["key", "rho", "lo", "hi", "p", "n"]].round(3).to_string(), res["smmh"]["students"])
    print(pd.DataFrame(res["survey"]).round(3).to_string())


if __name__ == "__main__":
    main()
