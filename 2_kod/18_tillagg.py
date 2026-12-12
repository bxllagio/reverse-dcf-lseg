"""
STEG 18: Tilläggsanalyser efter handledarens synpunkter (december 2026), för valt urval.

 1. Terminalvärdets andel av EV, per år och i median (huvudspecifikationen).
 2. Evig tillväxt 1, 2 och 3 % med ROIC = WACC i terminalperioden. Känsligheten blir nästan
    noll: med ROIC = WACC är terminalvärdet NOPAT(N+1) / WACC, och g_T påverkar bara
    NOPAT(N+1) = R_N (1 + g_T) m (1 - t). En procentenhet högre g_T höjer därför
    terminalvärdet med ungefär en procent. Samma tester med bolagets historiska avkastning på
    ny kapital (m (1 - t) S/K) som ROIC i terminalperioden, där g_T verkligen spelar roll.
 3. Prognoshorisont 5 år i stället för 10.
 4. Bolagsår över modellens övre gräns får den övre gränsen (+100 % per år) som implicit
    tillväxt, och gapet räknas om.
 5. Bolagsår utan entydig lösning: lönsamhet, storlek, år, bransch och åt vilket håll
    bortfallet snedvrider resultatet.
 6. Forskningsfråga 4 (extrapolering): implicit och faktisk tillväxt regresseras var för sig
    på historisk femårstillväxt med årsdummies (bolagsdummies som robusthet). Skillnaden
    b_implicit - b_faktisk testas genom att regressera gapet (implicit - faktisk) på samma
    variabler: med samma bolagsår och samma förklaringsvariabler är gapets koefficient exakt
    skillnaden, och dess standardfel tar hänsyn till kovariansen. Extrapolering innebär att
    skillnaden är positiv.

Kräver att 05 körts med taggarna evig_1pct, evig_3pct, roic_hist, roic_hist_1pct,
roic_hist_3pct och horisont_5 (kor_allt.py gör det). Sparar teknik/mellanresultat/<urval>/tillagg.xlsx.
Kör:  python 2_kod/18_tillagg.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import numpy as np
import pandas as pd
import statsmodels.api as sm

import config
import model_config as mc

RES = config.RESULTS_DIR
PERIODS = {"2009–2011": range(2009, 2012), "2012–2019": range(2012, 2020), "2020": range(2020, 2021)}
H = mc.MAIN_HORIZON
VARIANTER = [  # tagg, beskrivning, g_T, terminal-ROIC
    ("", "Huvudspecifikation (N = 10, g_T = 2 %, ROIC = WACC)", 0.02, "WACC"),
    ("evig_1pct", "g_T = 1 %, ROIC = WACC", 0.01, "WACC"),
    ("evig_3pct", "g_T = 3 %, ROIC = WACC", 0.03, "WACC"),
    ("roic_hist_1pct", "g_T = 1 %, ROIC = historisk", 0.01, "historisk"),
    ("roic_hist", "g_T = 2 %, ROIC = historisk", 0.02, "historisk"),
    ("roic_hist_3pct", "g_T = 3 %, ROIC = historisk", 0.03, "historisk"),
    ("horisont_5", "Prognoshorisont 5 år (g_T = 2 %, ROIC = WACC)", 0.02, "WACC"),
]


def load(tag=""):
    f = RES / f"implied_growth_long{'_' + tag if tag else ''}.csv"
    return pd.read_csv(f) if f.exists() else None


def period_of(y):
    return next((p for p, ys in PERIODS.items() if y in ys), None)


def cluster_fit(y, X, d, use_t=True):
    groups = np.column_stack([pd.factorize(d["ric"])[0], pd.factorize(d["year"])[0]])
    return sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=use_t)


# 1 ---------------------------------------------------------------------------
def tv_share(base):
    ok = base[base["status"] == "ok"]
    per_year = ok.groupby("year")["tv_share_of_ev"].agg(["median", "mean", "count"]).reset_index()
    per_year.columns = ["År", "Median TV-andel", "Medel TV-andel", "Antal bolagsår"]
    total = pd.DataFrame([{"År": "Alla år", "Median TV-andel": ok["tv_share_of_ev"].median(),
                           "Medel TV-andel": ok["tv_share_of_ev"].mean(), "Antal bolagsår": len(ok)}])
    return pd.concat([per_year, total], ignore_index=True)


# 2-3 -------------------------------------------------------------------------
def variant_table(base):
    rows, pairs = [], []
    b_ok = base[base["status"] == "ok"].set_index(["ric", "year"])
    for tag, desc, g_T, roic in VARIANTER:
        d = base if tag == "" else load(tag)
        if d is None:
            rows.append({"Variant": desc, "Kommentar": "körning saknas"})
            continue
        ok = d[d["status"] == "ok"]
        row = {"Variant": desc, "g_T": g_T, "ROIC i terminalperioden": roic,
               "Bolagsår med lösning": len(ok),
               "Median implicit tillväxt": ok["implied_growth"].median(),
               "Median gap alla år": ok["gap"].median(), "Medel gap alla år": ok["gap"].mean()}
        for p, ys in PERIODS.items():
            row[f"Median gap {p}"] = ok.loc[ok["year"].isin(ys), "gap"].median()
        if tag:
            j = ok.set_index(["ric", "year"])[["implied_growth"]].join(
                b_ok[["implied_growth"]], rsuffix="_bas", how="inner")
            diff = j["implied_growth"] - j["implied_growth_bas"]
            row["Samma bolagsår som bas"] = len(j)
            row["Median ändring implicit tillväxt (pe)"] = diff.median()
            row["Största absoluta ändring (pe)"] = diff.abs().max()
        if "tv_share_of_ev" in ok:
            row["Median TV-andel"] = ok["tv_share_of_ev"].median()
        rows.append(row)
    return pd.DataFrame(rows)


# 4 ---------------------------------------------------------------------------
def upper_bound(base):
    d = base.copy()
    hi = mc.SOLVER_BOUNDS[1]
    above = d["status"] == "ev_above_model_max"
    d["implicit_robust"] = np.where(above, hi, d["implied_growth"])
    d["gap_robust"] = d["implicit_robust"] - d[f"realized_cagr_{H}y"]
    use = (d["status"] == "ok") | above
    rows = []
    for name, sel_ok, col in [("Huvudspecifikation (bara lösning)", d["status"] == "ok", "gap"),
                              (f"Över övre gränsen satt till +{hi:.0%}", use, "gap_robust")]:
        x = d.loc[sel_ok & d[col].notna()]
        row = {"Variant": name, "Bolagsår": len(x), "Median gap alla år": x[col].median(),
               "Medel gap alla år": x[col].mean()}
        for p, ys in PERIODS.items():
            row[f"Median gap {p}"] = x.loc[x["year"].isin(ys), col].median()
        rows.append(row)
    extra = {"Variant": "Bolagsår över övre gränsen", "Bolagsår": int(above.sum()),
             "Median gap alla år": d.loc[above, "gap_robust"].median()}
    rows.append(extra)
    return pd.DataFrame(rows)


# 4b --------------------------------------------------------------------------
def with_without(base):
    """Huvudresultatet med och utan bolagsår där faktisk tillväxt är trunkerad."""
    ok = base[base["status"] == "ok"].copy()
    ex = ok.get("forsvinner_inom_horisont", False).astype(bool)
    ev = ok.get("stor_handelse_inom_horisont", False).astype(bool)
    rows = []
    for name, sel in [("Alla bolagsår", ok),
                      ("Utan bolag som försvinner inom fem år", ok[~ex]),
                      ("Utan mycket stora händelser (över 50 %)", ok[~ev]),
                      ("Utan båda", ok[~ex & ~ev]),
                      ("Utan bolagsår med för kort historik (sales-to-capital = årets median)",
                       ok[~((ok["s2c_source"] == "årsmedian") &
                            (ok["known_years"] <= mc.SALES_TO_CAPITAL_MIN_YEARS))])]:
        row = {"Urval": name, "Bolagsår": int(sel["gap"].notna().sum()), "Bolag": sel["ric"].nunique(),
               "Median gap alla år": sel["gap"].median(), "Medel gap alla år": sel["gap"].mean()}
        for p, ys in PERIODS.items():
            row[f"Median gap {p}"] = sel.loc[sel["year"].isin(ys), "gap"].median()
        rows.append(row)
    short = ok.get("for_kort_faktisk_horisont", False).astype(bool)
    alt = ok.copy()
    alt.loc[short, "gap"] = alt.loc[short, "implied_growth"] - alt.loc[short, "realized_kort_horisont"]
    row = {"Urval": f"Med korta avkortade bolagsår (under {mc.MIN_TRUNCATED_YEARS} år, robusthet)",
           "Bolagsår": int(alt["gap"].notna().sum()), "Bolag": alt["ric"].nunique(),
           "Median gap alla år": alt["gap"].median(), "Medel gap alla år": alt["gap"].mean(),
           "Bortfallna korta bolagsår i huvudanalysen": int(short.sum())}
    for p, ys in PERIODS.items():
        row[f"Median gap {p}"] = alt.loc[alt["year"].isin(ys), "gap"].median()
    rows.append(row)
    flagged = ok[ex | ev | short][["ric", "namn", "year", "base_fiscal_year", "faktisk_till_ar",
                           "forsvinner_inom_horisont", "stor_handelse_inom_horisont", "for_kort_faktisk_horisont",
                           "implied_growth", f"realized_cagr_{H}y", "gap"]]
    return pd.DataFrame(rows), flagged


# 5 ---------------------------------------------------------------------------
def no_solution(base):
    sect = pd.read_csv(config.DATA_DIR / "bransch.csv")
    d = base.merge(sect, on="ric", how="left")
    d["grupp"] = np.where(d["status"] == "ok", "ok (lösning)", d["status"])
    d["roic_minus_wacc"] = d["incremental_roic"] - d["wacc"]
    agg = d.groupby("grupp").agg(
        bolagsår=("ric", "size"), bolag=("ric", "nunique"),
        median_marginal=("margin", "median"), median_borsvarde_msek=("market_cap", "median"),
        median_ev_omsattning=("ev_market", "median"),
        median_s2c=("s2c", "median"), andel_roic_under_wacc=("roic_minus_wacc", lambda s: (s < 0).mean()),
        median_faktisk_5ar=(f"realized_cagr_{H}y", "median"),
    ).reset_index()
    by_year = d[d["grupp"] != "ok (lösning)"].pivot_table(index="year", columns="grupp", values="ric",
                                                         aggfunc="count", fill_value=0)
    by_sector = d[d["grupp"] != "ok (lösning)"].pivot_table(index="gics_sektor", columns="grupp", values="ric",
                                                           aggfunc="count", fill_value=0)
    lst = d[d["grupp"] != "ok (lösning)"][["ric", "namn", "year", "status", "margin", "market_cap", "wacc",
                                           "incremental_roic", "s2c", f"realized_cagr_{H}y", "gics_sektor"]]
    return agg, by_year.reset_index(), by_sector.reset_index(), lst


# 6 ---------------------------------------------------------------------------
def historical_growth(base):
    rev = pd.read_csv(config.DATA_DIR / "panel_ifylld.csv").set_index(["ric", "fiscal_year"])["revenue"]
    out = []
    for r in base.itertuples():
        if pd.isna(r.base_fiscal_year):
            out.append(np.nan)
            continue
        b = int(r.base_fiscal_year)
        r0, r1 = rev.get((r.ric, b - 5), np.nan), rev.get((r.ric, b), np.nan)
        out.append((r1 / r0) ** (1 / 5) - 1 if pd.notna(r0) and pd.notna(r1) and r0 > 0 and r1 > 0 else np.nan)
    return pd.Series(out, index=base.index)


def rq4(base):
    d = base[base["status"] == "ok"].copy()
    d["hist_5ar"] = historical_growth(d)
    d = d.dropna(subset=["hist_5ar", "implied_growth", f"realized_cagr_{H}y"])
    d["faktisk"] = d[f"realized_cagr_{H}y"]
    rows = []
    for fe, fe_name in [(["year"], "årsdummies"), (["year", "ric"], "års- och bolagsdummies (robusthet)")]:
        X = pd.get_dummies(d[fe].astype(str), drop_first=True).astype(float)
        X.insert(0, "hist_5ar", d["hist_5ar"])
        X = sm.add_constant(X)
        for y, lab in [("implied_growth", "Implicit tillväxt"), ("faktisk", "Faktisk femårstillväxt"),
                       ("gap", "Gap (implicit − faktisk) = b_implicit − b_faktisk")]:
            f = cluster_fit(d[y], X, d)
            ci = f.conf_int().loc["hist_5ar"]
            rows.append({"Beroende variabel": lab, "Fasta effekter": fe_name,
                         "Koefficient historisk tillväxt": f.params["hist_5ar"],
                         "Standardfel (kluster bolag + år)": f.bse["hist_5ar"],
                         "p-värde, t(G-1)": f.pvalues["hist_5ar"], "Nedre 95 %": ci[0], "Övre 95 %": ci[1],
                         "Bolagsår": int(f.nobs), "Bolag": d["ric"].nunique(),
                         "Tolkning": "positiv skillnad = extrapolering" if lab.startswith("Gap") else ""})
    data = d[["ric", "namn", "year", "base_fiscal_year", "hist_5ar", "implied_growth", "faktisk", "gap"]]
    return pd.DataFrame(rows), data


def main():
    base = load()
    out = RES / "tillagg.xlsx"
    agg, by_year, by_sector, lst = no_solution(base)
    rq, rq_data = rq4(base)
    ww, flagged = with_without(base)
    tables = {
        "med_och_utan": ww,
        "trunkerade_bolagsar": flagged,
        "tv_andel": tv_share(base),
        "varianter": variant_table(base),
        "ovre_grans": upper_bound(base),
        "bortfall_sammanfattning": agg,
        "bortfall_per_ar": by_year,
        "bortfall_per_bransch": by_sector,
        "bortfall_lista": lst,
        "fraga4_extrapolering": rq,
        "fraga4_data": rq_data,
    }
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        for name, df in tables.items():
            df.to_excel(xw, sheet_name=name, index=False)
    pd.set_option("display.width", 250)
    for name in ["med_och_utan", "tv_andel", "varianter", "ovre_grans", "bortfall_sammanfattning", "fraga4_extrapolering"]:
        print(f"\n== {name}\n" + tables[name].round(4).to_string(index=False))
    print(f"\nSparat: {out}")


if __name__ == "__main__":
    main()
