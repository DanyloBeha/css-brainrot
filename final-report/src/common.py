"""Shared paths, palette, chart style and small statistics helpers for the final report."""
from contextlib import contextmanager
from pathlib import Path
import json

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ROOT = Path(__file__).resolve().parents[2]
EDA = ROOT / "exploratory-data-analysis"
DATA = EDA / "data"
AGG = DATA / "aggregates"
DERIVED = DATA / "derived"
PROCESSED = DATA / "processed"
FONTS = EDA / "fonts"

REPORT = ROOT / "final-report"
FIG = REPORT / "figures"
RES = REPORT / "results"
VAL = REPORT / "validation"
for p in (FIG, RES, VAL):
    p.mkdir(exist_ok=True)

# ---- one palette for the whole report ---------------------------------------------------------------------------
INK, MUTED, FAINT, GRID = "#1c1c1c", "#6f6f6f", "#a3a3a3", "#e8e8e8"
# colour-blind safe palette (all pairs checked on a light surface): short-form = warm reds, long-form = violets
SUB_COLOR = {"memes": "#A82E3C", "teenagers": "#E8575F", "books": "#8E7BE0",
             "explainlikeimfive": "#4A4DA6", "todayilearned": "#E9A23B", "nosurf": "#10A38E"}
SUB_LABEL = {"memes": "r/memes", "teenagers": "r/teenagers", "books": "r/books",
             "explainlikeimfive": "r/explainlikeimfive", "todayilearned": "r/todayilearned", "nosurf": "r/nosurf"}
ORDER = ["memes", "teenagers", "books", "explainlikeimfive", "todayilearned", "nosurf"]
GROUP_OF = {"memes": "short_form", "teenagers": "short_form", "books": "long_form",
            "explainlikeimfive": "long_form", "todayilearned": "baseline", "nosurf": "reflective"}
GROUP_COLOR = {"short_form": "#C9404B", "long_form": "#4A4DA6", "baseline": "#E9A23B", "reflective": "#10A38E"}
GROUP_LABEL = {"short_form": "Short-form (r/memes, r/teenagers)", "long_form": "Long-form (r/books, r/ELI5)",
               "baseline": "Baseline (r/todayilearned)", "reflective": "Reflective (r/nosurf)"}
TEXT_TONE = {"#E9A23B": "#B87A14", "#10A38E": "#0A7566"}  # darker variants for text on white
HIGHLIGHT, NEUTRAL = "#A82E3C", "#c9c9c9"

EVENTS = {"COVID-19 declared a pandemic": "2020-03-11", "Russia's full-scale invasion of Ukraine": "2022-02-24",
          "Hamas attack / Gaza war": "2023-10-07", "Assassination of Charlie Kirk": "2025-09-10"}
EVENT_SHORT = {"COVID-19 pandemic declared": "COVID-19", "Russia full-scale invasion of Ukraine": "Ukraine invasion",
               "Hamas attack / Gaza war begins": "Gaza war", "Assassination of Charlie Kirk": "Kirk killing"}

_FONTS_DONE = []


def register_jost():
    if _FONTS_DONE:
        return
    for w, f in {300: "Light", 400: "Medium", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold"}.items():
        path = FONTS / f"Jost-{f}.ttf"
        if path.exists():
            fm.fontManager.ttflist.append(fm.FontEntry(fname=str(path), name="Jost", style="normal", variant="normal",
                                                       weight=w, stretch="normal", size="scalable"))
    _FONTS_DONE.append(True)


@contextmanager
def style():
    register_jost()
    rc = {"font.family": "Jost", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "axes.labelsize": 9.5,
          "axes.labelweight": 500, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 9, "ytick.labelsize": 9,
          "xtick.major.size": 0, "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False,
          "axes.spines.left": False, "axes.spines.bottom": False, "axes.grid": True, "grid.color": GRID,
          "grid.linewidth": 0.7, "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": "white",
          "legend.frameon": False, "legend.fontsize": 9, "pdf.fonttype": 42, "savefig.dpi": 300}
    with plt.rc_context(rc):
        yield


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.04)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", pad_inches=0.04, dpi=160)
    plt.close(fig)


def dump(obj, name):
    (RES / f"{name}.json").write_text(json.dumps(obj, indent=2, default=float), encoding="utf-8")


# ---- statistics helpers --------------------------------------------------------------------------------------------
def ols_newey_west(t, y, lag=12):
    """OLS slope of y on t with a Newey-West (HAC, Bartlett kernel) standard error."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    X = np.column_stack([np.ones_like(t), t])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    xu = X * u[:, None]
    S = xu.T @ xu
    for L in range(1, min(lag, len(t) - 1) + 1):
        w = 1 - L / (lag + 1)
        G = xu[L:].T @ xu[:-L]
        S += w * (G + G.T)
    XtX_inv = np.linalg.inv(X.T @ X)
    V = XtX_inv @ S @ XtX_inv
    return beta[1], np.sqrt(V[1, 1])


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan, np.nan
    p = k / n
    d = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / d
    return p, c - h, c + h


def spearman_boot(x, y, n_boot=4000, seed=7):
    """Spearman rho with a percentile bootstrap 95% CI and the usual p-value."""
    from scipy import stats
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = ~(np.isnan(x) | np.isnan(y))
    x, y = x[m], y[m]
    rho, p = stats.spearmanr(x, y)
    rng = np.random.default_rng(seed)
    rx, ry = stats.rankdata(x), stats.rankdata(y)
    idx = rng.integers(0, len(x), (n_boot, len(x)))
    boots = np.array([stats.spearmanr(x[i], y[i])[0] for i in idx])
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    return dict(rho=float(rho), lo=float(lo), hi=float(hi), p=float(p), n=int(len(x)))


def bh(pvals):
    """Benjamini-Hochberg adjusted p-values."""
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    adj = np.empty(n)
    cummin = 1.0
    for rank, i in reversed(list(enumerate(order, start=1))):
        cummin = min(cummin, p[i] * n / rank)
        adj[i] = cummin
    return adj
