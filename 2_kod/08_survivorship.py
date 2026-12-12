"""
STEG 8: Överlevnadsbias och bortfall genom avnotering.

GAMLA URVALET (URVAL=gammalt): urvalet bygger på dagens Large Cap. Bolag som var små 2009
och sedan växte in i Large Cap är med just för att de växte mer än väntat, vilket drar mot
"pessimism". Bolagen delas i "redan Large Cap" och "växte in senare".
  Huvudmått (beslut 2026-12-02): Nasdaqs officiella lista 4 december 2009 (Nasdaq Stockholm
  Large Cap). Robusthet: börsvärde (alla aktieslag) minst 1 miljard euro 31 dec 2009 och
  31 dec 2008, omräknat med EUR/SEK från LSEG samma dag.
  Skillnaden mellan grupperna testas DIREKT med en dummy och klustrade standardfel (bolag och
  år, t(G-1)), separat från testen av varje grupp mot noll.

POINT-IN-TIME (URVAL=pit): alla bolag är Large Cap vid värderingsdagen. Här jämförs bolagsår
där bolaget försvinner (avnoteras, köps upp) inom fem år med övriga, med en dummy
"försvinner inom fem år", och huvudresultatet visas med och utan dem.

Kör efter 05 och 07:  python 08_survivorship.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import importlib.util

import pandas as pd

import config
from lseg_utils import open_session, setup_logging
import lseg.data as ld

spec = importlib.util.spec_from_file_location("rob", config.CODE_DIR / "07_robustness.py")
rob = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rob)

RES = config.RESULTS_DIR
CUTOFF_DATES = {"large_cap_2008": "2008-12-31", "large_cap_2009": "2009-12-31"}   # EUR-gränsen (robusthet)
THRESHOLD_EUR = 1e9


def eursek(log):
    """
    EUR/SEK (mittkurs) vid varje datum, från LSEG. Sparas i teknik/data/eursek.csv första
    gången, så att steget går att köra om utan att Workspace är igång.
    """
    cache = config.DATA_DIR / "eursek.csv"
    if cache.exists():
        return pd.read_csv(cache).iloc[0].to_dict()
    open_session(log)
    out = {}
    for key, date in CUTOFF_DATES.items():
        start = (pd.Timestamp(date) - pd.Timedelta(days=10)).date().isoformat()
        h = ld.get_history("EURSEK=", interval="daily", start=start, end=date)
        out[key] = float(h["MID_PRICE"].dropna().iloc[-1])
    ld.close_session()
    pd.DataFrame([out]).to_csv(cache, index=False)
    return out


def classify(base: pd.DataFrame, fx: dict) -> pd.DataFrame:
    panel = pd.read_csv(config.DATA_DIR / "panel_ifylld.csv")
    pit = pd.read_excel(config.PIT_FILE, sheet_name="urval")
    nasdaq_2009 = set(pit.loc[pit["year"] == 2009, "ric"])
    frac = base.groupby("ric")["unlisted_share_frac"].first()
    rows = []
    for ric, f in panel.groupby("ric"):
        row = {"ric": ric, "namn": f["namn"].iloc[0], "andel_onoterade": frac.get(ric, 0.0),
               "large_cap_2009_nasdaq": ric in nasdaq_2009}
        for key, date in CUTOFF_DATES.items():
            year = int(date[:4])
            mc_listed = f.loc[f["fiscal_year"] == year, "market_cap_dec"]
            total_sek = mc_listed.iloc[0] / (1 - row["andel_onoterade"]) if len(mc_listed) else float("nan")
            row[f"borsvarde_{year}_mdr_eur"] = total_sek / fx[key] / 1e9
            row[key.replace("large_cap", "large_cap_eur")] = total_sek / fx[key] >= THRESHOLD_EUR
        rows.append(row)
    g = pd.DataFrame(rows)
    g["large_cap_2009"] = g["large_cap_2009_nasdaq"]      # huvudmått, används av steg 11-13
    return g[g["ric"].isin(base["ric"])]


def difference_test(df, flag_col, label):
    """Direkt test av skillnaden: gap = a + b * dummy, kluster bolag + år, t(G-1)."""
    import numpy as np
    import statsmodels.api as sm
    d = df[["ric", "year", "gap", flag_col]].dropna()
    X = sm.add_constant(d[flag_col].astype(float).rename(label))
    groups = np.column_stack([pd.factorize(d["ric"])[0], pd.factorize(d["year"])[0]])
    fit = sm.OLS(d["gap"], X).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
    return {"test": f"skillnad: {label} minus övriga (dummy, kluster bolag + år, t(G-1))",
            "testad_storhet": "skillnad i medelvärde bolagsår",
            "skattning": fit.params[label], "p": fit.pvalues[label],
            "median_grupp": d.loc[d[flag_col].astype(bool), "gap"].median(),
            "median_ovriga": d.loc[~d[flag_col].astype(bool), "gap"].median(),
            "n": len(d), "bolag_i_gruppen": d.loc[d[flag_col].astype(bool), "ric"].nunique()}


def main():
    log = setup_logging("08_survivorship")
    base = pd.read_csv(RES / "implied_growth_long.csv")
    ok = base[base["status"] == "ok"].copy()
    tests, summary, diffs = [], [], []

    if config.URVAL == "gammalt":
        fx = eursek(log)
        groups = classify(base, fx)
        defs = {"large_cap_2009_nasdaq": "Nasdaqs lista 4 dec 2009 (huvudmått)",
                "large_cap_eur_2009": "1 mdr EUR 31 dec 2009 (robusthet)",
                "large_cap_eur_2008": "1 mdr EUR 31 dec 2008 (robusthet)"}
        ok = ok.merge(groups[["ric"] + list(defs)], on="ric")
        for key, defname in defs.items():
            for flag, label in [(True, "redan Large Cap"), (False, "växte in senare")]:
                sub = ok[ok[key] == flag]
                t, _ = rob.dependence_robust_tests(sub, "gap", f"{label} ({defname})")
                t.insert(0, "definition", defname)
                tests.append(t)
                summary.append({"definition": defname, "grupp": label, "bolag": sub["ric"].nunique(),
                                "bolagsår": len(sub), "median_gap": sub["gap"].median(),
                                "medel_gap": sub["gap"].mean(),
                                "median_implicit": sub["implied_growth"].median(),
                                "median_faktisk_5ar": sub["realized_cagr_5y"].median()})
            ok[f"later_{key}"] = ~ok[key].astype(bool)
            r = difference_test(ok, f"later_{key}", "växte in senare")
            r["definition"] = defname
            diffs.append(r)
        extra = {"klassning_bolag": groups, "eursek": pd.DataFrame([fx])}
        print("Växte in senare (Nasdaq 2009):",
              ", ".join(groups.loc[~groups["large_cap_2009_nasdaq"], "namn"]))
    else:
        flag = "forsvinner_inom_horisont"
        ok[flag] = ok[flag].astype(bool)
        ev = ok["stor_handelse_inom_horisont"].astype(bool)
        for sel, label in [(ok, "alla bolagsår"), (ok[~ok[flag]], "utan bolag som försvinner inom fem år"),
                           (ok[ok[flag]], "bara bolag som försvinner inom fem år"),
                           (ok[~ev], "utan mycket stora händelser (över 50 %)"),
                           (ok[~ok[flag] & ~ev], "utan både försvinnande och mycket stora händelser")]:
            if len(sel) < 5:
                continue
            t, _ = rob.dependence_robust_tests(sel, "gap", label)
            t.insert(0, "definition", "försvinner inom fem år")
            tests.append(t)
            summary.append({"definition": "försvinner inom fem år", "grupp": label,
                            "bolag": sel["ric"].nunique(), "bolagsår": len(sel),
                            "median_gap": sel["gap"].median(), "medel_gap": sel["gap"].mean(),
                            "median_implicit": sel["implied_growth"].median(),
                            "median_faktisk_5ar": sel["realized_cagr_5y"].median()})
        r = difference_test(ok, flag, "försvinner inom fem år")
        r["definition"] = "försvinner inom fem år"
        diffs.append(r)
        extra = {"forsvinner": ok.loc[ok[flag], ["ric", "namn", "year", "base_fiscal_year",
                                                  "faktisk_till_ar", "implied_growth", "realized_cagr_5y", "gap"]]}

    tests = pd.concat(tests, ignore_index=True)
    summary, diffs = pd.DataFrame(summary), pd.DataFrame(diffs)
    pd.set_option("display.width", 220)
    print(summary.to_string(index=False))
    print(diffs.to_string(index=False))
    with pd.ExcelWriter(RES / "overlevnadsbias.xlsx", engine="openpyxl") as xw:
        summary.to_excel(xw, sheet_name="sammanfattning", index=False)
        diffs.to_excel(xw, sheet_name="skillnadstest", index=False)
        tests.to_excel(xw, sheet_name="test", index=False)
        for name, df in extra.items():
            df.to_excel(xw, sheet_name=name, index=False)
    print(f"\nSparat i {RES / 'overlevnadsbias.xlsx'}")


if __name__ == "__main__":
    main()
