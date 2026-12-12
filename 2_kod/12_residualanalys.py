"""
STEG 12: Residualanalys av modell (3) i steg 11.

  - Breusch–Pagan: är residualernas spridning olika stor för olika bolagsår?
    (heteroskedasticitet)
  - Durbin–Watson inom bolag: hänger ett bolags residual ihop med samma bolags
    residual året innan? Beräknas bara på på varandra följande år för samma bolag.
    Värde nära 2 = ingen autokorrelation, under 2 = positiv.
  - Runs-test inom bolag (Wald–Wolfowitz): byter residualen tecken (+/−) mer sällan
    än slumpen skulle ge? Antalet "runs" summeras över bolag och jämförs med
    förväntat antal under slump.
  - Residualplottar: residual mot skattat värde, residual per år, och residual
    mot föregående års residual för samma bolag.

Sparar teknik/mellanresultat/residualanalys.xlsx och figurer i 5_uppsats/figurer/.
Kör:  python 2_kod/12_residualanalys.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan

import config
from rdcf.ekonometri import fit, model3_vars, regression_data

BLUE, INK, INK2, GRID = "#2a78d6", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
    "savefig.dpi": 200, "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left",
})
PCT = mticker.FuncFormatter(lambda v, _: f"{round(v * 100) + 0:.0f} %".replace("-", "−"))


def within_firm_pairs(s):
    """Residual och föregående års residual för samma bolag (bara på varandra följande år)."""
    s = s.sort_values(["ric", "year"])
    prev = s.groupby("ric")["resid"].shift(1)
    consecutive = s.groupby("ric")["year"].diff() == 1
    return s.loc[consecutive, "resid"], prev[consecutive]


def durbin_watson_within(s):
    e, e_prev = within_firm_pairs(s)
    return ((e - e_prev) ** 2).sum() / (s["resid"] ** 2).sum(), len(e)


def runs_test_within(s):
    """Wald–Wolfowitz runs-test, summerat över bolag (tecken på residualen)."""
    obs = exp = var = 0.0
    for _, g in s.sort_values(["ric", "year"]).groupby("ric"):
        signs = np.sign(g["resid"].values)
        signs = signs[signs != 0]
        n1, n2 = (signs > 0).sum(), (signs < 0).sum()
        n = n1 + n2
        if n1 == 0 or n2 == 0 or n < 2:
            continue
        obs += 1 + (np.diff(signs) != 0).sum()
        exp += 2 * n1 * n2 / n + 1
        var += 2 * n1 * n2 * (2 * n1 * n2 - n) / (n ** 2 * (n - 1))
    z = (obs - exp) / np.sqrt(var)
    return obs, exp, z, 2 * stats.norm.sf(abs(z))


def plots(s):
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    ax = axes[0]
    ax.scatter(s["fitted"], s["resid"], s=14, color=BLUE, alpha=0.5, linewidths=0)
    ax.axhline(0, color=INK2, linewidth=1)
    ax.set_xlabel("Fitted gap")
    ax.set_ylabel("Residual")
    ax.set_title("Residuals against fitted values")
    ax.xaxis.set_major_formatter(PCT); ax.yaxis.set_major_formatter(PCT)

    ax = axes[1]
    years = sorted(s["year"].unique())
    ax.boxplot([s.loc[s["year"] == y, "resid"] for y in years], positions=years, widths=0.6,
               patch_artist=True, boxprops=dict(facecolor="#d6e4f5", edgecolor=BLUE),
               medianprops=dict(color=INK), whiskerprops=dict(color=INK2), capprops=dict(color=INK2),
               flierprops=dict(marker="o", markersize=3, markerfacecolor=INK2, markeredgecolor="none"))
    ax.axhline(0, color=INK2, linewidth=1)
    ax.set_xticks(years); ax.set_xticklabels([str(y)[2:] for y in years])
    ax.set_xlabel("Valuation year (20xx)")
    ax.set_title("Residuals by year")
    ax.yaxis.set_major_formatter(PCT)

    ax = axes[2]
    e, e_prev = within_firm_pairs(s)
    ax.scatter(e_prev, e, s=14, color=BLUE, alpha=0.5, linewidths=0)
    b = np.polyfit(e_prev, e, 1)
    xs = np.linspace(e_prev.min(), e_prev.max(), 10)
    ax.plot(xs, b[0] * xs + b[1], color=INK, linewidth=2)
    ax.xaxis.set_major_locator(mticker.MultipleLocator(0.2))
    ax.set_xlabel("Residual in the previous year (same firm)")
    ax.set_ylabel("Residual")
    ax.set_title(f"Year-to-year dependence (slope {b[0]:.2f})")
    ax.xaxis.set_major_formatter(PCT); ax.yaxis.set_major_formatter(PCT)

    fig.suptitle("Residual analysis of regression model (3)", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    out = config.FIGURE_DIR / "fig5_residuals.png"
    fig.savefig(out, bbox_inches="tight", facecolor="white", metadata=config.PNG_METADATA)
    plt.close(fig)
    return out, b[0]


def main():
    d = regression_data()
    xvars = model3_vars(d)
    res, s = fit(d, xvars, "nonrobust")
    s = s.copy()
    s["resid"], s["fitted"] = res.resid, res.fittedvalues

    lm, lm_p, f, f_p = het_breuschpagan(res.resid, res.model.exog)
    dw, n_pairs = durbin_watson_within(s)
    e, e_prev = within_firm_pairs(s)
    rho = np.corrcoef(e, e_prev)[0, 1]
    runs_obs, runs_exp, z, runs_p = runs_test_within(s)
    fig, slope = plots(s)

    tests = pd.DataFrame([
        {"Test": "Breusch–Pagan (heteroskedasticitet)", "Teststorhet": lm, "p-värde": lm_p,
         "Tolkning": "p under 0,05: spridningen skiljer sig mellan bolagsår, vanliga standardfel blir fel."},
        {"Test": "Durbin–Watson inom bolag", "Teststorhet": dw, "p-värde": np.nan,
         "Tolkning": "Nära 2 = ingen autokorrelation. Under 2 = ett bolags residualer hänger ihop över tid."},
        {"Test": "Korrelation med föregående års residual (samma bolag)", "Teststorhet": rho, "p-värde": np.nan,
         "Tolkning": f"Beräknad på {n_pairs} par av på varandra följande år."},
        {"Test": "Runs-test inom bolag (z-värde)", "Teststorhet": z, "p-värde": runs_p,
         "Tolkning": f"Observerade runs {runs_obs:.0f} mot förväntade {runs_exp:.1f}. Färre än förväntat = residualerna har samma tecken flera år i rad."},
    ])
    out = config.RESULTS_DIR / "residualanalys.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        tests.to_excel(xw, sheet_name="test", index=False)
        s[["ric", "namn", "year", "gap", "fitted", "resid"]].to_excel(xw, sheet_name="residualer", index=False)
    pd.set_option("display.width", 200)
    print(tests.drop(columns="Tolkning").round(4).to_string(index=False))
    print(f"\nSparat: {out}\nFigur: {fig}")


if __name__ == "__main__":
    main()
