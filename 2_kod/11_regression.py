"""
STEG 11: Regression med dummyvariabler (huvudtestet).

    gap = α + β1·Krisen(2009–11) + β2·Covid(2020) + β3·VäxteInSenare + kontrollvariabler

Referens (fångas av konstanten α): lågräntetiden 2012–2019 och bolag som redan var
Large Cap 2009. Kontrollvariabler i modell (3): riskfri ränta, log(börsvärde),
bransch (GICS, referens industri) och förvärvsintensitet (förvärv / omsättning,
senaste tre kända åren).

Tre uppsättningar standardfel sida vid sida:
  OLS (vanliga), HC1 (robusta mot heteroskedasticitet) och klustrade på bolag och år.
OBS: Covid är ett enda år. Med kluster på år finns då bara ett kluster för den
koefficienten, och dess klustrade standardfel ska inte tolkas.

Dessutom: periodmedel med 95 % konfidensintervall (utan konstant, klustrade
standardfel), som används i rapportens stapeldiagram.

Sparar teknik/mellanresultat/regression.xlsx. Kör:  python 2_kod/11_regression.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import numpy as np
import pandas as pd
import statsmodels.api as sm

import config
from rdcf.ekonometri import GROUP_SHORT, MODELS, fit, model3_vars, regression_data

COV = [("OLS", "nonrobust"), ("HC1", "HC1"), ("Klustrade", "kluster")]


def main():
    d = regression_data()
    models = {**MODELS, "(3) + Kontrollvariabler": model3_vars(d)}

    coef_rows, info_rows = [], []
    for mname, xvars in models.items():
        fits = {lab: fit(d, xvars, cov) for lab, cov in COV}
        res0, sample = fits["OLS"]
        for var in ["const", *xvars]:
            ref = "lågräntetiden" if mname.startswith("(1)") else (
                "lågräntetiden, redan Large Cap 2009" if config.URVAL == "gammalt" else "lågräntetiden, finns kvar efter fem år")
            row = {"Modell": mname, "Variabel": f"Konstant ({ref})" if var == "const" else var,
                   "Koefficient": res0.params[var]}
            for lab, _ in COV:
                r, _ = fits[lab]
                row[f"Standardfel {lab}"] = r.bse[var]
                row[f"p-värde {lab}"] = r.pvalues[var]
            coef_rows.append(row)
        info_rows.append({"Modell": mname, "Antal bolagsår": int(res0.nobs), "Antal bolag": sample["ric"].nunique(),
                          "R²": res0.rsquared, "Justerat R²": res0.rsquared_adj})

    coefs, info = pd.DataFrame(coef_rows), pd.DataFrame(info_rows)

    # Periodmedel med konfidensintervall (klustrade standardfel, ingen konstant)
    s = d.dropna(subset=["gap"]).copy()
    s["period"] = np.select([s["year"] <= 2011, s["year"] == 2020], ["2009–2011", "2020"], "2012–2019")
    X = pd.get_dummies(s["period"]).astype(float)[["2009–2011", "2012–2019", "2020"]]
    groups = np.column_stack([pd.factorize(s["ric"])[0], pd.factorize(s["year"])[0]])
    r = sm.OLS(s["gap"], X).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
    ci = r.conf_int()
    means = pd.DataFrame({"Period": X.columns, "Medelvärde gap": r.params.values,
                          "Median gap": [s.loc[s["period"] == c, "gap"].median() for c in X.columns],
                          "Nedre 95 %": ci[0].values, "Övre 95 %": ci[1].values, "p-värde": r.pvalues.values,
                          "Antal år": [3, 8, 1],
                          "Kommentar": ["", "", "Ett enda år: intervallet ska inte tolkas"]})

    out = config.RESULTS_DIR / "regression.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        coefs.to_excel(xw, sheet_name="koefficienter", index=False)
        info.to_excel(xw, sheet_name="modellinfo", index=False)
        means.to_excel(xw, sheet_name="periodmedel", index=False)
        d[["ric", "namn", "year", "gap", *models["(3) + Kontrollvariabler"]]].to_excel(
            xw, sheet_name="data", index=False)

    pd.set_option("display.width", 220)
    show = coefs.copy()
    for c in show.columns[2:]:
        show[c] = show[c].map(lambda v: f"{v:.3f}")
    print(show.to_string(index=False))
    print("\n" + info.round(3).to_string(index=False))
    print("\n" + means.round(4).to_string(index=False))
    print(f"\nSparat: {out}")


if __name__ == "__main__":
    main()
