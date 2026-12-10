"""RQ2: do crises intensify doomscrolling and negativity? Event study against random (placebo) dates."""
import numpy as np
import pandas as pd

from common import AGG, RES, bh, dump, ols_newey_west

EVENTS = {"COVID-19 pandemic declared": "2020-03-11", "Russia full-scale invasion of Ukraine": "2022-02-24",
          "Hamas attack / Gaza war begins": "2023-10-07", "Assassination of Charlie Kirk": "2025-09-10"}
EVENT_RATE = {"COVID-19 pandemic declared": "covid_rate", "Russia full-scale invasion of Ukraine": "ukraine_rate",
              "Hamas attack / Gaza war begins": "gaza_rate", "Assassination of Charlie Kirk": "kirk_rate"}
PRE, POST = 56, 28


def dense(daily, subs):
    d = daily[daily.subreddit.isin(subs)].drop(columns="subreddit").groupby("day").sum(numeric_only=True)
    full = pd.date_range("2012-01-01", "2026-09-30", freq="D")
    return d.reindex(full, fill_value=0)


def rate_change(d, i0, num, den, scale):
    def r(a, b):
        dv = d[den].iloc[a:b].sum()
        return np.nan if dv == 0 else d[num].iloc[a:b].sum() / dv
    return (r(i0, i0 + POST) - r(i0 - PRE, i0)) * scale


def placebo(d, num, den, scale, n=400, seed=42, buffer=120, min_n=300):
    rng = np.random.default_rng(seed)
    real = [pd.Timestamp(e) for e in EVENTS.values()]
    cand = [t for t in pd.date_range("2013-03-01", "2026-08-01", freq="D")
            if all(abs((t - r).days) > buffer for r in real)]
    out = []
    for j in rng.permutation(len(cand)):
        i0 = d.index.get_loc(cand[j])
        if d["n"].iloc[i0:i0 + POST].sum() < min_n or d["n"].iloc[i0 - PRE:i0].sum() < min_n:
            continue
        out.append(rate_change(d, i0, num, den, scale))
        if len(out) == n:
            break
    return np.array(out)


def main():
    eff = pd.read_parquet(AGG / "event_effects.parquet")
    eff["z"] = eff.effect / eff.placebo_sd

    reach = eff[eff.apply(lambda r: r.outcome == EVENT_RATE[r.event], axis=1)].copy()
    reach["p_bh"] = bh(reach.p)
    tone = eff[eff.outcome == "sentiment"].copy()
    tone["p_bh"] = bh(tone.p)
    neg = eff[eff.outcome == "neg_share"].copy()
    neg["p_bh"] = bh(neg.p)
    violent = tone[tone.event != "COVID-19 pandemic declared"]

    # doomscroll talk in r/nosurf (we hold every r/nosurf comment)
    daily = pd.read_parquet(AGG / "daily_features.parquet")
    d = dense(daily, ["nosurf"])
    yearly = d[d.index >= "2020-01-01"].groupby(d.index[d.index >= "2020-01-01"].year)[["hits_doom", "tokens"]].sum()
    yearly["per_10k"] = yearly.hits_doom / yearly.tokens * 1e4
    plc = placebo(d, "hits_doom", "tokens", 1e4)
    doom_events = []
    for ev, day in EVENTS.items():
        i0 = d.index.get_loc(pd.Timestamp(day))
        e = rate_change(d, i0, "hits_doom", "tokens", 1e4)
        p = float((np.abs(plc) >= abs(e)).mean())
        doom_events.append(dict(event=ev, effect=e, p=p))
    weekly = d[["hits_doom", "tokens"]].resample("W").sum()
    roll = weekly.rolling(4).sum()
    weekly["rate4"] = roll.hits_doom / roll.tokens * 1e4
    weekly.loc[weekly.index >= "2019-06-01", ["rate4"]].to_csv(RES / "doom_weekly.csv")

    # long-term tone in r/nosurf (monthly mean VADER compound)
    m = d[["sum_compound", "n"]].resample("MS").sum()
    m = m[(m.index >= "2017-01-01") & (m.n >= 300)]
    m["tone"] = m.sum_compound / m.n
    t = (m.index - pd.Timestamp("2017-01-01")).days / 365.25
    b, se = ols_newey_west(np.asarray(t), m.tone.values)
    tone_year = m.groupby(m.index.year).apply(lambda g: g.sum_compound.sum() / g.n.sum())

    out = dict(
        reach=reach.round(4).to_dict("records"),
        reach_sig=int((reach.p < 0.05).sum()), reach_sig_bh=int((reach.p_bh < 0.05).sum()),
        tone=tone.round(4).to_dict("records"),
        tone_sig=int((tone.p < 0.05).sum()), tone_sig_bh=int((tone.p_bh < 0.05).sum()),
        tone_violent_negative=int((violent.effect < 0).sum()), tone_violent_n=int(len(violent)),
        neg=neg.round(4).to_dict("records"), neg_sig_bh=int((neg.p_bh < 0.05).sum()),
        doom_yearly=yearly.per_10k.round(2).to_dict(),
        doom_events=doom_events, doom_placebo_sd=float(np.nanstd(plc)),
        doom_placebo_lo=float(np.nanpercentile(plc, 2.5)), doom_placebo_hi=float(np.nanpercentile(plc, 97.5)),
        nosurf_tone_slope_decade=b * 10, nosurf_tone_ci=[(b - 1.96 * se) * 10, (b + 1.96 * se) * 10],
        nosurf_tone_by_year=tone_year.round(3).to_dict(),
    )
    dump(out, "crises")
    pd.set_option("display.width", 200)
    print(reach[["group", "event", "effect", "p", "p_bh", "z"]].round(3).to_string())
    print(tone[["group", "event", "effect", "p", "p_bh", "z", "placebo_lo", "placebo_hi"]].round(3).to_string())
    print("neg sig BH", out["neg_sig_bh"])
    print(yearly.per_10k.round(2).to_dict())
    print(doom_events, out["doom_placebo_lo"], out["doom_placebo_hi"])
    print("nosurf tone slope/decade", out["nosurf_tone_slope_decade"], out["nosurf_tone_ci"])
    print(out["nosurf_tone_by_year"])


if __name__ == "__main__":
    main()
