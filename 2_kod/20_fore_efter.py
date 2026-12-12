"""
STEG 20: Före och efter slutgranskningen.

Jämför resultaten före slutgranskningen (teknik/arkiv_fore_slutgranskning_2026-11-20/) med
de slutliga resultaten för det gamla urvalet (samma 45 bolag) och visar huvudurvalet
(point-in-time) bredvid. Markerar varje p-värde som korsar 0,05.

Sparar 3_resultat/FORE_OCH_EFTER.xlsx. Kör:  python 2_kod/20_fore_efter.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import numpy as np
import pandas as pd

import config

BEFORE = config.TEKNIK_DIR / "arkiv_fore_slutgranskning_2026-11-20"
OUT = config.SUMMARY_DIR / "FORE_OCH_EFTER.xlsx"
PERIODS = {"2009–2011": range(2009, 2012), "2012–2019": range(2012, 2020), "2020": range(2020, 2021),
           "Alla år 2009–2020": range(2009, 2021)}
RUNS = [("", "Bas"), ("_utan_B", "Utan grupp B"), ("_rf_golv_2pct", "Räntegolv 2 %"), ("_mrp_fast_6pct", "Fast premie 6 %")]


def medians(path):
    d = pd.read_csv(path)
    ok = d[d["status"] == "ok"]
    return {p: ok.loc[ok["year"].isin(ys), "gap"].median() for p, ys in PERIODS.items()} | {"bolagsår med lösning": len(ok)}


def norm_test(t):
    t = str(t)
    if t.startswith("OLS"):
        return "Kluster bolag + år"
    if "Newey" in t:
        return "Newey–West (4 laggar)" if "(4 laggar)" in t else None
    if "Welch" in t:
        return "Welch (skillnad)"
    if "t-test" in t:
        return "t-test årsmedianer"
    return None


def tests(path):
    t = pd.read_excel(path, sheet_name="test")
    t["test_n"] = t["test"].map(norm_test)
    t = t.dropna(subset=["test_n"]).drop_duplicates(["mått", "period", "test_n"])
    t["mått"] = t["mått"].str.split(":").str[0]
    return t.set_index(["mått", "period", "test_n"])[["skattning", "p"]]


def main():
    rows = []
    for sfx, name in RUNS:
        b = medians(BEFORE / f"implied_growth_long{sfx}.csv")
        a = medians(config.MELLANRESULTAT_DIR / "gammalt" / f"implied_growth_long{sfx}.csv")
        p = medians(config.MELLANRESULTAT_DIR / "pit" / f"implied_growth_long{sfx}.csv")
        for k in [*PERIODS, "bolagsår med lösning"]:
            rows.append({"Körning": name, "Period": k, "Före (gamla urvalet)": b[k], "Efter (gamla urvalet)": a[k],
                         "Ändring": a[k] - b[k], "Point-in-time (huvudurval)": p[k]})
    med = pd.DataFrame(rows)

    tb = tests(BEFORE / "robusthet.xlsx")
    ta = tests(config.MELLANRESULTAT_DIR / "gammalt" / "robusthet.xlsx")
    tp = tests(config.MELLANRESULTAT_DIR / "pit" / "robusthet.xlsx")
    j = tb.join(ta, lsuffix="_fore", rsuffix="_efter", how="outer").join(tp.add_suffix("_pit"), how="left").reset_index()
    j["korsar 0,05"] = np.where((j["p_fore"] < 0.05) != (j["p_efter"] < 0.05),
                                np.where(j["p_efter"] < 0.05, "blev säkerställt", "inte längre säkerställt"), "")
    j.loc[j["p_fore"].isna() | j["p_efter"].isna(), "korsar 0,05"] = ""
    j = j.rename(columns={"mått": "Mått", "period": "Period", "test_n": "Test"})

    rb = pd.read_excel(BEFORE / "regression.xlsx", sheet_name="koefficienter")
    ra = pd.read_excel(config.MELLANRESULTAT_DIR / "gammalt" / "regression.xlsx", sheet_name="koefficienter")
    for r in (rb, ra):
        r["Variabel"] = r["Variabel"].where(~r["Variabel"].str.startswith("Konstant"), "Konstant")
        r["Modell"] = r["Modell"].str[:3]
    reg = rb[["Modell", "Variabel", "Koefficient", "p-värde Klustrade"]].merge(
        ra[["Modell", "Variabel", "Koefficient", "p-värde Klustrade"]], on=["Modell", "Variabel"],
        suffixes=(" före", " efter"), how="outer")
    reg["korsar 0,05"] = np.where((reg["p-värde Klustrade före"] < 0.05) != (reg["p-värde Klustrade efter"] < 0.05),
                                  np.where(reg["p-värde Klustrade efter"] < 0.05, "blev säkerställt", "inte längre säkerställt"), "")
    reg.loc[reg["p-värde Klustrade före"].isna() | reg["p-värde Klustrade efter"].isna(), "korsar 0,05"] = ""
    print(reg.round(4).to_string(index=False))
    with pd.ExcelWriter(OUT, engine="openpyxl") as xw:
        med.to_excel(xw, sheet_name="Median gap", index=False)
        reg.to_excel(xw, sheet_name="Regression", index=False)
        j.to_excel(xw, sheet_name="p-värden", index=False)
        cross = pd.concat([
            j[j["korsar 0,05"] != ""].assign(Källa="Robusthetstest").rename(columns={"p_fore": "p före", "p_efter": "p efter"})
             [["Källa", "Mått", "Period", "Test", "p före", "p efter", "korsar 0,05"]],
            reg[reg["korsar 0,05"] != ""].assign(Källa="Regression", Period="", Test="Kluster bolag + år")
             .rename(columns={"Modell": "Mått", "p-värde Klustrade före": "p före", "p-värde Klustrade efter": "p efter"})
             .assign(Mått=lambda x: x["Mått"] + " " + x["Variabel"])[["Källa", "Mått", "Period", "Test", "p före", "p efter", "korsar 0,05"]]])
        cross.to_excel(xw, sheet_name="Korsar 0,05", index=False)
    from openpyxl import load_workbook
    wb = load_workbook(OUT)
    config.mark_workbook(wb, "före och efter")
    for ws in wb.worksheets:
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 22
    wb.save(OUT)
    pd.set_option("display.width", 250)
    print(med.round(4).to_string(index=False))
    print(j[j["korsar 0,05"] != ""].round(4).to_string(index=False))
    print(f"Sparat: {OUT}")


if __name__ == "__main__":
    main()
