"""
STEG 19: Jämförelse mellan point-in-time-urvalet (huvudanalys) och det gamla urvalet.

 A. Översikt: bolag, bolagsår, lösningar, median och medel av gapet per period, och
    huvudtesten (kluster bolag + år med t(G-1), Newey-West på årsmedianer).
 B. Vad urvalet i sig gör: bolagsåren delas i
      - finns i båda urvalen,
      - bara i point-in-time (bolag som var Large Cap då men inte finns i dag, eller som
        inte uppfyllde kravet "noterad sedan 2004"),
      - bara i det gamla urvalet (bolag som ännu inte var Large Cap det året).
    För bolagsår i båda urvalen jämförs också värdena direkt. De kan skilja sig lite, eftersom
    årsmedianerna för beta och sales-to-capital (som används när egen historik saknas)
    räknas inom respektive urval.

Kräver att steg 05-08 körts för båda urvalen (kor_allt.py gör det).
Sparar 3_resultat-underlag i teknik/mellanresultat/jamforelse_urval.xlsx.
Kör:  python 2_kod/19_jamforelse.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import importlib.util

import pandas as pd

import config

spec = importlib.util.spec_from_file_location("rob", config.CODE_DIR / "07_robustness.py")
rob = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rob)

PERIODS = rob.PERIODS
NAMN = {"pit": "Point-in-time", "gammalt": "Gamla urvalet"}


def load(urval):
    return pd.read_csv(config.MELLANRESULTAT_DIR / urval / "implied_growth_long.csv")


def summary_row(d, label):
    ok = d[d["status"] == "ok"]
    row = {"Urval / grupp": label, "Bolag": d["ric"].nunique(), "Bolagsår": len(d),
           "Bolagsår med lösning": len(ok), "Median gap alla år": ok["gap"].median(),
           "Medel gap alla år": ok["gap"].mean(),
           "Median implicit": ok["implied_growth"].median(), "Median faktisk 5 år": ok["realized_cagr_5y"].median()}
    for p, ys in PERIODS.items():
        row[f"Median gap {p}"] = ok.loc[ok["year"].isin(ys), "gap"].median()
    if ok["gap"].notna().sum() >= 20:
        t, _ = rob.dependence_robust_tests(ok, "gap", label)
        allt = t[t["period"] == "Alla år 2009–2020"]
        cl = allt[allt["test"].str.startswith("OLS")].iloc[0]
        nw = allt[allt["test"].str.contains("huvudval")].iloc[0]
        row.update({"Medel gap (kluster)": cl["skattning"], "p kluster t(G-1)": cl["p"],
                    "Medel av årsmedianer (NW)": nw["skattning"], "p Newey-West 4 laggar": nw["p"]})
    return row


def main():
    pit, old = load("pit"), load("gammalt")
    rows = [summary_row(pit, NAMN["pit"]), summary_row(old, NAMN["gammalt"])]
    if "forsvinner_inom_horisont" in pit:
        rows.append(summary_row(pit[~pit["forsvinner_inom_horisont"].astype(bool)],
                                "Point-in-time utan bolag som försvinner inom fem år"))

    kp, ko = set(zip(pit["ric"], pit["year"])), set(zip(old["ric"], old["year"]))
    both, only_pit, only_old = kp & ko, kp - ko, ko - kp
    sel = lambda d, keys: d[[(r, y) in keys for r, y in zip(d["ric"], d["year"])]]
    rows += [summary_row(sel(pit, both), "Båda urvalen (värden från point-in-time)"),
             summary_row(sel(old, both), "Båda urvalen (värden från gamla urvalet)"),
             summary_row(sel(pit, only_pit), "Bara i point-in-time"),
             summary_row(sel(old, only_old), "Bara i gamla urvalet")]
    table = pd.DataFrame(rows)

    j = sel(pit, both).merge(sel(old, both), on=["ric", "year"], suffixes=("_pit", "_gammalt"))
    j = j[["ric", "namn_pit", "year", "status_pit", "status_gammalt", "implied_growth_pit",
           "implied_growth_gammalt", "gap_pit", "gap_gammalt", "beta_source_pit", "s2c_source_pit"]]
    j["skillnad_implicit"] = j["implied_growth_pit"] - j["implied_growth_gammalt"]

    per_year = pd.DataFrame({
        "År": sorted(set(pit["year"]) | set(old["year"])),
    })
    per_year["Bolag point-in-time"] = per_year["År"].map(pit.groupby("year")["ric"].nunique())
    per_year["Bolag gamla urvalet"] = per_year["År"].map(old.groupby("year")["ric"].nunique())
    per_year["I båda"] = per_year["År"].map(pd.Series([y for _, y in both]).value_counts())
    per_year["Median gap point-in-time"] = per_year["År"].map(pit[pit["status"] == "ok"].groupby("year")["gap"].median())
    per_year["Median gap gamla urvalet"] = per_year["År"].map(old[old["status"] == "ok"].groupby("year")["gap"].median())

    out = config.MELLANRESULTAT_DIR / "jamforelse_urval.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        table.to_excel(xw, sheet_name="jamforelse", index=False)
        per_year.to_excel(xw, sheet_name="per_ar", index=False)
        j.to_excel(xw, sheet_name="samma_bolagsar", index=False)
    pd.set_option("display.width", 250)
    print(table.round(4).to_string(index=False))
    print(per_year.round(4).to_string(index=False))
    print(f"\nSamma bolagsår: {len(j)}, median skillnad i implicit tillväxt "
          f"{j['skillnad_implicit'].median():+.4f}, största {j['skillnad_implicit'].abs().max():.4f}")
    print(f"Sparat: {out}")


if __name__ == "__main__":
    main()
