"""
Gemensam databeredning och skattning för de ekonometriska analyserna (steg 11-14).

Allt bygger på baskörningens resultat (teknik/mellanresultat/implied_growth_long.csv)
och ändrar inget i den. Kontrollvariabler mäts med information som var känd vid
värderingsdagen 31 december år t.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

import config

SMALL_SECTORS_TO_OTHER = ("Communication Services", "Consumer Staples")   # 2 bolag var
SECTOR_SV = {
    "Industrials": "Industri", "Consumer Discretionary": "Sällanköpsvaror",
    "Information Technology": "IT", "Materials": "Material", "Health Care": "Hälsovård",
    "Övriga": "Övriga (telekom, dagligvaror)",
}
ACQ_YEARS = 3   # förvärvsintensitet: summa förvärv senaste 3 kända år / summa omsättning samma år


def acquisition_intensity(base: pd.DataFrame) -> pd.Series:
    """
    Förvärv / omsättning över de tre senaste räkenskapsåren t.o.m. basåret (känt vid t).
    LSEG har bara rader för år med förvärv, så ett saknat år räknas som 0.
    """
    acq = pd.read_csv(config.DATA_DIR / "forvarv_ifylld.csv").set_index(["ric", "fiscal_year"])["acquisitions"]
    rev = pd.read_csv(config.DATA_DIR / "panel_ifylld.csv").set_index(["ric", "fiscal_year"])["revenue"]
    out = []
    for r in base.itertuples():
        if pd.isna(r.base_fiscal_year):
            out.append(np.nan)
            continue
        yrs = range(int(r.base_fiscal_year) - ACQ_YEARS + 1, int(r.base_fiscal_year) + 1)
        a = sum(-acq.get((r.ric, y), 0.0) for y in yrs)            # utbetalning = negativt tal
        s = sum(rev.get((r.ric, y), np.nan) for y in yrs)
        out.append(a / s if s and s > 0 else np.nan)
    return pd.Series(out, index=base.index)


def regression_data() -> pd.DataFrame:
    """En rad per bolagsår med lösning: gap, dummies och kontrollvariabler."""
    base = pd.read_csv(config.RESULTS_DIR / "implied_growth_long.csv")
    d = base[base["status"] == "ok"].copy()
    if config.URVAL == "gammalt":
        klass = pd.read_excel(config.RESULTS_DIR / "overlevnadsbias.xlsx", sheet_name="klassning_bolag")
        d = d.merge(klass[["ric", "large_cap_2009"]], on="ric", how="left")
    sect = pd.read_csv(config.DATA_DIR / "bransch.csv")
    sect["sektor"] = sect["gics_sektor"].where(~sect["gics_sektor"].isin(SMALL_SECTORS_TO_OTHER), "Övriga")
    d = d.merge(sect[["ric", "sektor"]], on="ric", how="left")

    d["Krisen 2009–2011"] = d["year"].between(2009, 2011).astype(float)
    d["Covid 2020"] = (d["year"] == 2020).astype(float)
    if config.URVAL == "gammalt":
        d[GROUP_VAR] = (~d["large_cap_2009"].astype(bool)).astype(float)
    else:
        d[GROUP_VAR] = d["forsvinner_inom_horisont"].astype(bool).astype(float)
    d["Riskfri ränta"] = d["rf"]
    d["Log börsvärde"] = np.log(d["market_cap"])
    d["Förvärvsintensitet"] = acquisition_intensity(d)
    for s in sorted(d["sektor"].dropna().unique()):
        if s != "Industrials":                                   # referens: industri
            d[f"Bransch: {SECTOR_SV.get(s, s)}"] = (d["sektor"] == s).astype(float)
    return d


# Gruppvariabeln: i gamla urvalet "växte in i Large Cap senare", i point-in-time
# "försvinner inom fem år" (alla bolag är där Large Cap vid värderingsdagen).
GROUP_VAR = "Växte in i Large Cap senare" if config.URVAL == "gammalt" else "Försvinner inom fem år"
GROUP_SHORT = "Växte in senare" if config.URVAL == "gammalt" else "Försvinner inom 5 år"
MODELS = {
    "(1) Perioder": ["Krisen 2009–2011", "Covid 2020"],
    f"(2) + {GROUP_SHORT}": ["Krisen 2009–2011", "Covid 2020", GROUP_VAR],
}


def model3_vars(d):
    return MODELS[f"(2) + {GROUP_SHORT}"] + ["Riskfri ränta", "Log börsvärde", "Förvärvsintensitet"] + \
        [c for c in d.columns if c.startswith("Bransch: ")]


def fit(d: pd.DataFrame, xvars, cov="nonrobust"):
    """OLS med konstant. cov: 'nonrobust', 'HC1' eller 'kluster' (bolag och år)."""
    s = d.dropna(subset=["gap", *xvars])
    X = sm.add_constant(s[xvars].astype(float))
    if cov == "kluster":
        groups = np.column_stack([pd.factorize(s["ric"])[0], pd.factorize(s["year"])[0]])
        return sm.OLS(s["gap"], X).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True), s
    return sm.OLS(s["gap"], X).fit(cov_type=cov), s
