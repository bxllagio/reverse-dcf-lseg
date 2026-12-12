"""
STEG 6: Periodanalys, statistiska test och jämförelse med analytiker (I/B/E/S).

Läser results/implied_growth_long*.csv (från 05) och data/ibes_revenue_consensus.csv.
Sparar results/periodanalys.xlsx och results/periodanalys.csv.

A. Gap = implicit tillväxt - faktisk 5-årig tillväxt, per period och körning:
   antal, median, medel, andel optimistiska, t-test och Wilcoxon (H0: gap = 0).
   OBS: samma bolag förekommer flera år, så observationerna är inte oberoende och
   p-värdena på bolagsårsnivå är för optimistiska. Därför testas även bolagens
   GENOMSNITTLIGA gap (ett tal per bolag), vilket är ett striktare test.

B. Analytiker (oberoende av WACC-antaganden). Per 31 dec år t är FY1 det år som
   just slutat (konsensus ≈ utfall), så analytikernas tillväxt är
       g_analytiker = (FY3 / FY1)^(1/2) - 1          (år t -> t+2)
   och jämförs med faktisk tillväxt över SAMMA år:
       g_faktisk_2 = (R_{t+2} / R_t)^(1/2) - 1
   samt med marknadens implicita tillväxt.

Kör:  python 06_period_analysis.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import numpy as np
import pandas as pd
from scipy import stats

import config
import model_config as mc

RES = config.RESULTS_DIR
RUNS = {"bas (PwC-premie)": "", "utan grupp B": "_utan_B",
        "räntegolv 2 %": "_rf_golv_2pct", "fast premie 6 %": "_mrp_fast_6pct"}
PERIODS = {"2009–2011 efter finanskrisen": range(2009, 2012),
           "2012–2019 lågräntetiden": range(2012, 2020),
           "2020 covid": range(2020, 2021),
           "Alla år 2009–2020": range(2009, 2021)}
TRIM = 0.05   # trunkera 5 % i varje ände för det trunkerade medelvärdet


def describe(x: pd.Series) -> dict:
    x = x.dropna()
    n = len(x)
    out = {"n": n, "median": x.median(), "medel": x.mean(),
           "medel_trunkerat": stats.trim_mean(x, TRIM) if n else np.nan,
           "andel_optimistisk": (x > 0).mean() if n else np.nan}
    out["p_ttest"] = stats.ttest_1samp(x, 0).pvalue if n > 2 else np.nan
    out["p_wilcoxon"] = stats.wilcoxon(x).pvalue if n > 2 else np.nan
    return out


def gap_table() -> pd.DataFrame:
    rows = []
    for run, sfx in RUNS.items():
        f = RES / f"implied_growth_long{sfx}.csv"
        if not f.exists():
            continue
        d = pd.read_csv(f)
        ok = d[d["status"] == "ok"]
        for per, yrs in PERIODS.items():
            sub = ok[ok["year"].isin(yrs)]
            rows.append({"körning": run, "period": per, "nivå": "bolagsår",
                         "bortfall": int((~d["status"].eq("ok") & d["year"].isin(yrs)).sum()),
                         **describe(sub["gap"])})
            firm_mean = sub.groupby("ric")["gap"].mean()
            rows.append({"körning": run, "period": per, "nivå": "bolagsmedel",
                         "bortfall": np.nan, **describe(firm_mean)})
    return pd.DataFrame(rows)


def analyst_table():
    ibes = pd.read_csv(config.DATA_DIR / "ibes_revenue_consensus.csv")
    ibes["year"] = pd.to_datetime(ibes["as_of"]).dt.year
    ibes["g_analytiker"] = (ibes["rev_consensus_fy3"] / ibes["rev_consensus_fy1"]) ** 0.5 - 1

    panel = pd.read_csv(config.DATA_DIR / "panel_ifylld.csv").set_index(["ric", "fiscal_year"])["revenue"]
    base = pd.read_csv(RES / "implied_growth_long.csv")
    # Bara bolagsår i valt urval. FY1 = basåret + 1 (även för brutna räkenskapsår), FY3 = basåret + 3.
    ibes = ibes.merge(base[["ric", "year", "base_fiscal_year"]], on=["ric", "year"], how="inner")

    def realized2(r):
        if pd.isna(r.base_fiscal_year):
            return np.nan
        b = int(r.base_fiscal_year)
        try:
            r1, r3 = panel.loc[(r.ric, b + 1)], panel.loc[(r.ric, b + 3)]
        except KeyError:
            return np.nan
        return (r3 / r1) ** 0.5 - 1 if r1 > 0 and r3 > 0 else np.nan

    ibes["g_faktisk_2ar"] = [realized2(r) for r in ibes.itertuples()]
    d = ibes.merge(base[["ric", "year", "status", "implied_growth"]], on=["ric", "year"], how="left")
    d["analytiker_minus_faktisk"] = d["g_analytiker"] - d["g_faktisk_2ar"]
    d["marknad_minus_analytiker"] = np.where(d["status"] == "ok",
                                             d["implied_growth"] - d["g_analytiker"], np.nan)

    rows = []
    for per, yrs in PERIODS.items():
        sub = d[d["year"].isin(yrs)]
        for col, label in [("analytiker_minus_faktisk", "analytiker − faktisk (2 år)"),
                           ("marknad_minus_analytiker", "marknad (implicit) − analytiker")]:
            rows.append({"jämförelse": label, "period": per, **describe(sub[col])})
    return pd.DataFrame(rows), d


def main():
    gaps = gap_table()
    analyst, analyst_detail = analyst_table()

    pct = ["median", "medel", "medel_trunkerat", "andel_optimistisk"]
    show = gaps[gaps["nivå"] == "bolagsår"].copy()
    for c in pct:
        show[c] = show[c].map(lambda v: f"{v:+.1%}" if c != "andel_optimistisk" else f"{v:.0%}")
    for c in ["p_ttest", "p_wilcoxon"]:
        show[c] = show[c].map(lambda v: f"{v:.3f}")
    pd.set_option("display.width", 220)
    print("A. GAP = implicit − faktisk 5-årig tillväxt (bolagsår)\n")
    print(show.drop(columns="nivå").to_string(index=False))

    a = analyst.copy()
    for c in pct:
        a[c] = a[c].map(lambda v: f"{v:+.1%}" if c != "andel_optimistisk" else f"{v:.0%}")
    for c in ["p_ttest", "p_wilcoxon"]:
        a[c] = a[c].map(lambda v: f"{v:.3f}")
    print("\nB. ANALYTIKER (oberoende av WACC)\n")
    print(a.to_string(index=False))

    with pd.ExcelWriter(RES / "periodanalys.xlsx", engine="openpyxl") as xw:
        gaps.to_excel(xw, sheet_name="gap_per_period", index=False)
        analyst.to_excel(xw, sheet_name="analytiker_per_period", index=False)
        analyst_detail.to_excel(xw, sheet_name="analytiker_bolagsar", index=False)
    gaps.to_csv(RES / "periodanalys.csv", index=False)
    print(f"\nSparat i {RES / 'periodanalys.xlsx'}")


if __name__ == "__main__":
    main()
