"""H2 evidence on the Social Media and Mental Health survey (real data), reproducing eda_wellbeing.ipynb with 95% CIs."""
import numpy as np
import pandas as pd
from scipy import stats

from common import DATA, bh, dump, spearman_boot, wilson

TIME_ORDER = ["Less than an Hour", "Between 1 and 2 hours", "Between 2 and 3 hours", "Between 3 and 4 hours",
              "Between 4 and 5 hours", "More than 5 hours"]


def boot_diff(a, b, n=4000, seed=9):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)]
    return float(a.mean() - b.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def main():
    df = pd.read_csv(DATA / "smmh_clean.csv")
    df["time_rank"] = df["avg_daily_time_social_media"].map({t: i + 1 for i, t in enumerate(TIME_ORDER)})
    # same index as eda_wellbeing.ipynb: mean of three loss-of-control items
    df["addiction_raw"] = df[["use_without_purpose", "distracted_when_busy", "restless_without_sm"]].mean(axis=1)

    corr = {}
    for x, ys in {"use_without_purpose": ["sleep_issues", "feel_depressed", "bothered_by_worries", "compare_to_others"],
                  "time_rank": ["distracted_when_busy", "restless_without_sm"],
                  "addiction_raw": ["easily_distracted", "difficulty_concentrating", "interest_fluctuation",
                                    "feeling_about_comparisons"]}.items():
        for y in ys:
            corr[f"{x}~{y}"] = spearman_boot(df[x], df[y])

    counts = df["use_without_purpose"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
    chi2, p_chi = stats.chisquare(counts)
    k = int(counts[[4, 5]].sum())
    p, lo, hi = wilson(k, int(counts.sum()))

    plat = []
    for col in [c for c in df.columns if c.startswith("platform_")]:
        u, non = df[df[col] == 1], df[df[col] == 0]
        d, dlo, dhi = boot_diff(u.feel_depressed.dropna(), non.feel_depressed.dropna())
        a, alo, ahi = boot_diff(u.bothered_by_worries.dropna(), non.bothered_by_worries.dropna())
        plat.append(dict(platform=col.replace("platform_", "").capitalize(), n=int(len(u)),
                         dep=d, dep_lo=dlo, dep_hi=dhi,
                         p_dep=float(stats.mannwhitneyu(u.feel_depressed.dropna(), non.feel_depressed.dropna()).pvalue),
                         anx=a, anx_lo=alo, anx_hi=ahi,
                         p_anx=float(stats.mannwhitneyu(u.bothered_by_worries.dropna(),
                                                        non.bothered_by_worries.dropna()).pvalue)))
    pl = pd.DataFrame(plat)
    pl["p_dep_bh"] = bh(pl.p_dep)
    pl["p_anx_bh"] = bh(pl.p_anx)

    out = dict(n=int(len(df)), corr=corr, purposeless_high=dict(k=k, n=int(counts.sum()), p=p, lo=lo, hi=hi),
               chi2=float(chi2), p_chi=float(p_chi), platforms=pl.round(4).to_dict("records"))
    dump(out, "smmh")
    pd.set_option("display.width", 200)
    for kk, v in corr.items():
        print(f"{kk:45s} rho={v['rho']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}] p={v['p']:.2e}")
    print("purposeless 4-5:", out["purposeless_high"], "chi2", chi2, p_chi)
    print(pl.round(3).to_string())


if __name__ == "__main__":
    main()
