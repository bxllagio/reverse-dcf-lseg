"""
STEG 10: Figurer till uppsatsen (PNG, svenska rubriker).

Läser detaljfilerna i teknik/mellanresultat/ och sparar i 5_uppsats/figurer/:
  fig1_gap_by_year.png                medianens gap per år
  fig2_implied_vs_realized.png        implicit och faktisk tillväxt per år
  fig3_samples.png                    gap per år: point-in-time mot gamla urvalet
  fig4_sensitivity.png                gap per period under olika antaganden
Figurerna har engelska titlar, axlar och förklaringar och inget figurnummer i bilden.
Inga beräkningar i modellen ändras här.

Kör:  python 2_kod/10_figurer.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

import config

DET = config.RESULTS_DIR
FIG = config.FIGURE_DIR
FIG.mkdir(parents=True, exist_ok=True)

# Palett (validerad referenspalett, de tre första kategorifärgerna) och textfärger
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
YEARS = list(range(2009, 2021))
PERIODS = [("2009–2011", range(2009, 2012)), ("2012–2019", range(2012, 2020)), ("2020", range(2020, 2021))]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.dpi": 100, "savefig.dpi": 200,
    "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left",
})
PCT = mticker.FuncFormatter(lambda v, _: f"{round(v * 100) + 0:.0f}%".replace("-", "−"))  # + 0 tar bort "−0"


def pct_label(v):
    return f"{v * 100:+.1f}%".replace("-", "−")


def base_ok():
    d = pd.read_csv(DET / "implied_growth_long.csv")
    return d[d["status"] == "ok"]


def period_shading(ax):
    ax.axvspan(2008.5, 2011.5, color="#f3f2ee", zorder=0)
    ax.axvspan(2019.5, 2020.5, color="#f3f2ee", zorder=0)
    for x, t in [(2010, "Post-crisis"), (2015.5, "Low interest rates"), (2020, "Covid")]:
        ax.text(x, 1.01, t, transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                fontsize=9, color=INK2)


def save(fig, name):
    fig.savefig(FIG / name, bbox_inches="tight", facecolor="white", metadata=config.PNG_METADATA)
    plt.close(fig)
    print("Saved:", FIG / name)


def fig1(ok):
    g = ok.groupby("year")["gap"].median().reindex(YEARS)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    period_shading(ax)
    ax.bar(g.index, g.values, width=0.62, color=BLUE, zorder=2)
    ax.axhline(0, color=INK2, linewidth=1)
    for x, v in g.items():
        ax.text(x, v + (0.004 if v >= 0 else -0.004), pct_label(v), ha="center",
                va="bottom" if v >= 0 else "top", fontsize=8, color=INK2)
    ax.set_ylim(g.min() - 0.012, g.max() + 0.014)
    ax.yaxis.set_major_locator(mticker.MultipleLocator(0.02))
    ax.yaxis.set_major_formatter(PCT)
    ax.set_xticks(YEARS)
    ax.set_ylabel("Gap (median)")
    ax.set_xlabel("Valuation date (31 December)")
    ax.set_title("Market-implied minus realized revenue growth by year", pad=22)
    fig.text(0.0, -0.09, "Negative gap: firms grew faster than the market value implied (the market was pessimistic). "
             "Realized growth = five-year annual revenue growth. Median of all firm-years with a solution.",
             fontsize=8, color=INK2, ha="left", wrap=True)
    save(fig, "fig1_gap_by_year.png")


def fig2(ok):
    m = ok.groupby("year")[["implied_growth", "realized_cagr_5y"]].median().reindex(YEARS)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    period_shading(ax)
    for col, color, name in [("implied_growth", BLUE, "Market-implied growth"),
                             ("realized_cagr_5y", ORANGE, "Realized growth (5 years)")]:
        ax.plot(m.index, m[col], color=color, linewidth=2, marker="o", markersize=6,
                markeredgecolor="white", markeredgewidth=1.5, label=name, zorder=3)
        ax.text(2020.25, m[col].iloc[-1], name, color=INK, fontsize=9, va="center")
    ax.axhline(0, color=INK2, linewidth=1)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_xticks(YEARS)
    ax.set_xlim(2008.5, 2022.6)
    ax.set_ylabel("Annual revenue growth (median)")
    ax.set_xlabel("Valuation date (31 December)")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    ax.set_title("Market-implied and realized revenue growth", pad=22)
    save(fig, "fig2_implied_vs_realized.png")


def fig3(ok):
    """Gap per år i point-in-time-urvalet och i det gamla urvalet (dagens storbolag)."""
    old = pd.read_csv(config.MELLANRESULTAT_DIR / "gammalt" / "implied_growth_long.csv")
    old = old[old["status"] == "ok"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    period_shading(ax)
    for d, color, name in [(ok, BLUE, "Point-in-time sample (main)"), (old, ORANGE, "Current constituents (comparison)")]:
        s = d.groupby("year")["gap"].median().reindex(YEARS)
        label = f"{name}, {d['ric'].nunique()} firms"
        ax.plot(s.index, s.values, color=color, linewidth=2, marker="o", markersize=6,
                markeredgecolor="white", markeredgewidth=1.5, label=label, zorder=3)
    ax.axhline(0, color=INK2, linewidth=1)
    ax.yaxis.set_major_locator(mticker.MultipleLocator(0.04))
    ax.yaxis.set_major_formatter(PCT)
    ax.set_xticks(YEARS)
    ax.set_xlim(2008.5, 2020.5)
    ax.set_ylabel("Gap (median)")
    ax.set_xlabel("Valuation date (31 December)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, fontsize=9)
    ax.set_title("Gap by year in the two samples", pad=22)
    fig.text(0.0, -0.13, "Point-in-time: all firms on Nasdaq Stockholm Large Cap at each year-end according to Nasdaq's lists.",
             fontsize=8, color=INK2, ha="left")
    save(fig, "fig3_samples.png")


def fig4(ok):
    variants = [("Base case (yearly PwC premium)", ok, "gap")]
    for sfx, name in [("_mrp_fast_6pct", "Fixed 6% risk premium"), ("_rf_golv_2pct", "2% floor on risk-free rate"),
                      ("_utan_B", "Excluding group B"), ("_horisont_5", "5-year forecast horizon"),
                      ("_roic_hist", "Historical ROIC in terminal value")]:
        d = pd.read_csv(DET / f"implied_growth_long{sfx}.csv")
        variants.append((name, d[d["status"] == "ok"], "gap"))
    infl = pd.read_excel(DET / "robusthet.xlsx", sheet_name="inflationsjusterad")
    variants.append(("Inflation set to 2% target", infl, "gap_inflation_adj"))

    fig, ax = plt.subplots(figsize=(8, 4.4))
    ys = list(range(len(variants)))[::-1]
    offsets = {"2009–2011": 0.18, "2012–2019": 0.0, "2020": -0.18}
    for (pname, yrs), color in zip(PERIODS, [BLUE, ORANGE, AQUA]):
        xs = [d[d["year"].isin(yrs)][col].median() for _, d, col in variants]
        ax.scatter(xs, [y + offsets[pname] for y in ys], s=75, color=color, edgecolor="white",
                   linewidth=1.5, zorder=3, label=pname)
    ax.axvline(0, color=INK2, linewidth=1)
    ax.set_yticks(ys)
    ax.set_yticklabels([v[0] for v in variants])
    ax.xaxis.set_major_formatter(PCT)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Gap (median): negative = market pessimistic")
    ax.legend(title="Period", loc="upper right", frameon=False, fontsize=9, title_fontsize=9)
    ax.set_title("Sensitivity analysis: median gap by period under alternative assumptions", pad=12)
    save(fig, "fig4_sensitivity.png")


def main():
    ok = base_ok()
    fig1(ok)
    fig2(ok)
    fig3(ok)
    fig4(ok)


if __name__ == "__main__":
    main()
