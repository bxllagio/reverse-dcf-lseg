"""
STEG 7: Robusthet inför opposition.

1. BEROENDE MELLAN OBSERVATIONER
   Bolagsår samma år delar ränta, riskpremie och konjunktur, och de femåriga
   faktiska tillväxttalen överlappar (2010 och 2011 delar fyra av fem år).
   Därför redovisas, för varje gapmått:
   a) OLS av gapet på perioddummies med standardfel klustrade på BÅDE bolag och år.
   b) Årsmedianer (12 värden): medel per period, t-test på årsvärdena och
      Newey-West (HAC, 4 laggar för den överlappande femårshorisonten).
   Med 12 år och 3 år efter krisen är b) det strängaste testet.

2. SAMMA HORISONT FÖR MARKNAD OCH ANALYTIKER
   Modellen löses om med analytikernas FY1-FY3 som omsättning för år 1-3.
   Implicit g gäller då år 4-10, BORTOM analytikernas horisont, och jämförs med
   faktisk tillväxt år 3 -> 6 efter basåret. Analytikernas egen FY1->FY3-tillväxt
   jämförs med faktisk tillväxt över samma två år.

3. INFLATION
   Den faktiska tillväxten för värderingsåren 2016-2020 innehåller inflationen
   2022-23. Faktisk nominell tillväxt räknas om till "real + förväntad inflation":
       g_justerad = (1 + g_nominell) / (KPI-tillväxt per år) * (1 + 2 %) - 1
   dvs. den faktiska inflationen byts mot Riksbankens mål, som marknaden rimligen
   förväntade sig. Den implicita tillväxten är nominell, så detta är det jämförbara.

Kör efter 05 (baskörningen):  python 07_robustness.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

import config
import model_config as mc
from rdcf.inputs import known_tax_path
from rdcf.model import ev_revenue_model, solve_implied_growth

RES = config.RESULTS_DIR
PERIODS = {"2009–2011": range(2009, 2012), "2012–2019": range(2012, 2020), "2020": range(2020, 2021)}
EXPECTED_INFLATION = 0.02
HAC_LAGS = 4              # huvudval: överlappande femårsfönster ger beroende i minst 4 år
HAC_LAGS_ALT = [2, 3, 5, 6]
MIN_YEARS_FOR_P = 3       # p-värde redovisas bara med minst 3 år i perioden


def period_of(year):
    for p, yrs in PERIODS.items():
        if year in yrs:
            return p
    return None


# ---------------------------------------------------------------------------
# 1. Statistik som tar hänsyn till beroende
# ---------------------------------------------------------------------------
def dependence_robust_tests(df: pd.DataFrame, col: str, label: str) -> pd.DataFrame:
    d = df[["ric", "year", col]].dropna().copy()
    d["period"] = d["year"].map(period_of)
    present = [p for p in PERIODS if (d["period"] == p).any()]       # delgrupper kan sakna en period
    dummies = pd.get_dummies(d["period"]).astype(float)[present]

    rows = []
    # a) två-vägs klustrade standardfel (bolag och år)
    groups = np.column_stack([pd.factorize(d["ric"])[0], pd.factorize(d["year"])[0]])
    # use_t: t-fördelning med G-1 frihetsgrader, G = minsta antalet kluster (12 år), t(11).
    # Cameron & Miller (2015) om få kluster.
    fit = sm.OLS(d[col].values, dummies.values).fit(cov_type="cluster", cov_kwds={"groups": groups},
                                                     use_t=True)
    for i, p in enumerate(present):
        n_years = len(PERIODS[p])
        in_p = d["period"] == p
        rows.append({"mått": label, "period": p, "test": "OLS, kluster bolag + år, t(G-1)",
                     "testad_storhet": "medelvärde bolagsår",
                     "median_bolagsår": d.loc[in_p, col].median(),
                     "skattning": fit.params[i],
                     # ett enda år ger inget meningsfullt klusterstandardfel
                     "p": fit.pvalues[i] if n_years >= MIN_YEARS_FOR_P else np.nan,
                     "n": int(dummies[p].sum()), "kluster_år": n_years})
    fit_all = sm.OLS(d[col].values, np.ones(len(d))).fit(cov_type="cluster", cov_kwds={"groups": groups},
                                                         use_t=True)
    rows.append({"mått": label, "period": "Alla år 2009–2020", "test": "OLS, kluster bolag + år, t(G-1)",
                 "testad_storhet": "medelvärde bolagsår", "median_bolagsår": d[col].median(),
                 "skattning": fit_all.params[0], "p": fit_all.pvalues[0], "n": len(d), "kluster_år": 12})

    # b) årsmedianer
    ym = d.groupby("year")[col].median()
    ydf = pd.DataFrame({"g": ym, "period": [period_of(y) for y in ym.index]})
    for p in PERIODS:
        vals = ydf.loc[ydf["period"] == p, "g"]
        t_p = stats.ttest_1samp(vals, 0).pvalue if len(vals) >= MIN_YEARS_FOR_P else np.nan
        rows.append({"mått": label, "period": p, "test": "årsmedianer, t-test",
                     "testad_storhet": "medel av årsmedianer",
                     "median_bolagsår": d.loc[d["period"] == p, col].median(),
                     "skattning": vals.mean(), "p": t_p, "n": len(vals), "kluster_år": len(vals)})
    # Newey-West bara på hela serien (12 år): per period är det för få observationer
    # B4: t-fördelning (11 frihetsgrader) även för Newey-West. Huvudval 4 laggar, alternativ visas.
    for lags in [HAC_LAGS] + HAC_LAGS_ALT:
        hac = sm.OLS(ydf["g"].values, np.ones(len(ydf))).fit(cov_type="HAC", cov_kwds={"maxlags": lags},
                                                             use_t=True)
        rows.append({"mått": label, "period": "Alla år 2009–2020",
                     "test": f"årsmedianer, Newey-West ({lags} laggar)" + (" [huvudval]" if lags == HAC_LAGS else " [alternativ]"),
                     "testad_storhet": "medel av årsmedianer", "median_bolagsår": d[col].median(),
                     "skattning": hac.params[0], "p": hac.pvalues[0], "n": len(ydf), "kluster_år": len(ydf)})
    tt = stats.ttest_1samp(ydf["g"].values, 0)
    rows.append({"mått": label, "period": "Alla år 2009–2020", "test": "årsmedianer, t-test",
                 "testad_storhet": "medel av årsmedianer", "median_bolagsår": d[col].median(),
                 "skattning": ydf["g"].mean(), "p": tt.pvalue, "n": len(ydf), "kluster_år": len(ydf)})
    # skillnad efter krisen mot lågräntetiden, på årsmedianer
    a = ydf.loc[ydf["period"] == "2009–2011", "g"]
    b = ydf.loc[ydf["period"] == "2012–2019", "g"]
    rows.append({"mått": label, "period": "2009–11 minus 2012–19", "test": "årsmedianer, Welch t-test",
                 "testad_storhet": "skillnad i medel av årsmedianer", "skattning": a.mean() - b.mean(), "p": stats.ttest_ind(a, b, equal_var=False).pvalue,
                 "n": len(a) + len(b), "kluster_år": len(a) + len(b)})
    return pd.DataFrame(rows), ym.rename(label)


# ---------------------------------------------------------------------------
# 2. Analytikerförankrad modell
# ---------------------------------------------------------------------------
def revenue_lookup():
    p = pd.read_csv(config.DATA_DIR / "panel_ifylld.csv")
    return p.set_index(["ric", "fiscal_year"])["revenue"]


def cagr(rev, ric, y0, y1):
    try:
        r0, r1 = rev.loc[(ric, y0)], rev.loc[(ric, y1)]
    except KeyError:
        return np.nan
    if pd.isna(r0) or pd.isna(r1) or r0 <= 0 or r1 <= 0:
        return np.nan
    return (r1 / r0) ** (1 / (y1 - y0)) - 1


def analyst_anchored(base: pd.DataFrame, rev) -> pd.DataFrame:
    ibes = pd.read_csv(config.DATA_DIR / "ibes_revenue_consensus.csv")
    ibes["year"] = pd.to_datetime(ibes["as_of"]).dt.year
    d = base[base["status"] == "ok"].merge(ibes, on=["ric", "year"], how="left")
    out = []
    for r in d.itertuples():
        early = [r.rev_consensus_fy1, r.rev_consensus_fy2, r.rev_consensus_fy3]
        row = {"ric": r.ric, "namn": r.namn, "grupp": r.grupp, "year": r.year}
        if any(pd.isna(x) or x <= 0 for x in early):
            row["status_anchored"] = "saknar_konsensus"
            out.append(row)
            continue
        g, status = solve_implied_growth(
            ev_revenue_model, r.ev_market, mc.SOLVER_BOUNDS,
            R0=r.revenue_base, margin=r.margin, tax=known_tax_path(int(r.year), mc.FORECAST_YEARS),
            s2c=r.s2c, wacc=r.wacc,
            N=mc.FORECAST_YEARS, g_T=mc.TERMINAL_GROWTH, roic_T=mc.TERMINAL_ROIC,
            tau=r.tau_years, capital_release=mc.CAPITAL_RELEASE, early_revenues=early)
        b = int(r.base_fiscal_year)
        row.update({
            "status_anchored": status,
            "implied_after_fy3": g,                                 # år 4-10
            "realized_after_fy3": cagr(rev, r.ric, b + 3, b + 6),   # år 3 -> 6
            "analyst_fy1_fy3": (early[2] / early[0]) ** 0.5 - 1,
            "realized_fy1_fy3": cagr(rev, r.ric, b + 1, b + 3),
        })
        out.append(row)
    a = pd.DataFrame(out)
    a["gap_after_fy3"] = np.where(a["status_anchored"] == "ok",
                                  a["implied_after_fy3"] - a["realized_after_fy3"], np.nan)
    a["analyst_gap_2y"] = a["analyst_fy1_fy3"] - a["realized_fy1_fy3"]
    return a


# ---------------------------------------------------------------------------
# 3. Inflationsjustering
# ---------------------------------------------------------------------------
def inflation_adjusted_gap(base: pd.DataFrame) -> pd.Series:
    k = pd.read_csv(config.DATA_DIR / "kpi_monthly.csv", parse_dates=["Date"])
    kpi = k.groupby(k["Date"].dt.year)["kpi"].mean()        # årsmedel
    H = mc.MAIN_HORIZON

    def adj(r):
        g = r[f"realized_cagr_{H}y"]
        b = r["base_fiscal_year"]
        end = int(r["faktisk_till_ar"]) if pd.notna(r.get("faktisk_till_ar")) else (int(b) + H if pd.notna(b) else None)
        if pd.isna(g) or pd.isna(b) or int(b) not in kpi or end not in kpi or end <= int(b):
            return np.nan
        infl = (kpi[end] / kpi[int(b)]) ** (1 / (end - int(b)))   # samma år som den faktiska tillväxten
        return (1 + g) / infl * (1 + EXPECTED_INFLATION) - 1

    realized_adj = base.apply(adj, axis=1)
    return base["implied_growth"] - realized_adj, realized_adj


def main():
    base = pd.read_csv(RES / "implied_growth_long.csv")
    ok = base[base["status"] == "ok"].copy()
    rev = revenue_lookup()

    anchored = analyst_anchored(base, rev)
    ok["gap_inflation_adj"], ok["realized_inflation_adj"] = inflation_adjusted_gap(ok)

    tests, yearly = [], []
    for df, col, label in [
        (ok, "gap", "Bas: implicit − faktisk 5 år"),
        (ok, "gap_inflation_adj", "Inflationsjusterad: implicit − faktisk 5 år"),
        (anchored, "gap_after_fy3", "Analytikerförankrad: implicit år 4–10 − faktisk år 3–6"),
        (anchored, "analyst_gap_2y", "Analytiker FY1→FY3 − faktisk samma 2 år"),
    ]:
        t, y = dependence_robust_tests(df, col, label)
        tests.append(t)
        yearly.append(y)
    tests = pd.concat(tests, ignore_index=True)
    yearly = pd.concat(yearly, axis=1)

    pd.set_option("display.width", 230)
    show = tests.copy()
    show["skattning"] = show["skattning"].map(lambda v: f"{v:+.1%}")
    show["p"] = show["p"].map(lambda v: "-" if pd.isna(v) else f"{v:.3f}")
    print(show.to_string(index=False))
    print("\nÅrsmedianer:")
    print(yearly.map(lambda v: f"{v:+.1%}").to_string())
    print("\nAnalytikerförankrad status:", anchored["status_anchored"].value_counts().to_dict())

    with pd.ExcelWriter(RES / "robusthet.xlsx", engine="openpyxl") as xw:
        tests.to_excel(xw, sheet_name="test", index=False)
        yearly.to_excel(xw, sheet_name="arsmedianer")
        anchored.to_excel(xw, sheet_name="analytikerforankrad", index=False)
        ok[["ric", "namn", "year", "implied_growth", f"realized_cagr_{mc.MAIN_HORIZON}y",
            "realized_inflation_adj", "gap", "gap_inflation_adj"]].to_excel(
            xw, sheet_name="inflationsjusterad", index=False)
    print(f"\nSparat i {RES / 'robusthet.xlsx'}")


if __name__ == "__main__":
    main()
