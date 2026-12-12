"""
STEG 14: Persistens. Är pessimismen bestående? AR(1) i panel.

    gap(i, t) = a + ρ·gap(i, t−1) + e

Skattas med OLS på bolagsår där samma bolag har ett gap både år t och t−1.
Standardfel klustrade på bolag och år.

Två varianter:
  1. Gapet (implicit minus faktisk 5-årig tillväxt).
  2. Bara den implicita tillväxten. Viktigt eftersom gapets faktiska del överlappar:
     femårsperioderna för år t och t−1 delar fyra år, så ρ för gapet blir högt
     delvis av ren konstruktion. Den implicita tillväxten har ingen sådan överlappning.

OBS: 12 år per bolag är kort. Skattningen av ρ i korta paneler är dessutom
nedåtsnedvriden (Nickell-bias) om man lägger till bolagseffekter, så de används inte här.

Sparar teknik/mellanresultat/persistens.xlsx och 5_uppsats/figurer/fig7_persistence.png.
Kör:  python 2_kod/14_persistens.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

import config


def lagged(base, col):
    d = base[["ric", "namn", "year", col]].dropna().sort_values(["ric", "year"])
    d["lag"] = d.groupby("ric")[col].shift(1)
    d = d[d.groupby("ric")["year"].diff() == 1].dropna(subset=["lag"])
    return d


def ar1(d, col):
    X = sm.add_constant(d[["lag"]])
    groups = np.column_stack([pd.factorize(d["ric"])[0], pd.factorize(d["year"])[0]])
    r = sm.OLS(d[col], X).fit(cov_type="cluster", cov_kwds={"groups": groups})
    ci = r.conf_int().loc["lag"]
    return {"rho": r.params["lag"], "se": r.bse["lag"], "p": r.pvalues["lag"], "ci_lo": ci[0], "ci_hi": ci[1],
            "konstant": r.params["const"], "R2": r.rsquared, "n": int(r.nobs), "bolag": d["ric"].nunique()}


def main():
    base = pd.read_csv(config.RESULTS_DIR / "implied_growth_long.csv")
    base = base[base["status"] == "ok"]
    rows, data = [], {}
    for col, name in [("gap", "Gap (implicit minus faktisk 5 år)"),
                      ("implied_growth", "Implicit tillväxt (ingen överlappning)")]:
        d = lagged(base, col)
        data[col] = d
        r = ar1(d, col)
        rows.append({"Variabel": name, "Persistens ρ (lutning)": r["rho"], "Standardfel (klustrade)": r["se"],
                     "p-värde (ρ = 0)": r["p"], "Nedre 95 %": r["ci_lo"], "Övre 95 %": r["ci_hi"],
                     "R²": r["R2"], "Antal bolagsår": r["n"], "Antal bolag": r["bolag"]})
    res = pd.DataFrame(rows)
    out = config.RESULTS_DIR / "persistens.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        res.to_excel(xw, sheet_name="ar1", index=False)
        data["gap"].rename(columns={"lag": "gap_foregaende_ar"}).to_excel(xw, sheet_name="data_gap", index=False)
    figure(data["gap"], res.iloc[0])
    pd.set_option("display.width", 200)
    print(res.round(3).to_string(index=False))
    print(f"\nSparat: {out}")


def figure(d, r):
    BLUE, INK, INK2, GRIDC = "#2a78d6", "#0b0b0b", "#52514e", "#e4e3df"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": GRIDC, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.grid": True, "grid.color": GRIDC, "axes.axisbelow": True})
    pct = plt.FuncFormatter(lambda v, _: f"{round(v * 100) + 0:.0f}%".replace("-", "−"))
    fig, ax = plt.subplots(figsize=(6.5, 5))
    ax.scatter(d["lag"], d["gap"], s=16, color=BLUE, alpha=0.5, linewidths=0)
    xs = np.linspace(d["lag"].min(), d["lag"].max(), 10)
    ax.plot(xs, r["Persistens ρ (lutning)"] * xs + (d["gap"].mean() - r["Persistens ρ (lutning)"] * d["lag"].mean()),
            color=INK, lw=2)
    ax.axhline(0, color=INK2, lw=1); ax.axvline(0, color=INK2, lw=1)
    ax.xaxis.set_major_formatter(pct); ax.yaxis.set_major_formatter(pct)
    ax.set_xlabel("Gap in the previous year")
    ax.set_ylabel("Gap this year")
    rho = f"{r['Persistens ρ (lutning)']:.2f}"
    ax.set_title(f"Persistence: the gap against the same firm's gap a year earlier (slope {rho})",
                 loc="left", fontweight="bold", fontsize=10)
    fig.savefig(config.FIGURE_DIR / "fig7_persistence.png", dpi=200, bbox_inches="tight", facecolor="white", metadata=config.PNG_METADATA)
    plt.close(fig)


if __name__ == "__main__":
    main()
