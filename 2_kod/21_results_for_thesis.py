"""
STEG 21: Resultatsammanfattning på engelska för uppsatsen, ordnad efter forskningsfrågorna.

Skapar 5_uppsats/RESULTS_FOR_THESIS.md. Alla siffror läses ur resultatfilerna (inga
handskrivna tal). Point-in-time-urvalet först, det gamla urvalet som jämförelse.

Kör efter steg 05-20:  python 2_kod/21_results_for_thesis.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import importlib.util
from datetime import date

import numpy as np
import pandas as pd

import config
import model_config as mc

spec = importlib.util.spec_from_file_location("summ", config.CODE_DIR / "09_sammanfattning.py")
summ = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summ)

M = config.MELLANRESULTAT_DIR
OUT = config.BASE_DIR / "5_uppsats" / "RESULTS_FOR_THESIS.md"
H = mc.MAIN_HORIZON
P_CL, P_YT, P_NW = summ.P_STATS
PERIOD_EN = {"2009–2011": "2009–2011 (post-crisis)", "2012–2019": "2012–2019 (low interest rates)",
             "2020": "2020 (covid)", "Alla år": "All years 2009–2020"}
FIG = {1: "fig1_gap_by_year.png", 2: "fig2_implied_vs_realized.png", 3: "fig3_samples.png",
       4: "fig4_sensitivity.png", 5: "fig5_residuals.png", 6: "fig6_portfolios.png", 7: "fig7_persistence.png"}


def pc(v, plus=True, dec=1):
    if v is None or pd.isna(v):
        return "n/a"
    return f"{v * 100:+.{dec}f}%".replace("-", "−") if plus else f"{v * 100:.{dec}f}%"


def pv(v):
    if v is None or pd.isna(v):
        return "n/a"
    return "< 0.001" if v < 0.001 else f"{v:.3f}"


def fig(n):
    return f"Figure: `5_uppsats/figurer/{FIG[n]}`"


def load(urval, tag=""):
    d = pd.read_csv(M / urval / f"implied_growth_long{'_' + tag if tag else ''}.csv")
    return d, d[d["status"] == "ok"]


def md_table(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def period_table(ok, label):
    t = summ.stats_rows(ok, "gap", label)
    rows = []
    for key, en in PERIOD_EN.items():
        r = t[t["Period"].str.startswith(key)].iloc[0]
        rows.append({"Period": en, "Firm-years": int(r["Antal bolagsår"]), "Median gap": pc(r["Median"]),
                     "Mean gap": pc(r["Medelvärde"]), "Mean of yearly medians": pc(r["Medel av årsmedianer"]),
                     "p, clustered t(11)": pv(r[P_CL]), "p, Newey–West (4 lags)": pv(r[P_NW]),
                     "p, t-test on yearly medians": pv(r[P_YT])})
    diff = t[t["Period"].str.startswith("Skillnad")].iloc[0]
    return pd.DataFrame(rows), diff


def main():
    pit_all, pit = load("pit")
    old_all, old = load("gammalt")
    pitlist = pd.read_excel(config.PIT_FILE, sheet_name="urval")
    till = pd.read_excel(M / "pit" / "tillagg.xlsx", sheet_name=None)
    till_old = pd.read_excel(M / "gammalt" / "tillagg.xlsx", sheet_name=None)
    jm = pd.read_excel(M / "jamforelse_urval.xlsx", sheet_name=None)
    so = pd.read_excel(M / "gammalt" / "overlevnadsbias.xlsx", sheet_name=None)
    sp = pd.read_excel(M / "pit" / "overlevnadsbias.xlsx", sheet_name=None)
    reg = pd.read_excel(M / "pit" / "regression.xlsx", sheet_name="koefficienter")
    reg_old = pd.read_excel(M / "gammalt" / "regression.xlsx", sheet_name="koefficienter")
    port = pd.read_excel(M / "pit" / "portfoljer.xlsx", sheet_name="alfa")
    pers = pd.read_excel(M / "pit" / "persistens.xlsx", sheet_name="ar1")
    L = []
    w = L.append

    w(f"# Results for the thesis\n")
    w(f"*What Did the Market Expect? A Reverse DCF Study of Market-Implied Growth in Swedish Large-Cap Firms, 2009–2020* "
      f"({', '.join(config.AUTHORS[:-1])} and {config.AUTHORS[-1]}). Generated {date.today().isoformat()} directly from the result files; "
      "no number is typed by hand. Medians describe the typical firm; all tests concern means (stated next to each p-value). "
      "Clustered standard errors are two-way (firm and year) with a t-distribution with G − 1 = 11 degrees of freedom "
      "(Cameron & Miller, 2015). Newey–West uses 4 lags on the 12 yearly medians (overlapping five-year windows). "
      "Significance level 0.05.\n")

    w("## Samples\n")
    w(f"- **Main sample, point-in-time:** every firm with a primary listing on Nasdaq Stockholm Large Cap at each 31 December "
      f"2009–2020 (Nasdaq's official lists), including later delisted or acquired firms, same exclusions as before. "
      f"{pitlist['ric'].nunique()} firms, {len(pit_all)} firm-years, {len(pit)} with a unique solution, "
      f"{int(pit['gap'].notna().sum())} with realized growth.")
    w(f"- **Comparison, current constituents:** the 45 firms listed on Large Cap today and since 2004. "
      f"{len(old_all)} firm-years, {len(old)} with a unique solution, {int(old['gap'].notna().sum())} with realized growth.\n")

    # RQ1
    w("## RQ1. Market-implied versus realized revenue growth\n")
    for name, ok in [("Point-in-time (main)", pit), ("Current constituents (comparison)", old)]:
        t, _ = period_table(ok, name)
        a = t[t["Period"].str.startswith("All")].iloc[0]
        same = ok[ok["gap"].notna()]
        w(f"- **{name}** ({a['Firm-years']} firm-years with both a solution and realized growth): median implied growth "
          f"{pc(same['implied_growth'].median())}, median realized five-year growth {pc(same[f'realized_cagr_{H}y'].median())}, "
          f"median gap {a['Median gap']} (descriptive, not tested). Tests of means: mean gap over all firm-years "
          f"{a['Mean gap']}, p = {a['p, clustered t(11)']} (two-way clustered, t(11)); mean of the 12 yearly medians "
          f"{a['Mean of yearly medians']}, p = {a['p, t-test on yearly medians']} (t-test on yearly medians) and "
          f"p = {a['p, Newey–West (4 lags)']} (Newey–West, 4 lags).")
    w(f"\n{fig(1)} (gap by year), {fig(2)} (implied and realized growth by year).\n")

    # RQ2
    w("## RQ2. Differences between periods\n")
    for name, ok in [("Point-in-time (main)", pit), ("Current constituents (comparison)", old)]:
        t, diff = period_table(ok, name)
        w(f"**{name}**\n")
        w(md_table(t) + "\n")
        w(f"Post-crisis minus low-rate period, difference in mean of yearly medians: {pc(diff['Medel av årsmedianer'])} "
          f"(p = {pv(diff[P_YT])}, Welch t-test on yearly medians). 2020 is a single year and cannot be tested; Newey–West "
          "is only computed for the full period.\n")
    m1 = reg[reg["Modell"].str.startswith("(1)")].set_index("Variabel")
    w(f"Regression model (1), point-in-time, mean gap relative to the low-rate period: post-crisis dummy "
      f"{pc(m1.loc['Krisen 2009–2011', 'Koefficient'])} (p = {pv(m1.loc['Krisen 2009–2011', 'p-värde Klustrade'])}), "
      f"covid dummy {pc(m1.loc['Covid 2020', 'Koefficient'])} (single year, not interpretable). {fig(1)}.\n")

    # RQ3
    w("## RQ3. Survivorship bias and the cost of capital\n")
    w("### Sample comparison\n")
    jt = jm["jamforelse"]
    rows = [{"Sample / group": r["Urval / grupp"], "Firms": r["Bolag"], "Firm-years with a solution": r["Bolagsår med lösning"],
             "Median gap": pc(r["Median gap alla år"]), "Mean gap": pc(r["Medel gap alla år"]),
             "p, clustered t(11)": pv(r.get("p kluster t(G-1)")), "p, Newey–West (4 lags)": pv(r.get("p Newey-West 4 laggar"))}
            for r in jt.to_dict("records")]
    tr = {"Point-in-time": "Point-in-time (main)", "Gamla urvalet": "Current constituents",
          "Point-in-time utan bolag som försvinner inom fem år": "Point-in-time excluding firms that disappear within five years",
          "Båda urvalen (värden från point-in-time)": "In both samples (point-in-time values)",
          "Båda urvalen (värden från gamla urvalet)": "In both samples (current-constituent values)",
          "Bara i point-in-time": "Only in point-in-time", "Bara i gamla urvalet": "Only in current constituents"}
    for r in rows:
        r["Sample / group"] = tr.get(r["Sample / group"], r["Sample / group"])
    w(md_table(pd.DataFrame(rows)) + "\n")
    w("Gap statistics use the firm-years that also have realized growth. The comparison between samples is descriptive; "
      "the tests of a difference are the dummy regressions below.\n")
    w(f"{fig(3)}.\n")
    w("### Test of the difference between groups (dummy, clustered t(11))\n")
    dts = so["skillnadstest"]
    for r in dts.to_dict("records"):
        defin = {"Nasdaqs lista 4 dec 2009 (huvudmått)": "Nasdaq list 4 Dec 2009 (main definition)",
                 "1 mdr EUR 31 dec 2009 (robusthet)": "EUR 1bn market cap 31 Dec 2009 (robustness)",
                 "1 mdr EUR 31 dec 2008 (robusthet)": "EUR 1bn market cap 31 Dec 2008 (robustness)"}.get(r["definition"], r["definition"])
        w(f"- Current constituents, entered Large Cap after 2009 minus already Large Cap, {defin}: difference in mean gap "
          f"{pc(r['skattning'])} (p = {pv(r['p'])}); medians {pc(r['median_grupp'])} versus {pc(r['median_ovriga'])}; "
          f"{r['n']} firm-years, {r['bolag_i_gruppen']} firms in the group.")
    r = sp["skillnadstest"].iloc[0]
    w(f"- Point-in-time, firms that disappear within five years minus others: difference in mean gap {pc(r['skattning'])} "
      f"(p = {pv(r['p'])}); medians {pc(r['median_grupp'])} versus {pc(r['median_ovriga'])}; {r['bolag_i_gruppen']} firms.\n")
    w("### Cost of capital\n")
    for tag, en in [("rf_golv_2pct", "2% floor on the risk-free rate"), ("mrp_fast_6pct", "Fixed 6% market risk premium")]:
        _, ok = load("pit", tag)
        t, _ = period_table(ok, en)
        w(f"- {en} (point-in-time): " + "; ".join(f"{x['Period']} median {x['Median gap']}" for x in t.to_dict("records")) + ".")
    w(f"\n{fig(4)}.\n")

    # RQ4
    w("## RQ4. Extrapolation of historical growth\n")
    q = till["fraga4_extrapolering"]
    en_dep = {"Implicit tillväxt": "Implied growth", "Faktisk femårstillväxt": "Realized five-year growth"}
    rows = [{"Dependent variable": en_dep.get(r["Beroende variabel"], "Gap (implied − realized) = b_implied − b_realized"),
             "Fixed effects": "year" if r["Fasta effekter"] == "årsdummies" else "year and firm (robustness)",
             "Coefficient on historical 5-year growth": f"{r['Koefficient historisk tillväxt']:.3f}".replace("-", "−"),
             "95% CI": f"{r['Nedre 95 %']:.3f} to {r['Övre 95 %']:.3f}".replace("-", "−"), "p, clustered t(11)": pv(r["p-värde, t(G-1)"]),
             "Firm-years": int(r["Bolagsår"])} for r in q.to_dict("records")]
    w("Point-in-time sample. Extrapolation implies a positive difference b_implied − b_realized (the gap row).\n")
    w(md_table(pd.DataFrame(rows)) + "\n")

    # TV share
    w("## Terminal value share of enterprise value\n")
    tv = till["tv_andel"]
    a = tv[tv["År"].astype(str) == "Alla år"].iloc[0]
    w(f"Point-in-time: median {pc(a['Median TV-andel'], False, 0)} of enterprise value comes from the terminal value "
      f"(mean {pc(a['Medel TV-andel'], False, 0)}; the mean is pulled up by firm-years with negative explicit-period cash flow). "
      "By year: " + ", ".join(f"{int(r['År'])}: {pc(r['Median TV-andel'], False, 0)}" for r in tv.to_dict("records")
                              if str(r["År"]) != "Alla år") + ".")
    v = till["varianter"].set_index("Variant")
    g1 = v[v.index.str.startswith("g_T = 1 %, ROIC = WACC")].iloc[0]
    g3 = v[v.index.str.startswith("g_T = 3 %, ROIC = WACC")].iloc[0]
    w(f"\nWith ROIC = WACC in the terminal period, TV = NOPAT(N+1)/WACC, so terminal growth only enters through the factor "
      f"(1 + g) in NOPAT(N+1). Terminal growth of 1% and 3% instead of 2% changes median implied growth on the same firm-years "
      f"by {pc(g1['Median ändring implicit tillväxt (pe)'], True, 2)} and {pc(g3['Median ändring implicit tillväxt (pe)'], True, 2)}. "
      "With the firm's historical return on new capital as terminal ROIC, terminal growth matters (robustness table).\n")

    # No solution
    w("## Firm-years without a solution\n")
    st = pit_all["status"].value_counts()
    en_status = {"ok": "unique solution", "ev_above_model_max": "market value above what the model can produce (growth > +100%)",
                 "multiple_roots": "two solutions", "nonpositive_margin": "non-positive operating margin",
                 "wacc_too_low": "cost of capital too close to terminal growth",
                 "missing_input:utdelning/återköp (utdelning eller återköp oklart i årsredovisningen)":
                     "dividend or buyback ambiguous in the annual report (dropped)",
                 "missing_input:utdelning/återköp (utdelning saknas)": "dividend not found (dropped)",
                 "missing_input:ev_market,market_cap": "share count ambiguous in the annual report (dropped)"}
    w("Point-in-time: " + "; ".join(f"{en_status.get(k, k)}: {n}"
                                    for k, n in st.items()) + ".")
    b = till["bortfall_sammanfattning"]
    above = b[b["grupp"] == "ev_above_model_max"]
    okr = b[b["grupp"] == "ok (lösning)"]
    if len(above) and len(okr):
        w(f"\nFirm-years above the model's upper bound have a median operating margin of {pc(above['median_marginal'].iloc[0], False)} "
          f"(versus {pc(okr['median_marginal'].iloc[0], False)} with a solution) and in "
          f"{pc(above['andel_roic_under_wacc'].iloc[0], False, 0)} of them the return on new capital is below WACC. Dropping them removes "
          "the most optimistic expectations and biases the gap towards pessimism.")
    ub = till["ovre_grans"]
    w(f"Setting them to the upper bound (+{mc.SOLVER_BOUNDS[1]:.0%}) moves the median gap from {pc(ub.iloc[0]['Median gap alla år'])} "
      f"to {pc(ub.iloc[1]['Median gap alla år'])} ({int(ub.iloc[1]['Bolagsår'])} firm-years).\n")

    # Robustness
    w("## Robustness table (point-in-time)\n")
    runs = [("", "Base case"), ("utan_B", "Excluding group B (structural events ≥ 20% of revenue)"),
            ("full_tillvaxt_scania_ica", "Scania and ICA with realized growth after delisting"),
            ("rf_golv_2pct", "2% floor on risk-free rate"), ("mrp_fast_6pct", "Fixed 6% risk premium"),
            ("horisont_5", "5-year forecast horizon"), ("evig_1pct", "Terminal growth 1%"), ("evig_3pct", "Terminal growth 3%"),
            ("roic_hist", "Historical ROIC in terminal value"), ("roic_hist_1pct", "Historical ROIC, terminal growth 1%"),
            ("roic_hist_3pct", "Historical ROIC, terminal growth 3%")]
    rows = []
    for tag, en in runs:
        _, ok = load("pit", tag)
        t, _ = period_table(ok, en)
        a = t[t["Period"].str.startswith("All")].iloc[0]
        rows.append({"Specification": en, "Firm-years": a["Firm-years"], "Median gap": a["Median gap"],
                     "Mean gap": a["Mean gap"], "2009–2011": t.iloc[0]["Median gap"], "2012–2019": t.iloc[1]["Median gap"],
                     "2020": t.iloc[2]["Median gap"], "p, clustered t(11)": a["p, clustered t(11)"],
                     "p, Newey–West (4 lags)": a["p, Newey–West (4 lags)"]})
    infl = pd.read_excel(M / "pit" / "robusthet.xlsx", sheet_name="inflationsjusterad").dropna(subset=["gap_inflation_adj"])
    t, _ = period_table(infl.rename(columns={"gap": "gap_nom"}).rename(columns={"gap_inflation_adj": "gap"}), "infl")
    a = t[t["Period"].str.startswith("All")].iloc[0]
    rows.append({"Specification": "Realized inflation replaced by 2% target", "Firm-years": a["Firm-years"],
                 "Median gap": a["Median gap"], "Mean gap": a["Mean gap"], "2009–2011": t.iloc[0]["Median gap"],
                 "2012–2019": t.iloc[1]["Median gap"], "2020": t.iloc[2]["Median gap"],
                 "p, clustered t(11)": a["p, clustered t(11)"], "p, Newey–West (4 lags)": a["p, Newey–West (4 lags)"]})
    ww = till["med_och_utan"]
    tr_ww = {"Utan bolag som försvinner inom fem år": "Excluding firms that disappear within five years",
             "Utan mycket stora händelser (över 50 %)": "Excluding very large events (> 50%)",
             "Utan båda": "Excluding both",
             "Utan bolagsår med för kort historik (sales-to-capital = årets median)": "Excluding firm-years with too short history"}
    for r in ww.to_dict("records"):
        if r["Urval"] in tr_ww:
            rows.append({"Specification": tr_ww[r["Urval"]], "Firm-years": r["Bolagsår"], "Median gap": pc(r["Median gap alla år"]),
                         "Mean gap": pc(r["Medel gap alla år"]), "2009–2011": pc(r["Median gap 2009–2011"]),
                         "2012–2019": pc(r["Median gap 2012–2019"]), "2020": pc(r["Median gap 2020"]),
                         "p, clustered t(11)": "", "p, Newey–West (4 lags)": ""})
    rows.append({"Specification": f"Firm-years above the model's upper bound set to +{mc.SOLVER_BOUNDS[1]:.0%}", "Firm-years": int(ub.iloc[1]["Bolagsår"]),
                 "Median gap": pc(ub.iloc[1]["Median gap alla år"]), "Mean gap": pc(ub.iloc[1]["Medel gap alla år"]),
                 "2009–2011": pc(ub.iloc[1]["Median gap 2009–2011"]), "2012–2019": pc(ub.iloc[1]["Median gap 2012–2019"]),
                 "2020": pc(ub.iloc[1]["Median gap 2020"]), "p, clustered t(11)": "", "p, Newey–West (4 lags)": ""})
    w(md_table(pd.DataFrame(rows)) + "\n")
    w(f"{fig(4)}. Newey–West lag choice (point-in-time, base case): " + ", ".join(
        f"{int(x.split('(')[1].split()[0])} lags p = {pv(p)}" for x, p in
        pd.read_excel(M / "pit" / "robusthet.xlsx", sheet_name="test").query(
            "mått.str.startswith('Bas') and test.str.contains('Newey')", engine="python")[["test", "p"]].itertuples(index=False)) + ".\n")

    # Other
    w("## Portfolio test, persistence and residuals\n")
    pb = port[(port["Sortering"].str.startswith("B")) & (port["Urval"] == "Hela urvalet") &
              port["Portfölj"].str.startswith("Skillnad")].iloc[0]
    w(f"- Portfolios sorted on implied growth minus the analyst forecast (information known at year-end), most underestimated "
      f"minus most overestimated: annual CAPM alpha {pc(pb['Alfa per år (×12)'])} (95% CI {pc(pb['Alfa per år, nedre 95 %'])} to "
      f"{pc(pb['Alfa per år, övre 95 %'])}, p = {pv(pb['p-värde'])}, Newey–West), equal to "
      f"{pc(pb['Alfa i andel av riskpremien'], True, 0)} of the average annual market risk premium "
      f"({pc(pb['Riskpremie per år (PwC, medel 2009–2020)'], False)}). {fig(6)}.")
    g, i = pers.iloc[0], pers.iloc[1]
    w(f"- Persistence (AR(1), clustered): gap slope {g['Persistens ρ (lutning)']:.2f} (p = {pv(g['p-värde (ρ = 0)'])}), "
      f"implied growth slope {i['Persistens ρ (lutning)']:.2f} (p = {pv(i['p-värde (ρ = 0)'])}). {fig(7)}.")
    w(f"- Residual analysis of regression model (3): {fig(5)}.\n")
    text = "\n".join(L).replace("p = < 0.001", "p < 0.001").replace("(p = < 0.001", "(p < 0.001")
    OUT.write_text(text, encoding="utf-8")
    print(f"Sparat: {OUT}")


if __name__ == "__main__":
    main()
